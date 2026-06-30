"""
JWT authentication & FastAPI dependency for extracting the current user.

Usage in routes:
    @router.get("/protected")
    async def protected(user: AuthUser = Depends(get_current_user)):
        ...
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import jwt
from jwt import PyJWKClient
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)

# ── JWKS client — fetches the public keys from Supabase (cached internally) ──
_jwks_url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
_jwks_client = PyJWKClient(_jwks_url, cache_keys=True)


@dataclass
class AuthUser:
    """Minimal representation of the authenticated user from Supabase JWT."""
    id: str          # UUID as string
    email: str
    role: str = "authenticated"


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> AuthUser:
    """
    Validate the Supabase JWT from the Authorization header and return an AuthUser.

    Supabase signs auth tokens with ES256 (ECDSA P-256). We fetch the public
    key from the JWKS endpoint and verify the token.  Falls back to HS256 with
    the JWT secret for older projects that still use symmetric signing.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # 1) Try verifying via JWKS (ES256 — modern Supabase projects)
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256"],
            audience="authenticated",
        )
    except (jwt.ExpiredSignatureError,):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except (jwt.InvalidTokenError, Exception) as jwks_err:
        # 2) Fallback: try HS256 with JWT secret (older Supabase projects)
        logger.debug("JWKS verification failed (%s), trying HS256 fallback", jwks_err)
        try:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
            )
        except jwt.InvalidTokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: {exc}",
            )

    user_id: str | None = payload.get("sub")
    email: str | None = payload.get("email")
    role: str = payload.get("role", "authenticated")

    if not user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload missing required claims",
        )

    return AuthUser(id=user_id, email=email, role=role)
