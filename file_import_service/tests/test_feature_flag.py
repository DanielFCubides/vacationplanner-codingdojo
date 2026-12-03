"""FILE_IMPORT_ENABLED: off unless set to "true", and then the API doesn't exist."""
import pytest
from fastapi.testclient import TestClient

from main import app
from src.imports.presentation.settings import get_settings


@pytest.fixture
def client_with_flag(monkeypatch):
    def make(value: str | None) -> TestClient:
        if value is None:
            monkeypatch.delenv("FILE_IMPORT_ENABLED", raising=False)
        else:
            monkeypatch.setenv("FILE_IMPORT_ENABLED", value)
        get_settings.cache_clear()
        return TestClient(app)

    yield make
    get_settings.cache_clear()


@pytest.mark.parametrize("value", [None, "", "false", "TRUE", "1"])
def test_imports_do_not_exist_unless_switched_on(client_with_flag, value):
    client = client_with_flag(value)

    upload = client.post("/api/imports", files={"file": ("a.pdf", b"%PDF-", "application/pdf")})
    status = client.get("/api/imports/some-job")

    assert (upload.status_code, status.status_code) == (404, 404)
    assert client.get("/health").status_code == 200


def test_switched_on_the_api_asks_who_is_calling(client_with_flag):
    client = client_with_flag("true")

    assert client.get("/api/imports/some-job").status_code == 401
