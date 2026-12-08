"""Zone, DiningTable, Reservation, Shift and ShiftHandover ORM models."""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Zone(Base):
    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    floor: Mapped[str] = mapped_column(String(40), default="Tầng 1")
    description: Mapped[str] = mapped_column(String(200), default="")

    tables = relationship("DiningTable", back_populates="zone", cascade="all, delete-orphan")


class DiningTable(Base):
    __tablename__ = "dining_tables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    zone_id: Mapped[int] = mapped_column(ForeignKey("zones.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    # AVAILABLE | RESERVED | OCCUPIED | PAYING | CLEANING
    status: Mapped[str] = mapped_column(String(24), default="AVAILABLE", nullable=False, index=True)
    assigned_waiter_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    guest_count: Mapped[int] = mapped_column(Integer, default=0)
    seated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notes: Mapped[str] = mapped_column(String(200), default="")

    zone = relationship("Zone", back_populates="tables")
    assigned_waiter = relationship("User", foreign_keys=[assigned_waiter_id])


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("dining_tables.id", ondelete="CASCADE"), nullable=False)
    customer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    guest_count: Mapped[int] = mapped_column(Integer, default=4)
    reserved_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # CONFIRMED | CHECKED_IN | CANCELLED
    status: Mapped[str] = mapped_column(String(24), default="CONFIRMED", nullable=False)
    note: Mapped[str] = mapped_column(String(250), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    table = relationship("DiningTable")
    customer = relationship("User")


class Shift(Base):
    __tablename__ = "shifts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    shift_date: Mapped[str] = mapped_column(String(20), nullable=False)
    time_range: Mapped[str] = mapped_column(String(40), default="18:00 - 23:00")
    assigned_zone: Mapped[str] = mapped_column(String(80), default="Toàn quán")
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # SCHEDULED | ACTIVE | CLOSED
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    opening_cash: Mapped[float] = mapped_column(Float, default=1000000.0)
    notes: Mapped[str] = mapped_column(Text, default="")

    staff = relationship("User")
    handovers = relationship("ShiftHandover", back_populates="shift", cascade="all, delete-orphan")


class ShiftHandover(Base):
    __tablename__ = "shift_handovers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    shift_id: Mapped[int] = mapped_column(ForeignKey("shifts.id", ondelete="CASCADE"), nullable=False)
    from_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    from_user_name: Mapped[str] = mapped_column(String(120), default="")
    open_tables_count: Mapped[int] = mapped_column(Integer, default=0)
    pending_items_count: Mapped[int] = mapped_column(Integer, default=0)
    unpaid_invoices_count: Mapped[int] = mapped_column(Integer, default=0)
    expected_cash: Mapped[float] = mapped_column(Float, default=0.0)
    actual_cash: Mapped[float] = mapped_column(Float, default=0.0)
    qr_revenue: Mapped[float] = mapped_column(Float, default=0.0)
    handover_notes: Mapped[str] = mapped_column(Text, default="")
    acknowledged_by: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    shift = relationship("Shift", back_populates="handovers")
