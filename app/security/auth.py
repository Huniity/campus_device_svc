import os
from functools import lru_cache

import azure.functions as func
import jwt
from jwt import PyJWKClient

ROLES_CLAIM = "https://api.campus-loans.local/roles"


class AuthError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


@lru_cache(maxsize=1)
def get_jwks_client() -> PyJWKClient:
    domain = os.environ["AUTH0_DOMAIN"]

    return PyJWKClient(
        f"https://{domain}/.well-known/jwks.json",
        timeout=10,
    )


def authenticate(req: func.HttpRequest) -> dict:
    authorization = req.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token.strip():
        raise AuthError(401, "The Bearer token is missing or malformed")

    domain = os.environ["AUTH0_DOMAIN"]
    audience = os.environ["AUTH0_AUDIENCE"]

    try:
        signing_key = get_jwks_client().get_signing_key_from_jwt(token.strip())

        return jwt.decode(
            token.strip(),
            signing_key.key,
            algorithms=["RS256"],
            audience=audience,
            issuer=f"https://{domain}/",
            options={"require": ["sub", "exp", "iss", "aud"]},
        )

    except jwt.exceptions.PyJWKClientConnectionError as exc:
        raise AuthError(503, "Unable to retrieve signing keys") from exc

    except jwt.PyJWTError as exc:
        raise AuthError(401, "The token is invalid or expired") from exc


def require_role(
    req: func.HttpRequest,
    role: str | tuple[str, ...],
    permission: str | None = None,
) -> dict:
    claims = authenticate(req)

    roles = claims.get(ROLES_CLAIM, [])
    allowed_roles = (role,) if isinstance(role, str) else role

    if not isinstance(roles, list) or not any(r in roles for r in allowed_roles):
        raise AuthError(403, "Insufficient role")

    if permission is not None:
        permissions = claims.get("permissions", [])

        if not isinstance(permissions, list) or permission not in permissions:
            raise AuthError(403, "Insufficient permission")

    return claims


def require_permission(req: func.HttpRequest, permission: str) -> dict:
    claims = authenticate(req)
    permissions = claims.get("permissions", [])

    if not isinstance(permissions, list) or permission not in permissions:
        raise AuthError(403, "Insufficient permission")

    return claims
