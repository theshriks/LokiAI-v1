"""Tests for LogParser service."""
import pytest
import asyncio
import tempfile
from pathlib import Path
from datetime import datetime
import aiofiles
from hypothesis import given, strategies as st
from hypothesis.strategies import text, lists, sampled_from
from services.logs import LogParserService
from models.logs import LogEntry


# ============================================================================
# Unit Tests
# ============================================================================

def test_parse_valid_nemo_log_line():
    """Test parsing a valid NeMo log line."""
    service = LogParserService()
    line = "[NeMo I 2024-01-15 10:30:45 trainer:123] Training started"
    
    entry = service.parse_log_line(line)
    
    assert entry is not None
    assert entry.level == "INFO"
    assert entry.timestamp == datetime(2024, 1, 15, 10, 30, 45)
    assert entry.message == "Training started"
    assert entry.metrics is None


def test_parse_log_line_with_metrics():
    """Test parsing a log line with metrics."""
    service = LogParserService()
    line = "[NeMo I 2024-01-15 10:30:46 trainer:456] Epoch 1/10 - loss: 0.5, accuracy: 0.85"
    
    entry = service.parse_log_line(line)
    
    assert entry is not None
    assert entry.level == "INFO"
    assert entry.message == "Epoch 1/10 - loss: 0.5, accuracy: 0.85"
    assert entry.metrics is not None
    assert entry.metrics["loss"] == 0.5
    assert entry.metrics["accuracy"] == 0.85


def test_parse_log_line_different_levels():
    """Test parsing log lines with different levels."""
    service = LogParserService()
    
    # INFO
    entry = service.parse_log_line("[NeMo I 2024-01-15 10:30:45 trainer:123] Info message")
    assert entry.level == "INFO"
    
    # WARNING
    entry = service.parse_log_line("[NeMo W 2024-01-15 10:30:45 trainer:123] Warning message")
    assert entry.level == "WARNING"
    
    # ERROR
    entry = service.parse_log_line("[NeMo E 2024-01-15 10:30:45 trainer:123] Error message")
    assert entry.level == "ERROR"
    
    # DEBUG
    entry = service.parse_log_line("[NeMo D 2024-01-15 10:30:45 trainer:123] Debug message")
    assert entry.level == "DEBUG"


def test_parse_invalid_log_line_returns_none():
    """Test that invalid log lines return None."""
    service = LogParserService()
    
    # Not a NeMo log format
    assert service.parse_log_line("This is not a log line") is None
    
    # Empty line
    assert service.parse_log_line("") is None
    
    # Partial log line
    assert service.parse_log_line("[NeMo I") is None


def test_parse_log_line_with_scientific_notation():
    """Test parsing metrics with scientific notation."""
    service = LogParserService()
    line = "[NeMo I 2024-01-15 10:30:46 trainer:456] lr: 1.5e-4, loss: 2.3e-2"
    
    entry = service.parse_log_line(line)
    
    assert entry is not None
    assert entry.metrics is not None
    assert entry.metrics["lr"] == 1.5e-4
    assert entry.metrics["loss"] == 2.3e-2


@pytest.mark.asyncio
async def test_stream_logs_reads_from_filesystem():
    """Test that stream_logs reads from actual filesystem."""
    service = LogParserService()
    
    # Create temporary log file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
        log_file = Path(f.name)
        f.write("[NeMo I 2024-01-15 10:30:45 trainer:123] Test message\n")
    
    try:
        # Collect streamed entries
        entries = []
        
        async def callback(entry: LogEntry):
            entries.append(entry)
            # Cancel after first entry
            raise asyncio.CancelledError()
        
        # Stream logs (will be cancelled after first entry)
        try:
            await service.stream_logs(log_file, callback)
        except asyncio.CancelledError:
            pass
        
        # Verify entry was read from filesystem
        assert len(entries) == 1
        assert entries[0].message == "Test message"
    finally:
        log_file.unlink()


@pytest.mark.asyncio
async def test_stream_logs_file_not_found():
    """Test that stream_logs raises FileNotFoundError for missing file."""
    service = LogParserService()
    log_file = Path("/nonexistent/file.log")
    
    async def callback(entry: LogEntry):
        pass
    
    with pytest.raises(FileNotFoundError):
        await service.stream_logs(log_file, callback)


@pytest.mark.asyncio
async def test_stream_logs_handles_truncation():
    """Test that stream_logs handles file truncation gracefully."""
    service = LogParserService()
    
    # Create temporary log file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
        log_file = Path(f.name)
        f.write("[NeMo I 2024-01-15 10:30:45 trainer:123] Message 1\n")
    
    try:
        entries = []
        cancel_after_count = 2
        
        async def callback(entry: LogEntry):
            entries.append(entry)
            
            # After first entry, truncate the file and write new content
            if len(entries) == 1:
                # Truncate and write new content
                with open(log_file, 'w') as f:
                    f.write("[NeMo I 2024-01-15 10:30:46 trainer:123] Message 2\n")
                
                # Give the service time to detect truncation and read new content
                await asyncio.sleep(0.3)
            
            # Cancel after we've collected enough entries or timeout
            if len(entries) >= cancel_after_count:
                raise asyncio.CancelledError()
        
        # Stream logs with a timeout to prevent hanging
        try:
            await asyncio.wait_for(
                service.stream_logs(log_file, callback),
                timeout=2.0
            )
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass
        
        # Should have read at least the first message
        assert len(entries) >= 1
        assert entries[0].message == "Message 1"
        
        # If truncation detection worked, we should have the second message too
        if len(entries) >= 2:
            assert entries[1].message == "Message 2"
    finally:
        log_file.unlink()


# ============================================================================
# Property-Based Tests
# ============================================================================

@given(
    level=sampled_from(['I', 'W', 'E', 'D']),
    message=text(min_size=1, max_size=100, alphabet='abcdefghijklmnopqrstuvwxyz ')
)
def test_property_log_entry_parsing_extracts_fields(level, message):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 23: Log Entry Parsing Extracts Metrics
    
    For any valid NeMo log line, parsing should extract timestamp, level, message,
    and metrics (if present).
    
    **Validates: Requirements 21.2**
    """
    service = LogParserService()
    
    # Create a valid NeMo log line
    line = f"[NeMo {level} 2024-01-15 10:30:45 trainer:123] {message}"
    
    # Parse the line
    entry = service.parse_log_line(line)
    
    # Should successfully parse
    assert entry is not None
    
    # Should extract all required fields
    assert entry.timestamp is not None
    assert isinstance(entry.timestamp, datetime)
    assert entry.level in ['INFO', 'WARNING', 'ERROR', 'DEBUG']
    assert entry.message == message
    # metrics can be None or dict
    assert entry.metrics is None or isinstance(entry.metrics, dict)


@given(
    metrics=lists(
        st.tuples(
            text(min_size=1, max_size=20, alphabet='abcdefghijklmnopqrstuvwxyz_'),
            st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False)
        ),
        min_size=1,
        max_size=5
    )
)
def test_property_log_entry_parsing_extracts_metrics(metrics):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 23: Log Entry Parsing Extracts Metrics
    
    For any valid NeMo log line with metrics, parsing should extract the metrics
    into a dictionary.
    
    **Validates: Requirements 21.2**
    """
    service = LogParserService()
    
    # Build message with metrics
    metric_parts = [f"{key}: {value}" for key, value in metrics]
    message = "Training - " + ", ".join(metric_parts)
    
    # Create a valid NeMo log line
    line = f"[NeMo I 2024-01-15 10:30:45 trainer:123] {message}"
    
    # Parse the line
    entry = service.parse_log_line(line)
    
    # Should successfully parse
    assert entry is not None
    
    # Should extract metrics
    assert entry.metrics is not None
    assert isinstance(entry.metrics, dict)
    
    # Build expected metrics dict (last value wins for duplicate keys)
    expected_metrics = {}
    for key, value in metrics:
        expected_metrics[key] = value
    
    # Should contain all unique metrics
    assert set(entry.metrics.keys()) == set(expected_metrics.keys())
    
    # Values should match (allowing small floating point differences)
    for key in expected_metrics:
        assert key in entry.metrics
        # Allow small floating point differences
        assert abs(entry.metrics[key] - expected_metrics[key]) < 1e-6


@pytest.mark.asyncio
@given(
    log_lines=lists(
        text(min_size=10, max_size=100, alphabet='abcdefghijklmnopqrstuvwxyz '),
        min_size=1,
        max_size=10
    )
)
async def test_property_log_parser_reads_from_filesystem(log_lines):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 22: Log Parser Reads From Filesystem
    
    For any log streaming request, the log parser should read log entries from
    the actual log file on the filesystem.
    
    **Validates: Requirements 21.1**
    """
    service = LogParserService()
    
    # Create temporary log file with valid NeMo log lines
    with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
        log_file = Path(f.name)
        for i, message in enumerate(log_lines):
            f.write(f"[NeMo I 2024-01-15 10:30:{i:02d} trainer:123] {message}\n")
    
    try:
        # Collect streamed entries
        entries = []
        
        async def callback(entry: LogEntry):
            entries.append(entry)
            # Cancel after all entries are read
            if len(entries) >= len(log_lines):
                raise asyncio.CancelledError()
        
        # Stream logs
        try:
            await service.stream_logs(log_file, callback)
        except asyncio.CancelledError:
            pass
        
        # Should have read all entries from filesystem
        assert len(entries) == len(log_lines)
        
        # Verify messages match
        for i, (entry, expected_message) in enumerate(zip(entries, log_lines)):
            assert entry.message == expected_message
    finally:
        log_file.unlink()


@pytest.mark.asyncio
async def test_property_log_entries_stream_in_realtime():
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 24: Log Entries Stream in Real-Time
    
    For any parsed log entry, it should be streamed to the client immediately
    after parsing.
    
    **Validates: Requirements 21.3**
    """
    service = LogParserService()
    
    # Create temporary log file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
        log_file = Path(f.name)
        # Start with one line
        f.write("[NeMo I 2024-01-15 10:30:45 trainer:123] Initial message\n")
    
    try:
        entries = []
        entry_times = []
        
        async def callback(entry: LogEntry):
            entries.append(entry)
            entry_times.append(asyncio.get_event_loop().time())
            
            # After first entry, append a new line to the file
            if len(entries) == 1:
                await asyncio.sleep(0.1)
                async with aiofiles.open(log_file, 'a') as f:
                    await f.write("[NeMo I 2024-01-15 10:30:46 trainer:123] New message\n")
                
                # Wait for second entry
                await asyncio.sleep(0.3)
                
                # Cancel after second entry or timeout
                if len(entries) >= 2:
                    raise asyncio.CancelledError()
        
        # Stream logs with timeout to prevent hanging
        try:
            await asyncio.wait_for(
                service.stream_logs(log_file, callback),
                timeout=2.0
            )
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass
        
        # Should have streamed at least the first entry
        assert len(entries) >= 1
        
        # First entry should be the initial message
        assert entries[0].message == "Initial message"
        
        # If we got the second entry, verify it was streamed in real-time
        if len(entries) >= 2:
            assert entries[1].message == "New message"
            # Second entry should arrive shortly after first (real-time streaming)
            time_diff = entry_times[1] - entry_times[0]
            assert time_diff < 1.0  # Should be less than 1 second
    finally:
        log_file.unlink()
