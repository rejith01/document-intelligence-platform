# app/storage/local_fs.py

import os
import hashlib
import tempfile
from pathlib import Path


class StorageIntegrityError(Exception):
    """Raised when stored content does not match expected hash."""
    pass


class LocalFileStorage:
    """
    Enterprise-grade local filesystem blob storage.

    Design:
    - Content-addressed (sha256)
    - Immutable (write-once)
    - Logical URIs: localfs://<hash>
    - Atomic writes
    - Env-configured base path
    """

    def __init__(self, base_path: str | None = None) -> None:
        if base_path is None:
            base_path = os.getenv("BLOB_STORAGE_PATH")

        if base_path is None:
            from app.core.config import settings
            base_path = settings.blob_storage_path

        if not base_path:
            raise RuntimeError("BLOB_STORAGE_PATH is not configured")

        self.base_dir = Path(base_path)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------
    # Public API
    # -------------------------

    def store_bytes(self, data: bytes) -> tuple[str, str]:
        """
        Stores bytes in content-addressed storage.

        Returns:
            (content_uri, content_hash)
        """
        content_hash = self._hash_bytes(data)
        blob_path = self._blob_path(content_hash)

        if blob_path.exists():
            # Verify integrity
            existing_hash = self._hash_file(blob_path)
            if existing_hash != content_hash:
                raise StorageIntegrityError(
                    f"Hash collision or corrupted blob at {blob_path}"
                )
            return self._make_uri(content_hash), content_hash

        # Atomic write: temp file then rename
        self._atomic_write(blob_path, data)

        return self._make_uri(content_hash), content_hash

    def resolve_uri(self, uri: str) -> Path:
        """
        Resolves a logical URI (localfs://<hash>) to a filesystem path.
        """
        if not uri.startswith("localfs://"):
            raise ValueError(f"Unsupported URI scheme: {uri}")

        content_hash = uri.removeprefix("localfs://")
        return self._blob_path(content_hash)

    # -------------------------
    # Internal helpers
    # -------------------------

    def _make_uri(self, content_hash: str) -> str:
        return f"localfs://{content_hash}"

    def _blob_path(self, content_hash: str) -> Path:
        return self.base_dir / content_hash

    def _hash_bytes(self, data: bytes) -> str:
        h = hashlib.sha256()
        h.update(data)
        return h.hexdigest()

    def _hash_file(self, path: Path) -> str:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def _atomic_write(self, target_path: Path, data: bytes) -> None:
        target_path.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(
            dir=target_path.parent, delete=False
        ) as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp_path = Path(tmp.name)

        try:
            tmp_path.replace(target_path)
        except FileExistsError:
            # Another process won the race → verify integrity
            existing_hash = self._hash_file(target_path)
            new_hash = self._hash_bytes(data)
            if existing_hash != new_hash:
                raise StorageIntegrityError(
                    f"Race condition produced mismatched blob at {target_path}"
                )
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
