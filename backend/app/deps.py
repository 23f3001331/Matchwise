"""Reusable typed dependencies (FastAPI's modern `Annotated` style)."""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.security import require_user
from app.services.container import Services


def get_services(request: Request) -> Services:
    return request.app.state.services


DB = Annotated[Session, Depends(get_db)]
Svc = Annotated[Services, Depends(get_services)]
CurrentUser = Annotated[User, Depends(require_user)]
