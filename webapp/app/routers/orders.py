"""Orders (NV04, NV09), KDS (NV05), Out-of-stock (NV06), Serve (NV07), Care (NV08), Cancel (NV10), Issues (NV11) & Multi-table (NV12)."""
from __future__ import annotations

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db, get_write_db
from app.core.security import require_roles
from app.models.menu_inventory import MenuItem
from app.models.order_billing import IssueReport, Order, OrderItem, TableCall
from app.models.table_zone import DiningTable
from app.models.user import User
from app.schemas.pos import (
    IssueCreateRequest,
    IssueResolveRequest,
    OrderAddItemsRequest,
    OrderItemCancelRequest,
    OrderItemOutOfStockRequest,
    OrderItemQuantityRequest,
    OrderItemSubstituteRequest,
    TableCallCreateRequest,
)
from app.services.audit_service import log_audit, push_notification
from app.services.inventory_service import deduct_stock_for_menu_item, restore_stock_for_menu_item
from app.services.order_service import (
    add_items_to_order,
    cancel_item_with_rules,
    check_customer_order_access,
    invalidate_order_bill,
    require_editable_order,
    report_item_out_of_stock,
    serialize_order,
    transition_kds_status,
)

router = APIRouter(prefix="/api", tags=["Orders, KDS & Service"])


@router.get("/orders")
def list_orders(
    status: str | None = "ACTIVE",
    mine_only: bool = False,
    current_user: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER", "CUSTOMER"])),
    db: Session = Depends(get_db),
):
    q = db.query(Order)
    if current_user.role == "CUSTOMER":
        q = q.filter(Order.customer_id == current_user.id)
    if status == "ACTIVE":
        q = q.filter(Order.status.in_(["OPEN", "BILL_REQUESTED", "PAID"]))
    elif status and status != "ALL":
        q = q.filter(Order.status == status)
    if mine_only and current_user.role == "WAITER":
        q = q.join(DiningTable, Order.table_id == DiningTable.id).filter(
            (DiningTable.assigned_waiter_id == current_user.id) | (Order.waiter_id == current_user.id)
        )
    orders = q.order_by(Order.id.desc()).all()
    serialized = [serialize_order(db, o) for o in orders]
    # NV12: sort active orders by priority score descending
    serialized.sort(key=lambda x: (-x["priority_score"], x["id"]))
    return {"orders": serialized}


@router.get("/orders/{order_id}")
def get_order(order_id: int, current_user: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER", "CUSTOMER"])), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng.")
    check_customer_order_access(current_user, order)
    return serialize_order(db, order)


@router.post("/orders/{order_id}/items", status_code=201)
def add_order_items(
    order_id: int,
    payload: OrderAddItemsRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng.")
    check_customer_order_access(actor, order)
    add_items_to_order(db, order, payload.items, actor)
    return serialize_order(db, order)


# -------------------- KDS (BẾP & QUẦY BIA - NV05, NV06) --------------------
@router.get("/kds/items")
def list_kds_items(
    station: str | None = None,
    _actor: User = Depends(require_roles(["OWNER", "MANAGER", "KITCHEN_BAR", "WAITER"])),
    db: Session = Depends(get_db),
):
    q = db.query(OrderItem).filter(OrderItem.status.in_(["ORDERED", "PREPARING", "READY"]))
    if station in ("BAR", "KITCHEN"):
        q = q.filter(OrderItem.station == station)
    items = q.order_by(OrderItem.created_at.asc()).all()
    results = []
    for it in items:
        order = db.query(Order).filter(Order.id == it.order_id).first()
        tbl = db.query(DiningTable).filter(DiningTable.id == order.table_id).first() if order else None
        results.append(
            {
                "id": it.id,
                "order_id": it.order_id,
                "table_id": tbl.id if tbl else None,
                "table_code": tbl.code if tbl else "",
                "zone_name": tbl.zone.name if (tbl and tbl.zone) else "",
                "menu_item_id": it.menu_item_id,
                "item_name": it.item_name,
                "station": it.station,
                "round_no": it.round_no,
                "quantity": it.quantity,
                "status": it.status,
                "note": it.note,
                "wait_minutes": int((datetime.utcnow() - it.created_at).total_seconds() // 60),
                "created_at": it.created_at.isoformat(),
            }
        )
    return {"items": results}


@router.post("/order-items/{item_id}/prepare")
def mark_item_preparing(
    item_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "KITCHEN_BAR"])),
    db: Session = Depends(get_write_db),
):
    it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món trong đơn.")
    it = transition_kds_status(db, it, "PREPARING", actor)
    return {"id": it.id, "status": it.status}


@router.post("/order-items/{item_id}/ready")
def mark_item_ready(
    item_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "KITCHEN_BAR"])),
    db: Session = Depends(get_write_db),
):
    it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món trong đơn.")
    it = transition_kds_status(db, it, "READY", actor)
    return {"id": it.id, "status": it.status}


@router.post("/order-items/{item_id}/serve")
def mark_item_served(
    item_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER"])),
    db: Session = Depends(get_write_db),
):
    it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món trong đơn.")
    it = transition_kds_status(db, it, "SERVED", actor)
    return {"id": it.id, "status": it.status}


@router.post("/order-items/{item_id}/out-of-stock")
def mark_item_out_of_stock(
    item_id: int,
    payload: OrderItemOutOfStockRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "KITCHEN_BAR"])),
    db: Session = Depends(get_write_db),
):
    it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món trong đơn.")
    it = report_item_out_of_stock(db, it, payload.reason, payload.disable_menu_item, actor)
    return {"id": it.id, "status": it.status, "reason": it.cancel_reason}


@router.post("/order-items/{item_id}/substitute")
def substitute_unavailable_item(
    item_id: int,
    payload: OrderItemSubstituteRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    old_it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not old_it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món cần đổi.")
    order = old_it.order
    check_customer_order_access(actor, order)
    require_editable_order(order)
    if old_it.status not in ("UNAVAILABLE", "ORDERED"):
        raise HTTPException(status_code=400, detail="Chỉ thay thế được món hết (NV06) hoặc món chưa chế biến.")

    new_mi = db.query(MenuItem).filter(MenuItem.id == payload.new_menu_item_id).first()
    if not new_mi or not new_mi.is_available:
        raise HTTPException(status_code=400, detail="Món thay thế hiện không khả dụng.")

    invalidate_order_bill(db, order)
    if old_it.status == "ORDERED":
        restore_stock_for_menu_item(db, old_it.menu_item_id, old_it.quantity, actor.full_name, "Đổi món")

    qty = payload.quantity or old_it.quantity
    deduct_stock_for_menu_item(db, new_mi, qty, actor.full_name)

    old_it.status = "CANCELLED"
    old_it.cancel_reason = f"Đổi sang {new_mi.name}"
    old_it.updated_at = datetime.utcnow()

    new_it = OrderItem(
        order_id=old_it.order_id,
        menu_item_id=new_mi.id,
        item_name=new_mi.name,
        station=new_mi.station,
        round_no=old_it.round_no,
        quantity=qty,
        unit_price=new_mi.price,
        status="ORDERED",
        note=payload.note,
        created_by_role=actor.role,
    )
    db.add(new_it)
    push_notification(db, "KITCHEN_BAR", f"Món thay thế (NV06)", f"{qty}x {new_mi.name}", level="INFO")
    log_audit(db, actor, "NV06_SUBSTITUTE", "OrderItem", old_it.id, f"{old_it.item_name} -> {new_mi.name}")
    db.commit()
    return serialize_order(db, order)


@router.patch("/order-items/{item_id}")
def update_order_item_quantity(
    item_id: int,
    payload: OrderItemQuantityRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món.")
    order = it.order
    check_customer_order_access(actor, order)
    require_editable_order(order)
    if it.status != "ORDERED":
        raise HTTPException(status_code=400, detail="Chỉ sửa số lượng khi món đang ở trạng thái Đã đặt (chưa chế biến).")

    diff = payload.quantity - it.quantity
    if diff:
        invalidate_order_bill(db, order)
    if diff > 0:
        mi = db.query(MenuItem).filter(MenuItem.id == it.menu_item_id).first()
        if mi:
            deduct_stock_for_menu_item(db, mi, diff, actor.full_name)
    elif diff < 0:
        restore_stock_for_menu_item(db, it.menu_item_id, -diff, actor.full_name, "NV10 giảm số lượng")

    it.quantity = payload.quantity
    if payload.note is not None:
        it.note = payload.note.strip()
    it.updated_at = datetime.utcnow()
    log_audit(db, actor, "NV10_UPDATE_QTY", "OrderItem", it.id, f"{it.item_name} SL={it.quantity}")
    db.commit()
    return {"id": it.id, "quantity": it.quantity, "note": it.note}


@router.post("/order-items/{item_id}/cancel")
def cancel_order_item(
    item_id: int,
    payload: OrderItemCancelRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    it = db.query(OrderItem).filter(OrderItem.id == item_id).first()
    if not it:
        raise HTTPException(status_code=404, detail="Không tìm thấy món.")
    check_customer_order_access(actor, it.order)
    it = cancel_item_with_rules(db, it, payload.reason, actor)
    return {"id": it.id, "status": it.status, "cancel_reason": it.cancel_reason}


# -------------------- TABLE CALLS (NV08) --------------------
@router.get("/table-calls")
def list_table_calls(
    _actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER"])),
    db: Session = Depends(get_db),
):
    rows = db.query(TableCall).filter(TableCall.status == "OPEN").order_by(TableCall.created_at.desc()).all()
    return {
        "calls": [
            {
                "id": c.id,
                "table_id": c.table_id,
                "table_code": c.table.code if c.table else "",
                "call_type": c.call_type,
                "note": c.note,
                "requested_by": c.requested_by,
                "status": c.status,
                "created_at": c.created_at.isoformat(),
            }
            for c in rows
        ]
    }


@router.post("/tables/{table_id}/calls", status_code=201)
def create_table_call(
    table_id: int,
    payload: TableCallCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    t = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn.")
    order = db.query(Order).filter(Order.table_id == t.id, Order.status.in_(["OPEN", "BILL_REQUESTED", "PAID"])).first()
    if not order:
        raise HTTPException(status_code=409, detail="Bàn hiện chưa có phiên phục vụ.")
    check_customer_order_access(actor, order)
    call = TableCall(
        table_id=t.id,
        requested_by=actor.full_name,
        call_type=payload.call_type.strip(),
        note=payload.note.strip(),
        status="OPEN",
    )
    db.add(call)
    db.flush()
    push_notification(
        db,
        "WAITER",
        f"Chăm sóc bàn {t.code} (NV08)",
        f"{payload.call_type}: {payload.note}" if payload.note else payload.call_type,
        level="WARNING",
    )
    log_audit(db, actor, "NV08_TABLE_CALL", "TableCall", call.id, f"{t.code}: {payload.call_type}")
    db.commit()
    db.refresh(call)
    return {"id": call.id, "table_code": t.code, "call_type": call.call_type, "status": call.status}


@router.post("/table-calls/{call_id}/resolve")
def resolve_table_call(
    call_id: int,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER"])),
    db: Session = Depends(get_write_db),
):
    c = db.query(TableCall).filter(TableCall.id == call_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy yêu cầu.")
    c.status = "RESOLVED"
    c.resolved_at = datetime.utcnow()
    log_audit(db, actor, "NV08_RESOLVE_CALL", "TableCall", c.id, f"Đã xử lý yêu cầu {c.call_type}")
    db.commit()
    return {"id": c.id, "status": c.status}


# -------------------- ISSUES (NV11) --------------------
@router.get("/issues")
def list_issues(
    _actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "KITCHEN_BAR"])),
    db: Session = Depends(get_db),
):
    rows = db.query(IssueReport).order_by(IssueReport.id.desc()).all()
    return {
        "issues": [
            {
                "id": r.id,
                "order_id": r.order_id,
                "table_id": r.table_id,
                "table_code": r.table.code if r.table else "",
                "issue_type": r.issue_type,
                "description": r.description,
                "severity": r.severity,
                "status": r.status,
                "resolution_action": r.resolution_action,
                "discount_compensation": r.discount_compensation,
                "reported_by": r.reported_by,
                "resolved_by": r.resolved_by,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/issues", status_code=201)
def create_issue(
    payload: IssueCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "KITCHEN_BAR", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng.")
    check_customer_order_access(actor, order)
    require_editable_order(order)
    isr = IssueReport(
        order_id=order.id,
        table_id=order.table_id,
        issue_type=payload.issue_type.strip(),
        description=payload.description.strip(),
        severity=payload.severity,
        status="OPEN",
        reported_by=actor.full_name,
    )
    db.add(isr)
    db.flush()
    t = db.query(DiningTable).filter(DiningTable.id == order.table_id).first()
    tcode = t.code if t else ""
    push_notification(db, "MANAGER", f"Sự cố bàn {tcode} (NV11)", f"[{payload.severity}] {payload.issue_type}: {payload.description}", level="URGENT")
    log_audit(db, actor, "NV11_REPORT_ISSUE", "IssueReport", isr.id, f"{tcode}: {payload.issue_type}")
    db.commit()
    db.refresh(isr)
    return {"id": isr.id, "status": isr.status}


@router.post("/issues/{issue_id}/resolve")
def resolve_issue(
    issue_id: int,
    payload: IssueResolveRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER"])),
    db: Session = Depends(get_write_db),
):
    isr = db.query(IssueReport).filter(IssueReport.id == issue_id).first()
    if not isr:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu sự cố.")
    order = db.get(Order, isr.order_id)
    require_editable_order(order)
    old_discount = isr.discount_compensation if isr.status == "RESOLVED" else 0
    new_discount = payload.discount_compensation if payload.status == "RESOLVED" else 0
    if (old_discount or payload.discount_compensation) and actor.role not in ("OWNER", "MANAGER"):
        raise HTTPException(status_code=403, detail="Chỉ Quản lý hoặc Chủ quán được điều chỉnh giảm giá bồi hoàn.")
    if old_discount != new_discount:
        invalidate_order_bill(db, order)
    isr.status = payload.status
    isr.resolution_action = payload.resolution_action.strip()
    isr.discount_compensation = payload.discount_compensation
    isr.resolved_by = actor.full_name
    isr.resolved_at = datetime.utcnow() if payload.status == "RESOLVED" else None
    log_audit(db, actor, "NV11_RESOLVE_ISSUE", "IssueReport", isr.id, f"{isr.resolution_action} (bù {isr.discount_compensation:,.0f}đ)")
    db.commit()
    return {"id": isr.id, "status": isr.status, "resolution_action": isr.resolution_action}
