"""
storage.py
----------
Storage abstraction so submission files don't have to live on local disk.

Backends:
  - LocalStorage   — default; writes under data/submissions/<team>/
  - SupabaseStorage — uses Supabase Storage REST API; activates when
                      STORAGE_BACKEND=supabase and SUPABASE_URL +
                      SUPABASE_SERVICE_KEY are set.

Both return a stable path-like string that the rest of the app treats
as opaque. Extraction code reads via `open_for_read()` which lets us
add caching / streaming later without touching callers.

The seam lives here, not in submission_service.py. To swap backends:
    STORAGE_BACKEND=supabase
"""
import os
import shutil
from pathlib import Path
from typing import BinaryIO

from fastapi import UploadFile

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


# ─── Interface ──────────────────────────────────────────────────────────────

class StorageBackend:
    """Save uploads + read them back. All backends honor this contract."""

    def save(self, *, upload: UploadFile, key: str) -> str:
        raise NotImplementedError

    def open_for_read(self, path_or_key: str) -> BinaryIO:
        raise NotImplementedError

    def delete(self, path_or_key: str) -> None:
        raise NotImplementedError

    def url_for(self, path_or_key: str) -> str | None:
        """Optional public/signed URL. Returns None if backend can't serve URLs."""
        return None


# ─── Local-disk backend ─────────────────────────────────────────────────────

class LocalStorage(StorageBackend):
    """Writes under settings.SUBMISSIONS_DIR. Returns the absolute path."""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, *, upload: UploadFile, key: str) -> str:
        dest = self.base_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("wb") as buf:
            shutil.copyfileobj(upload.file, buf)
        return str(dest)

    def open_for_read(self, path_or_key: str) -> BinaryIO:
        return open(path_or_key, "rb")

    def delete(self, path_or_key: str) -> None:
        try:
            Path(path_or_key).unlink(missing_ok=True)
        except Exception as exc:
            log.warning("storage.local.delete_failed", path=path_or_key, error=str(exc))

    def url_for(self, path_or_key: str) -> str | None:
        return None


# ─── Supabase backend (stub — wired but inert until creds are set) ─────────

class SupabaseStorage(StorageBackend):
    """
    Stores files in a Supabase Storage bucket. Returns "supabase://bucket/key"
    so callers can still use the path as an opaque ID.

    Requires:
        SUPABASE_URL
        SUPABASE_SERVICE_KEY      (service-role key — server-side only)
        SUPABASE_STORAGE_BUCKET   (default: girlgeeks-submissions)

    NOTE: this is a *stub* — the upload + download HTTP calls are sketched
    so swapping in is one config flip + `pip install httpx` (already present).
    """

    def __init__(self):
        self.url = os.getenv("SUPABASE_URL", "").rstrip("/")
        self.service_key = os.getenv("SUPABASE_SERVICE_KEY", "")
        self.bucket = os.getenv("SUPABASE_STORAGE_BUCKET", "girlgeeks-submissions")
        if not (self.url and self.service_key):
            raise RuntimeError("Supabase backend selected but SUPABASE_URL / SUPABASE_SERVICE_KEY are missing.")

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.service_key}"}

    def save(self, *, upload: UploadFile, key: str) -> str:
        import httpx
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{key}"
        upload.file.seek(0)
        with httpx.Client(timeout=120.0) as client:
            r = client.post(
                endpoint,
                headers={**self._headers(), "Content-Type": upload.content_type or "application/octet-stream"},
                content=upload.file.read(),
            )
            r.raise_for_status()
        return f"supabase://{self.bucket}/{key}"

    def open_for_read(self, path_or_key: str) -> BinaryIO:
        import httpx
        import io
        key = path_or_key.removeprefix(f"supabase://{self.bucket}/")
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{key}"
        with httpx.Client(timeout=120.0) as client:
            r = client.get(endpoint, headers=self._headers())
            r.raise_for_status()
            return io.BytesIO(r.content)

    def delete(self, path_or_key: str) -> None:
        import httpx
        key = path_or_key.removeprefix(f"supabase://{self.bucket}/")
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{key}"
        with httpx.Client(timeout=30.0) as client:
            client.delete(endpoint, headers=self._headers())

    def url_for(self, path_or_key: str) -> str | None:
        key = path_or_key.removeprefix(f"supabase://{self.bucket}/")
        return f"{self.url}/storage/v1/object/public/{self.bucket}/{key}"


# ─── Factory ────────────────────────────────────────────────────────────────

_storage: StorageBackend | None = None


def get_storage() -> StorageBackend:
    """Lazy singleton — picks backend on first call based on STORAGE_BACKEND."""
    global _storage
    if _storage is not None:
        return _storage

    backend = os.getenv("STORAGE_BACKEND", "local").lower()
    if backend == "supabase":
        _storage = SupabaseStorage()
        log.info("storage.backend_selected", backend="supabase")
    else:
        _storage = LocalStorage(settings.SUBMISSIONS_DIR)
        log.info("storage.backend_selected", backend="local")
    return _storage
