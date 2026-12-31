"""Two ways in: an API key (services, scripts) or a user JWT (the web app)."""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User

_password_hash = PasswordHash.recommended()  # Argon2id
_DUMMY_HASH = _password_hash.hash("not-a-real-password")
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False, description="Service API key")
_bearer = HTTPBearer(auto_error=False, description="User access token from /auth/login")


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    # Always do the expensive hash check so unknown emails take as long as wrong passwords.
    return _password_hash.verify(password, hashed or _DUMMY_HASH) and hashed is not None


def create_access_token(user_id: int, secret: str, expires_minutes: int) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=expires_minutes)},
        secret,
        algorithm="HS256",
    )


def _user_id_from_token(token: str, secret: str) -> int:
    try:
        return int(
            jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})["sub"]
        )
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"}) from None


def _check_api_key(key: str, valid: list[str]) -> None:
    ok = [secrets.compare_digest(key.encode(), v.encode()) for v in valid]  # constant time, no early exit
    if not any(ok):
        raise HTTPException(403, "Invalid API key")


Bearer = Annotated[HTTPAuthorizationCredentials | None, Security(_bearer)]
ApiKey = Annotated[str | None, Security(_api_key_header)]


def require_user(request: Request, creds: Bearer, db: Annotated[Session, Depends(get_db)]) -> User:
    """User-owned data (resumes, history): JWT only. The user comes from the token, never the request body."""
    if creds is None:
        raise HTTPException(401, "Missing bearer token", headers={"WWW-Authenticate": "Bearer"})
    user = db.get(User, _user_id_from_token(creds.credentials, request.app.state.settings.jwt_secret))
    if user is None:
        raise HTTPException(401, "User no longer exists", headers={"WWW-Authenticate": "Bearer"})
    return user


def optional_user(request: Request, creds: Bearer, db: Annotated[Session, Depends(get_db)]) -> User | None:
    """The logged-in user if a valid token was sent, else None (never raises)."""
    if creds is None:
        return None
    try:
        user_id = _user_id_from_token(creds.credentials, request.app.state.settings.jwt_secret)
    except HTTPException:
        return None
    return db.get(User, user_id)


def require_caller(request: Request, api_key: ApiKey, creds: Bearer) -> None:
    """Stateless inference endpoints: a valid API key OR a valid user token."""
    settings = request.app.state.settings
    if api_key:
        _check_api_key(api_key, settings.key_set)
    elif creds:
        _user_id_from_token(creds.credentials, settings.jwt_secret)
    else:
        raise HTTPException(
            401, "Provide X-API-Key or a bearer token", headers={"WWW-Authenticate": "ApiKey, Bearer"}
        )
