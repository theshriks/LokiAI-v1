"""Tests for CheckpointManager service."""
import pytest
from pathlib import Path
import tempfile
import shutil
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
import httpx

from services.checkpoint_manager import CheckpointManager
from exceptions import FilesystemError, AuthenticationError, NetworkError
from models.checkpoint import DownloadProgress, CheckpointMetadata, CheckpointComparison


@pytest.fixture
def temp_checkpoint_dir():
    """Create temporary directory for checkpoint tests."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


def test_scan_empty_directory(temp_checkpoint_dir):
    """Test scanning an empty checkpoint directory returns empty list."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    checkpoints = manager.scan_checkpoints()
    assert checkpoints == []


def test_scan_creates_directory_if_not_exists():
    """Test that scan_checkpoints creates directory if it doesn't exist."""
    with tempfile.TemporaryDirectory() as temp_dir:
        nonexistent_dir = Path(temp_dir) / "new_checkpoints"
        assert not nonexistent_dir.exists()
        
        manager = CheckpointManager(str(nonexistent_dir))
        checkpoints = manager.scan_checkpoints()
        
        assert nonexistent_dir.exists()
        assert checkpoints == []


def test_scan_with_nemo_checkpoints(temp_checkpoint_dir):
    """Test scanning directory with .nemo checkpoint files."""
    # Create test checkpoint files
    (temp_checkpoint_dir / "model1.nemo").write_text("fake checkpoint data")
    (temp_checkpoint_dir / "model2.nemo").write_text("fake checkpoint data")
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    checkpoints = manager.scan_checkpoints()
    
    assert len(checkpoints) == 2
    assert all(cp.file_type == ".nemo" for cp in checkpoints)
    assert all(cp.name in ["model1.nemo", "model2.nemo"] for cp in checkpoints)


def test_scan_with_ckpt_checkpoints(temp_checkpoint_dir):
    """Test scanning directory with .ckpt checkpoint files."""
    # Create test checkpoint files
    (temp_checkpoint_dir / "checkpoint1.ckpt").write_text("fake checkpoint data")
    (temp_checkpoint_dir / "checkpoint2.ckpt").write_text("fake checkpoint data")
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    checkpoints = manager.scan_checkpoints()
    
    assert len(checkpoints) == 2
    assert all(cp.file_type == ".ckpt" for cp in checkpoints)


def test_scan_with_mixed_checkpoints(temp_checkpoint_dir):
    """Test scanning directory with both .nemo and .ckpt files."""
    # Create test checkpoint files
    (temp_checkpoint_dir / "model1.nemo").write_text("fake checkpoint")
    (temp_checkpoint_dir / "model2.ckpt").write_text("fake checkpoint")
    (temp_checkpoint_dir / "readme.txt").write_text("not a checkpoint")
    (temp_checkpoint_dir / "config.yaml").write_text("not a checkpoint")
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    checkpoints = manager.scan_checkpoints()
    
    # Should only find checkpoint files, not other files
    assert len(checkpoints) == 2
    assert all(cp.file_type in [".nemo", ".ckpt"] for cp in checkpoints)


def test_checkpoint_metadata_structure(temp_checkpoint_dir):
    """Test that checkpoint metadata has all required fields."""
    # Create test checkpoint file
    checkpoint_file = temp_checkpoint_dir / "test_model.nemo"
    checkpoint_file.write_text("fake checkpoint data")
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    checkpoints = manager.scan_checkpoints()
    
    assert len(checkpoints) == 1
    cp = checkpoints[0]
    
    # Verify all required fields are present
    assert cp.id is not None and len(cp.id) > 0
    assert cp.name == "test_model.nemo"
    assert cp.path == str(checkpoint_file.absolute())
    assert cp.size_bytes > 0
    assert isinstance(cp.modified_at, datetime)
    assert cp.file_type == ".nemo"


def test_scan_with_custom_directory(temp_checkpoint_dir):
    """Test scanning a custom directory passed as parameter."""
    # Create a subdirectory with checkpoints
    custom_dir = temp_checkpoint_dir / "custom"
    custom_dir.mkdir()
    (custom_dir / "model.nemo").write_text("fake checkpoint")
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    checkpoints = manager.scan_checkpoints(directory=custom_dir)
    
    assert len(checkpoints) == 1
    assert checkpoints[0].name == "model.nemo"


def test_delete_checkpoint_success(temp_checkpoint_dir):
    """Test successfully deleting a checkpoint file."""
    # Create a checkpoint file
    checkpoint_file = temp_checkpoint_dir / "model.nemo"
    checkpoint_file.write_text("fake checkpoint data")
    assert checkpoint_file.exists()
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    result = manager.delete_checkpoint(checkpoint_file)
    
    assert result is True
    assert not checkpoint_file.exists()


def test_delete_checkpoint_with_string_path(temp_checkpoint_dir):
    """Test deleting a checkpoint using string path."""
    # Create a checkpoint file
    checkpoint_file = temp_checkpoint_dir / "model.ckpt"
    checkpoint_file.write_text("fake checkpoint data")
    assert checkpoint_file.exists()
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    result = manager.delete_checkpoint(str(checkpoint_file))
    
    assert result is True
    assert not checkpoint_file.exists()


def test_delete_checkpoint_nonexistent_file(temp_checkpoint_dir):
    """Test deleting a file that doesn't exist raises FilesystemError."""
    nonexistent_file = temp_checkpoint_dir / "nonexistent.nemo"
    assert not nonexistent_file.exists()
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    with pytest.raises(FilesystemError) as exc_info:
        manager.delete_checkpoint(nonexistent_file)
    
    assert "does not exist" in str(exc_info.value)


def test_delete_checkpoint_directory_not_file(temp_checkpoint_dir):
    """Test deleting a directory (not a file) raises FilesystemError."""
    # Create a subdirectory
    subdir = temp_checkpoint_dir / "subdir"
    subdir.mkdir()
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    with pytest.raises(FilesystemError) as exc_info:
        manager.delete_checkpoint(subdir)
    
    assert "not a file" in str(exc_info.value)


# NGC Download Tests

def test_download_from_ngc_success(temp_checkpoint_dir):
    """Test successful NGC model download with progress updates."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    # Mock response data
    mock_content = b"fake model checkpoint data" * 1000  # ~26KB
    
    # Track progress callbacks
    progress_updates = []
    
    def progress_callback(progress: DownloadProgress):
        progress_updates.append(progress)
    
    # Mock httpx client and response
    with patch('httpx.Client') as mock_client_class:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"Content-Length": str(len(mock_content))}
        mock_response.iter_bytes = Mock(return_value=[mock_content[i:i+8192] for i in range(0, len(mock_content), 8192)])
        
        mock_stream_context = MagicMock()
        mock_stream_context.__enter__ = Mock(return_value=mock_response)
        mock_stream_context.__exit__ = Mock(return_value=False)
        
        mock_client = MagicMock()
        mock_client.stream = Mock(return_value=mock_stream_context)
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download
        result_path = manager.download_from_ngc(
            model_id="nvidia/nemo/test_model",
            api_key="test_api_key",
            progress_callback=progress_callback
        )
        
        # Verify file was created
        assert result_path.exists()
        assert result_path.name == "test_model.nemo"
        assert result_path.read_bytes() == mock_content
        
        # Verify progress updates were sent
        assert len(progress_updates) > 0
        
        # Verify progress structure
        for progress in progress_updates:
            assert isinstance(progress, DownloadProgress)
            assert progress.bytes_downloaded >= 0
            assert progress.total_bytes == len(mock_content)
            assert 0 <= progress.percentage <= 100
            assert progress.speed_mbps >= 0
        
        # Verify final progress shows completion
        final_progress = progress_updates[-1]
        assert final_progress.bytes_downloaded == len(mock_content)
        assert final_progress.percentage == 100.0


def test_download_from_ngc_authentication_error_401(temp_checkpoint_dir):
    """Test NGC download with invalid API key (401 response)."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    def progress_callback(progress: DownloadProgress):
        pass
    
    # Mock httpx client with 401 response
    with patch('httpx.Client') as mock_client_class:
        mock_response = MagicMock()
        mock_response.status_code = 401
        
        mock_stream_context = MagicMock()
        mock_stream_context.__enter__ = Mock(return_value=mock_response)
        mock_stream_context.__exit__ = Mock(return_value=False)
        
        mock_client = MagicMock()
        mock_client.stream = Mock(return_value=mock_stream_context)
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download and expect AuthenticationError
        with pytest.raises(AuthenticationError) as exc_info:
            manager.download_from_ngc(
                model_id="nvidia/nemo/test_model",
                api_key="invalid_key",
                progress_callback=progress_callback
            )
        
        assert "invalid" in str(exc_info.value).lower()


def test_download_from_ngc_authentication_error_403(temp_checkpoint_dir):
    """Test NGC download with forbidden access (403 response)."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    def progress_callback(progress: DownloadProgress):
        pass
    
    # Mock httpx client with 403 response
    with patch('httpx.Client') as mock_client_class:
        mock_response = MagicMock()
        mock_response.status_code = 403
        
        mock_stream_context = MagicMock()
        mock_stream_context.__enter__ = Mock(return_value=mock_response)
        mock_stream_context.__exit__ = Mock(return_value=False)
        
        mock_client = MagicMock()
        mock_client.stream = Mock(return_value=mock_stream_context)
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download and expect AuthenticationError
        with pytest.raises(AuthenticationError) as exc_info:
            manager.download_from_ngc(
                model_id="nvidia/nemo/test_model",
                api_key="forbidden_key",
                progress_callback=progress_callback
            )
        
        assert "invalid" in str(exc_info.value).lower() or "access" in str(exc_info.value).lower()


def test_download_from_ngc_network_error_404(temp_checkpoint_dir):
    """Test NGC download with model not found (404 response)."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    def progress_callback(progress: DownloadProgress):
        pass
    
    # Mock httpx client with 404 response
    with patch('httpx.Client') as mock_client_class:
        mock_response = MagicMock()
        mock_response.status_code = 404
        
        mock_stream_context = MagicMock()
        mock_stream_context.__enter__ = Mock(return_value=mock_response)
        mock_stream_context.__exit__ = Mock(return_value=False)
        
        mock_client = MagicMock()
        mock_client.stream = Mock(return_value=mock_stream_context)
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download and expect NetworkError
        with pytest.raises(NetworkError) as exc_info:
            manager.download_from_ngc(
                model_id="nvidia/nemo/nonexistent_model",
                api_key="valid_key",
                progress_callback=progress_callback
            )
        
        assert "404" in str(exc_info.value)


def test_download_from_ngc_network_timeout(temp_checkpoint_dir):
    """Test NGC download with network timeout."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    def progress_callback(progress: DownloadProgress):
        pass
    
    # Mock httpx client with timeout exception
    with patch('httpx.Client') as mock_client_class:
        mock_client = MagicMock()
        mock_client.stream = Mock(side_effect=httpx.TimeoutException("Request timed out"))
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download and expect NetworkError
        with pytest.raises(NetworkError) as exc_info:
            manager.download_from_ngc(
                model_id="nvidia/nemo/test_model",
                api_key="valid_key",
                progress_callback=progress_callback
            )
        
        assert "timed out" in str(exc_info.value).lower()


def test_download_from_ngc_network_connection_error(temp_checkpoint_dir):
    """Test NGC download with network connection error."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    def progress_callback(progress: DownloadProgress):
        pass
    
    # Mock httpx client with connection error
    with patch('httpx.Client') as mock_client_class:
        mock_client = MagicMock()
        mock_client.stream = Mock(side_effect=httpx.ConnectError("Connection failed"))
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download and expect NetworkError
        with pytest.raises(NetworkError) as exc_info:
            manager.download_from_ngc(
                model_id="nvidia/nemo/test_model",
                api_key="valid_key",
                progress_callback=progress_callback
            )
        
        assert "network" in str(exc_info.value).lower() or "connection" in str(exc_info.value).lower()


def test_download_from_ngc_creates_checkpoint_directory(temp_checkpoint_dir):
    """Test that download creates checkpoint directory if it doesn't exist."""
    # Use a non-existent subdirectory
    new_checkpoint_dir = temp_checkpoint_dir / "new_checkpoints"
    assert not new_checkpoint_dir.exists()
    
    manager = CheckpointManager(str(new_checkpoint_dir))
    
    mock_content = b"fake model data"
    
    def progress_callback(progress: DownloadProgress):
        pass
    
    # Mock httpx client
    with patch('httpx.Client') as mock_client_class:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"Content-Length": str(len(mock_content))}
        mock_response.iter_bytes = Mock(return_value=[mock_content])
        
        mock_stream_context = MagicMock()
        mock_stream_context.__enter__ = Mock(return_value=mock_response)
        mock_stream_context.__exit__ = Mock(return_value=False)
        
        mock_client = MagicMock()
        mock_client.stream = Mock(return_value=mock_stream_context)
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download
        result_path = manager.download_from_ngc(
            model_id="nvidia/nemo/test_model",
            api_key="test_api_key",
            progress_callback=progress_callback
        )
        
        # Verify directory was created
        assert new_checkpoint_dir.exists()
        assert result_path.exists()
        assert result_path.parent == new_checkpoint_dir


def test_download_from_ngc_progress_callback_receives_updates(temp_checkpoint_dir):
    """Test that progress callback receives multiple updates during download."""
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    # Create larger mock content to ensure multiple chunks
    mock_content = b"x" * 50000  # 50KB
    
    progress_updates = []
    
    def progress_callback(progress: DownloadProgress):
        progress_updates.append(progress)
    
    # Mock httpx client
    with patch('httpx.Client') as mock_client_class:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"Content-Length": str(len(mock_content))}
        # Split into multiple chunks to trigger multiple progress updates
        chunks = [mock_content[i:i+8192] for i in range(0, len(mock_content), 8192)]
        mock_response.iter_bytes = Mock(return_value=chunks)
        
        mock_stream_context = MagicMock()
        mock_stream_context.__enter__ = Mock(return_value=mock_response)
        mock_stream_context.__exit__ = Mock(return_value=False)
        
        mock_client = MagicMock()
        mock_client.stream = Mock(return_value=mock_stream_context)
        
        mock_client_context = MagicMock()
        mock_client_context.__enter__ = Mock(return_value=mock_client)
        mock_client_context.__exit__ = Mock(return_value=False)
        
        mock_client_class.return_value = mock_client_context
        
        # Execute download
        manager.download_from_ngc(
            model_id="nvidia/nemo/test_model",
            api_key="test_api_key",
            progress_callback=progress_callback
        )
        
        # Verify multiple progress updates were received
        assert len(progress_updates) >= len(chunks)
        
        # Verify progress increases monotonically
        for i in range(1, len(progress_updates)):
            assert progress_updates[i].bytes_downloaded >= progress_updates[i-1].bytes_downloaded
        
        # Verify all progress updates have correct structure
        for progress in progress_updates:
            assert progress.bytes_downloaded <= progress.total_bytes
            assert 0 <= progress.percentage <= 100
            assert progress.speed_mbps >= 0




# Property-Based Tests using Hypothesis

from hypothesis import given, strategies as st


@given(
    st.lists(
        st.tuples(
            st.text(
                min_size=1,
                max_size=50,
                alphabet=st.characters(
                    blacklist_categories=('Cs', 'Cc'),
                    blacklist_characters='/\\:*?"<>|'
                )
            ),
            st.sampled_from([".nemo", ".ckpt"])
        ),
        min_size=0,
        max_size=20
    )
)
def test_property_scan_completeness(checkpoint_files):
    """
    **Validates: Requirements 1.1, 1.2, 10.2**
    
    Property 1: Filesystem Scan Completeness
    
    For any directory containing .nemo and .ckpt files, scanning the directory
    should return metadata for all checkpoint files present.
    
    This property test generates random lists of checkpoint files with various
    names and extensions, creates them in a temporary directory, and verifies
    that scan_checkpoints() finds all of them.
    """
    # Create a fresh temporary directory for each test example
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        
        # Create checkpoint files with generated names
        created_files = []
        for filename, ext in checkpoint_files:
            # Sanitize filename to be filesystem-safe
            safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
            if not safe_filename:  # If sanitization resulted in empty string
                safe_filename = "file"
            
            file_path = temp_checkpoint_dir / f"{safe_filename}{ext}"
            
            # Handle potential duplicate filenames by appending counter
            counter = 1
            while file_path.exists():
                file_path = temp_checkpoint_dir / f"{safe_filename}_{counter}{ext}"
                counter += 1
            
            file_path.write_text("fake checkpoint data")
            created_files.append(file_path)
        
        # Scan the directory
        manager = CheckpointManager(str(temp_checkpoint_dir))
        checkpoints = manager.scan_checkpoints()
        
        # Property 1: Should find exactly the same number of checkpoints as created
        assert len(checkpoints) == len(created_files), \
            f"Expected {len(created_files)} checkpoints, but found {len(checkpoints)}"
        
        # Property 2: All returned checkpoints should have required metadata fields
        for cp in checkpoints:
            assert cp.id is not None and len(cp.id) > 0, "Checkpoint ID should not be empty"
            assert cp.name, "Checkpoint name should not be empty"
            assert cp.path, "Checkpoint path should not be empty"
            assert cp.size_bytes >= 0, "Checkpoint size should be non-negative"
            assert cp.modified_at is not None, "Checkpoint modified_at should not be None"
            assert cp.file_type in [".nemo", ".ckpt"], \
                f"Checkpoint file_type should be .nemo or .ckpt, got {cp.file_type}"
        
        # Property 3: All created files should be represented in the scan results
        scanned_names = {cp.name for cp in checkpoints}
        created_names = {f.name for f in created_files}
        assert scanned_names == created_names, \
            f"Scanned files {scanned_names} don't match created files {created_names}"


@given(
    st.lists(
        st.tuples(
            st.text(
                min_size=1,
                max_size=50,
                alphabet=st.characters(
                    blacklist_categories=('Cs', 'Cc'),
                    blacklist_characters='/\\:*?"<>|'
                )
            ),
            st.sampled_from([".nemo", ".ckpt"]),
            st.integers(min_value=0, max_value=1000000)  # File size in bytes
        ),
        min_size=1,  # At least one checkpoint file
        max_size=20
    )
)
def test_property_checkpoint_metadata_structure(checkpoint_files):
    """
    **Validates: Requirements 1.2**
    
    Property 3: Checkpoint Metadata Structure
    
    For any checkpoint file returned by the scan operation, the metadata should
    include name, size, path, modified_at, and file_type fields.
    
    This property test generates random checkpoint files with various names,
    extensions, and sizes, creates them in a temporary directory, and verifies
    that each checkpoint returned by scan_checkpoints() has all required
    metadata fields with correct types and values.
    """
    # Create a fresh temporary directory for each test example
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        
        # Create checkpoint files with generated names and sizes
        created_files = []
        for filename, ext, size in checkpoint_files:
            # Sanitize filename to be filesystem-safe
            safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
            if not safe_filename:  # If sanitization resulted in empty string
                safe_filename = "file"
            
            file_path = temp_checkpoint_dir / f"{safe_filename}{ext}"
            
            # Handle potential duplicate filenames by appending counter
            counter = 1
            while file_path.exists():
                file_path = temp_checkpoint_dir / f"{safe_filename}_{counter}{ext}"
                counter += 1
            
            # Write file with specified size
            file_path.write_bytes(b"x" * size)
            created_files.append((file_path, size, ext))
        
        # Scan the directory
        manager = CheckpointManager(str(temp_checkpoint_dir))
        checkpoints = manager.scan_checkpoints()
        
        # Verify we got checkpoints back
        assert len(checkpoints) > 0, "Should have found at least one checkpoint"
        assert len(checkpoints) == len(created_files), \
            f"Expected {len(created_files)} checkpoints, but found {len(checkpoints)}"
        
        # Property: Every checkpoint must have all required metadata fields
        for cp in checkpoints:
            # Field 1: name - must be non-empty string
            assert hasattr(cp, 'name'), "Checkpoint must have 'name' field"
            assert isinstance(cp.name, str), f"name must be string, got {type(cp.name)}"
            assert len(cp.name) > 0, "name must not be empty"
            
            # Field 2: size_bytes - must be non-negative integer
            assert hasattr(cp, 'size_bytes'), "Checkpoint must have 'size_bytes' field"
            assert isinstance(cp.size_bytes, int), \
                f"size_bytes must be int, got {type(cp.size_bytes)}"
            assert cp.size_bytes >= 0, f"size_bytes must be non-negative, got {cp.size_bytes}"
            
            # Field 3: path - must be non-empty string representing absolute path
            assert hasattr(cp, 'path'), "Checkpoint must have 'path' field"
            assert isinstance(cp.path, str), f"path must be string, got {type(cp.path)}"
            assert len(cp.path) > 0, "path must not be empty"
            assert Path(cp.path).is_absolute(), f"path must be absolute, got {cp.path}"
            
            # Field 4: modified_at - must be datetime object
            assert hasattr(cp, 'modified_at'), "Checkpoint must have 'modified_at' field"
            assert isinstance(cp.modified_at, datetime), \
                f"modified_at must be datetime, got {type(cp.modified_at)}"
            
            # Field 5: file_type - must be .nemo or .ckpt
            assert hasattr(cp, 'file_type'), "Checkpoint must have 'file_type' field"
            assert isinstance(cp.file_type, str), \
                f"file_type must be string, got {type(cp.file_type)}"
            assert cp.file_type in [".nemo", ".ckpt"], \
                f"file_type must be .nemo or .ckpt, got {cp.file_type}"
            
            # Verify the metadata matches the actual file
            file_path = Path(cp.path)
            assert file_path.exists(), f"File path {cp.path} should exist"
            assert file_path.name == cp.name, \
                f"name {cp.name} should match filename {file_path.name}"
            assert file_path.suffix == cp.file_type, \
                f"file_type {cp.file_type} should match extension {file_path.suffix}"
            
            # Verify size matches what we created
            actual_size = file_path.stat().st_size
            assert cp.size_bytes == actual_size, \
                f"size_bytes {cp.size_bytes} should match actual size {actual_size}"


@given(
    st.lists(
        st.tuples(
            st.text(
                min_size=1,
                max_size=50,
                alphabet=st.characters(
                    blacklist_categories=('Cs', 'Cc'),
                    blacklist_characters='/\\:*?"<>|'
                )
            ),
            st.sampled_from([".nemo", ".ckpt"])
        ),
        min_size=1,  # At least one checkpoint file
        max_size=20
    )
)
def test_property_checkpoint_deletion_removes_file(checkpoint_files):
    """
    **Validates: Requirements 2.3, 2.4**
    
    Property 2: Checkpoint Deletion Removes File
    
    For any existing checkpoint file, when deletion is requested and succeeds,
    the file should no longer exist on the filesystem.
    
    This property test generates random checkpoint files with various names and
    extensions, creates them in a temporary directory, deletes each one using
    delete_checkpoint(), and verifies that:
    1. The method returns True (success)
    2. The file no longer exists on the filesystem
    """
    # Create a fresh temporary directory for each test example
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        
        # Create checkpoint files with generated names
        created_files = []
        for filename, ext in checkpoint_files:
            # Sanitize filename to be filesystem-safe
            safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
            if not safe_filename:  # If sanitization resulted in empty string
                safe_filename = "file"
            
            file_path = temp_checkpoint_dir / f"{safe_filename}{ext}"
            
            # Handle potential duplicate filenames by appending counter
            counter = 1
            while file_path.exists():
                file_path = temp_checkpoint_dir / f"{safe_filename}_{counter}{ext}"
                counter += 1
            
            file_path.write_text("fake checkpoint data")
            created_files.append(file_path)
        
        # Create checkpoint manager
        manager = CheckpointManager(str(temp_checkpoint_dir))
        
        # Property: For each existing checkpoint file, deletion should succeed
        # and the file should no longer exist
        for file_path in created_files:
            # Verify file exists before deletion
            assert file_path.exists(), f"File {file_path} should exist before deletion"
            
            # Delete the checkpoint
            result = manager.delete_checkpoint(file_path)
            
            # Property 1: delete_checkpoint should return True on success
            assert result is True, \
                f"delete_checkpoint should return True for {file_path}, got {result}"
            
            # Property 2: File should no longer exist on filesystem
            assert not file_path.exists(), \
                f"File {file_path} should not exist after deletion"
        
        # Verify all files were deleted
        remaining_files = list(temp_checkpoint_dir.glob("*"))
        assert len(remaining_files) == 0, \
            f"All checkpoint files should be deleted, but {len(remaining_files)} remain"


# Property-Based Tests for NGC Download (Properties 12, 13, 14)

@given(
    st.text(min_size=5, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        min_codepoint=ord('a'), max_codepoint=ord('z')
    )).map(lambda s: f"nvidia/nemo/{s}"),  # Generate valid model IDs
    st.integers(min_value=1000, max_value=1000000),  # File size in bytes
    st.text(min_size=20, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd')
    ))  # API key
)
def test_property_download_progress_streaming(model_id, file_size, api_key):
    """
    **Validates: Requirements 3.2, 3.3**
    
    Property 12: Download Progress Streaming
    
    For any NGC model download, progress updates should be streamed to the client
    with bytes_downloaded, total_bytes, and percentage fields.
    
    This property test verifies that:
    1. Progress updates are sent during download
    2. Each update contains bytes_downloaded, total_bytes, percentage, and speed_mbps
    3. bytes_downloaded increases monotonically
    4. Final progress shows 100% completion
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        manager = CheckpointManager(str(temp_checkpoint_dir))
        
        # Create mock content with specified size
        mock_content = b"x" * file_size
        
        # Track progress updates
        progress_updates = []
        
        def progress_callback(progress: DownloadProgress):
            progress_updates.append(progress)
        
        # Mock httpx client
        with patch('httpx.Client') as mock_client_class:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"Content-Length": str(file_size)}
            
            # Split into chunks to simulate streaming
            chunk_size = 8192
            chunks = [mock_content[i:i+chunk_size] for i in range(0, len(mock_content), chunk_size)]
            mock_response.iter_bytes = Mock(return_value=chunks)
            
            mock_stream_context = MagicMock()
            mock_stream_context.__enter__ = Mock(return_value=mock_response)
            mock_stream_context.__exit__ = Mock(return_value=False)
            
            mock_client = MagicMock()
            mock_client.stream = Mock(return_value=mock_stream_context)
            
            mock_client_context = MagicMock()
            mock_client_context.__enter__ = Mock(return_value=mock_client)
            mock_client_context.__exit__ = Mock(return_value=False)
            
            mock_client_class.return_value = mock_client_context
            
            # Execute download
            result_path = manager.download_from_ngc(
                model_id=model_id,
                api_key=api_key,
                progress_callback=progress_callback
            )
            
            # Property 1: Progress updates should be sent
            assert len(progress_updates) > 0, \
                "At least one progress update should be sent during download"
            
            # Property 2: Each progress update must have required fields
            for progress in progress_updates:
                assert isinstance(progress, DownloadProgress), \
                    f"Progress must be DownloadProgress instance, got {type(progress)}"
                
                # Field: bytes_downloaded
                assert hasattr(progress, 'bytes_downloaded'), \
                    "Progress must have bytes_downloaded field"
                assert isinstance(progress.bytes_downloaded, int), \
                    f"bytes_downloaded must be int, got {type(progress.bytes_downloaded)}"
                assert progress.bytes_downloaded >= 0, \
                    f"bytes_downloaded must be non-negative, got {progress.bytes_downloaded}"
                
                # Field: total_bytes
                assert hasattr(progress, 'total_bytes'), \
                    "Progress must have total_bytes field"
                assert isinstance(progress.total_bytes, int), \
                    f"total_bytes must be int, got {type(progress.total_bytes)}"
                assert progress.total_bytes == file_size, \
                    f"total_bytes should be {file_size}, got {progress.total_bytes}"
                
                # Field: percentage
                assert hasattr(progress, 'percentage'), \
                    "Progress must have percentage field"
                assert isinstance(progress.percentage, (int, float)), \
                    f"percentage must be numeric, got {type(progress.percentage)}"
                assert 0 <= progress.percentage <= 100, \
                    f"percentage must be 0-100, got {progress.percentage}"
                
                # Field: speed_mbps
                assert hasattr(progress, 'speed_mbps'), \
                    "Progress must have speed_mbps field"
                assert isinstance(progress.speed_mbps, (int, float)), \
                    f"speed_mbps must be numeric, got {type(progress.speed_mbps)}"
                assert progress.speed_mbps >= 0, \
                    f"speed_mbps must be non-negative, got {progress.speed_mbps}"
            
            # Property 3: bytes_downloaded should increase monotonically
            for i in range(1, len(progress_updates)):
                assert progress_updates[i].bytes_downloaded >= progress_updates[i-1].bytes_downloaded, \
                    f"bytes_downloaded should increase monotonically: " \
                    f"{progress_updates[i-1].bytes_downloaded} -> {progress_updates[i].bytes_downloaded}"
            
            # Property 4: Final progress should show completion
            final_progress = progress_updates[-1]
            assert final_progress.bytes_downloaded == file_size, \
                f"Final bytes_downloaded should be {file_size}, got {final_progress.bytes_downloaded}"
            assert final_progress.percentage == 100.0, \
                f"Final percentage should be 100.0, got {final_progress.percentage}"


@given(
    st.text(min_size=5, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        min_codepoint=ord('a'), max_codepoint=ord('z')
    )).map(lambda s: f"nvidia/nemo/{s}"),  # Generate valid model IDs
    st.integers(min_value=100, max_value=100000),  # File size in bytes
    st.text(min_size=20, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd')
    ))  # API key
)
def test_property_download_completion_creates_file(model_id, file_size, api_key):
    """
    **Validates: Requirements 3.4**
    
    Property 13: Download Completion Creates File
    
    For any successful NGC download, the downloaded file should exist in the
    /checkpoints directory after completion.
    
    This property test verifies that:
    1. The download method returns a Path object
    2. The returned path exists on the filesystem
    3. The file is in the checkpoint directory
    4. The file has the correct size
    5. The file has a valid checkpoint extension (.nemo or .ckpt)
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        manager = CheckpointManager(str(temp_checkpoint_dir))
        
        # Create mock content with specified size
        mock_content = b"x" * file_size
        
        def progress_callback(progress: DownloadProgress):
            pass  # We don't need to track progress for this test
        
        # Mock httpx client
        with patch('httpx.Client') as mock_client_class:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"Content-Length": str(file_size)}
            
            # Return content in chunks
            chunk_size = 8192
            chunks = [mock_content[i:i+chunk_size] for i in range(0, len(mock_content), chunk_size)]
            mock_response.iter_bytes = Mock(return_value=chunks)
            
            mock_stream_context = MagicMock()
            mock_stream_context.__enter__ = Mock(return_value=mock_response)
            mock_stream_context.__exit__ = Mock(return_value=False)
            
            mock_client = MagicMock()
            mock_client.stream = Mock(return_value=mock_stream_context)
            
            mock_client_context = MagicMock()
            mock_client_context.__enter__ = Mock(return_value=mock_client)
            mock_client_context.__exit__ = Mock(return_value=False)
            
            mock_client_class.return_value = mock_client_context
            
            # Execute download
            result_path = manager.download_from_ngc(
                model_id=model_id,
                api_key=api_key,
                progress_callback=progress_callback
            )
            
            # Property 1: Method should return a Path object
            assert isinstance(result_path, Path), \
                f"download_from_ngc should return Path, got {type(result_path)}"
            
            # Property 2: Returned path should exist on filesystem
            assert result_path.exists(), \
                f"Downloaded file should exist at {result_path}"
            
            # Property 3: File should be in the checkpoint directory
            assert result_path.parent == temp_checkpoint_dir, \
                f"File should be in checkpoint directory {temp_checkpoint_dir}, " \
                f"but is in {result_path.parent}"
            
            # Property 4: File should have correct size
            actual_size = result_path.stat().st_size
            assert actual_size == file_size, \
                f"Downloaded file should be {file_size} bytes, got {actual_size} bytes"
            
            # Property 5: File should have valid checkpoint extension
            assert result_path.suffix in [".nemo", ".ckpt"], \
                f"Downloaded file should have .nemo or .ckpt extension, got {result_path.suffix}"
            
            # Property 6: File should be readable
            assert result_path.is_file(), \
                f"Downloaded path should be a file, not a directory"
            
            # Property 7: File content should match mock content
            downloaded_content = result_path.read_bytes()
            assert downloaded_content == mock_content, \
                f"Downloaded content should match original content"


@given(
    st.text(min_size=5, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        min_codepoint=ord('a'), max_codepoint=ord('z')
    )).map(lambda s: f"nvidia/nemo/{s}"),  # Generate valid model IDs
    st.text(min_size=20, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd')
    ))  # API key
)
def test_property_download_uses_configured_api_key(model_id, api_key):
    """
    **Validates: Requirements 3.1**
    
    Property 14: Download Uses Configured API Key
    
    For any NGC download request, the download operation should authenticate
    using the NGC_API_KEY from the settings.
    
    This property test verifies that:
    1. The API key is included in the Authorization header
    2. The header format is correct (Bearer token)
    3. The exact API key provided is used (no modification)
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        manager = CheckpointManager(str(temp_checkpoint_dir))
        
        # Create small mock content
        mock_content = b"fake model data"
        
        def progress_callback(progress: DownloadProgress):
            pass
        
        # Track the headers sent in the request
        captured_headers = {}
        
        def capture_stream(method, url, headers=None, **kwargs):
            """Capture the headers from the stream call"""
            nonlocal captured_headers
            if headers:
                captured_headers.update(headers)
            
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"Content-Length": str(len(mock_content))}
            mock_response.iter_bytes = Mock(return_value=[mock_content])
            
            mock_stream_context = MagicMock()
            mock_stream_context.__enter__ = Mock(return_value=mock_response)
            mock_stream_context.__exit__ = Mock(return_value=False)
            
            return mock_stream_context
        
        # Mock httpx client
        with patch('httpx.Client') as mock_client_class:
            mock_client = MagicMock()
            mock_client.stream = Mock(side_effect=capture_stream)
            
            mock_client_context = MagicMock()
            mock_client_context.__enter__ = Mock(return_value=mock_client)
            mock_client_context.__exit__ = Mock(return_value=False)
            
            mock_client_class.return_value = mock_client_context
            
            # Execute download
            result_path = manager.download_from_ngc(
                model_id=model_id,
                api_key=api_key,
                progress_callback=progress_callback
            )
            
            # Property 1: Authorization header should be present
            assert "Authorization" in captured_headers, \
                "Request should include Authorization header"
            
            # Property 2: Authorization header should use Bearer token format
            auth_header = captured_headers["Authorization"]
            assert auth_header.startswith("Bearer "), \
                f"Authorization header should start with 'Bearer ', got: {auth_header}"
            
            # Property 3: The exact API key should be used (no modification)
            expected_header = f"Bearer {api_key}"
            assert auth_header == expected_header, \
                f"Authorization header should be '{expected_header}', got: {auth_header}"
            
            # Property 4: API key should not be empty or modified
            token_part = auth_header.replace("Bearer ", "")
            assert token_part == api_key, \
                f"Token in header should be '{api_key}', got: {token_part}"
            assert len(token_part) > 0, \
                "API key should not be empty"


# Tests for Checkpoint Comparison (Task 2.8)

def test_compare_checkpoints_success(temp_checkpoint_dir):
    """Test successfully comparing two checkpoint files."""
    import torch
    
    # Create two mock checkpoint files with different structures
    checkpoint1_path = temp_checkpoint_dir / "model1.ckpt"
    checkpoint2_path = temp_checkpoint_dir / "model2.ckpt"
    
    # Create checkpoint 1 with some layers
    ckpt1_data = {
        'state_dict': {
            'encoder.layer1.weight': torch.randn(10, 5),
            'encoder.layer2.weight': torch.randn(20, 10),
            'decoder.layer1.weight': torch.randn(5, 20),
        },
        'hyper_parameters': {
            'learning_rate': 0.001,
            'batch_size': 32,
        },
        'epoch': 10,
        'global_step': 1000,
    }
    torch.save(ckpt1_data, checkpoint1_path)
    
    # Create checkpoint 2 with slightly different structure
    ckpt2_data = {
        'state_dict': {
            'encoder.layer1.weight': torch.randn(10, 5),
            'encoder.layer2.weight': torch.randn(25, 10),  # Different shape
            'decoder.layer1.weight': torch.randn(5, 20),
            'decoder.layer2.weight': torch.randn(10, 5),  # New layer
        },
        'hyper_parameters': {
            'learning_rate': 0.0005,  # Different value
            'batch_size': 32,
        },
        'epoch': 20,
        'global_step': 2000,
    }
    torch.save(ckpt2_data, checkpoint2_path)
    
    # Compare checkpoints
    manager = CheckpointManager(str(temp_checkpoint_dir))
    comparison = manager.compare_checkpoints(checkpoint1_path, checkpoint2_path)
    
    # Verify comparison structure
    assert comparison.checkpoint1 is not None
    assert comparison.checkpoint2 is not None
    assert comparison.architecture_diff is not None
    assert comparison.hyperparameters_diff is not None
    
    # Verify checkpoint metadata
    assert comparison.checkpoint1.name == "model1.ckpt"
    assert comparison.checkpoint2.name == "model2.ckpt"
    
    # Verify architecture differences are detected
    assert comparison.architecture_diff['total_layers_checkpoint1'] == 3
    assert comparison.architecture_diff['total_layers_checkpoint2'] == 4
    assert 'decoder.layer2.weight' in comparison.architecture_diff['only_in_checkpoint2']
    assert len(comparison.architecture_diff['shape_differences']) > 0
    
    # Verify hyperparameter differences are detected
    assert 'learning_rate' in comparison.hyperparameters_diff['differences']


def test_compare_checkpoints_nonexistent_file(temp_checkpoint_dir):
    """Test comparing checkpoints when one file doesn't exist."""
    import torch
    
    # Create only one checkpoint
    checkpoint1_path = temp_checkpoint_dir / "model1.ckpt"
    ckpt1_data = {'state_dict': {'layer1.weight': torch.randn(10, 5)}}
    torch.save(ckpt1_data, checkpoint1_path)
    
    # Try to compare with nonexistent file
    nonexistent_path = temp_checkpoint_dir / "nonexistent.ckpt"
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    with pytest.raises(FilesystemError) as exc_info:
        manager.compare_checkpoints(checkpoint1_path, nonexistent_path)
    
    # The error could be either "does not exist" or "Failed to load checkpoint metadata"
    error_msg = str(exc_info.value)
    assert "does not exist" in error_msg or "Failed to load checkpoint metadata" in error_msg


def test_compare_checkpoints_invalid_file(temp_checkpoint_dir):
    """Test comparing checkpoints when file is not a valid checkpoint."""
    import torch
    
    # Create one valid checkpoint
    checkpoint1_path = temp_checkpoint_dir / "model1.ckpt"
    ckpt1_data = {'state_dict': {'layer1.weight': torch.randn(10, 5)}}
    torch.save(ckpt1_data, checkpoint1_path)
    
    # Create an invalid checkpoint file (not a torch file)
    invalid_path = temp_checkpoint_dir / "invalid.ckpt"
    invalid_path.write_text("not a valid checkpoint")
    
    manager = CheckpointManager(str(temp_checkpoint_dir))
    
    with pytest.raises(FilesystemError) as exc_info:
        manager.compare_checkpoints(checkpoint1_path, invalid_path)
    
    assert "Failed to read checkpoint file" in str(exc_info.value)


def test_compare_checkpoints_identical_files(temp_checkpoint_dir):
    """Test comparing two identical checkpoint files."""
    import torch
    
    # Create two identical checkpoints
    checkpoint1_path = temp_checkpoint_dir / "model1.ckpt"
    checkpoint2_path = temp_checkpoint_dir / "model2.ckpt"
    
    ckpt_data = {
        'state_dict': {
            'encoder.layer1.weight': torch.randn(10, 5),
            'decoder.layer1.weight': torch.randn(5, 10),
        },
        'hyper_parameters': {
            'learning_rate': 0.001,
            'batch_size': 32,
        },
        'epoch': 10,
        'global_step': 1000,
    }
    torch.save(ckpt_data, checkpoint1_path)
    torch.save(ckpt_data, checkpoint2_path)
    
    # Compare checkpoints
    manager = CheckpointManager(str(temp_checkpoint_dir))
    comparison = manager.compare_checkpoints(checkpoint1_path, checkpoint2_path)
    
    # Verify no differences in architecture
    assert comparison.architecture_diff['total_layers_checkpoint1'] == \
           comparison.architecture_diff['total_layers_checkpoint2']
    assert len(comparison.architecture_diff['only_in_checkpoint1']) == 0
    assert len(comparison.architecture_diff['only_in_checkpoint2']) == 0
    assert len(comparison.architecture_diff['shape_differences']) == 0


def test_compare_checkpoints_with_metrics(temp_checkpoint_dir):
    """Test comparing checkpoints that include training metrics."""
    import torch
    
    checkpoint1_path = temp_checkpoint_dir / "model1.ckpt"
    checkpoint2_path = temp_checkpoint_dir / "model2.ckpt"
    
    # Create checkpoint 1 with metrics
    ckpt1_data = {
        'state_dict': {'layer1.weight': torch.randn(10, 5)},
        'epoch': 10,
        'global_step': 1000,
        'callbacks': {
            'ModelCheckpoint': {
                'best_model_score': 0.95,
                'best_model_path': '/path/to/best.ckpt'
            }
        }
    }
    torch.save(ckpt1_data, checkpoint1_path)
    
    # Create checkpoint 2 with different metrics
    ckpt2_data = {
        'state_dict': {'layer1.weight': torch.randn(10, 5)},
        'epoch': 20,
        'global_step': 2000,
        'callbacks': {
            'ModelCheckpoint': {
                'best_model_score': 0.97,
                'best_model_path': '/path/to/best2.ckpt'
            }
        }
    }
    torch.save(ckpt2_data, checkpoint2_path)
    
    # Compare checkpoints
    manager = CheckpointManager(str(temp_checkpoint_dir))
    comparison = manager.compare_checkpoints(checkpoint1_path, checkpoint2_path)
    
    # Verify metrics comparison exists
    assert comparison.metrics_diff is not None
    assert 'epoch' in comparison.metrics_diff['differences']
    assert 'global_step' in comparison.metrics_diff['differences']


def test_compare_checkpoints_nemo_files(temp_checkpoint_dir):
    """Test comparing .nemo checkpoint files."""
    import torch
    
    checkpoint1_path = temp_checkpoint_dir / "model1.nemo"
    checkpoint2_path = temp_checkpoint_dir / "model2.nemo"
    
    # Create two .nemo checkpoints
    ckpt1_data = {
        'state_dict': {'encoder.weight': torch.randn(10, 5)},
        'hyper_parameters': {'model_type': 'asr'},
    }
    torch.save(ckpt1_data, checkpoint1_path)
    
    ckpt2_data = {
        'state_dict': {'encoder.weight': torch.randn(15, 5)},
        'hyper_parameters': {'model_type': 'tts'},
    }
    torch.save(ckpt2_data, checkpoint2_path)
    
    # Compare checkpoints
    manager = CheckpointManager(str(temp_checkpoint_dir))
    comparison = manager.compare_checkpoints(checkpoint1_path, checkpoint2_path)
    
    # Verify comparison works for .nemo files
    assert comparison.checkpoint1.file_type == ".nemo"
    assert comparison.checkpoint2.file_type == ".nemo"
    assert comparison.architecture_diff is not None
    assert comparison.hyperparameters_diff is not None


# Property-Based Test for Checkpoint Comparison (Task 2.9)

@given(
    st.lists(
        st.tuples(
            st.text(
                min_size=1,
                max_size=30,
                alphabet=st.characters(
                    blacklist_categories=('Cs', 'Cc'),
                    blacklist_characters='/\\:*?"<>|'
                )
            ),
            st.integers(min_value=5, max_value=50),  # Number of layers
            st.integers(min_value=5, max_value=100),  # Layer dimension
        ),
        min_size=2,  # Need at least 2 checkpoints to compare
        max_size=2,  # Exactly 2 checkpoints
        unique_by=lambda x: x[0]  # Ensure unique filenames
    )
)
def test_property_comparison_loads_both_checkpoints(checkpoint_specs):
    """
    **Validates: Requirements 4.2, 4.3**
    
    Property 4: Comparison Loads Both Checkpoints
    
    For any two valid checkpoint files, the compare_checkpoints() method should:
    1. Load metadata from both checkpoint files
    2. Return a CheckpointComparison object
    3. Include architecture_diff, hyperparameters_diff, and metrics_diff
    4. Include both checkpoint metadata objects in the result
    
    This property test generates random checkpoint files with various structures,
    creates them in a temporary directory, and verifies that compare_checkpoints()
    correctly loads and compares both files.
    """
    import torch
    
    # Create a fresh temporary directory for each test example
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_checkpoint_dir = Path(temp_dir)
        
        # Create two checkpoint files with generated specifications
        checkpoint_paths = []
        for i, (base_name, num_layers, layer_dim) in enumerate(checkpoint_specs):
            # Sanitize filename to be filesystem-safe
            safe_filename = "".join(c for c in base_name if c.isalnum() or c in "._- ")
            if not safe_filename:
                safe_filename = f"checkpoint{i}"
            
            checkpoint_path = temp_checkpoint_dir / f"{safe_filename}.ckpt"
            
            # Handle potential duplicate filenames
            counter = 1
            while checkpoint_path.exists():
                checkpoint_path = temp_checkpoint_dir / f"{safe_filename}_{counter}.ckpt"
                counter += 1
            
            # Create checkpoint data with random structure
            state_dict = {}
            for layer_idx in range(num_layers):
                layer_name = f"layer{layer_idx}.weight"
                # Create random tensor with varying dimensions
                tensor_shape = (layer_dim + layer_idx, layer_dim)
                state_dict[layer_name] = torch.randn(*tensor_shape)
            
            # Create hyperparameters with some variation
            hyperparameters = {
                'learning_rate': 0.001 * (i + 1),
                'batch_size': 32 * (i + 1),
                'optimizer': 'adam' if i == 0 else 'sgd',
            }
            
            # Create metrics with some variation
            metrics = {
                'epoch': 10 * (i + 1),
                'global_step': 1000 * (i + 1),
            }
            
            # Combine into checkpoint data
            ckpt_data = {
                'state_dict': state_dict,
                'hyper_parameters': hyperparameters,
                **metrics
            }
            
            # Save checkpoint
            torch.save(ckpt_data, checkpoint_path)
            checkpoint_paths.append(checkpoint_path)
        
        # Ensure we have exactly 2 checkpoints
        assert len(checkpoint_paths) == 2, \
            f"Should have 2 checkpoints, got {len(checkpoint_paths)}"
        
        # Compare the checkpoints
        manager = CheckpointManager(str(temp_checkpoint_dir))
        comparison = manager.compare_checkpoints(checkpoint_paths[0], checkpoint_paths[1])
        
        # Property 1: Result should be a CheckpointComparison object
        assert isinstance(comparison, CheckpointComparison), \
            f"compare_checkpoints should return CheckpointComparison, got {type(comparison)}"
        
        # Property 2: Both checkpoint metadata should be loaded and present
        assert hasattr(comparison, 'checkpoint1'), \
            "Comparison must have checkpoint1 metadata"
        assert hasattr(comparison, 'checkpoint2'), \
            "Comparison must have checkpoint2 metadata"
        
        assert comparison.checkpoint1 is not None, \
            "checkpoint1 metadata should not be None"
        assert comparison.checkpoint2 is not None, \
            "checkpoint2 metadata should not be None"
        
        # Verify checkpoint1 metadata structure
        assert isinstance(comparison.checkpoint1, CheckpointMetadata), \
            f"checkpoint1 should be CheckpointMetadata, got {type(comparison.checkpoint1)}"
        assert comparison.checkpoint1.name == checkpoint_paths[0].name, \
            f"checkpoint1 name should be {checkpoint_paths[0].name}, got {comparison.checkpoint1.name}"
        assert comparison.checkpoint1.path == str(checkpoint_paths[0].absolute()), \
            f"checkpoint1 path should match"
        assert comparison.checkpoint1.file_type == ".ckpt", \
            f"checkpoint1 file_type should be .ckpt, got {comparison.checkpoint1.file_type}"
        
        # Verify checkpoint2 metadata structure
        assert isinstance(comparison.checkpoint2, CheckpointMetadata), \
            f"checkpoint2 should be CheckpointMetadata, got {type(comparison.checkpoint2)}"
        assert comparison.checkpoint2.name == checkpoint_paths[1].name, \
            f"checkpoint2 name should be {checkpoint_paths[1].name}, got {comparison.checkpoint2.name}"
        assert comparison.checkpoint2.path == str(checkpoint_paths[1].absolute()), \
            f"checkpoint2 path should match"
        assert comparison.checkpoint2.file_type == ".ckpt", \
            f"checkpoint2 file_type should be .ckpt, got {comparison.checkpoint2.file_type}"
        
        # Property 3: architecture_diff should be present and contain required fields
        assert hasattr(comparison, 'architecture_diff'), \
            "Comparison must have architecture_diff"
        assert comparison.architecture_diff is not None, \
            "architecture_diff should not be None"
        assert isinstance(comparison.architecture_diff, dict), \
            f"architecture_diff should be dict, got {type(comparison.architecture_diff)}"
        
        # Verify architecture_diff contains expected keys
        required_arch_keys = [
            'total_layers_checkpoint1',
            'total_layers_checkpoint2',
            'only_in_checkpoint1',
            'only_in_checkpoint2',
            'shape_differences',
            'common_layers'
        ]
        for key in required_arch_keys:
            assert key in comparison.architecture_diff, \
                f"architecture_diff should contain '{key}' key"
        
        # Property 4: hyperparameters_diff should be present and contain required fields
        assert hasattr(comparison, 'hyperparameters_diff'), \
            "Comparison must have hyperparameters_diff"
        assert comparison.hyperparameters_diff is not None, \
            "hyperparameters_diff should not be None"
        assert isinstance(comparison.hyperparameters_diff, dict), \
            f"hyperparameters_diff should be dict, got {type(comparison.hyperparameters_diff)}"
        
        # Verify hyperparameters_diff contains expected keys
        required_hyper_keys = [
            'total_params_checkpoint1',
            'total_params_checkpoint2',
            'differences',
            'common_params'
        ]
        for key in required_hyper_keys:
            assert key in comparison.hyperparameters_diff, \
                f"hyperparameters_diff should contain '{key}' key"
        
        # Property 5: metrics_diff should be present (can be None or dict)
        assert hasattr(comparison, 'metrics_diff'), \
            "Comparison must have metrics_diff"
        
        if comparison.metrics_diff is not None:
            assert isinstance(comparison.metrics_diff, dict), \
                f"metrics_diff should be dict or None, got {type(comparison.metrics_diff)}"
            
            # If metrics_diff exists, verify it contains expected keys
            if comparison.metrics_diff:
                required_metrics_keys = [
                    'checkpoint1_metrics',
                    'checkpoint2_metrics',
                    'differences'
                ]
                for key in required_metrics_keys:
                    assert key in comparison.metrics_diff, \
                        f"metrics_diff should contain '{key}' key"
        
        # Property 6: Verify that the comparison actually detected differences
        # (since we created checkpoints with different structures)
        spec1, spec2 = checkpoint_specs
        num_layers1 = spec1[1]
        num_layers2 = spec2[1]
        
        # Architecture should reflect the different number of layers
        assert comparison.architecture_diff['total_layers_checkpoint1'] == num_layers1, \
            f"Should have {num_layers1} layers in checkpoint1"
        assert comparison.architecture_diff['total_layers_checkpoint2'] == num_layers2, \
            f"Should have {num_layers2} layers in checkpoint2"
        
        # Hyperparameters should show differences (we set different learning rates)
        assert len(comparison.hyperparameters_diff['differences']) > 0, \
            "Should detect hyperparameter differences between checkpoints"
        
        # Property 7: Verify that both checkpoint files were actually loaded
        # (not just metadata, but actual checkpoint data was read)
        # This is evidenced by having architecture and hyperparameter information
        assert comparison.architecture_diff['total_layers_checkpoint1'] > 0, \
            "Should have loaded layers from checkpoint1"
        assert comparison.architecture_diff['total_layers_checkpoint2'] > 0, \
            "Should have loaded layers from checkpoint2"
