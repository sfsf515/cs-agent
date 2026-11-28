"""Minimal JWT auth for the workbench.

Credentials come from env (ADMIN_USERNAME / ADMIN_PASSWORD). The defaults are
dev-only and must be overridden before any deployment.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import get_settings

ALGORITHM = "HS256"
_bearer = HTTPBearer(auto_error=False)

ROLE_TABLE = {"admin": "admin", "agent": "agent"}


def authenticate(username: str, password: str) -> dict | None:
    settings = get_settings()
    if username == settings.admin_username and password == settings.admin_password:
        return {"sub": username, "role": "admin"}
    if username == settings.agent_username and password == settings.agent_password:
        return {"sub": username, "role": "agent"}
    return None


def create_token(claims: dict) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        **claims,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_ttl_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing token")
    settings = get_settings()
    try:
        return jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=f"invalid token: {exc}"
        ) from exc


def require_admin(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin role required")
    return user