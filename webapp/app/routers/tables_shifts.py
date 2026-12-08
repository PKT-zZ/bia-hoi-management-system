"""Zones, Tables (NV02, NV15, NV16), Reservations & Shifts/Handover (NV01, NV17) endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import RESTAURANT_TZ
from app.core.database import get_db, get_write_db
from app.core.security import get_current_user, require_roles
from app.models.order_billing import Invoice, Order, OrderItem, TableCall
from app.models.table_zone import DiningTable, Reservation, Shift, ShiftHandover, Zone
from app.models.user import User
from app.schemas.pos import (
    ReservationCreateRequest,
    ShiftCreateRequest,
    ShiftHandoverRequest,
    TableAssignRequest,
    TableCreateRequest,
    TableSeatRequest,
    ZoneCreateRequest,
)
from app.services.audit_service import log_audit, push_notification
from app.services.order_service import invalidate_order_bill
from app.services.shift_service import active_shift, shift_payment_totals

router = APIRouter(prefix="/api", tags=["Tables, Reservations & Shifts"])


def _serialize_table(db: Session, tbl: DiningTable, viewer: User | None = None) -> dict:
    active_order = (
        db.query(Order)
        .filter(Order.table_id == tbl.id, Order.status.in_(["OPEN", "BILL_REQUESTED", "PAID"]))
        .order_by(Order.id.desc())
        .first()
    )
    own_details = not viewer or viewer.role != "CUSTOMER" or (
        active_order is not None and active_order.customer_id == viewer.id
    )
    waiter = db.query(User).filter(User.id == tbl.assigned_waiter_id).first() if tbl.assigned_waiter_id else None
    return {
        "id": tbl.id,
        "zone_id": tbl.zone_id,
        "zone_name": tbl.zone.name if tbl.zone else "",
        "code": tbl.code,
        "name": tbl.name,
        "capacity": tbl.capacity,
        "status": tbl.status,
        "assigned_waiter_id": tbl.assigned_waiter_id,
        "assigned_waiter_name": waiter.full_name if waiter else "",
        "guest_count": tbl.guest_count if own_details else 0,
        "seated_at": tbl.seated_at.isoformat() if own_details and tbl.seated_at else None,
        "notes": tbl.notes if own_details else "",
        "active_order_id": active_order.id if active_order and own_details else None,
        "active_order_status": active_order.status if active_order and own_details else None,
    }


@router.get("/zones")
def list_zones(db: Session = Depends(get_db)):
    zones = db.query(Zone).order_by(Zone.id.asc()).all()
    return {
        "zones": [
            {"id": z.id, "name": z.name, "floor": z.floor, "description": z.description}
            for z in zones
        ]
    }


@router.post("/zones", status_code=201)
def create_zone(
    payload: ZoneCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    if db.query(Zone).filter(Zone.name == payload.name.strip()).first():
        raise HTTPException(status_code=400, detail="Tên khu vực đã tồn tại.")
    z = Zone(name=payload.name.strip(), floor=payload.floor.strip(), description=payload.description.strip())
    db.add(z)
    db.flush()
    log_audit(db, actor, "ZONE_CREATE", "Zone", z.id, z.name)
    db.commit()
    db.refresh(z)
    return {"id": z.id, "name": z.name, "floor": z.floor, "description": z.description}


@router.get("/tables")
def list_tables(
    zone_id: int | None = None,
    mine_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(DiningTable)
    if zone_id:
        q = q.filter(DiningTable.zone_id == zone_id)
    if mine_only and current_user.role == "WAITER":
        q = q.filter(DiningTable.assigned_waiter_id == current_user.id)
    tables = q.order_by(DiningTable.id.asc()).all()
    return {"tables": [_serialize_table(db, t, current_user) for t in tables]}


@router.post("/tables", status_code=201)
def create_table(
    payload: TableCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(DiningTable).filter(DiningTable.code == code).first():
        raise HTTPException(status_code=400, detail=f"Mã bàn '{code}' đã tồn tại.")
    t = DiningTable(zone_id=payload.zone_id, code=code, name=payload.name.strip(), capacity=payload.capacity)
    db.add(t)
    db.flush()
    log_audit(db, actor, "TABLE_CREATE", "DiningTable", t.id, f"{code} - {t.name}")
    db.commit()
    db.refresh(t)
    return _serialize_table(db, t)


@router.patch("/tables/{table_id}/assign")
def assign_waiter(
    table_id: int,
    payload: TableAssignRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_write_db),
):
    t = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn.")
    t.assigned_waiter_id = payload.assigned_waiter_id
    log_audit(db, actor, "NV01_ASSIGN_TABLE", "DiningTable", t.id, f"Phân bàn {t.code} cho NV #{payload.assigned_waiter_id}")
    db.commit()
    db.refresh(t)
    return _serialize_table(db, t)


@router.post("/tables/{table_id}/seat")
def seat_table(
    table_id: int,
    payload: TableSeatRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    t = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn.")
    if t.status not in ("AVAILABLE", "RESERVED"):
        raise HTTPException(status_code=409, detail=f"Bàn {t.code} hiện đang ở trạng thái '{t.status}', không thể nhận khách mới.")

    if payload.guest_count > t.capacity:
        raise HTTPException(status_code=400, detail="Số khách vượt sức chứa của bàn.")
    if db.query(Order.id).filter(Order.table_id == t.id, Order.status != "CLOSED").first():
        raise HTTPException(status_code=409, detail="Bàn đã có phiên phục vụ đang hoạt động.")

    cust_id = actor.id if actor.role == "CUSTOMER" else payload.customer_id
    if actor.role == "CUSTOMER" and payload.customer_id not in (None, actor.id):
        raise HTTPException(status_code=403, detail="Bạn chỉ được nhận bàn cho tài khoản của mình.")
    if t.status == "RESERVED" or payload.reservation_id is not None:
        res = db.get(Reservation, payload.reservation_id) if payload.reservation_id is not None else None
        if not res or t.status != "RESERVED" or res.table_id != t.id or res.status != "CONFIRMED":
            raise HTTPException(status_code=409, detail="Cần phiếu đặt còn hiệu lực của chính bàn này.")
        if actor.role == "CUSTOMER" and res.customer_id != actor.id:
            raise HTTPException(status_code=403, detail="Bạn chỉ được nhận bàn theo phiếu đặt của chính mình.")
        if res.customer_id is not None:
            if cust_id not in (None, res.customer_id):
                raise HTTPException(status_code=409, detail="Tài khoản khách không khớp phiếu đặt bàn.")
            cust_id = res.customer_id
        res.status = "CHECKED_IN"

    if cust_id is not None:
        customer = db.get(User, cust_id)
        if not customer or customer.role != "CUSTOMER" or not customer.is_active:
            raise HTTPException(status_code=400, detail="Tài khoản khách hàng không hợp lệ.")

    t.status = "OCCUPIED"
    t.guest_count = payload.guest_count
    t.seated_at = datetime.utcnow()
    t.notes = payload.notes
    if actor.role == "WAITER" and not t.assigned_waiter_id:
        t.assigned_waiter_id = actor.id

    order = Order(
        table_id=t.id,
        waiter_id=actor.id if actor.role in ("WAITER", "MANAGER", "OWNER") else t.assigned_waiter_id,
        customer_id=cust_id,
        status="OPEN",
        current_round=1,
        notes=payload.notes,
    )
    db.add(order)
    db.flush()
    log_audit(db, actor, "NV02_SEAT_TABLE", "DiningTable", t.id, f"Mở bàn {t.code} ({payload.guest_count} khách) -> Đơn #{order.id}")
    db.commit()
    db.refresh(t)
    return {"table": _serialize_table(db, t, actor), "order_id": order.id}


@router.post("/tables/{table_id}/finish-service")
def finish_service(
    table_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER"])),
    db: Session = Depends(get_write_db),
):
    t = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn.")
    order = (
        db.query(Order)
        .filter(Order.table_id == t.id, Order.status.in_(["OPEN", "BILL_REQUESTED", "PAID"]))
        .order_by(Order.id.desc())
        .first()
    )
    if not order or t.status not in ("OCCUPIED", "PAYING"):
        raise HTTPException(status_code=409, detail="Bàn chưa có phiên phục vụ để kết thúc.")
    if order.status != "PAID":
        has_items = db.query(OrderItem.id).filter(
            OrderItem.order_id == order.id, OrderItem.status != "CANCELLED"
        ).first()
        if has_items:
            raise HTTPException(status_code=400, detail="Bàn chưa thanh toán hóa đơn. Không thể giải phóng bàn (NV15).")
        invalidate_order_bill(db, order)

    now = datetime.utcnow()
    order.status = "CLOSED"
    order.closed_at = now
    db.query(TableCall).filter(TableCall.table_id == t.id, TableCall.status == "OPEN").update(
        {"status": "RESOLVED", "resolved_at": now}
    )

    t.status = "CLEANING"
    t.guest_count = 0
    log_audit(db, actor, "NV15_FINISH_SERVICE", "DiningTable", t.id, f"Kết thúc phục vụ bàn {t.code} -> Chờ dọn")
    db.commit()
    db.refresh(t)
    return _serialize_table(db, t)


@router.post("/tables/{table_id}/mark-clean")
def mark_table_clean(
    table_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER"])),
    db: Session = Depends(get_write_db),
):
    t = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn.")
    if t.status != "CLEANING":
        raise HTTPException(status_code=400, detail="Chỉ bàn đang ở trạng thái Chờ dọn mới có thể xác nhận dọn xong (NV16).")
    t.status = "AVAILABLE"
    t.seated_at = None
    t.notes = ""
    log_audit(db, actor, "NV16_MARK_CLEAN", "DiningTable", t.id, f"Dọn xong bàn {t.code} -> Trống/Sẵn sàng")
    db.commit()
    db.refresh(t)
    return _serialize_table(db, t)


# -------------------- RESERVATIONS --------------------
@router.get("/reservations")
def list_reservations(
    current_user: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_db),
):
    q = db.query(Reservation)
    if current_user.role == "CUSTOMER":
        q = q.filter(Reservation.customer_id == current_user.id)
    rows = q.order_by(Reservation.id.desc()).all()
    return {
        "reservations": [
            {
                "id": r.id,
                "table_id": r.table_id,
                "table_code": r.table.code if r.table else "",
                "table_name": r.table.name if r.table else "",
                "customer_id": r.customer_id,
                "customer_name": r.customer_name,
                "customer_phone": r.customer_phone,
                "guest_count": r.guest_count,
                "reserved_time": r.reserved_time.isoformat(),
                "status": r.status,
                "note": r.note,
            }
            for r in rows
        ]
    }


@router.post("/reservations", status_code=201)
def create_reservation(
    payload: ReservationCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    t = db.query(DiningTable).filter(DiningTable.id == payload.table_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn.")
    if t.status != "AVAILABLE":
        raise HTTPException(status_code=409, detail=f"Bàn {t.code} hiện không trống để đặt trước.")
    if payload.guest_count > t.capacity:
        raise HTTPException(status_code=400, detail="Số khách vượt sức chứa của bàn.")
    try:
        time_input = payload.reserved_time.strip().replace(" ", "T", 1)
        if "T" not in time_input:
            raise ValueError
        dt = datetime.fromisoformat(time_input)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Giờ đặt bàn phải có ngày và giờ hợp lệ.") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=RESTAURANT_TZ)
    dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    if dt <= datetime.utcnow():
        raise HTTPException(status_code=422, detail="Giờ đặt bàn phải ở trong tương lai.")

    r = Reservation(
        customer_id=actor.id if actor.role == "CUSTOMER" else None,
        table_id=t.id,
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone.strip(),
        guest_count=payload.guest_count,
        reserved_time=dt,
        status="CONFIRMED",
        note=payload.note.strip(),
    )
    t.status = "RESERVED"
    db.add(r)
    db.flush()
    push_notification(db, "WAITER", f"Đặt bàn mới - {t.code}", f"{r.customer_name} ({r.guest_count} khách)", level="INFO")
    push_notification(db, "MANAGER", f"Đặt bàn mới - {t.code}", f"{r.customer_name} ({r.guest_count} khách)", level="INFO")
    log_audit(db, actor, "RESERVATION_CREATE", "Reservation", r.id, f"Đặt bàn {t.code} cho {r.customer_name}")
    db.commit()
    db.refresh(r)
    return {"id": r.id, "table_code": t.code, "status": r.status}


@router.post("/reservations/{res_id}/cancel")
def cancel_reservation(
    res_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    r = db.query(Reservation).filter(Reservation.id == res_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu đặt bàn.")
    if actor.role == "CUSTOMER" and r.customer_id != actor.id:
        raise HTTPException(status_code=403, detail="Bạn chỉ được hủy phiếu đặt bàn của chính mình.")
    if r.status != "CONFIRMED":
        raise HTTPException(status_code=400, detail="Chỉ hủy được phiếu đặt đang ở trạng thái CONFIRMED.")
    r.status = "CANCELLED"
    t = db.query(DiningTable).filter(DiningTable.id == r.table_id).first()
    if t and t.status == "RESERVED":
        t.status = "AVAILABLE"
    log_audit(db, actor, "RESERVATION_CANCEL", "Reservation", r.id, f"Hủy đặt bàn #{r.id}")
    db.commit()
    return {"message": "Đã hủy phiếu đặt bàn."}


# -------------------- SHIFTS & HANDOVER (NV01, NV17) --------------------
@router.get("/shifts")
def list_shifts(
    _actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER", "KITCHEN_BAR"])),
    db: Session = Depends(get_db),
):
    shifts = db.query(Shift).order_by(Shift.id.desc()).all()
    handovers = db.query(ShiftHandover).order_by(ShiftHandover.id.desc()).limit(20).all()
    return {
        "shifts": [
            {
                "id": s.id,
                "name": s.name,
                "shift_date": s.shift_date,
                "time_range": s.time_range,
                "assigned_zone": s.assigned_zone,
                "staff_id": s.staff_id,
                "staff_name": s.staff.full_name if s.staff else "",
                "status": s.status,
                "checked_in_at": s.checked_in_at.isoformat() if s.checked_in_at else None,
                "closed_at": s.closed_at.isoformat() if s.closed_at else None,
                "opening_cash": s.opening_cash,
            }
            for s in shifts
        ],
        "handovers": [
            {
                "id": h.id,
                "shift_id": h.shift_id,
                "from_user_name": h.from_user_name,
                "open_tables_count": h.open_tables_count,
                "pending_items_count": h.pending_items_count,
                "unpaid_invoices_count": h.unpaid_invoices_count,
                "expected_cash": h.expected_cash,
                "actual_cash": h.actual_cash,
                "qr_revenue": h.qr_revenue,
                "handover_notes": h.handover_notes,
                "acknowledged_by": h.acknowledged_by,
                "created_at": h.created_at.isoformat(),
            }
            for h in handovers
        ],
    }


@router.post("/shifts", status_code=201)
def create_shift(
    payload: ShiftCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    s = Shift(
        name=payload.name.strip(),
        shift_date=payload.shift_date,
        time_range=payload.time_range,
        assigned_zone=payload.assigned_zone,
        staff_id=payload.staff_id,
        status="SCHEDULED",
        opening_cash=payload.opening_cash,
    )
    db.add(s)
    db.flush()
    log_audit(db, actor, "SHIFT_CREATE", "Shift", s.id, f"Phân ca {s.name} ({s.assigned_zone})")
    db.commit()
    db.refresh(s)
    return {"id": s.id, "name": s.name, "status": s.status}


@router.post("/shifts/{shift_id}/check-in")
def check_in_shift(
    shift_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER", "KITCHEN_BAR"])),
    db: Session = Depends(get_write_db),
):
    s = db.query(Shift).filter(Shift.id == shift_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Không tìm thấy ca làm việc.")
    if s.status == "CLOSED":
        raise HTTPException(status_code=409, detail="Ca đã kết thúc.")
    if s.status == "ACTIVE" and s.checked_in_at:
        return {"message": f"Ca '{s.name}' đã được nhận.", "shift_id": s.id}
    if db.query(Shift.id).filter(Shift.status == "ACTIVE", Shift.id != s.id).first():
        raise HTTPException(status_code=409, detail="Cần bàn giao ca hiện tại trước khi nhận ca mới.")
    s.status = "ACTIVE"
    s.checked_in_at = datetime.utcnow()
    if not s.staff_id:
        s.staff_id = actor.id
    log_audit(db, actor, "NV01_SHIFT_CHECKIN", "Shift", s.id, f"Nhận ca {s.name}")
    db.commit()
    return {"message": f"Đã nhận ca '{s.name}' ({s.assigned_zone}).", "shift_id": s.id}


def _handover_summary(db: Session, shift: Shift | None, until: datetime) -> dict:
    open_tables = db.query(DiningTable).filter(DiningTable.status.in_(["OCCUPIED", "PAYING"])).count()
    pending_items = db.query(OrderItem).join(Order).filter(
        Order.status.in_(["OPEN", "BILL_REQUESTED"]),
        OrderItem.status.in_(["ORDERED", "PREPARING", "READY", "UNAVAILABLE"]),
    ).count()
    unpaid_invoices = db.query(Invoice).join(Order).filter(
        Invoice.status == "PENDING", Order.status == "BILL_REQUESTED"
    ).count()
    totals = shift_payment_totals(db, shift, until)
    cash_payments = totals.get("CASH", 0.0)
    opening = shift.opening_cash if shift else 0.0
    return {
        "active_shift_id": shift.id if shift else None,
        "active_shift_name": shift.name if shift else "Chưa nhận ca",
        "open_tables_count": open_tables,
        "pending_items_count": pending_items,
        "unpaid_invoices_count": unpaid_invoices,
        "opening_cash": opening,
        "cash_revenue": cash_payments,
        "expected_cash": opening + cash_payments,
        "qr_revenue": totals.get("VIETQR", 0.0),
        "card_revenue": totals.get("CARD", 0.0),
        "total_revenue": sum(totals.values()),
    }


@router.get("/shifts/handover-preview")
def handover_preview(
    shift_id: int | None = None,
    _actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER"])),
    db: Session = Depends(get_db),
):
    shift = db.get(Shift, shift_id) if shift_id is not None else active_shift(db)
    if shift_id is not None and (not shift or shift.status != "ACTIVE"):
        raise HTTPException(status_code=409, detail="Ca cần đối soát chưa được nhận hoặc đã kết thúc.")
    return _handover_summary(db, shift, datetime.utcnow())


@router.post("/shifts/handover")
def submit_handover(
    payload: ShiftHandoverRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER"])),
    db: Session = Depends(get_write_db),
):
    shift = db.get(Shift, payload.shift_id) if payload.shift_id is not None else active_shift(db)
    if not shift or shift.status != "ACTIVE" or not shift.checked_in_at:
        raise HTTPException(status_code=409, detail="Ca cần bàn giao chưa được nhận hoặc đã kết thúc.")
    shift_id = shift.id
    now = datetime.utcnow()
    preview = _handover_summary(db, shift, now)
    ho = ShiftHandover(
        shift_id=shift_id,
        from_user_id=actor.id,
        from_user_name=actor.full_name,
        open_tables_count=preview["open_tables_count"],
        pending_items_count=preview["pending_items_count"],
        unpaid_invoices_count=preview["unpaid_invoices_count"],
        expected_cash=preview["expected_cash"],
        actual_cash=payload.actual_cash,
        qr_revenue=preview["qr_revenue"],
        handover_notes=payload.handover_notes.strip(),
        acknowledged_by=payload.acknowledged_by.strip(),
    )
    db.add(ho)
    shift.status = "CLOSED"
    shift.closed_at = now
    push_notification(
        db,
        "MANAGER",
        "Biên bản bàn giao ca (NV17)",
        f"{actor.full_name} chốt ca: Còn {preview['open_tables_count']} bàn mở, két thực tế {payload.actual_cash:,.0f}đ.",
        level="INFO",
    )
    log_audit(db, actor, "NV17_SHIFT_HANDOVER", "Shift", shift_id, f"Bàn giao ca -> Két {payload.actual_cash:,.0f}đ")
    db.commit()
    db.refresh(ho)
    return {"message": "Đã lưu biên bản bàn giao và kết thúc ca thành công.", "handover_id": ho.id}
