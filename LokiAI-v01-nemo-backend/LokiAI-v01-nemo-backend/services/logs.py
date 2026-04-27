"""Log Parser Service for NeMo training logs."""
import asyncio
import re
from pathlib import Path
from typing import Callable, Awaitable, Optional
from datetime import datetime
import aiofiles
from models.logs import LogEntry


class LogParserService:
    """Service for parsing and streaming NeMo training logs."""
    
    def __init__(self):
        """Initialize the log parser service."""
        # Regex pattern for NeMo log format
        # Example: [NeMo I 2024-01-15 10:30:45 trainer:123] Training started
        # Example: [NeMo I 2024-01-15 10:30:46 trainer:456] Epoch 1/10 - loss: 0.5, accuracy: 0.85
        # Note: We expect exactly one space after ] as separator, rest is part of message
        self.log_pattern = re.compile(
            r'\[NeMo\s+(?P<level>[IWED])\s+'
            r'(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})'
            r'\s+(?P<module>[^\]]+)\] '
            r'(?P<message>.*)'
        )
        
        # Regex pattern for extracting metrics from message
        # Example: "loss: 0.5, accuracy: 0.85, lr: 0.001"
        self.metrics_pattern = re.compile(
            r'(?P<key>[a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(?P<value>[-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)'
        )
    
    async def stream_logs(
        self,
        log_file: Path,
        callback: Callable[[LogEntry], Awaitable[None]]
    ) -> None:
        """
        Parse log file and stream entries in real-time.
        
        Implements tail-like behavior for real-time streaming.
        Handles log rotation gracefully.
        
        Args:
            log_file: Path to the log file to stream
            callback: Async callback function to receive parsed log entries
            
        Raises:
            FileNotFoundError: If log file does not exist
        """
        if not log_file.exists():
            raise FileNotFoundError(f"Log file not found: {log_file}")
        
        # Track file position and inode for rotation detection
        last_position = 0
        last_inode = log_file.stat().st_ino
        
        try:
            while True:
                # Check if file was rotated (inode changed)
                try:
                    current_inode = log_file.stat().st_ino
                    if current_inode != last_inode:
                        # File was rotated, start from beginning of new file
                        last_position = 0
                        last_inode = current_inode
                except FileNotFoundError:
                    # File doesn't exist yet after rotation, wait and retry
                    await asyncio.sleep(0.1)
                    continue
                
                # Read new lines from file
                async with aiofiles.open(log_file, 'r') as f:
                    # Seek to last position
                    await f.seek(last_position)
                    
                    # Read all new lines
                    while True:
                        line = await f.readline()
                        if not line:
                            # No more lines, update position and break
                            last_position = await f.tell()
                            break
                        
                        # Parse the line
                        log_entry = self.parse_log_line(line.rstrip('\n\r'))
                        if log_entry:
                            # Stream the parsed entry
                            await callback(log_entry)
                        
                        # Update position
                        last_position = await f.tell()
                
                # Check if file was truncated (size smaller than position)
                try:
                    file_size = log_file.stat().st_size
                    if file_size < last_position:
                        # File was truncated, start from beginning
                        last_position = 0
                except FileNotFoundError:
                    # File doesn't exist, reset position
                    last_position = 0
                
                # Wait a bit before checking for new lines
                await asyncio.sleep(0.1)
                
        except asyncio.CancelledError:
            # Graceful shutdown
            pass
    
    def parse_log_line(self, line: str) -> Optional[LogEntry]:
        """
        Parse single NeMo log line into structured entry.
        
        Args:
            line: Raw log line string
            
        Returns:
            LogEntry if line is parseable, None otherwise
        """
        if not line:
            return None
        
        # Try to match the log pattern
        match = self.log_pattern.match(line)
        if not match:
            # Line doesn't match NeMo log format, skip silently
            return None
        
        # Extract basic fields
        level_map = {
            'I': 'INFO',
            'W': 'WARNING',
            'E': 'ERROR',
            'D': 'DEBUG'
        }
        
        level = level_map.get(match.group('level'), 'INFO')
        timestamp_str = match.group('timestamp')
        message = match.group('message')
        
        # Parse timestamp
        try:
            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            # Invalid timestamp format, skip
            return None
        
        # Extract metrics from message if present
        metrics = None
        metric_matches = list(self.metrics_pattern.finditer(message))
        if metric_matches:
            metrics = {}
            for metric_match in metric_matches:
                key = metric_match.group('key')
                value_str = metric_match.group('value')
                try:
                    value = float(value_str)
                    metrics[key] = value
                except ValueError:
                    # Skip invalid metric values
                    pass
        
        return LogEntry(
            timestamp=timestamp,
            level=level,
            message=message,
            metrics=metrics
        )
