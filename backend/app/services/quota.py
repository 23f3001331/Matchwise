"""Daily limits so a shared server AI key can't be drained by one user (or by sign-up spam)."""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import UsageCounter


class QuotaExceeded(Exception):
    def __init__(self, scope: str):
        super().__init__(scope)
        self.scope = scope  # "user" | "total"


def today() -> date:
    return datetime.now(UTC).date()


def next_reset() -> datetime:
    return datetime.combine(today() + timedelta(days=1), datetime.min.time(), tzinfo=UTC)


def used_by(db: Session, user_id: int) -> int:
    return (
        db.scalar(
            select(UsageCounter.asks).where(UsageCounter.day == today(), UsageCounter.user_id == user_id)
        )
        or 0
    )


def used_total(db: Session) -> int:
    return (
        db.scalar(select(func.coalesce(func.sum(UsageCounter.asks), 0)).where(UsageCounter.day == today()))
        or 0
    )


def check(db: Session, user_id: int, per_user: int, total: int) -> None:
    if per_user > 0 and used_by(db, user_id) >= per_user:
        raise QuotaExceeded("user")
    if total > 0 and used_total(db) >= total:
        raise QuotaExceeded("total")


def record(db: Session, user_id: int) -> None:
    row = db.get(UsageCounter, (today(), user_id))
    if row is None:
        row = UsageCounter(day=today(), user_id=user_id, asks=0)
        db.add(row)
    row.asks += 1
    db.commit()
