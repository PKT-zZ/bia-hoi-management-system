"""Billing (NV13), Cash/VietQR Payment (NV14) & PDF Receipt endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.database import get_db, get_write_db
from app.core.security import require_roles
from app.models.order_billing import Invoice, Order
from app.models.user import User
from app.schemas.pos import BillRequestPayload, InvoiceApplyPromoRequest, PaymentCreateRequest
from app.services.order_service import check_customer_order_access
from app.services.billing_service import (
    apply_promo_to_invoice,
    generate_invoice_pdf,
    pay_invoice,
    request_bill_for_order,
    require_pending_bill,
    serialize_invoice,
)

router = APIRouter(prefix="/api", tags=["Billing & Payment"])
invoice_reader = require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER", "CUSTOMER"])


def _check_invoice_access(actor: User, inv: Invoice) -> None:
    if actor.role == "CUSTOMER" and inv.customer_id != actor.id:
        raise HTTPException(status_code=403, detail="Bạn chỉ được xem hóa đơn của chính mình.")


@router.post("/orders/{order_id}/request-bill")
def request_bill(
    order_id: int,
    payload: BillRequestPayload | None = None,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "WAITER", "CASHIER", "CUSTOMER"])),
    db: Session = Depends(get_write_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng.")
    check_customer_order_access(actor, order)
    promo_code = payload.promo_code if payload else None
    if promo_code and actor.role in ("WAITER", "CUSTOMER"):
        raise HTTPException(status_code=403, detail="Bạn không có quyền áp mã khuyến mãi cho hóa đơn.")
    inv = request_bill_for_order(db, order, promo_code, actor)
    return serialize_invoice(db, inv)


@router.get("/invoices")
def list_invoices(
    status: str | None = None,
    current_user: User = Depends(invoice_reader),
    db: Session = Depends(get_db),
):
    q = db.query(Invoice).join(Order).filter(
        (Invoice.status == "PAID") | ((Invoice.status == "PENDING") & (Order.status == "BILL_REQUESTED"))
    )
    if current_user.role == "CUSTOMER":
        q = q.filter(Invoice.customer_id == current_user.id)
    if status in ("PENDING", "PAID"):
        q = q.filter(Invoice.status == status)
    invs = q.order_by(Invoice.id.desc()).all()
    return {"invoices": [serialize_invoice(db, i) for i in invs]}


@router.get("/invoices/{invoice_id}")
def get_invoice(
    invoice_id: int,
    current_user: User = Depends(invoice_reader),
    db: Session = Depends(get_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn.")
    _check_invoice_access(current_user, inv)
    return serialize_invoice(db, inv)


@router.post("/invoices/{invoice_id}/apply-promo")
def apply_promo(
    invoice_id: int,
    payload: InvoiceApplyPromoRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "CASHIER"])),
    db: Session = Depends(get_write_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn.")
    inv = apply_promo_to_invoice(db, inv, payload.promo_code, actor)
    return serialize_invoice(db, inv)


@router.post("/invoices/{invoice_id}/pay")
def pay_invoice_endpoint(
    invoice_id: int,
    payload: PaymentCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "CASHIER"])),
    db: Session = Depends(get_write_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn.")
    payment = pay_invoice(db, inv, payload.method, payload.cash_given, payload.transaction_ref, actor, payload.expected_total)
    return {
        "payment_id": payment.id,
        "invoice": serialize_invoice(db, inv),
    }


@router.get("/invoices/{invoice_id}/pdf")
def download_invoice_pdf(
    invoice_id: int,
    current_user: User = Depends(invoice_reader),
    db: Session = Depends(get_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn.")
    _check_invoice_access(current_user, inv)
    if inv.status != "PAID":
        require_pending_bill(inv)
    pdf_bytes = generate_invoice_pdf(db, inv)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{inv.invoice_code}.pdf"'},
    )
