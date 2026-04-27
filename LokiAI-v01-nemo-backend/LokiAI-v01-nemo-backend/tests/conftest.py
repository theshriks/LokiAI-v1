"""Pytest configuration and shared fixtures."""
import pytest
import tempfile
import shutil
import sys
from pathlib import Path
from hypothesis import settings, Verbosity

# Add the backend directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure Hypothesis profiles
settings.register_profile("ci", max_examples=100, verbosity=Verbosity.verbose)
settings.register_profile("dev", max_examples=20, verbosity=Verbosity.normal)
settings.load_profile("ci")


@pytest.fixture
def temp_checkpoint_dir():
    """Create temporary directory for checkpoint tests."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def temp_env_file():
    """Create temporary .env file for settings tests."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False)
    temp_path = Path(temp_file.name)
    temp_file.close()
    yield temp_path
    if temp_path.exists():
        temp_path.unlink()


@pytest.fixture
def temp_log_file():
    """Create temporary log file for log parser tests."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False)
    temp_path = Path(temp_file.name)
    temp_file.close()
    yield temp_path
    if temp_path.exists():
        temp_path.unlink()
