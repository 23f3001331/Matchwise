import jwt
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.deps import DB, CurrentUser
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.security import create_access_token, hash_password, verify_password
from app.services import google

router = APIRouter(prefix="/auth", tags=["auth"])
GOOGLE_ONLY = "google"  # no password: this account signs in with Google


def _require_password_auth(request: Request) -> None:
    # Sign-up never verified emails, so once Google sign-in is configured it is the only way in.
    if request.app.state.settings.google_client_id:
        raise HTTPException(403, "Please sign in with Google.")


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, request: Request, db: DB):
    _require_password_auth(request)
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two simultaneous registrations; the unique index is the real guard
        db.rollback()
        raise HTTPException(409, "Email already registered") from None
    return user


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: DB):
    _require_password_auth(request)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    stored = user.password_hash if user and user.password_hash != GOOGLE_ONLY else None
    if not verify_password(body.password, stored):
        raise HTTPException(401, "Invalid credentials")
    s = request.app.state.settings
    return TokenResponse(access_token=create_access_token(user.id, s.jwt_secret, s.jwt_expire_minutes))


class GoogleLogin(BaseModel):
    credential: str = Field(max_length=5000)


@router.post("/google", response_model=TokenResponse)
def google_login(body: GoogleLogin, request: Request, db: DB):
    s = request.app.state.settings
    if not s.google_client_id:
        raise HTTPException(503, "Google sign-in is not set up.")
    try:
        email = google.verified_email(body.credential, s.google_client_id)
    except jwt.PyJWTError:
        raise HTTPException(401, "Google sign-in failed. Please try again.") from None
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, password_hash=GOOGLE_ONLY)
        db.add(user)
        db.commit()
    elif user.password_hash != GOOGLE_ONLY:
        # Google proved who owns this email. Remove any old password so nobody else can use it.
        user.password_hash = GOOGLE_ONLY
        db.commit()
    return TokenResponse(access_token=create_access_token(user.id, s.jwt_secret, s.jwt_expire_minutes))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
