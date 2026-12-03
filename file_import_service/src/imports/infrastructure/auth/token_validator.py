import logging

import jwt

logger = logging.getLogger(__name__)


class InvalidToken(Exception):
    pass


class IdentityProviderUnavailable(Exception):
    pass


class KeycloakTokenValidator:
    """Check a token's signature (by key id), issuer, audience and expiry."""

    def __init__(self, issuer: str, audience: str):
        self._issuer = issuer
        self._audience = audience
        # The timeout stays below the proxy's 5 seconds.
        self.keys = jwt.PyJWKClient(
            f"{issuer}/protocol/openid-connect/certs",
            headers={"User-Agent": "file-import-service"},
            timeout=3,
        )

    def user_id(self, token: str) -> str:
        try:
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                key.key,
                algorithms=["RS256"],
                issuer=self._issuer,
                audience=self._audience,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as error:
            logger.warning("Couldn't fetch the identity provider's signing keys")
            raise IdentityProviderUnavailable from error
        except jwt.PyJWTError as error:
            raise InvalidToken from error
        return claims["sub"]
