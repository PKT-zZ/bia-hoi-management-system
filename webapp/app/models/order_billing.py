"""Order, OrderItem, TableCall, IssueReport, Invoice, Payment and Notification ORM models."""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("dining_tables.id", ondelete="CASCADE"), nullable=False, index=True)
    waiter_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # OPEN | BILL_REQUESTED | PAID | CLOSED
    status: Mapped[str] = mapped_column(String(24), default="OPEN", nullable=False, index=True)
    current_round: Mapped[int] = mapped_column(Integer, default=1)
    notes: Mapped[str] = mapped_column(String(250), default="")
    opened_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    table = relationship("DiningTable")
    waiter = relationship("User", foreign_keys=[waiter_id])
    customer = relationship("User", foreign_keys=[customer_id])
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False)
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    station: Mapped[str] = mapped_column(String(20), nullable=False)  # BAR | KITCHEN
    round_no: Mapped[int] = mapped_column(Integer, default=1)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    # ORDERED | PREPARING | READY | SERVED | UNAVAILABLE | CANCELLED
    status: Mapped[str] = mapped_column(String(24), default="ORDERED", nullable=False, index=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    cancel_reason: Mapped[str] = mapped_column(String(200), default="")
    created_by_role: Mapped[str] = mapped_column(String(32), default="WAITER")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    order = relationship("Order", back_populates="items")
    menu_item = relationship("MenuItem")


class TableCall(Base):
    __tablename__ = "table_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("dining_tables.id", ondelete="CASCADE"), nullable=False)
    requested_by: Mapped[str] = mapped_column(String(120), default="Khách hàng")
    call_type: Mapped[str] = mapped_column(String(60), nullable=False)  # Thêm đá, Thêm cốc, Thêm bia, Khăn giấy, Thu dọn
    note: Mapped[str] = mapped_column(String(200), default="")
    # OPEN | RESOLVED
    status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    table = relationship("DiningTable")


class IssueReport(Base):
    __tablename__ = "issue_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    table_id: Mapped[int] = mapped_column(ForeignKey("dining_tables.id", ondelete="CASCADE"), nullable=False)
    issue_type: Mapped[str] = mapped_column(String(60), nullable=False)  # Món sai, Món thiếu, Món chậm, Chất lượng kém
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM")  # LOW | MEDIUM | HIGH
    # OPEN | IN_PROGRESS | RESOLVED
    status: Mapped[str] = mapped_column(String(24), default="OPEN", nullable=False)
    resolution_action: Mapped[str] = mapped_column(String(200), default="")
    discount_compensation: Mapped[float] = mapped_column(Float, default=0.0)
    reported_by: Mapped[str] = mapped_column(String(120), default="")
    resolved_by: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    table = relationship("DiningTable")


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    table_id: Mapped[int] = mapped_column(ForeignKey("dining_tables.id", ondelete="CASCADE"), nullable=False)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    subtotal: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    promo_code: Mapped[str] = mapped_column(String(32), default="")
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # PENDING | STALE | PAID
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    order = relationship("Order")
    table = relationship("DiningTable")
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False)
    cashier_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    cashier_name: Mapped[str] = mapped_column(String(120), default="")
    # CASH | VIETQR | CARD
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    cash_given: Mapped[float] = mapped_column(Float, default=0.0)
    change_amount: Mapped[float] = mapped_column(Float, default=0.0)
    transaction_ref: Mapped[str] = mapped_column(String(64), default="")
    paid_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    invoice = relationship("Invoice", back_populates="payments")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    target_role: Mapped[str] = mapped_column(String(32), default="ALL", index=True)  # ALL or specific role
    target_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    message: Mapped[str] = mapped_column(String(300), nullable=False)
    level: Mapped[str] = mapped_column(String(20), default="INFO")  # INFO | WARNING | URGENT | SUCCESS
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
