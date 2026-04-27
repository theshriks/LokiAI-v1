"""Tests for JobExecutionService."""
import pytest
import asyncio
import tempfile
import shutil
import sys
from pathlib import Path
from hypothesis import given, strategies as st
from hypothesis.strategies import text, integers, dictionaries

from services.job_execution_service import JobExecutionService
from models.jobs import CuratorJobParams, DataDesignerJobParams


# ============================================================================
# Unit Tests for Curator Job Execution
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_curator_job_execution_success():
    """Test successful curator job execution with echo command."""
    service = JobExecutionService()
    
    # Use echo command as a simple test
    params = CuratorJobParams(
        input_path="/tmp/input",
        output_path="/tmp/output",
        config={"test": "value"}
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock the command to use echo instead of nemo_curator
    # We'll create a simple test by patching the command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        # Replace command with echo for testing
        test_command = ["echo", "test output"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_curator_job(params, capture_output, timeout=5)
    
    assert result.status == "success"
    assert result.exit_code == 0
    assert len(output_lines) > 0


@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_curator_job_execution_failure():
    """Test curator job execution with failing command."""
    service = JobExecutionService()
    
    params = CuratorJobParams(
        input_path="/tmp/input",
        output_path="/tmp/output",
        config={}
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock with a failing command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        # Use a command that will fail
        test_command = ["false"]  # false command always exits with 1
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_curator_job(params, capture_output, timeout=5)
    
    assert result.status == "failed"
    assert result.exit_code != 0


@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_curator_job_timeout():
    """Test curator job execution timeout."""
    service = JobExecutionService()
    
    params = CuratorJobParams(
        input_path="/tmp/input",
        output_path="/tmp/output",
        config={}
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock with a long-running command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        # Use sleep command that will timeout
        test_command = ["sleep", "10"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_curator_job(params, capture_output, timeout=1)
    
    assert result.status == "failed"
    assert "timed out" in result.error_message.lower()


# ============================================================================
# Unit Tests for DataDesigner Job Execution
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_datadesigner_job_execution_success():
    """Test successful DataDesigner job execution."""
    service = JobExecutionService()
    
    params = DataDesignerJobParams(
        input_path="/tmp/input",
        output_path="/tmp/output",
        config={"test": "value"}
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock the command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        test_command = ["echo", "datadesigner output"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_datadesigner_job(params, capture_output, timeout=5)
    
    assert result.status == "success"
    assert result.exit_code == 0


# ============================================================================
# Property Tests for Curator Job Execution
# ============================================================================

@given(
    input_path=text(min_size=1, max_size=50),
    output_path=text(min_size=1, max_size=50),
    config=dictionaries(
        keys=text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz'),
        values=text(min_size=1, max_size=20),
        min_size=0,
        max_size=5
    )
)
@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_property_curator_job_streams_output(input_path, output_path, config):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 19: Job Execution Streams Output
    
    For any long-running job (Curator or DataDesigner), output should be streamed
    to the client in real-time as it's produced.
    
    **Validates: Requirements 12.2, 12.3, 12.5**
    """
    service = JobExecutionService()
    
    params = CuratorJobParams(
        input_path=input_path,
        output_path=output_path,
        config=config
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        """Callback that captures output lines."""
        output_lines.append(line)
    
    # Mock with echo command that produces output
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        # Echo multiple lines to test streaming
        test_command = ["sh", "-c", "echo line1; echo line2; echo line3"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_curator_job(params, capture_output, timeout=5)
    
    # Property: Output should be streamed (callback should be called)
    assert len(output_lines) > 0, "Output callback should receive lines"
    
    # Property: Each line should be a string
    assert all(isinstance(line, str) for line in output_lines), "All output lines should be strings"


@given(
    input_path=text(min_size=1, max_size=50),
    output_path=text(min_size=1, max_size=50),
    config=dictionaries(
        keys=text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz'),
        values=text(min_size=1, max_size=20),
        min_size=0,
        max_size=5
    )
)
@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_property_curator_job_returns_status_and_files(input_path, output_path, config):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 20: Job Completion Returns Status and Files
    
    For any completed job, the final result should include status, exit_code, and output_files.
    
    **Validates: Requirements 12.2, 12.3, 12.5**
    """
    service = JobExecutionService()
    
    params = CuratorJobParams(
        input_path=input_path,
        output_path=output_path,
        config=config
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock with successful command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        test_command = ["echo", "success"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_curator_job(params, capture_output, timeout=5)
    
    # Property: Result must have required fields
    assert hasattr(result, 'status'), "Result must have status field"
    assert hasattr(result, 'exit_code'), "Result must have exit_code field"
    assert hasattr(result, 'output_files'), "Result must have output_files field"
    assert hasattr(result, 'job_id'), "Result must have job_id field"
    
    # Property: Status must be one of the valid values
    assert result.status in ["success", "failed", "cancelled"], "Status must be valid"
    
    # Property: Exit code must be an integer
    assert isinstance(result.exit_code, int), "Exit code must be an integer"
    
    # Property: Output files must be a list
    assert isinstance(result.output_files, list), "Output files must be a list"


@given(
    input_path=text(min_size=1, max_size=50),
    output_path=text(min_size=1, max_size=50),
    config=dictionaries(
        keys=text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz'),
        values=text(min_size=1, max_size=20),
        min_size=0,
        max_size=5
    )
)
@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_property_curator_job_uses_provided_parameters(input_path, output_path, config):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 21: Job Execution Uses Provided Parameters
    
    For any job execution request, the job should be executed with the parameters
    provided in the request.
    
    **Validates: Requirements 12.2, 12.3, 12.5**
    """
    service = JobExecutionService()
    
    params = CuratorJobParams(
        input_path=input_path,
        output_path=output_path,
        config=config
    )
    
    output_lines = []
    captured_command = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Capture the command that would be executed
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        captured_command.extend(command)
        # Use echo to simulate success
        test_command = ["echo", "test"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_curator_job(params, capture_output, timeout=5)
    
    # Property: Command should include the provided input_path
    assert any(input_path in str(arg) for arg in captured_command), \
        "Command should include input_path parameter"
    
    # Property: Command should include the provided output_path
    assert any(output_path in str(arg) for arg in captured_command), \
        "Command should include output_path parameter"
    
    # Property: Command should include config parameters
    for key, value in config.items():
        # Config keys should appear as --key in command
        assert any(f"--{key}" in str(arg) for arg in captured_command), \
            f"Command should include config key: {key}"


# ============================================================================
# Property Tests for DataDesigner Job Execution
# ============================================================================

@given(
    input_path=text(min_size=1, max_size=50),
    output_path=text(min_size=1, max_size=50),
    config=dictionaries(
        keys=text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz'),
        values=text(min_size=1, max_size=20),
        min_size=0,
        max_size=5
    )
)
@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_property_datadesigner_job_streams_output(input_path, output_path, config):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 19: Job Execution Streams Output
    
    For any long-running job (Curator or DataDesigner), output should be streamed
    to the client in real-time as it's produced.
    
    **Validates: Requirements 13.2, 13.3, 13.5**
    """
    service = JobExecutionService()
    
    params = DataDesignerJobParams(
        input_path=input_path,
        output_path=output_path,
        config=config
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock with echo command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        test_command = ["sh", "-c", "echo line1; echo line2"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_datadesigner_job(params, capture_output, timeout=5)
    
    # Property: Output should be streamed
    assert len(output_lines) > 0, "Output callback should receive lines"
    assert all(isinstance(line, str) for line in output_lines), "All output lines should be strings"


@given(
    input_path=text(min_size=1, max_size=50),
    output_path=text(min_size=1, max_size=50),
    config=dictionaries(
        keys=text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz'),
        values=text(min_size=1, max_size=20),
        min_size=0,
        max_size=5
    )
)
@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_property_datadesigner_job_returns_status_and_files(input_path, output_path, config):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 20: Job Completion Returns Status and Files
    
    For any completed job, the final result should include status, exit_code, and output_files.
    
    **Validates: Requirements 13.2, 13.3, 13.5**
    """
    service = JobExecutionService()
    
    params = DataDesignerJobParams(
        input_path=input_path,
        output_path=output_path,
        config=config
    )
    
    output_lines = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Mock with successful command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        test_command = ["echo", "success"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_datadesigner_job(params, capture_output, timeout=5)
    
    # Property: Result must have required fields
    assert hasattr(result, 'status'), "Result must have status field"
    assert hasattr(result, 'exit_code'), "Result must have exit_code field"
    assert hasattr(result, 'output_files'), "Result must have output_files field"
    assert hasattr(result, 'job_id'), "Result must have job_id field"
    
    # Property: Status must be valid
    assert result.status in ["success", "failed", "cancelled"], "Status must be valid"
    
    # Property: Exit code must be an integer
    assert isinstance(result.exit_code, int), "Exit code must be an integer"
    
    # Property: Output files must be a list
    assert isinstance(result.output_files, list), "Output files must be a list"


@given(
    input_path=text(min_size=1, max_size=50),
    output_path=text(min_size=1, max_size=50),
    config=dictionaries(
        keys=text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz'),
        values=text(min_size=1, max_size=20),
        min_size=0,
        max_size=5
    )
)
@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform == "win32", reason="Job execution tests require Unix-like shell commands")
async def test_property_datadesigner_job_uses_provided_parameters(input_path, output_path, config):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 21: Job Execution Uses Provided Parameters
    
    For any job execution request, the job should be executed with the parameters
    provided in the request.
    
    **Validates: Requirements 13.2, 13.3, 13.5**
    """
    service = JobExecutionService()
    
    params = DataDesignerJobParams(
        input_path=input_path,
        output_path=output_path,
        config=config
    )
    
    output_lines = []
    captured_command = []
    
    async def capture_output(line: str):
        output_lines.append(line)
    
    # Capture the command
    original_execute = service._execute_job
    
    async def mock_execute(job_id, command, output_callback, timeout, job_type):
        captured_command.extend(command)
        test_command = ["echo", "test"]
        return await original_execute(job_id, test_command, output_callback, timeout, job_type)
    
    service._execute_job = mock_execute
    
    result = await service.execute_datadesigner_job(params, capture_output, timeout=5)
    
    # Property: Command should include provided parameters
    assert any(input_path in str(arg) for arg in captured_command), \
        "Command should include input_path parameter"
    
    assert any(output_path in str(arg) for arg in captured_command), \
        "Command should include output_path parameter"
    
    for key, value in config.items():
        assert any(f"--{key}" in str(arg) for arg in captured_command), \
            f"Command should include config key: {key}"
