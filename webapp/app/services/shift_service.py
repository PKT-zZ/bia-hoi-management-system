"""Assign cash-register receipts to actual shift windows."""
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.order_billing import Payment
from app.models.table_zone import Shift


def active_shift(db: Session) -> Shift | None:
    return db.query(Shift).filter(Shift.status == "ACTIVE").order_by(
        Shift.checked_in_at.desc(), Shift.id.desc()
    ).first()


def next_shift_start(db: Session, shift: Shift) -> datetime | None:
    if shift.checked_in_at is None:
        return None
    return db.query(func.min(Shift.checked_in_at)).filter(Shift.checked_in_at > shift.checked_in_at).scalar()


def shift_payment_totals(db: Session, shift: Shift | None, until: datetime) -> dict[str, float]:
    if shift is None or shift.checked_in_at is None:
        return {}
    # Bound overlapping windows from databases created before check-in was exclusive.
    next_start = next_shift_start(db, shift)
    end = min(t for t in (until, shift.closed_at, next_start) if t is not None)
    return dict(db.query(Payment.method, func.sum(Payment.amount)).filter(
        Payment.paid_at >= shift.checked_in_at,
        Payment.paid_at < end,
    ).group_by(Payment.method).all())
