"""Billing (NV13), Cash/VietQR Payment (NV14) & ReportLab Vietnamese PDF Receipt Generator."""
from __future__ import annotations

import io
import os
from datetime import datetime, timezone
from pathlib import Path
from fastapi import HTTPException
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.core.config import RESTAURANT_INFO, RESTAURANT_TZ
from app.models.menu_inventory import Promotion
from app.models.order_billing import Invoice, IssueReport, Order, OrderItem, Payment
from app.models.table_zone import DiningTable
from app.models.user import User
from app.services.audit_service import log_audit, push_notification
from app.services.order_service import BILLABLE_STATUSES, compute_order_subtotal, require_editable_order
from app.services.shift_service import active_shift, next_shift_start


RECEIPT_FONT_PAIRS = (
    (Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", "arial.ttf", "arialbd.ttf"),
    (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
)
_FONTS_REGISTERED = False


def _ensure_pdf_fonts():
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    for directory, regular, bold in RECEIPT_FONT_PAIRS:
        reg_path, bold_path = directory / regular, directory / bold
        if reg_path.is_file() and bold_path.is_file():
            pdfmetrics.registerFont(TTFont("ReceiptRegular", str(reg_path)))
            pdfmetrics.registerFont(TTFont("ReceiptBold", str(bold_path)))
            _FONTS_REGISTERED = True
            return
    raise HTTPException(status_code=503, detail="Cần cài phông Arial hoặc DejaVu Sans để xuất biên lai tiếng Việt.")


def _calc_promo_discount(db: Session, subtotal: float, promo_code: str | None) -> tuple[float, str]:
    if not promo_code:
        return 0.0, ""
    code = promo_code.strip().upper()
    promo = db.query(Promotion).filter(Promotion.code == code, Promotion.is_active == True).first()
    if not promo:
        raise HTTPException(status_code=404, detail=f"Mã khuyến mãi '{code}' không tồn tại hoặc đã hết hạn.")
    if subtotal < promo.min_order_amount:
        raise HTTPException(
            status_code=400,
            detail=f"Đơn hàng cần tối thiểu {promo.min_order_amount:,.0f}đ để áp dụng mã '{code}'.",
        )
    if promo.discount_type == "PERCENT":
        disc = subtotal * (promo.discount_value / 100.0)
        if promo.max_discount > 0:
            disc = min(disc, promo.max_discount)
    else:
        disc = promo.discount_value
    return round(min(disc, subtotal), 0), code


def _bill_amounts(db: Session, order: Order, promo_code: str | None) -> tuple[float, float, str, float]:
    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    unfinished = [i for i in items if i.status not in ("SERVED", "CANCELLED")]
    if unfinished:
        names = ", ".join(f"{i.item_name} ({i.status})" for i in unfinished[:3])
        raise HTTPException(
            status_code=400,
            detail=f"Còn món chưa giao hoặc chưa xử lý ({names}). Hãy phục vụ hoặc hủy trước khi chốt hóa đơn.",
        )
    if not any(i.status == "SERVED" for i in items):
        raise HTTPException(status_code=400, detail="Không có món hợp lệ nào để lập hóa đơn.")
    subtotal = compute_order_subtotal(items)
    comp = sum(
        r.discount_compensation
        for r in db.query(IssueReport).filter(IssueReport.order_id == order.id, IssueReport.status == "RESOLVED").all()
    )
    promo_disc, clean_code = _calc_promo_discount(db, subtotal, promo_code)
    discount = min(subtotal, round(promo_disc + comp, 0))
    return subtotal, discount, clean_code, round(subtotal - discount, 0)


def request_bill_for_order(db: Session, order: Order, promo_code: str | None, actor: User) -> Invoice:
    require_editable_order(order)
    inv = db.query(Invoice).filter(Invoice.order_id == order.id).first()
    if not promo_code and inv and inv.status == "PENDING" and order.status == "BILL_REQUESTED":
        promo_code = inv.promo_code
    subtotal, total_disc, clean_code, total_amount = _bill_amounts(db, order, promo_code)
    if not inv:
        inv_code = f"HD{datetime.utcnow().strftime('%y%m%d')}-{order.id:04d}"
        inv = Invoice(
            invoice_code=inv_code,
            order_id=order.id,
            table_id=order.table_id,
            customer_id=order.customer_id,
            subtotal=subtotal,
            discount_amount=total_disc,
            promo_code=clean_code,
            total_amount=total_amount,
            status="PENDING",
        )
        db.add(inv)
    else:
        if inv.status == "PAID":
            raise HTTPException(status_code=400, detail="Hóa đơn đã được thanh toán.")
        inv.subtotal = subtotal
        inv.discount_amount = total_disc
        inv.promo_code = clean_code
        inv.total_amount = total_amount
        inv.status = "PENDING"

    order.status = "BILL_REQUESTED"
    table = db.query(DiningTable).filter(DiningTable.id == order.table_id).first()
    if table:
        table.status = "PAYING"

    tcode = table.code if table else f"#{order.table_id}"
    push_notification(
        db,
        "CASHIER",
        f"Yêu cầu thanh toán (NV13) - {tcode}",
        f"Bàn {tcode} chốt tạm tính {total_amount:,.0f}đ chờ thanh toán.",
        level="INFO",
    )
    log_audit(db, actor, "NV13_REQUEST_BILL", "Order", order.id, f"Lập hóa đơn bàn {tcode}: {total_amount:,.0f}đ")
    db.commit()
    db.refresh(inv)
    return inv


def require_pending_bill(inv: Invoice) -> None:
    if inv.status == "PAID":
        raise HTTPException(status_code=400, detail="Hóa đơn này đã thanh toán.")
    if inv.status != "PENDING" or inv.order.status != "BILL_REQUESTED":
        raise HTTPException(status_code=409, detail="Hóa đơn đã thay đổi. Hãy yêu cầu lập lại hóa đơn.")


def apply_promo_to_invoice(db: Session, inv: Invoice, promo_code: str, actor: User) -> Invoice:
    require_pending_bill(inv)
    subtotal, discount, code, total = _bill_amounts(db, inv.order, promo_code)
    if subtotal != inv.subtotal:
        raise HTTPException(status_code=409, detail="Tạm tính đã thay đổi. Hãy lập lại hóa đơn.")
    inv.discount_amount = discount
    inv.promo_code = code
    inv.total_amount = total
    log_audit(db, actor, "INVOICE_APPLY_PROMO", "Invoice", inv.id, f"Áp mã {code} -> Tổng {inv.total_amount:,.0f}đ")
    db.commit()
    db.refresh(inv)
    return inv


def pay_invoice(
    db: Session,
    inv: Invoice,
    method: str,
    cash_given: float,
    transaction_ref: str,
    cashier: User,
    expected_total: float,
) -> Payment:
    require_pending_bill(inv)
    if db.query(Payment).filter(Payment.invoice_id == inv.id).first():
        raise HTTPException(status_code=409, detail="Hóa đơn đã có giao dịch thanh toán.")
    try:
        current_amounts = _bill_amounts(db, inv.order, inv.promo_code)
    except HTTPException as exc:
        raise HTTPException(status_code=409, detail="Đơn hoặc ưu đãi đã thay đổi. Hãy lập lại hóa đơn.") from exc
    if current_amounts != (inv.subtotal, inv.discount_amount, inv.promo_code, inv.total_amount):
        raise HTTPException(status_code=409, detail="Số tiền đã thay đổi. Hãy lập lại hóa đơn.")
    if expected_total != inv.total_amount:
        raise HTTPException(status_code=409, detail="Số tiền đã thay đổi. Hãy kiểm tra lại hóa đơn.")
    shift = active_shift(db)
    if not shift or not shift.checked_in_at or next_shift_start(db, shift):
        raise HTTPException(status_code=409, detail="Cần nhận ca trước khi xác nhận thanh toán.")

    change_amount = 0.0
    if method == "CASH":
        if cash_given < inv.total_amount:
            raise HTTPException(
                status_code=400,
                detail=f"Số tiền khách đưa ({cash_given:,.0f}đ) nhỏ hơn tổng hóa đơn ({inv.total_amount:,.0f}đ).",
            )
        change_amount = round(cash_given - inv.total_amount, 0)
    else:
        cash_given = inv.total_amount
        if not transaction_ref:
            transaction_ref = f"{method}-{inv.invoice_code}-{datetime.utcnow().strftime('%H%M%S')}"

    now = datetime.utcnow()
    payment = Payment(
        invoice_id=inv.id,
        cashier_id=cashier.id,
        cashier_name=cashier.full_name,
        method=method,
        amount=inv.total_amount,
        cash_given=cash_given,
        change_amount=change_amount,
        transaction_ref=transaction_ref,
        paid_at=now,
    )
    db.add(payment)

    inv.status = "PAID"
    inv.paid_at = now

    inv.order.status = "PAID"

    table = db.query(DiningTable).filter(DiningTable.id == inv.table_id).first()
    tcode = table.code if table else f"#{inv.table_id}"

    push_notification(
        db,
        "WAITER",
        f"Đã thanh toán (NV14) - {tcode}",
        f"Hóa đơn {inv.invoice_code} đã thu {inv.total_amount:,.0f}đ ({method}). Phục vụ có thể kết thúc bàn (NV15).",
        level="SUCCESS",
    )
    if inv.customer_id:
        push_notification(
            db,
            "CUSTOMER",
            f"Thanh toán thành công {inv.invoice_code}",
            f"Cảm ơn quý khách! Hóa đơn {inv.total_amount:,.0f}đ đã thanh toán hoàn tất.",
            level="SUCCESS",
            target_user_id=inv.customer_id,
        )

    log_audit(db, cashier, "NV14_PAY_INVOICE", "Invoice", inv.id, f"{inv.invoice_code}: {inv.total_amount:,.0f}đ ({method})")
    db.commit()
    db.refresh(payment)
    return payment


def serialize_invoice(db: Session, inv: Invoice) -> dict:
    table = db.query(DiningTable).filter(DiningTable.id == inv.table_id).first()
    items = (
        db.query(OrderItem)
        .filter(OrderItem.order_id == inv.order_id, OrderItem.status.in_(BILLABLE_STATUSES))
        .order_by(OrderItem.id.asc())
        .all()
    )
    payments = db.query(Payment).filter(Payment.invoice_id == inv.id).all()
    qr_content = f"VIETQR|{RESTAURANT_INFO['bank_name']}|{RESTAURANT_INFO['bank_account']}|{int(inv.total_amount)}|{inv.invoice_code}"
    return {
        "id": inv.id,
        "invoice_code": inv.invoice_code,
        "order_id": inv.order_id,
        "table_id": inv.table_id,
        "table_code": table.code if table else "",
        "table_name": table.name if table else "",
        "customer_id": inv.customer_id,
        "subtotal": inv.subtotal,
        "discount_amount": inv.discount_amount,
        "promo_code": inv.promo_code,
        "total_amount": inv.total_amount,
        "status": inv.status,
        "created_at": inv.created_at.isoformat(),
        "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
        "qr_payload": qr_content if inv.status == "PENDING" and inv.order.status == "BILL_REQUESTED" else "",
        "bank_info": RESTAURANT_INFO,
        "items": [
            {
                "item_name": it.item_name,
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "line_total": it.quantity * it.unit_price,
            }
            for it in items
        ],
        "payments": [
            {
                "id": p.id,
                "method": p.method,
                "amount": p.amount,
                "cash_given": p.cash_given,
                "change_amount": p.change_amount,
                "cashier_name": p.cashier_name,
                "transaction_ref": p.transaction_ref,
                "paid_at": p.paid_at.isoformat(),
            }
            for p in payments
        ],
    }


def generate_invoice_pdf(db: Session, inv: Invoice) -> bytes:
    _ensure_pdf_fonts()
    data = serialize_invoice(db, inv)

    buf = io.BytesIO()
    page_w, page_h = A5
    c = canvas.Canvas(buf, pagesize=A5)
    font_reg = "ReceiptRegular"
    font_bold = "ReceiptBold"

    y = page_h - 16 * mm
    c.setFont(font_bold, 13)
    c.drawCentredString(page_w / 2, y, RESTAURANT_INFO["name"])
    y -= 5 * mm
    c.setFont(font_reg, 8.5)
    c.drawCentredString(page_w / 2, y, f"{RESTAURANT_INFO['address']} - ĐT: {RESTAURANT_INFO['phone']}")
    y -= 7 * mm
    c.line(12 * mm, y, page_w - 12 * mm, y)
    y -= 6 * mm

    c.setFont(font_bold, 12)
    c.drawCentredString(page_w / 2, y, "HÓA ĐƠN THANH TOÁN")
    y -= 6 * mm

    c.setFont(font_reg, 9)
    c.drawString(12 * mm, y, f"Số HĐ: {data['invoice_code']}")
    c.drawRightString(page_w - 12 * mm, y, f"Bàn: {data['table_code']} ({data['table_name']})")
    y -= 4.5 * mm
    c.drawString(12 * mm, y, f"Trạng thái: {'ĐÃ THANH TOÁN' if data['status'] == 'PAID' else 'CHỜ THANH TOÁN'}")
    issued_local = inv.created_at.replace(tzinfo=timezone.utc).astimezone(RESTAURANT_TZ)
    c.drawRightString(page_w - 12 * mm, y, f"Ngày: {issued_local:%Y-%m-%d %H:%M}")
    y -= 5 * mm
    c.line(12 * mm, y, page_w - 12 * mm, y)
    y -= 5 * mm

    # Header columns
    c.setFont(font_bold, 8.5)
    c.drawString(12 * mm, y, "Món / Đồ uống")
    c.drawRightString(92 * mm, y, "SL")
    c.drawRightString(114 * mm, y, "Đơn giá")
    c.drawRightString(page_w - 12 * mm, y, "Thành tiền")
    y -= 3.5 * mm
    c.line(12 * mm, y, page_w - 12 * mm, y)
    y -= 4.5 * mm

    c.setFont(font_reg, 8.5)
    for it in data["items"]:
        if y < 38 * mm:
            c.showPage()
            y = page_h - 18 * mm
            c.setFont(font_reg, 8.5)
        name_txt = it["item_name"][:28]
        c.drawString(12 * mm, y, name_txt)
        c.drawRightString(92 * mm, y, str(it["quantity"]))
        c.drawRightString(114 * mm, y, f"{it['unit_price']:,.0f}")
        c.drawRightString(page_w - 12 * mm, y, f"{it['line_total']:,.0f}")
        y -= 4.8 * mm

    y -= 2 * mm
    c.line(12 * mm, y, page_w - 12 * mm, y)
    y -= 5.5 * mm

    c.setFont(font_reg, 9)
    c.drawString(12 * mm, y, "Tạm tính:")
    c.drawRightString(page_w - 12 * mm, y, f"{data['subtotal']:,.0f} đ")
    y -= 4.8 * mm
    if data["discount_amount"] > 0:
        lbl = f"Giảm giá ({data['promo_code']}):" if data["promo_code"] else "Giảm giá / Bù trừ:"
        c.drawString(12 * mm, y, lbl)
        c.drawRightString(page_w - 12 * mm, y, f"-{data['discount_amount']:,.0f} đ")
        y -= 4.8 * mm

    c.setFont(font_bold, 11)
    c.drawString(12 * mm, y, "TỔNG CỘNG:")
    c.drawRightString(page_w - 12 * mm, y, f"{data['total_amount']:,.0f} đ")
    y -= 6 * mm

    if data["payments"]:
        p = data["payments"][-1]
        c.setFont(font_reg, 8.5)
        c.drawString(12 * mm, y, f"Hình thức: {p['method']} | Thu ngân: {p['cashier_name']}")
        y -= 4.5 * mm
        if p["method"] == "CASH":
            c.drawString(12 * mm, y, f"Khách đưa: {p['cash_given']:,.0f} đ | Tiền thừa: {p['change_amount']:,.0f} đ")
            y -= 4.5 * mm

    y -= 5 * mm
    c.setFont(font_bold, 9)
    c.drawCentredString(page_w / 2, y, "Cảm ơn Quý khách & Hẹn gặp lại!")
    c.save()
    return buf.getvalue()
