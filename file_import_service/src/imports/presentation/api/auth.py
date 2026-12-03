from functools import lru_cache

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ...infrastructure.auth.token_validator import (
    IdentityProviderUnavailable,
    InvalidToken,
    KeycloakTokenValidator,
)
from ..settings import get_settings

_bearer = HTTPBearer(auto_error=False)


@lru_cache
def get_token_validator() -> KeycloakTokenValidator:
    settings = get_settings()
    return KeycloakTokenValidator(settings.issuer, settings.audience)


def current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    validator: KeycloakTokenValidator = Depends(get_token_validator),
) -> str:
    unauthorized = HTTPException(401, "Sign in again.", {"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    try:
        return validator.user_id(credentials.credentials)
    except InvalidToken:
        raise unauthorized
    except IdentityProviderUnavailable:
        raise HTTPException(503, "Sign-in can't be checked right now. Try again.")
