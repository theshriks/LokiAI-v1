from __future__ import annotations

from io import BytesIO

import pytest

from app.core.exceptions import StorageOperationError
from app.services.storage_service import StorageService


pytestmark = pytest.mark.anyio


class DummyUpload:
    def __init__(self, filename: str, content: bytes) -> None:
        self.filename = filename
        self._buffer = BytesIO(content)

    async def read(self, size: int) -> bytes:
        return self._buffer.read(size)

    async def close(self) -> None:
        self._buffer.close()


async def test_storage_service_save_exists_size_and_delete(tmp_path):
    service = StorageService()
    upload = DummyUpload(filename="weights.bin", content=b"checkpoint-bytes")

    file_path, size_bytes = await service.save_file(upload, tmp_path, "saved.bin")

    assert file_path.exists()
    assert size_bytes == len(b"checkpoint-bytes")
    assert service.file_exists(file_path) is True
    assert service.get_file_size(file_path) == len(b"checkpoint-bytes")
    assert service.delete_file(file_path) is True
    assert service.file_exists(file_path) is False


async def test_storage_service_delete_missing_file_returns_false(tmp_path):
    service = StorageService()

    assert service.delete_file(tmp_path / "missing.bin") is False


async def test_storage_service_rejects_directory_components_in_stored_name(tmp_path):
    service = StorageService()
    upload = DummyUpload(filename="weights.bin", content=b"checkpoint-bytes")

    with pytest.raises(StorageOperationError, match="must not include directory components"):
        await service.save_file(upload, tmp_path, "../saved.bin")


async def test_storage_service_refuses_to_overwrite_existing_file(tmp_path):
    service = StorageService()
    existing = tmp_path / "saved.bin"
    existing.write_bytes(b"existing")
    upload = DummyUpload(filename="weights.bin", content=b"checkpoint-bytes")

    with pytest.raises(StorageOperationError, match="Refusing to overwrite"):
        await service.save_file(upload, tmp_path, "saved.bin")
