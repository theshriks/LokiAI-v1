"""Job Execution Service for running long-running NeMo Curator and DataDesigner jobs."""
import asyncio
import uuid
from pathlib import Path
from typing import Callable, Awaitable, Optional, List
import signal

from models.jobs import CuratorJobParams, DataDesignerJobParams, JobResult
from exceptions import JobExecutionError


class JobExecutionService:
    """Service for executing long-running NeMo Curator and DataDesigner jobs."""
    
    def __init__(self, default_timeout: int = 3600):
        """Initialize the JobExecutionService.
        
        Args:
            default_timeout: Default timeout in seconds for job execution (default: 1 hour)
        """
        self.default_timeout = default_timeout
        self._active_processes = {}
    
    async def execute_curator_job(
        self,
        params: CuratorJobParams,
        output_callback: Callable[[str], Awaitable[None]],
        timeout: Optional[int] = None
    ) -> JobResult:
        """Execute NeMo Curator job with streaming output.
        
        Args:
            params: Curator job parameters including input_path, output_path, and config
            output_callback: Async callback function to receive real-time output lines
            timeout: Optional timeout in seconds (uses default_timeout if None)
            
        Returns:
            JobResult with status, exit_code, output_files, and error_message
            
        Raises:
            JobExecutionError: If job execution fails
        """
        job_id = str(uuid.uuid4())
        timeout_seconds = timeout if timeout is not None else self.default_timeout
        
        # Build command for NeMo Curator
        # Format: nemo_curator --input <input_path> --output <output_path> [config options]
        command = ["nemo_curator", "--input", params.input_path, "--output", params.output_path]
        
        # Add config parameters as command-line arguments
        for key, value in params.config.items():
            command.append(f"--{key}")
            command.append(str(value))
        
        # Execute the job
        return await self._execute_job(
            job_id=job_id,
            command=command,
            output_callback=output_callback,
            timeout=timeout_seconds,
            job_type="curator"
        )
    
    async def execute_datadesigner_job(
        self,
        params: DataDesignerJobParams,
        output_callback: Callable[[str], Awaitable[None]],
        timeout: Optional[int] = None
    ) -> JobResult:
        """Execute DataDesigner job with streaming output.
        
        Args:
            params: DataDesigner job parameters including input_path, output_path, and config
            output_callback: Async callback function to receive real-time output lines
            timeout: Optional timeout in seconds (uses default_timeout if None)
            
        Returns:
            JobResult with status, exit_code, output_files, and error_message
            
        Raises:
            JobExecutionError: If job execution fails
        """
        job_id = str(uuid.uuid4())
        timeout_seconds = timeout if timeout is not None else self.default_timeout
        
        # Build command for DataDesigner
        # Format: datadesigner --input <input_path> --output <output_path> [config options]
        command = ["datadesigner", "--input", params.input_path, "--output", params.output_path]
        
        # Add config parameters as command-line arguments
        for key, value in params.config.items():
            command.append(f"--{key}")
            command.append(str(value))
        
        # Execute the job
        return await self._execute_job(
            job_id=job_id,
            command=command,
            output_callback=output_callback,
            timeout=timeout_seconds,
            job_type="datadesigner"
        )
    
    async def _execute_job(
        self,
        job_id: str,
        command: List[str],
        output_callback: Callable[[str], Awaitable[None]],
        timeout: int,
        job_type: str
    ) -> JobResult:
        """Execute a job subprocess with streaming output.
        
        Args:
            job_id: Unique job identifier
            command: Command and arguments to execute
            output_callback: Async callback for output lines
            timeout: Timeout in seconds
            job_type: Type of job ("curator" or "datadesigner")
            
        Returns:
            JobResult with execution details
            
        Raises:
            JobExecutionError: If job execution fails
        """
        process = None
        stdout_lines = []
        stderr_lines = []
        
        try:
            # Create subprocess with asyncio
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Store process for potential cancellation
            self._active_processes[job_id] = process
            
            # Create tasks for reading stdout and stderr
            async def read_stdout():
                """Read and stream stdout."""
                if process.stdout:
                    async for line in process.stdout:
                        line_str = line.decode('utf-8', errors='replace').rstrip()
                        stdout_lines.append(line_str)
                        await output_callback(line_str)
            
            async def read_stderr():
                """Read and stream stderr."""
                if process.stderr:
                    async for line in process.stderr:
                        line_str = line.decode('utf-8', errors='replace').rstrip()
                        stderr_lines.append(line_str)
                        await output_callback(f"[STDERR] {line_str}")
            
            # Run output readers and wait for process with timeout
            try:
                await asyncio.wait_for(
                    asyncio.gather(
                        read_stdout(),
                        read_stderr(),
                        process.wait()
                    ),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                # Timeout occurred - terminate the process
                await self._terminate_process(process)
                
                return JobResult(
                    job_id=job_id,
                    status="failed",
                    exit_code=-1,
                    output_files=[],
                    error_message=f"Job execution timed out after {timeout} seconds"
                )
            
            # Get exit code
            exit_code = process.returncode
            
            # Determine status based on exit code
            if exit_code == 0:
                status = "success"
                error_message = None
            else:
                status = "failed"
                error_message = "\n".join(stderr_lines) if stderr_lines else f"Process exited with code {exit_code}"
            
            # Find output files (scan output directory)
            output_files = []
            if exit_code == 0:
                # Extract output path from command
                try:
                    output_idx = command.index("--output")
                    if output_idx + 1 < len(command):
                        output_path = Path(command[output_idx + 1])
                        if output_path.exists():
                            if output_path.is_dir():
                                # List files in output directory
                                output_files = [str(f) for f in output_path.iterdir() if f.is_file()]
                            else:
                                # Single output file
                                output_files = [str(output_path)]
                except (ValueError, IndexError):
                    # --output not found in command
                    pass
            
            return JobResult(
                job_id=job_id,
                status=status,
                exit_code=exit_code,
                output_files=output_files,
                error_message=error_message
            )
        
        except asyncio.CancelledError:
            # Job was cancelled
            if process:
                await self._terminate_process(process)
            
            return JobResult(
                job_id=job_id,
                status="cancelled",
                exit_code=-1,
                output_files=[],
                error_message="Job was cancelled"
            )
        
        except Exception as e:
            # Unexpected error during execution
            if process:
                await self._terminate_process(process)
            
            raise JobExecutionError(
                f"Failed to execute {job_type} job",
                details={
                    "job_id": job_id,
                    "command": " ".join(command),
                    "error": str(e)
                }
            )
        
        finally:
            # Clean up process from active processes
            if job_id in self._active_processes:
                del self._active_processes[job_id]
    
    async def _terminate_process(self, process: asyncio.subprocess.Process) -> None:
        """Terminate a subprocess gracefully.
        
        Args:
            process: The subprocess to terminate
        """
        try:
            # Try graceful termination first (SIGTERM)
            process.terminate()
            
            # Wait up to 5 seconds for graceful shutdown
            try:
                await asyncio.wait_for(process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                # Force kill if graceful termination didn't work (SIGKILL)
                process.kill()
                await process.wait()
        
        except ProcessLookupError:
            # Process already terminated
            pass
    
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job.
        
        Args:
            job_id: ID of the job to cancel
            
        Returns:
            True if job was found and cancelled, False if job not found
        """
        if job_id in self._active_processes:
            process = self._active_processes[job_id]
            await self._terminate_process(process)
            return True
        return False
