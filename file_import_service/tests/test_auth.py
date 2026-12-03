"""The real token check, with Keycloak's published keys replaced by a local one."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from src.imports.infrastructure.auth.token_validator import KeycloakTokenValidator
from src.imports.presentation.api import dependencies
from src.imports.presentation.api.auth import get_token_validator
from tests.fakes import PNG

ISSUER = "https://keycloak.test/realms/example"
KEY, OTHER_KEY, ENCRYPTION_KEY = (rsa.generate_private_key(65537, 2048) for _ in range(3))


def jwk(key, kid, use):
    return {**RSAAlgorithm.to_jwk(key.public_key(), as_dict=True), "kid": kid, "use": use}


@pytest.fixture
def validator(client):
    del client.app.dependency_overrides[dependencies.current_user_id]
    validator = KeycloakTokenValidator(ISSUER, "account")
    validator.keys.fetch_data = lambda: {
        "keys": [jwk(ENCRYPTION_KEY, "enc-1", "enc"), jwk(KEY, "sig-1", "sig")]
    }
    client.app.dependency_overrides[get_token_validator] = lambda: validator
    return validator


def token(key=KEY, kid="sig-1", **changes):
    claims = {"sub": "user-1", "iss": ISSUER, "aud": "account", "exp": time.time() + 60}
    claims.update(changes)
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


def post(client, authorization=None):
    headers = {"Authorization": authorization} if authorization else {}
    return client.post("/api/imports", files={"file": ("a.png", PNG)}, headers=headers)


def test_a_valid_token_is_accepted(client, validator, jobs):
    response = post(client, f"Bearer {token()}")

    assert response.status_code == 202
    assert jobs.jobs[response.json()["id"]].owner_id == "user-1"


@pytest.mark.parametrize("authorization", [
    None,
    "Basic dXNlcjpwYXNz",
    "Bearer not-a-token",
    f"Bearer {token(iss='https://elsewhere.test/realms/example')}",
    f"Bearer {token(aud='another-app')}",
    f"Bearer {token(exp=time.time() - 60)}",
    f"Bearer {token(exp=None)}",
    f"Bearer {token(sub=None)}",
    f"Bearer {token(key=OTHER_KEY)}",
    f"Bearer {token(kid='unknown')}",
])
def test_anything_else_is_refused_before_the_file_is_read(client, validator, extractor, authorization):
    response = post(client, authorization)

    assert response.status_code == 401
    assert extractor.read == []


def test_unreachable_keycloak_is_not_a_bad_token(client, validator):
    def unreachable():
        raise jwt.PyJWKClientConnectionError("timed out")

    validator.keys.fetch_data = unreachable

    assert post(client, f"Bearer {token()}").status_code == 503


def test_reading_a_job_needs_a_token_too(client, validator):
    assert client.get("/api/imports/any").status_code == 401
