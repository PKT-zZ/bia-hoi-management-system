"""Reports & Analytics Dashboard (Owner & Manager) + Notifications endpoints."""
from __future__ import annotations

from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.menu_inventory import Ingredient
from app.models.order_billing import Invoice, IssueReport, Notification, OrderItem, Order, Payment
from app.models.table_zone import DiningTable
from app.models.user import User

router = APIRouter(prefix="/api", tags=["Reports & Notifications"])


@router.get("/reports/overview")
def reports_overview(
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    paid_invoices = db.query(Invoice).filter(Invoice.status == "PAID").all()
    pending_invoices = db.query(Invoice).join(Order).filter(
        Invoice.status == "PENDING", Order.status == "BILL_REQUESTED"
    ).all()
    total_revenue = sum(i.total_amount for i in paid_invoices)
    total_discount = sum(i.discount_amount for i in paid_invoices)

    # Top selling items
    item_stats: dict[str, dict] = defaultdict(lambda: {"name": "", "qty": 0, "revenue": 0.0})
    sold_items = db.query(OrderItem).join(Invoice, Invoice.order_id == OrderItem.order_id).filter(
        Invoice.status == "PAID", OrderItem.status.in_(["SERVED", "READY"])
    ).all()
    total_cost = 0.0
    for it in sold_items:
        st = item_stats[it.item_name]
        st["name"] = it.item_name
        st["qty"] += it.quantity
        st["revenue"] += it.quantity * it.unit_price
        if actor.role == "OWNER":
            cost = it.quantity * (it.menu_item.cost_price or 0.0)
            st["cost"] = st.get("cost", 0.0) + cost
            total_cost += cost

    top_items = sorted(item_stats.values(), key=lambda x: x["revenue"], reverse=True)[:8]

    # Table occupancy
    tables = db.query(DiningTable).all()
    status_counts = defaultdict(int)
    for t in tables:
        status_counts[t.status] += 1

    # Payment methods
    payments = db.query(Payment).join(Invoice).filter(Invoice.status == "PAID").all()
    method_totals = defaultdict(float)
    for p in payments:
        method_totals[p.method] += p.amount

    # Low stock
    low_stock = [
        {"id": i.id, "name": i.name, "stock_qty": i.stock_qty, "min_threshold": i.min_threshold, "unit": i.unit}
        for i in db.query(Ingredient).all()
        if i.stock_qty <= i.min_threshold
    ]

    open_issues = db.query(IssueReport).filter(IssueReport.status != "RESOLVED").count()

    data = {
        "total_revenue": total_revenue,
        "paid_invoice_count": len(paid_invoices),
        "pending_invoice_count": len(pending_invoices),
        "pending_amount": sum(i.total_amount for i in pending_invoices),
        "total_discount": total_discount,
        "table_counts": dict(status_counts),
        "total_tables": len(tables),
        "payment_methods": dict(method_totals),
        "top_items": top_items,
        "low_stock": low_stock,
        "open_issues": open_issues,
    }
    # Owner gets full profit & cost breakdown; Manager sees operational revenue only
    if actor.role == "OWNER":
        data["estimated_cogs"] = round(total_cost, 0)
        data["estimated_profit"] = round(total_revenue - total_cost, 0)
    return data


@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter((Notification.target_role == "ALL") | (Notification.target_role == current_user.role))
        .order_by(Notification.id.desc())
        .limit(30)
        .all()
    )
    filtered = [r for r in rows if r.target_user_id is None or r.target_user_id == current_user.id]
    return {
        "unread_count": sum(1 for r in filtered if not r.is_read),
        "notifications": [
            {
                "id": r.id,
                "title": r.title,
                "message": r.message,
                "level": r.level,
                "is_read": r.is_read,
                "created_at": r.created_at.isoformat(),
            }
            for r in filtered
        ],
    }


@router.post("/notifications/read-all")
def mark_all_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter((Notification.target_role == "ALL") | (Notification.target_role == current_user.role))
        .all()
    )
    for r in rows:
        if r.target_user_id is None or r.target_user_id == current_user.id:
            r.is_read = True
    db.commit()
    return {"message": "Đã đánh dấu toàn bộ thông báo là đã đọc."}
