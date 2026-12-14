"""Penyimpanan berkas CV: folder lokal (default) atau container Azure Blob Storage privat.

Azure aktif bila AZURE_STORAGE_CONNECTION_STRING terisi (App Settings di App Service atau .env di VM).
CV hanya bisa diunduh lewat SAS URL read-only berbatas waktu; container tetap tanpa akses anonim.
"""

import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from azure.core.exceptions import ResourceNotFoundError
from azure.storage.blob import (
    BlobSasPermissions,
    BlobServiceClient,
    ContentSettings,
    generate_blob_sas,
)

# Nama container Azure minimal 3 karakter, sehingga "cv" saja tidak diterima.
DEFAULT_CONTAINER = "cv-pelamar"
DEFAULT_SAS_MINUTES = 15
# Toleransi selisih jam antara server aplikasi dan Azure Storage untuk waktu mulai SAS.
SAS_CLOCK_SKEW = timedelta(minutes=5)


class CvLinkUnavailable(Exception):
    """Backend penyimpanan tidak dapat membuat tautan unduh berbatas waktu."""


@dataclass(frozen=True)
class CvLink:
    url: str
    expires_at: datetime


class CvStorage(Protocol):
    backend: str

    def save(self, name: str, content: bytes) -> None: ...

    def delete(self, name: str) -> None: ...

    def signed_url(self, name: str, minutes: int) -> CvLink: ...


class LocalCvStorage:
    backend = "local"

    def __init__(self, directory: Path):
        self.directory = directory

    def save(self, name: str, content: bytes) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / name).write_bytes(content)

    def delete(self, name: str) -> None:
        (self.directory / name).unlink(missing_ok=True)

    def signed_url(self, name: str, minutes: int) -> CvLink:
        raise CvLinkUnavailable(
            "SAS URL CV hanya tersedia saat Azure Blob Storage aktif (AZURE_STORAGE_CONNECTION_STRING)."
        )


class AzureBlobCvStorage:
    backend = "azure-blob"

    def __init__(self, connection_string: str, container: str = DEFAULT_CONTAINER):
        self._service = BlobServiceClient.from_connection_string(connection_string)
        self._account_key = getattr(self._service.credential, "account_key", None)
        if not self._account_key:
            raise RuntimeError("AZURE_STORAGE_CONNECTION_STRING harus memuat AccountName dan AccountKey.")
        self._container = self._service.get_container_client(container)

    def save(self, name: str, content: bytes) -> None:
        self._container.upload_blob(
            name,
            content,
            overwrite=False,
            content_settings=ContentSettings(content_type="application/pdf"),
        )

    def delete(self, name: str) -> None:
        try:
            self._container.delete_blob(name)
        except ResourceNotFoundError:
            pass

    def signed_url(self, name: str, minutes: int) -> CvLink:
        now = datetime.now(UTC)
        expires_at = (now + timedelta(minutes=minutes)).replace(microsecond=0)
        blob_url = self._container.get_blob_client(name).url
        token = generate_blob_sas(
            account_name=self._service.account_name,
            container_name=self._container.container_name,
            blob_name=name,
            account_key=self._account_key,
            permission=BlobSasPermissions(read=True),
            start=now - SAS_CLOCK_SKEW,
            expiry=expires_at,
            # Azurite lokal berjalan di HTTP; endpoint Azure asli selalu HTTPS-only.
            protocol="https" if blob_url.startswith("https://") else "https,http",
        )
        return CvLink(url=f"{blob_url}?{token}", expires_at=expires_at)


@lru_cache(maxsize=4)
def _azure_storage(connection_string: str, container: str) -> AzureBlobCvStorage:
    return AzureBlobCvStorage(connection_string, container)


def get_cv_storage() -> CvStorage:
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "").strip()
    if connection_string:
        container = os.getenv("AZURE_STORAGE_CV_CONTAINER", DEFAULT_CONTAINER).strip() or DEFAULT_CONTAINER
        return _azure_storage(connection_string, container)
    return LocalCvStorage(Path(os.getenv("CV_STORAGE_PATH", "./data/cv")))


def sas_max_minutes() -> int:
    """Masa berlaku SAS bawaan sekaligus batas atas (App Setting CV_SAS_MINUTES, default 15)."""
    value = int(os.getenv("CV_SAS_MINUTES", str(DEFAULT_SAS_MINUTES)))
    if value < 1:
        raise RuntimeError("CV_SAS_MINUTES minimal 1.")
    return value
