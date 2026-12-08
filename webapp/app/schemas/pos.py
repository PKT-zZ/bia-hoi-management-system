"""Pydantic schemas for Tables, Shifts, Reservations, Menu, Inventory, Orders and Billing."""
from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class ZoneCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    floor: str = Field(default="Tầng 1", max_length=40)
    description: str = Field(default="", max_length=200)


class TableCreateRequest(BaseModel):
    zone_id: int
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=60)
    capacity: int = Field(default=4, ge=1, le=30)


class TableSeatRequest(BaseModel):
    guest_count: int = Field(default=4, ge=1, le=30)
    reservation_id: Optional[int] = None
    customer_id: Optional[int] = None
    notes: str = Field(default="", max_length=200)


class TableAssignRequest(BaseModel):
    assigned_waiter_id: Optional[int] = None


class ReservationCreateRequest(BaseModel):
    table_id: int
    customer_name: str = Field(..., min_length=2, max_length=120)
    customer_phone: str = Field(..., min_length=6, max_length=30)
    guest_count: int = Field(default=4, ge=1, le=30)
    reserved_time: str  # ISO format or YYYY-MM-DD HH:MM
    note: str = Field(default="", max_length=250)


class ShiftCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    shift_date: str
    time_range: str = "18:00 - 23:00"
    assigned_zone: str = "Toàn quán"
    staff_id: Optional[int] = None
    opening_cash: float = Field(default=1000000.0, ge=0, allow_inf_nan=False)


class ShiftHandoverRequest(BaseModel):
    shift_id: Optional[int] = None
    actual_cash: float = Field(..., ge=0, allow_inf_nan=False)
    handover_notes: str = Field(default="", max_length=1000)
    acknowledged_by: str = Field(default="Quản lý ca sau", max_length=120)


class MenuItemCreateRequest(BaseModel):
    category_id: int
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field(default="", max_length=250)
    station: str = Field(default="KITCHEN", pattern="^(BAR|KITCHEN)$")
    price: float = Field(..., gt=0)
    cost_price: float = Field(default=0.0, ge=0)
    unit: str = Field(default="Đĩa", max_length=30)
    prep_minutes: int = Field(default=8, ge=1, le=120)
    tag: str = Field(default="", max_length=50)
    is_available: bool = True


class MenuItemUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    station: Optional[str] = Field(default=None, pattern="^(BAR|KITCHEN)$")
    price: Optional[float] = Field(default=None, gt=0)
    cost_price: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    prep_minutes: Optional[int] = None
    tag: Optional[str] = None
    is_available: Optional[bool] = None


class IngredientAdjustRequest(BaseModel):
    delta_qty: float
    tx_type: str = Field(default="IMPORT", pattern="^(IMPORT|EXPORT|ADJUST)$")
    note: str = Field(default="", max_length=200)


class IngredientCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    unit: str = Field(..., min_length=1, max_length=30)
    stock_qty: float = Field(default=0.0, ge=0)
    min_threshold: float = Field(default=10.0, ge=0)
    unit_cost: float = Field(default=0.0, ge=0)


class PromotionCreateRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=32)
    title: str = Field(..., min_length=2, max_length=120)
    discount_type: str = Field(default="PERCENT", pattern="^(PERCENT|FIXED)$")
    discount_value: float = Field(..., gt=0)
    max_discount: float = Field(default=0.0, ge=0)
    min_order_amount: float = Field(default=0.0, ge=0)


class OrderItemAddInput(BaseModel):
    menu_item_id: int
    quantity: int = Field(default=1, ge=1, le=50)
    note: str = Field(default="", max_length=200)


class OrderAddItemsRequest(BaseModel):
    items: List[OrderItemAddInput] = Field(..., min_length=1)


class OrderItemCancelRequest(BaseModel):
    reason: str = Field(default="Khách yêu cầu đổi/hủy", max_length=200)


class OrderItemOutOfStockRequest(BaseModel):
    reason: str = Field(default="Hết nguyên liệu trong bếp/quầy", max_length=200)
    disable_menu_item: bool = True


class OrderItemSubstituteRequest(BaseModel):
    new_menu_item_id: int
    quantity: Optional[int] = Field(default=None, ge=1, le=50)
    note: str = Field(default="Thay thế món hết", max_length=200)


class OrderItemQuantityRequest(BaseModel):
    quantity: int = Field(..., ge=1, le=50)
    note: Optional[str] = None


class TableCallCreateRequest(BaseModel):
    call_type: str = Field(..., min_length=2, max_length=60)
    note: str = Field(default="", max_length=200)


class IssueCreateRequest(BaseModel):
    order_id: int
    issue_type: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=3, max_length=500)
    severity: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH)$")


class IssueResolveRequest(BaseModel):
    status: str = Field(default="RESOLVED", pattern="^(IN_PROGRESS|RESOLVED)$")
    resolution_action: str = Field(..., min_length=2, max_length=200)
    discount_compensation: float = Field(default=0.0, ge=0, allow_inf_nan=False)


class BillRequestPayload(BaseModel):
    promo_code: Optional[str] = None


class InvoiceApplyPromoRequest(BaseModel):
    promo_code: str = Field(..., min_length=1, max_length=32)


class PaymentCreateRequest(BaseModel):
    expected_total: float = Field(ge=0, allow_inf_nan=False)
    method: str = Field(..., pattern="^(CASH|VIETQR|CARD)$")
    cash_given: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    transaction_ref: str = Field(default="", max_length=64)
