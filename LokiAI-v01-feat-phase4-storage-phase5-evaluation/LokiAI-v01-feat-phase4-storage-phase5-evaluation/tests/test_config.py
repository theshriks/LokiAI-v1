from __future__ import annotations

import pytest

from app.config import Settings
from app.core.exceptions import ConfigurationError


def test_settings_reject_same_upload_and_checkpoint_dir(tmp_path) -> None:
    shared_dir = tmp_path / "shared"

    with pytest.raises(ValueError, match="different directories"):
        Settings(upload_dir=shared_dir, checkpoint_dir=shared_dir)


def test_settings_reject_vllm_base_url_with_path(tmp_path) -> None:
    with pytest.raises(ValueError, match="must not include a path"):
        Settings(
            upload_dir=tmp_path / "uploads",
            checkpoint_dir=tmp_path / "checkpoints",
            inference_backend="vllm",
            vllm_base_url="http://127.0.0.1:8011/v1",
            vllm_model_name="served-model",
        )


def test_settings_normalize_blank_optional_values(tmp_path) -> None:
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
        vllm_base_url="   ",
        vllm_model_name="   ",
        vllm_api_key="   ",
    )

    assert settings.vllm_base_url is None
    assert settings.vllm_model_name is None
    assert settings.vllm_api_key is None


def test_ensure_runtime_directories_rejects_existing_file_paths(tmp_path) -> None:
    upload_file = tmp_path / "uploads-file"
    upload_file.write_text("not-a-directory")
    settings = Settings(
        upload_dir=upload_file,
        checkpoint_dir=tmp_path / "checkpoints",
    )

    with pytest.raises(ConfigurationError, match="UPLOAD_DIR"):
        settings.ensure_runtime_directories()


def test_settings_accept_local_evaluation_backend(tmp_path) -> None:
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
        evaluation_backend="local",
    )

    assert settings.evaluation_backend == "local"
