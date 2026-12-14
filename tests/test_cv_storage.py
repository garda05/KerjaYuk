import base64
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest

from app import main
from app.storage import AzureBlobCvStorage, CvLink, get_cv_storage

FAKE_KEY = base64.b64encode(b"kunci-uji-kerjayuk-bukan-rahasia").decode()
FAKE_CONNECTION_STRING = (
    "DefaultEndpointsProtocol=https;AccountName=stk09kerjayuk;"
    f"AccountKey={FAKE_KEY};EndpointSuffix=core.windows.net"
)


def submit_application(client, job_id, email="sas@example.com"):
    return client.post(
        f"/api/v1/jobs/{job_id}/applications",
        data={"name": "Pelamar SAS", "email": email},
        files={"cv": ("cv.pdf", b"%PDF-1.4\nCV uji SAS", "application/pdf")},
    )


class FakeBlobStorage:
    backend = "fake-blob"

    def __init__(self):
        self.blobs: dict[str, bytes] = {}
        self.requested_minutes: list[int] = []

    def save(self, name, content):
        self.blobs[name] = content

    def delete(self, name):
        self.blobs.pop(name, None)

    def signed_url(self, name, minutes):
        self.requested_minutes.append(minutes)
        expires_at = datetime.now(UTC) + timedelta(minutes=minutes)
        return CvLink(url=f"https://stk09kerjayuk.blob.core.windows.net/cv-pelamar/{name}?sig=x", expires_at=expires_at)


@pytest.fixture
def blob_storage(client):
    storage = FakeBlobStorage()
    main.app.dependency_overrides[get_cv_storage] = lambda: storage
    yield storage
    main.app.dependency_overrides.pop(get_cv_storage, None)


def test_application_uploads_cv_to_blob_storage(client, create_job, blob_storage):
    job = create_job()
    response = submit_application(client, job["id"])

    assert response.status_code == 201
    assert blob_storage.blobs == {response.json()["cv_path"]: b"%PDF-1.4\nCV uji SAS"}


def test_cv_url_defaults_to_fifteen_minutes(client, create_job, blob_storage):
    application = submit_application(client, create_job()["id"]).json()

    response = client.get(f"/api/v1/applications/{application['id']}/cv-url")

    assert response.status_code == 200
    body = response.json()
    assert body["valid_minutes"] == 15
    assert body["url"].startswith(f"https://stk09kerjayuk.blob.core.windows.net/cv-pelamar/{application['cv_path']}?")
    assert blob_storage.requested_minutes == [15]


def test_cv_url_accepts_shorter_ttl_for_expiry_test(client, create_job, blob_storage):
    application = submit_application(client, create_job()["id"]).json()

    response = client.get(f"/api/v1/applications/{application['id']}/cv-url", params={"minutes": 1})

    assert response.status_code == 200
    assert response.json()["valid_minutes"] == 1


@pytest.mark.parametrize("minutes", [0, 16])
def test_cv_url_rejects_ttl_outside_configured_range(client, create_job, blob_storage, minutes):
    application = submit_application(client, create_job()["id"]).json()

    response = client.get(f"/api/v1/applications/{application['id']}/cv-url", params={"minutes": minutes})

    assert response.status_code == 422


def test_cv_url_for_unknown_application_returns_404(client, blob_storage):
    assert client.get("/api/v1/applications/999/cv-url").status_code == 404


def test_cv_url_without_azure_storage_returns_501(client, create_job):
    application = submit_application(client, create_job()["id"]).json()

    response = client.get(f"/api/v1/applications/{application['id']}/cv-url")

    assert response.status_code == 501


def test_azure_sas_is_read_only_https_and_expires_on_time():
    storage = AzureBlobCvStorage(FAKE_CONNECTION_STRING)
    before = datetime.now(UTC)

    link = storage.signed_url("abc.pdf", 1)

    url = urlsplit(link.url)
    query = parse_qs(url.query)
    assert (url.scheme, url.netloc, url.path) == ("https", "stk09kerjayuk.blob.core.windows.net", "/cv-pelamar/abc.pdf")
    assert query["sp"] == ["r"]
    assert query["spr"] == ["https"]
    assert query["sr"] == ["b"]
    assert "sig" in query
    expiry = datetime.fromisoformat(query["se"][0].replace("Z", "+00:00"))
    assert expiry == link.expires_at
    assert timedelta(seconds=55) <= expiry - before <= timedelta(seconds=61)


def test_azure_storage_requires_account_key():
    sas_only = "BlobEndpoint=https://stk09kerjayuk.blob.core.windows.net/;SharedAccessSignature=sv=2024&sig=x"
    with pytest.raises(RuntimeError, match="AccountKey"):
        AzureBlobCvStorage(sas_only)
