"""Daily request limits, counted in the database because serverless instances share no memory."""

import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.models import RateCounter
from app.services.quota import today

# path: (per caller per day, everyone per day; 0 = no total)
LIMITS = {
    "/extract-text": (10, 60),
    "/match": (50, 500),
    "/analyses": (50, 500),
    "/auth/register": (20, 200),
    "/auth/login": (50, 0),
}


def _add(db, bucket: str) -> int:
    bump = update(RateCounter).where(RateCounter.bucket == bucket).values(count=RateCounter.count + 1)
    count = db.scalar(bump.returning(RateCounter.count))
    if count is None:
        try:
            db.add(RateCounter(bucket=bucket, count=1))
            db.commit()
            return 1
        except IntegrityError:  # another request created it first
            db.rollback()
            count = db.scalar(bump.returning(RateCounter.count))
    db.commit()
    return count


def _caller(request: Request) -> str:
    token = request.headers.get("authorization", "").removeprefix("Bearer ")
    try:
        secret = request.app.state.settings.jwt_secret
        return "u" + jwt.decode(token, secret, algorithms=["HS256"])["sub"]
    except (jwt.PyJWTError, KeyError):
        forwarded = request.headers.get("x-forwarded-for", "")  # set by Vercel
        return forwarded.split(",")[0].strip() or (request.client.host if request.client else "?")


async def rate_limit(request: Request, call_next):
    limit = LIMITS.get(request.url.path)
    if limit and request.method == "POST":
        per_caller, total = limit
        path = request.url.path
        with request.app.state.session_factory() as db:
            over = _add(db, f"{today()}:{path}:{_caller(request)}") > per_caller
            if not over and total:
                over = _add(db, f"{today()}:{path}:all") > total
        if over:
            return JSONResponse({"detail": "Daily limit reached. Try again tomorrow."}, status_code=429)
    return await call_next(request)
