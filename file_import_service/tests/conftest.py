import pytest
from fastapi import Header
from fastapi.testclient import TestClient

from main import app
from src.imports.presentation.api import dependencies
from src.imports.presentation.api.routes import require_file_import
from tests.fakes import FakeExtractor, InMemoryJobStore, InMemoryUploadCounter


def _signed_in_user(x_user: str = Header("user-1")) -> str:
    return x_user


@pytest.fixture
def jobs():
    return InMemoryJobStore()


@pytest.fixture
def extractor():
    return FakeExtractor()


@pytest.fixture
def client(jobs, extractor):
    counter = InMemoryUploadCounter()
    app.dependency_overrides.update({
        require_file_import: lambda: None,  # test_feature_flag.py covers the switch
        dependencies.get_job_store: lambda: jobs,
        dependencies.get_upload_counter: lambda: counter,
        dependencies.get_flight_extractor: lambda: extractor,
        dependencies.current_user_id: _signed_in_user,
    })
    yield TestClient(app)
    app.dependency_overrides.clear()
