from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, func, or_, select, update

from bank.db import SessionLocal
from bank.models import Outbox


@dataclass(frozen=True)
class Job:
    id: int
    message: str
    token: str


def claim(*, lease_seconds=30, ids=None) -> Job | None:
    if lease_seconds <= 0:
        raise ValueError("lease must be positive")
    with SessionLocal.begin() as session:
        stmt = select(Outbox).where(or_(
            Outbox.status == "pending",
            and_(Outbox.status == "processing", Outbox.lease_until <= func.clock_timestamp()),
        )).order_by(Outbox.id).limit(1).with_for_update(skip_locked=True)
        if ids is not None:
            stmt = stmt.where(Outbox.id.in_(ids))
        row = session.scalar(stmt)
        if row is None:
            return None
        row.status = "processing"
        row.lease_until = session.scalar(select(func.clock_timestamp())) + timedelta(seconds=lease_seconds)
        row.lease_token = uuid4().hex
        return Job(row.id, row.message, row.lease_token)


def complete(job: Job) -> bool:
    with SessionLocal.begin() as session:
        return session.scalar(update(Outbox).where(
            Outbox.id == job.id,
            Outbox.status == "processing",
            Outbox.lease_token == job.token,
            Outbox.lease_until > func.clock_timestamp(),
        ).values(status="done", lease_until=None, lease_token=None).returning(Outbox.id)) is not None
