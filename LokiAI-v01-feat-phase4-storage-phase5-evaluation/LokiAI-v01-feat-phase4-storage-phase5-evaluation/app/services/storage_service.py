from __future__ import annotations

from pathlib import Path

from fastapi import UploadFile

from app.core.exceptions import StorageOperationError


class StorageService:
    async def save_file(self, upload: UploadFile, destination_dir: Path, stored_name: str) -> tuple[Path, int]:
        destination_root, destination = self._resolve_destination(destination_dir, stored_name)
        try:
            destination_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageOperationError(f"Failed to create storage directory: {destination_root}") from exc

        size_bytes = 0
        try:
            with destination.open("xb") as output_file:
                while True:
                    chunk = await upload.read(1024 * 1024)
                    if not chunk:
                        break
                    size_bytes += len(chunk)
                    output_file.write(chunk)
        except FileExistsError as exc:
            self._cleanup_partial_file(destination)
            raise StorageOperationError(f"Refusing to overwrite existing stored file: {destination}") from exc
        except OSError as exc:
            self._cleanup_partial_file(destination)
            raise StorageOperationError(f"Failed to write stored file: {destination}") from exc
        except Exception:
            self._cleanup_partial_file(destination)
            raise
        finally:
            await upload.close()

        return destination, size_bytes

    def delete_file(self, file_path: str | Path) -> bool:
        path = Path(file_path).resolve()
        existed = path.exists()
        try:
            path.unlink(missing_ok=True)
        except TypeError:
            if existed:
                try:
                    path.unlink()
                except OSError as exc:
                    raise StorageOperationError(f"Failed to delete stored file: {path}") from exc
        except OSError as exc:
            raise StorageOperationError(f"Failed to delete stored file: {path}") from exc
        return existed

    def file_exists(self, file_path: str | Path) -> bool:
        return Path(file_path).resolve().exists()

    def get_file_size(self, file_path: str | Path) -> int:
        return Path(file_path).resolve().stat().st_size

    def _resolve_destination(self, destination_dir: Path, stored_name: str) -> tuple[Path, Path]:
        normalized_root = Path(destination_dir).expanduser().resolve()
        candidate = Path(stored_name)
        if not stored_name or stored_name in {".", ".."}:
            raise StorageOperationError("Stored filename must be a non-empty base name.")
        if candidate.is_absolute() or candidate.name != stored_name:
            raise StorageOperationError("Stored filename must not include directory components.")

        destination = (normalized_root / stored_name).resolve()
        try:
            destination.relative_to(normalized_root)
        except ValueError as exc:
            raise StorageOperationError("Resolved storage path escaped the destination directory.") from exc
        return normalized_root, destination

    def _cleanup_partial_file(self, file_path: Path) -> None:
        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            pass
