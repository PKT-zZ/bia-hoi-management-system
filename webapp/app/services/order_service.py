"""Order, KDS station routing, NV06 out-of-stock, NV10 state-based cancel & NV12 priority engine."""
from __future__ import annotations

from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.menu_inventory import MenuItem
from app.models.order_billing import Invoice, IssueReport, Order, OrderItem, TableCall
from app.models.table_zone import DiningTable
from app.models.user import User
from app.services.audit_service import log_audit, push_notification
from app.services.inventory_service import deduct_stock_for_menu_item, restore_stock_for_menu_item


BILLABLE_STATUSES = {"ORDERED", "PREPARING", "READY", "SERVED"}


def check_customer_order_access(actor: User, order: Order) -> None:
    if actor.role == "CUSTOMER" and order.customer_id != actor.id:
        raise HTTPException(status_code=403, detail="Bạn chỉ được thao tác với đơn hàng của bàn mình.")


def require_editable_order(order: Order) -> None:
    if order.status not in ("OPEN", "BILL_REQUESTED"):
        raise HTTPException(status_code=400, detail="Đơn đã thanh toán hoặc đã đóng.")


def invalidate_order_bill(db: Session, order: Order) -> None:
    invoice = db.query(Invoice).filter(Invoice.order_id == order.id).first()
    if invoice and invoice.status == "PENDING":
        invoice.status = "STALE"
    if order.status == "BILL_REQUESTED":
        order.status = "OPEN"
        order.table.status = "OCCUPIED"


def compute_order_subtotal(items: list[OrderItem]) -> float:
    return round(sum(it.unit_price * it.quantity for it in items if it.status in BILLABLE_STATUSES), 0)


def serialize_order(db: Session, order: Order) -> dict:
    status, table = (
        db.query(Order.status, DiningTable)
        .outerjoin(DiningTable, DiningTable.id == Order.table_id)
        .filter(Order.id == order.id)
        .one()
    )
    is_active = status != "CLOSED"
    items = (
        db.query(OrderItem)
        .filter(OrderItem.order_id == order.id)
        .order_by(OrderItem.round_no.asc(), OrderItem.id.asc())
        .all()
    )
    calls = []
    issues = []
    ready_count = unavail_count = waiting_minutes = priority_score = 0
    if is_active:
        calls = (
            db.query(TableCall)
            .join(Order, Order.table_id == TableCall.table_id)
            .filter(
                Order.id == order.id,
                Order.status != "CLOSED",
                TableCall.status == "OPEN",
                TableCall.created_at >= Order.opened_at,
            )
            .order_by(TableCall.created_at.desc())
            .all()
        )
        issues = (
            db.query(IssueReport)
            .filter(IssueReport.order_id == order.id, IssueReport.status != "RESOLVED")
            .order_by(IssueReport.created_at.desc())
            .all()
        )
        ready_count = sum(1 for i in items if i.status == "READY")
        unavail_count = sum(1 for i in items if i.status == "UNAVAILABLE")
        oldest = min((i.created_at for i in items if i.status in ("ORDERED", "PREPARING")), default=None)
        if oldest:
            waiting_minutes = int((datetime.utcnow() - oldest).total_seconds() // 60)
        priority_score = (
            ready_count * 100
            + unavail_count * 90
            + len(calls) * 70
            + len(issues) * 80
            + (50 if table and table.status == "PAYING" else 0)
            + min(waiting_minutes * 2, 40)
        )

    inv = db.query(Invoice).filter(Invoice.order_id == order.id).first()
    return {
        "id": order.id,
        "table_id": order.table_id,
        "table_code": table.code if table else "",
        "table_name": table.name if table else "",
        "table_status": table.status if table and is_active else "",
        "zone_name": table.zone.name if (table and table.zone) else "",
        "waiter_id": order.waiter_id,
        "customer_id": order.customer_id,
        "status": status,
        "current_round": order.current_round,
        "notes": order.notes,
        "opened_at": order.opened_at.isoformat(),
        "subtotal": compute_order_subtotal(items),
        "ready_count": ready_count,
        "unavailable_count": unavail_count,
        "waiting_minutes": waiting_minutes,
        "priority_score": priority_score,
        "invoice_id": inv.id if inv and inv.status != "STALE" else None,
        "invoice_status": inv.status if inv else None,
        "open_calls": [
            {
                "id": c.id,
                "call_type": c.call_type,
                "note": c.note,
                "requested_by": c.requested_by,
                "created_at": c.created_at.isoformat(),
            }
            for c in calls
        ],
        "open_issues": [
            {
                "id": isr.id,
                "issue_type": isr.issue_type,
                "description": isr.description,
                "severity": isr.severity,
                "status": isr.status,
                "created_at": isr.created_at.isoformat(),
            }
            for isr in issues
        ],
        "items": [
            {
                "id": it.id,
                "order_id": it.order_id,
                "menu_item_id": it.menu_item_id,
                "item_name": it.item_name,
                "station": it.station,
                "round_no": it.round_no,
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "line_total": it.unit_price * it.quantity if it.status in BILLABLE_STATUSES else 0,
                "status": it.status,
                "note": it.note,
                "cancel_reason": it.cancel_reason,
                "created_by_role": it.created_by_role,
                "created_at": it.created_at.isoformat(),
                "updated_at": it.updated_at.isoformat(),
            }
            for it in items
        ],
    }


def add_items_to_order(db: Session, order: Order, items_input: list, actor: User) -> Order:
    require_editable_order(order)
    invalidate_order_bill(db, order)

    existing_count = db.query(OrderItem).filter(OrderItem.order_id == order.id).count()
    next_round = 1 if existing_count == 0 else (order.current_round + 1)
    order.current_round = next_round

    bar_names: list[str] = []
    kitchen_names: list[str] = []

    for row in items_input:
        mi = db.query(MenuItem).filter(MenuItem.id == row.menu_item_id).first()
        if not mi:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy món ID={row.menu_item_id}.")
        if not mi.is_available:
            raise HTTPException(status_code=400, detail=f"Món '{mi.name}' hiện đang tạm hết (NV06). Vui lòng chọn món khác.")

        deduct_stock_for_menu_item(db, mi, row.quantity, actor.full_name)

        it = OrderItem(
            order_id=order.id,
            menu_item_id=mi.id,
            item_name=mi.name,
            station=mi.station,
            round_no=next_round,
            quantity=row.quantity,
            unit_price=mi.price,
            status="ORDERED",
            note=row.note.strip(),
            created_by_role=actor.role,
        )
        db.add(it)
        if mi.station == "BAR":
            bar_names.append(f"{row.quantity}x {mi.name}")
        else:
            kitchen_names.append(f"{row.quantity}x {mi.name}")

    table = db.query(DiningTable).filter(DiningTable.id == order.table_id).first()
    tcode = table.code if table else f"#{order.table_id}"
    if bar_names:
        push_notification(
            db,
            "KITCHEN_BAR",
            f"Quầy bia - {tcode} (Lượt #{next_round})",
            ", ".join(bar_names),
            level="INFO",
        )
    if kitchen_names:
        push_notification(
            db,
            "KITCHEN_BAR",
            f"Bếp nhậu - {tcode} (Lượt #{next_round})",
            ", ".join(kitchen_names),
            level="INFO",
        )
    if actor.role == "CUSTOMER":
        push_notification(
            db,
            "WAITER",
            f"Khách bàn {tcode} tự gọi món (Lượt #{next_round})",
            ", ".join(bar_names + kitchen_names),
            level="INFO",
        )

    log_audit(db, actor, "ORDER_ADD_ITEMS", "Order", order.id, f"Bàn {tcode} Lượt #{next_round}: {', '.join(bar_names + kitchen_names)}")
    db.commit()
    db.refresh(order)
    return order


def transition_kds_status(db: Session, item: OrderItem, new_status: str, actor: User) -> OrderItem:
    order = item.order
    require_editable_order(order)

    valid_transitions = {
        "ORDERED": {"PREPARING", "READY"},
        "PREPARING": {"READY"},
        "READY": {"SERVED"},
    }
    allowed_next = valid_transitions.get(item.status, set())
    if new_status not in allowed_next:
        raise HTTPException(
            status_code=400,
            detail=f"Không thể chuyển trạng thái món '{item.item_name}' từ {item.status} sang {new_status}.",
        )
    item.status = new_status
    item.updated_at = datetime.utcnow()

    table = order.table
    tcode = table.code if table else ""

    if new_status == "READY":
        push_notification(
            db,
            "WAITER",
            f"Món sẵn sàng - {tcode} (NV07)",
            f"{item.quantity}x {item.item_name} đã hoàn tất tại {'Quầy bia' if item.station == 'BAR' else 'Bếp'}.",
            level="SUCCESS",
        )
    log_audit(db, actor, f"ITEM_{new_status}", "OrderItem", item.id, f"{tcode}: {item.item_name} -> {new_status}")
    db.commit()
    db.refresh(item)
    return item


def report_item_out_of_stock(
    db: Session,
    item: OrderItem,
    reason: str,
    disable_menu_item: bool,
    actor: User,
) -> OrderItem:
    order = item.order
    require_editable_order(order)
    if item.status not in ("ORDERED", "PREPARING"):
        raise HTTPException(status_code=400, detail="Chỉ báo hết món với món đang đặt hoặc đang chuẩn bị.")

    item.status = "UNAVAILABLE"
    item.cancel_reason = reason
    item.updated_at = datetime.utcnow()

    restore_stock_for_menu_item(db, item.menu_item_id, item.quantity, actor.full_name, f"NV06 hết món: {reason}")
    invalidate_order_bill(db, order)

    if disable_menu_item:
        mi = db.query(MenuItem).filter(MenuItem.id == item.menu_item_id).first()
        if mi:
            mi.is_available = False

    table = order.table
    tcode = table.code if table else ""

    push_notification(
        db,
        "WAITER",
        f"KHẨN (NV06): {tcode} hết món!",
        f"Món '{item.item_name}' không thể phục vụ ({reason}). Vui lòng báo khách đổi món hoặc hủy.",
        level="URGENT",
    )
    if order and order.customer_id:
        push_notification(
            db,
            "CUSTOMER",
            f"Thông báo từ bếp - {tcode}",
            f"Rất tiếc món '{item.item_name}' tạm hết ({reason}). Nhân viên sẽ hỗ trợ đổi món ngay.",
            level="WARNING",
            target_user_id=order.customer_id,
        )
    log_audit(db, actor, "NV06_OUT_OF_STOCK", "OrderItem", item.id, f"{tcode}: {item.item_name} - {reason}")
    db.commit()
    db.refresh(item)
    return item


def cancel_item_with_rules(db: Session, item: OrderItem, reason: str, actor: User) -> OrderItem:
    order = item.order
    require_editable_order(order)
    if item.status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Món này đã được hủy trước đó.")

    if item.status == "ORDERED":
        restore_stock_for_menu_item(db, item.menu_item_id, item.quantity, actor.full_name, f"NV10 hủy món: {reason}")
        item.status = "CANCELLED"
        item.cancel_reason = reason
        item.updated_at = datetime.utcnow()
        log_audit(db, actor, "NV10_CANCEL_ORDERED", "OrderItem", item.id, f"Hủy trực tiếp {item.item_name}: {reason}")
    elif item.status == "UNAVAILABLE":
        item.status = "CANCELLED"
        item.cancel_reason = reason or item.cancel_reason
        item.updated_at = datetime.utcnow()
        log_audit(db, actor, "NV06_CANCEL_UNAVAILABLE", "OrderItem", item.id, f"Xác nhận hủy món hết {item.item_name}")
    else:
        # PREPARING, READY, SERVED -> requires MANAGER or OWNER!
        if actor.role not in ("OWNER", "MANAGER"):
            raise HTTPException(
                status_code=403,
                detail=f"Món '{item.item_name}' đã ở trạng thái '{item.status}' (NV10). Cần Quản lý hoặc Chủ quán phê duyệt hủy ngoại lệ.",
            )
        item.status = "CANCELLED"
        item.cancel_reason = f"[Duyệt bởi {actor.full_name}] {reason}"
        item.updated_at = datetime.utcnow()
        log_audit(db, actor, "NV10_CANCEL_OVERRIDE", "OrderItem", item.id, f"Quản lý hủy ngoại lệ {item.item_name} ({reason})")

    invalidate_order_bill(db, order)
    db.commit()
    db.refresh(item)
    return item
