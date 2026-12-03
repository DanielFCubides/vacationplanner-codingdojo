import pytest

from main import app
from src.imports.presentation.api import dependencies
from src.imports.presentation.settings import Settings, get_settings
from tests.fakes import PNG, pdf, upload

MB = 1024 * 1024


def image(size: int) -> bytes:
    return PNG + b"0" * (size - len(PNG))


@pytest.mark.parametrize("content, status, message", [
    (image(7 * MB + 1), 413, "7 MB"),
    (b"%PDF-" + b"0" * (10 * MB), 413, "10 MB"),
    (image(25 * MB), 413, "10 MB"),
    (b"GIF89a....", 415, "PDF, PNG or JPEG"),
    (b"", 415, "PDF, PNG or JPEG"),
    (b"%PDF-1.7 damaged", 422, "couldn't be opened"),
    (pdf(password="secret"), 422, "password-protected"),
    (pdf(password=""), 422, "password-protected"),
    (pdf(pages=0), 422, "no pages"),
    (pdf(pages=11), 422, "more than 10 pages"),
], ids=[
    "image too large", "pdf too large", "upload too large", "gif", "empty",
    "damaged pdf", "encrypted pdf", "encrypted without password", "no pages", "too many pages",
])
def test_a_file_that_cannot_be_imported_is_rejected(client, jobs, extractor, content, status, message):
    response = upload(client, content)

    assert response.status_code == status
    assert message in response.json()["detail"]
    assert (jobs.jobs, extractor.read) == ({}, [])


def test_an_image_of_exactly_the_limit_is_accepted(client):
    assert upload(client, image(7 * MB)).status_code == 202


@pytest.mark.parametrize("request_body", [
    {},
    {"data": {"file": "text"}},
    {"files": {"other": ("a.png", PNG)}},
    {"files": [("file", ("a.png", PNG)), ("file", ("b.png", PNG))]},
    {"content": b"raw", "headers": {"Content-Type": "multipart/form-data"}},
], ids=["nothing", "not multipart", "wrong field", "two files", "no boundary"])
def test_an_upload_must_be_one_file(client, jobs, request_body):
    response = client.post("/api/imports", **request_body)

    assert response.status_code == 422
    assert "one file" in response.json()["detail"]
    assert jobs.jobs == {}


@pytest.fixture
def two_a_day(client):
    app.dependency_overrides[get_settings] = lambda: Settings("issuer", "account", daily_limit=2)


def test_the_daily_limit_counts_accepted_uploads_per_user(client, two_a_day, extractor):
    extractor.error = RuntimeError()  # an accepted upload counts even if reading fails

    assert upload(client, b"not a booking").status_code == 415  # rejected: not counted
    assert upload(client, PNG).status_code == 202
    assert upload(client, PNG).status_code == 202
    third = upload(client, PNG)

    assert third.status_code == 429
    assert "2 imports a day" in third.json()["detail"]
    assert upload(client, PNG, user="user-2").status_code == 202


def test_without_a_model_key_imports_are_unavailable_and_not_counted(client, two_a_day, extractor):
    extractor.configured = False
    assert [upload(client, PNG).status_code for _ in range(3)] == [503, 503, 503]

    extractor.configured = True
    assert upload(client, PNG).status_code == 202


@pytest.fixture
def fresh_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_an_empty_key_file_makes_imports_unavailable(client, fresh_settings, monkeypatch, tmp_path):
    key_file = tmp_path / "anthropic_api_key"
    key_file.write_text("\n")
    monkeypatch.setenv("ANTHROPIC_API_KEY_FILE", str(key_file))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-must-not-be-used")
    del app.dependency_overrides[dependencies.get_flight_extractor]

    response = upload(client, PNG)

    assert response.status_code == 503
    assert "isn't available" in response.json()["detail"]
