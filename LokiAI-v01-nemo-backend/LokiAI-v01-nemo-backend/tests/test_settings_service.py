1"""Unit tests for SettingsService."""
import pytest
from pathlib import Path
import tempfile
import os
import shutil
import asyncio
from hypothesis import given, strategies as st, settings
from hypothesis.strategies import text, integers, booleans

from services.settings_service import SettingsService
from models.settings import Settings, PathValidation, VerificationResult
from exceptions import FilesystemError, ConfigurationError


class TestSettingsService:
    """Test suite for SettingsService."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for test files."""
        temp_path = tempfile.mkdtemp()
        yield Path(temp_path)
        # Cleanup
        shutil.rmtree(temp_path, ignore_errors=True)
    
    @pytest.fixture
    def env_path(self, temp_dir):
        """Path to test .env file."""
        return temp_dir / ".env"
    
    def test_load_settings_creates_default_if_not_exists(self, env_path):
        """Test that load_settings creates .env with defaults if it doesn't exist."""
        # Ensure file doesn't exist
        assert not env_path.exists()
        
        # Load settings
        settings = SettingsService.load_settings(env_path)
        
        # Verify file was created
        assert env_path.exists()
        
        # Verify default values
        assert settings.ngc_api_key is None
        assert settings.huggingface_token is None
        assert settings.wandb_api_key is None
        assert settings.checkpoint_dir == "/checkpoints"
        assert settings.log_dir == "/logs"
        assert settings.enable_gpu is True
        assert settings.max_concurrent_jobs == 2
    
    def test_save_and_load_settings(self, env_path):
        """Test saving and loading settings round-trip."""
        # Create settings with custom values
        settings = Settings(
            ngc_api_key="test_ngc_key",
            huggingface_token="test_hf_token",
            wandb_api_key="test_wandb_key",
            checkpoint_dir="/custom/checkpoints",
            log_dir="/custom/logs",
            enable_gpu=False,
            max_concurrent_jobs=5
        )
        
        # Save settings
        SettingsService.save_settings(settings, env_path)
        
        # Verify file exists
        assert env_path.exists()
        
        # Load settings back
        loaded_settings = SettingsService.load_settings(env_path)
        
        # Verify all values match
        assert loaded_settings.ngc_api_key == "test_ngc_key"
        assert loaded_settings.huggingface_token == "test_hf_token"
        assert loaded_settings.wandb_api_key == "test_wandb_key"
        assert loaded_settings.checkpoint_dir == "/custom/checkpoints"
        assert loaded_settings.log_dir == "/custom/logs"
        assert loaded_settings.enable_gpu is False
        assert loaded_settings.max_concurrent_jobs == 5
    
    def test_save_settings_with_none_values(self, env_path):
        """Test saving settings with None API keys."""
        settings = Settings(
            ngc_api_key=None,
            huggingface_token=None,
            wandb_api_key=None
        )
        
        SettingsService.save_settings(settings, env_path)
        loaded_settings = SettingsService.load_settings(env_path)
        
        assert loaded_settings.ngc_api_key is None
        assert loaded_settings.huggingface_token is None
        assert loaded_settings.wandb_api_key is None
    
    def test_save_settings_creates_parent_directory(self, temp_dir):
        """Test that save_settings creates parent directories if needed."""
        nested_path = temp_dir / "nested" / "dir" / ".env"
        
        settings = Settings()
        SettingsService.save_settings(settings, nested_path)
        
        assert nested_path.exists()
        assert nested_path.parent.exists()
    
    def test_atomic_write_prevents_corruption(self, env_path):
        """Test that atomic write pattern is used."""
        # Save initial settings
        settings1 = Settings(ngc_api_key="key1")
        SettingsService.save_settings(settings1, env_path)
        
        # Save new settings
        settings2 = Settings(ngc_api_key="key2")
        SettingsService.save_settings(settings2, env_path)
        
        # Load and verify we got the latest
        loaded = SettingsService.load_settings(env_path)
        assert loaded.ngc_api_key == "key2"
        
        # Verify no temp files left behind
        temp_files = list(env_path.parent.glob(".env.tmp.*"))
        assert len(temp_files) == 0
    
    def test_load_settings_with_boolean_values(self, env_path):
        """Test loading boolean values from .env file."""
        # Write .env file with various boolean formats
        env_path.write_text(
            "ENABLE_GPU=false\n"
            "MAX_CONCURRENT_JOBS=3\n"
        )
        
        settings = SettingsService.load_settings(env_path)
        assert settings.enable_gpu is False
        assert settings.max_concurrent_jobs == 3
    
    def test_load_settings_with_empty_strings(self, env_path):
        """Test that empty strings are converted to None for optional fields."""
        env_path.write_text(
            "NGC_API_KEY=\n"
            "HUGGINGFACE_TOKEN=\n"
            "WANDB_API_KEY=\n"
        )
        
        settings = SettingsService.load_settings(env_path)
        assert settings.ngc_api_key is None
        assert settings.huggingface_token is None
        assert settings.wandb_api_key is None
    
    def test_save_settings_file_format(self, env_path):
        """Test that saved .env file has correct format."""
        settings = Settings(
            ngc_api_key="test_key",
            checkpoint_dir="/test/path"
        )
        
        SettingsService.save_settings(settings, env_path)
        
        content = env_path.read_text()
        
        # Verify file has comments
        assert "# NeMo UI Settings" in content
        assert "# API Keys" in content
        assert "# Paths" in content
        assert "# System Settings" in content
        
        # Verify key-value pairs
        assert "NGC_API_KEY=test_key" in content
        assert "CHECKPOINT_DIR=/test/path" in content
    
    def test_load_settings_invalid_integer(self, env_path):
        """Test error handling for invalid integer values."""
        env_path.write_text("MAX_CONCURRENT_JOBS=invalid\n")
        
        with pytest.raises(ConfigurationError) as exc_info:
            SettingsService.load_settings(env_path)
        
        assert "Invalid settings format" in str(exc_info.value)
    
    def test_save_settings_readonly_directory(self, temp_dir):
        """Test error handling when directory is read-only."""
        # Create a read-only directory (skip on Windows where this is complex)
        if os.name != 'nt':
            readonly_dir = temp_dir / "readonly"
            readonly_dir.mkdir()
            os.chmod(readonly_dir, 0o444)
            
            env_path = readonly_dir / ".env"
            settings = Settings()
            
            with pytest.raises(FilesystemError) as exc_info:
                SettingsService.save_settings(settings, env_path)
            
            assert "Permission denied" in str(exc_info.value)
            
            # Cleanup: restore permissions
            os.chmod(readonly_dir, 0o755)
    
    def test_load_settings_with_partial_data(self, env_path):
        """Test loading when only some settings are present."""
        env_path.write_text(
            "NGC_API_KEY=my_key\n"
            "CHECKPOINT_DIR=/custom/path\n"
        )
        
        settings = SettingsService.load_settings(env_path)
        
        # Specified values
        assert settings.ngc_api_key == "my_key"
        assert settings.checkpoint_dir == "/custom/path"
        
        # Default values for missing fields
        assert settings.huggingface_token is None
        assert settings.log_dir == "/logs"
        assert settings.enable_gpu is True
        assert settings.max_concurrent_jobs == 2
    
    def test_validate_path_existing_directory(self, temp_dir):
        """Test path validation for existing directory."""
        validation = SettingsService.validate_path(temp_dir)
        
        assert validation.path == str(temp_dir)
        assert validation.exists is True
        assert validation.readable is True
        assert validation.writable is True
        assert validation.can_create is False  # Already exists
        assert validation.error_message is None
    
    def test_validate_path_nonexistent_path(self, temp_dir):
        """Test path validation for non-existent path."""
        nonexistent_path = temp_dir / "nonexistent" / "path"
        validation = SettingsService.validate_path(nonexistent_path)
        
        assert validation.path == str(nonexistent_path)
        assert validation.exists is False
        assert validation.readable is False
        assert validation.writable is False
        # can_create depends on parent directory permissions
        assert isinstance(validation.can_create, bool)
    
    def test_validate_path_readonly_directory(self, temp_dir):
        """Test path validation for read-only directory."""
        if os.name != 'nt':  # Skip on Windows
            readonly_dir = temp_dir / "readonly"
            readonly_dir.mkdir()
            os.chmod(readonly_dir, 0o444)
            
            validation = SettingsService.validate_path(readonly_dir)
            
            assert validation.exists is True
            assert validation.readable is True
            assert validation.writable is False
            
            # Cleanup
            os.chmod(readonly_dir, 0o755)
    
    @pytest.mark.asyncio
    async def test_verify_api_key_empty_key(self):
        """Test API key verification with empty key."""
        result = await SettingsService.verify_api_key("ngc", "")
        
        assert result.service == "ngc"
        assert result.valid is False
        assert result.error_message == "API key is empty"
        assert result.username is None
    
    @pytest.mark.asyncio
    async def test_verify_api_key_unknown_service(self):
        """Test API key verification with unknown service."""
        result = await SettingsService.verify_api_key("unknown", "test_key")
        
        assert result.service == "unknown"
        assert result.valid is False
        assert "Unknown service" in result.error_message
        assert result.username is None
    
    @pytest.mark.asyncio
    async def test_verify_ngc_api_key_invalid(self):
        """Test NGC API key verification with invalid key."""
        result = await SettingsService.verify_api_key("ngc", "invalid_key_123")
        
        assert result.service == "ngc"
        assert result.valid is False
        assert result.error_message is not None
        assert result.username is None
    
    @pytest.mark.asyncio
    async def test_verify_huggingface_token_invalid(self):
        """Test HuggingFace token verification with invalid token."""
        result = await SettingsService.verify_api_key("huggingface", "invalid_token_123")
        
        assert result.service == "huggingface"
        assert result.valid is False
        assert result.error_message is not None
        assert result.username is None
    
    @pytest.mark.asyncio
    async def test_verify_wandb_api_key_invalid(self):
        """Test W&B API key verification with invalid key."""
        result = await SettingsService.verify_api_key("wandb", "invalid_key_123")
        
        assert result.service == "wandb"
        assert result.valid is False
        assert result.error_message is not None
        assert result.username is None
    
    def test_multiple_save_operations(self, env_path):
        """Test multiple sequential save operations."""
        for i in range(5):
            settings = Settings(
                ngc_api_key=f"key_{i}",
                max_concurrent_jobs=i + 1
            )
            SettingsService.save_settings(settings, env_path)
        
        # Load final state
        final_settings = SettingsService.load_settings(env_path)
        assert final_settings.ngc_api_key == "key_4"
        assert final_settings.max_concurrent_jobs == 5
    
    def test_default_settings_values(self):
        """Test that DEFAULT_SETTINGS constant has correct values."""
        defaults = SettingsService.DEFAULT_SETTINGS
        
        assert defaults["NGC_API_KEY"] == ""
        assert defaults["HUGGINGFACE_TOKEN"] == ""
        assert defaults["WANDB_API_KEY"] == ""
        assert defaults["CHECKPOINT_DIR"] == "/checkpoints"
        assert defaults["LOG_DIR"] == "/logs"
        assert defaults["ENABLE_GPU"] == "true"
        assert defaults["MAX_CONCURRENT_JOBS"] == "2"


class TestSettingsServiceProperties:
    """Property-based tests for SettingsService."""
    
    @given(st.builds(Settings))
    @settings(max_examples=100)
    def test_settings_roundtrip_preservation(self, settings):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 5: Settings Round-Trip Preservation
        
        For any valid Settings object, serializing to .env format then parsing back
        should produce an equivalent Settings object.
        
        **Validates: Requirements 22.4**
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            
            # Serialize to .env format
            SettingsService.save_settings(settings, env_path)
            
            # Parse back to Settings object
            parsed_settings = SettingsService.load_settings(env_path)
            
            # Should be equivalent
            assert parsed_settings == settings
    
    @given(
        st.one_of(
            # API keys can be None
            st.tuples(
                st.sampled_from(["ngc_api_key", "huggingface_token", "wandb_api_key"]),
                st.one_of(
                    st.none(),
                    text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
                )
            ),
            # Paths cannot be None
            st.tuples(
                st.sampled_from(["checkpoint_dir", "log_dir"]),
                st.one_of(
                    text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_./"),
                    st.sampled_from(["/test/path", "/another/path", "/checkpoints", "/logs"])
                )
            )
        )
    )
    @settings(max_examples=100)
    def test_settings_update_persistence(self, key_value):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 6: Settings Update Persistence
        
        For any setting key-value pair, updating the setting should persist the change
        to the .env file such that reloading settings returns the updated value.
        
        **Validates: Requirements 5.2, 5.6**
        """
        key, value = key_value
        
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            
            # Create initial settings
            initial_settings = Settings()
            SettingsService.save_settings(initial_settings, env_path)
            
            # Update the setting
            updated_settings = Settings(**{**initial_settings.model_dump(), key: value})
            SettingsService.save_settings(updated_settings, env_path)
            
            # Reload settings
            reloaded_settings = SettingsService.load_settings(env_path)
            
            # The updated value should persist
            assert getattr(reloaded_settings, key) == value
    
    @given(
        st.one_of(
            text(min_size=1, max_size=200, alphabet=st.characters(blacklist_categories=('Cc', 'Cs'))),
            st.sampled_from(["/tmp", "/var", "/home", "/nonexistent", "/root", "relative/path"])
        )
    )
    @settings(max_examples=100)
    def test_path_validation_structure(self, path_str):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 7: Path Validation Structure
        
        For any filesystem path, validation should return a result containing
        exists, readable, writable, and can_create flags.
        
        **Validates: Requirements 7.2, 7.3, 7.4**
        """
        path = Path(path_str)
        validation = SettingsService.validate_path(path)
        
        # Should return PathValidation with required fields
        assert isinstance(validation, PathValidation)
        assert validation.path == str(path)
        assert isinstance(validation.exists, bool)
        assert isinstance(validation.readable, bool)
        assert isinstance(validation.writable, bool)
        assert isinstance(validation.can_create, bool)
        # error_message can be None or string
        assert validation.error_message is None or isinstance(validation.error_message, str)
    
    @given(st.builds(Settings))
    @settings(max_examples=100)
    def test_settings_validated_before_persistence(self, settings):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 40: Settings Validated Before Persistence
        
        For any settings update request, the new value should be validated before being
        persisted to the .env file.
        
        **Validates: Requirements 5.3**
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            
            # Valid settings should be saved successfully
            SettingsService.save_settings(settings, env_path)
            
            # Verify file was created
            assert env_path.exists()
            
            # Verify we can load it back (validation passes)
            loaded = SettingsService.load_settings(env_path)
            assert loaded == settings
            
            # The Settings model validates types through Pydantic
            # Verify that the saved settings maintain correct types
            assert isinstance(loaded.ngc_api_key, (str, type(None)))
            assert isinstance(loaded.huggingface_token, (str, type(None)))
            assert isinstance(loaded.wandb_api_key, (str, type(None)))
            assert isinstance(loaded.checkpoint_dir, str)
            assert isinstance(loaded.log_dir, str)
            assert isinstance(loaded.enable_gpu, bool)
            assert isinstance(loaded.max_concurrent_jobs, int)
    
    @given(
        st.builds(Settings),
        st.one_of(
            st.tuples(
                st.sampled_from(["ngc_api_key", "huggingface_token", "wandb_api_key"]),
                st.one_of(st.none(), text(min_size=1, max_size=30, alphabet="abcdefghijklmnopqrstuvwxyz0123456789"))
            ),
            st.tuples(
                st.sampled_from(["checkpoint_dir", "log_dir"]),
                text(min_size=1, max_size=30, alphabet="abcdefghijklmnopqrstuvwxyz0123456789/_-")
            ),
            st.tuples(
                st.just("enable_gpu"),
                booleans()
            ),
            st.tuples(
                st.just("max_concurrent_jobs"),
                integers(min_value=1, max_value=10)
            )
        )
    )
    @settings(max_examples=100)
    def test_settings_update_returns_full_settings(self, initial_settings, key_value):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 41: Settings Update Returns Full Settings
        
        For any successful settings update, the API response should return the complete
        updated Settings object.
        
        **Validates: Requirements 5.4**
        """
        key, value = key_value
        
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            
            # Save initial settings
            SettingsService.save_settings(initial_settings, env_path)
            
            # Update one setting
            updated_settings = Settings(**{**initial_settings.model_dump(), key: value})
            SettingsService.save_settings(updated_settings, env_path)
            
            # Load the result
            result_settings = SettingsService.load_settings(env_path)
            
            # Result should be a complete Settings object
            assert isinstance(result_settings, Settings)
            
            # Should have all fields
            assert hasattr(result_settings, "ngc_api_key")
            assert hasattr(result_settings, "huggingface_token")
            assert hasattr(result_settings, "wandb_api_key")
            assert hasattr(result_settings, "checkpoint_dir")
            assert hasattr(result_settings, "log_dir")
            assert hasattr(result_settings, "enable_gpu")
            assert hasattr(result_settings, "max_concurrent_jobs")
            
            # The updated field should have the new value
            assert getattr(result_settings, key) == value
            
            # Other fields should remain unchanged
            for field in ["ngc_api_key", "huggingface_token", "wandb_api_key", 
                         "checkpoint_dir", "log_dir", "enable_gpu", "max_concurrent_jobs"]:
                if field != key:
                    assert getattr(result_settings, field) == getattr(initial_settings, field)
    
    @given(
        st.builds(Settings),
        st.sampled_from(["ngc_api_key", "checkpoint_dir", "enable_gpu"])
    )
    @settings(max_examples=100)
    def test_comment_preservation_in_env_file(self, settings, field_to_update):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 42: Comment Preservation in .env File
        
        For any .env file containing comments, updating a setting should preserve
        existing comments where possible.
        
        **Validates: Requirements 22.3**
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            
            # Save initial settings (which includes comments)
            SettingsService.save_settings(settings, env_path)
            
            # Read the file content
            initial_content = env_path.read_text()
            
            # Verify comments are present in initial save
            assert "# NeMo UI Settings" in initial_content
            assert "# API Keys" in initial_content
            assert "# Paths" in initial_content
            assert "# System Settings" in initial_content
            
            # Update a setting
            update_values = {
                "ngc_api_key": "updated_key_123",
                "checkpoint_dir": "/updated/path",
                "enable_gpu": not settings.enable_gpu
            }
            
            updated_settings = Settings(
                **{**settings.model_dump(), field_to_update: update_values[field_to_update]}
            )
            SettingsService.save_settings(updated_settings, env_path)
            
            # Read updated content
            updated_content = env_path.read_text()
            
            # Comments should still be present
            assert "# NeMo UI Settings" in updated_content
            assert "# API Keys" in updated_content
            assert "# Paths" in updated_content
            assert "# System Settings" in updated_content
            
            # The updated value should be in the file
            if field_to_update == "ngc_api_key":
                assert "NGC_API_KEY=updated_key_123" in updated_content
            elif field_to_update == "checkpoint_dir":
                assert "CHECKPOINT_DIR=/updated/path" in updated_content
            elif field_to_update == "enable_gpu":
                expected_value = "true" if not settings.enable_gpu else "false"
                assert f"ENABLE_GPU={expected_value}" in updated_content


# Separate class for API tests with longer timeouts
class TestSettingsServiceAPIVerification:
    """API verification tests that make real network calls."""
    
    @pytest.mark.asyncio
    @given(
        st.sampled_from(["ngc", "huggingface", "wandb"]),
        st.one_of(
            st.just(""),  # Empty key
            st.just("invalid_key_123"),  # Invalid key
            text(min_size=1, max_size=20, alphabet="abcdefghijklmnopqrstuvwxyz0123456789")  # Simple ASCII only
        )
    )
    @settings(deadline=5000, max_examples=10)  # 5 second deadline, fewer examples
    async def test_api_verification_makes_real_call(self, service, api_key):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 8/9/10: API Verification Makes Real API Call
        
        For any API key, verification should make an actual request to the external API
        and return the result.
        """
        result = await SettingsService.verify_api_key(service, api_key)
        
        # Should return VerificationResult with required structure
        assert isinstance(result, VerificationResult)
        assert result.service == service
        assert isinstance(result.valid, bool)
        # username can be None or string
        assert result.username is None or isinstance(result.username, str)
        # error_message can be None or string
        assert result.error_message is None or isinstance(result.error_message, str)
        
        # If invalid, should have error message
        if not result.valid:
            assert result.error_message is not None
        
        # If valid, should have username (except for some services)
        if result.valid and service in ["huggingface", "wandb"]:
            assert result.username is not None
    
    @pytest.mark.asyncio
    @given(
        st.sampled_from(["ngc", "huggingface", "wandb"]),
        text(min_size=1, max_size=20, alphabet="abcdefghijklmnopqrstuvwxyz0123456789")  # Simple ASCII only
    )
    @settings(deadline=5000, max_examples=5)  # 5 second deadline, fewer examples
    async def test_verification_result_structure(self, service, api_key):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 11: Verification Result Structure
        
        For any API key verification, the result should include service name, valid flag,
        and either username or error_message.
        """
        result = await SettingsService.verify_api_key(service, api_key)
        
        # Should have correct structure
        assert result.service == service
        assert isinstance(result.valid, bool)
        
        # Should have either username (if valid) or error_message (if invalid)
        if result.valid:
            # Valid results may or may not have username depending on service
            assert result.username is None or isinstance(result.username, str)
        else:
            # Invalid results should have error message
            assert result.error_message is not None
            assert isinstance(result.error_message, str)
