"""Menu (NV03), Inventory/Beer Kegs (Kho), Stock Transactions & Promotions endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db, get_write_db
from app.core.security import get_current_user, require_roles
from app.models.menu_inventory import Category, Ingredient, MenuItem, Promotion, StockTransaction
from app.models.user import User
from app.schemas.pos import (
    IngredientAdjustRequest,
    IngredientCreateRequest,
    MenuItemCreateRequest,
    MenuItemUpdateRequest,
    PromotionCreateRequest,
)
from app.services.audit_service import log_audit
from app.services.inventory_service import adjust_ingredient_stock

router = APIRouter(prefix="/api", tags=["Menu, Inventory & Promotions"])


def _serialize_menu_item(m: MenuItem, include_cost: bool = False) -> dict:
    item = {
        "id": m.id,
        "category_id": m.category_id,
        "category_name": m.category.name if m.category else "",
        "name": m.name,
        "description": m.description,
        "station": m.station,
        "price": m.price,
        "unit": m.unit,
        "prep_minutes": m.prep_minutes,
        "tag": m.tag,
        "is_available": m.is_available,
    }

    if include_cost:
        item["cost_price"] = m.cost_price
    return item


def _menu_data(db: Session, category_id: int | None, include_cost: bool = False):
    cats = db.query(Category).order_by(Category.sort_order.asc(), Category.id.asc()).all()
    q = db.query(MenuItem)
    if category_id:
        q = q.filter(MenuItem.category_id == category_id)
    items = q.order_by(MenuItem.category_id.asc(), MenuItem.id.asc()).all()
    return {
        "categories": [{"id": c.id, "name": c.name, "sort_order": c.sort_order} for c in cats],
        "items": [_serialize_menu_item(m, include_cost) for m in items],
    }


@router.get("/menu")
def get_menu(category_id: int | None = None, db: Session = Depends(get_db)):
    return _menu_data(db, category_id)


@router.get("/menu/manage")
def get_menu_for_management(
    category_id: int | None = None,
    _actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    return _menu_data(db, category_id, include_cost=True)


@router.post("/menu/items", status_code=201)
def create_menu_item(
    payload: MenuItemCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    m = MenuItem(
        category_id=payload.category_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        station=payload.station,
        price=payload.price,
        cost_price=payload.cost_price,
        unit=payload.unit.strip(),
        prep_minutes=payload.prep_minutes,
        tag=payload.tag.strip(),
        is_available=payload.is_available,
    )
    db.add(m)
    db.flush()
    log_audit(db, actor, "MENU_CREATE", "MenuItem", m.id, f"Thêm món {m.name} ({m.price:,.0f}đ)")
    db.commit()
    db.refresh(m)
    return _serialize_menu_item(m, include_cost=actor.role in ("OWNER", "MANAGER"))


@router.patch("/menu/items/{item_id}")
def update_menu_item(
    item_id: int,
    payload: MenuItemUpdateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER", "KITCHEN_BAR"])),
    db: Session = Depends(get_write_db),
):
    m = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy món.")

    # Kitchen/Bar staff can ONLY toggle availability (NV06), not change price/cost
    if actor.role == "KITCHEN_BAR":
        if payload.is_available is None or any(
            v is not None for v in (payload.name, payload.price, payload.cost_price, payload.station)
        ):
            raise HTTPException(status_code=403, detail="Nhân viên Bếp/Quầy chỉ được bật/tắt trạng thái Còn/Hết món.")
        m.is_available = payload.is_available
    else:
        for field in ("name", "description", "station", "price", "cost_price", "unit", "prep_minutes", "tag", "is_available"):
            val = getattr(payload, field)
            if val is not None:
                setattr(m, field, val.strip() if isinstance(val, str) else val)

    log_audit(db, actor, "MENU_UPDATE", "MenuItem", m.id, f"Cập nhật {m.name} (available={m.is_available})")
    db.commit()
    db.refresh(m)
    return _serialize_menu_item(m, include_cost=actor.role in ("OWNER", "MANAGER"))


# -------------------- INVENTORY (KHO BIA & NGUYÊN LIỆU) --------------------
@router.get("/inventory")
def list_inventory(
    _actor: User = Depends(require_roles(["OWNER", "MANAGER", "KITCHEN_BAR"])),
    db: Session = Depends(get_db),
):
    ings = db.query(Ingredient).order_by(Ingredient.id.asc()).all()
    txs = db.query(StockTransaction).order_by(StockTransaction.id.desc()).limit(40).all()
    return {
        "ingredients": [
            {
                "id": i.id,
                "name": i.name,
                "unit": i.unit,
                "stock_qty": i.stock_qty,
                "min_threshold": i.min_threshold,
                **({"unit_cost": i.unit_cost} if _actor.role in ("OWNER", "MANAGER") else {}),
                "is_low": i.stock_qty <= i.min_threshold,
                "updated_at": i.updated_at.isoformat(),
            }
            for i in ings
        ],
        "transactions": [
            {
                "id": tx.id,
                "ingredient_name": tx.ingredient.name if tx.ingredient else "",
                "tx_type": tx.tx_type,
                "delta_qty": tx.delta_qty,
                "note": tx.note,
                "created_by": tx.created_by,
                "created_at": tx.created_at.isoformat(),
            }
            for tx in txs
        ],
    }


@router.post("/inventory", status_code=201)
def create_ingredient(
    payload: IngredientCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    if db.query(Ingredient).filter(Ingredient.name == payload.name.strip()).first():
        raise HTTPException(status_code=400, detail="Nguyên liệu này đã có trong kho.")
    ing = Ingredient(
        name=payload.name.strip(),
        unit=payload.unit.strip(),
        stock_qty=payload.stock_qty,
        min_threshold=payload.min_threshold,
        unit_cost=payload.unit_cost,
    )
    db.add(ing)
    db.flush()
    log_audit(db, actor, "INVENTORY_CREATE", "Ingredient", ing.id, f"Thêm kho {ing.name} ({ing.stock_qty} {ing.unit})")
    db.commit()
    db.refresh(ing)
    return {"id": ing.id, "name": ing.name, "stock_qty": ing.stock_qty}


@router.post("/inventory/{ingredient_id}/adjust")
def adjust_inventory(
    ingredient_id: int,
    payload: IngredientAdjustRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_write_db),
):
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Không tìm thấy nguyên liệu trong kho.")
    delta = payload.delta_qty
    if payload.tx_type == "EXPORT" and delta > 0:
        delta = -delta
    adjust_ingredient_stock(db, ing, delta, payload.tx_type, payload.note, actor.full_name)
    log_audit(db, actor, "INVENTORY_ADJUST", "Ingredient", ing.id, f"{ing.name}: {delta:+} {ing.unit}")
    db.commit()
    db.refresh(ing)
    return {"id": ing.id, "name": ing.name, "stock_qty": ing.stock_qty, "is_low": ing.stock_qty <= ing.min_threshold}


# -------------------- PROMOTIONS --------------------
@router.get("/promotions")
def list_promotions(_actor: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Promotion).order_by(Promotion.id.asc()).all()
    return {
        "promotions": [
            {
                "id": p.id,
                "code": p.code,
                "title": p.title,
                "discount_type": p.discount_type,
                "discount_value": p.discount_value,
                "max_discount": p.max_discount,
                "min_order_amount": p.min_order_amount,
                "is_active": p.is_active,
            }
            for p in rows
        ]
    }


@router.post("/promotions", status_code=201)
def create_promotion(
    payload: PromotionCreateRequest,
    actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(Promotion).filter(Promotion.code == code).first():
        raise HTTPException(status_code=400, detail=f"Mã khuyến mãi '{code}' đã tồn tại.")
    p = Promotion(
        code=code,
        title=payload.title.strip(),
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        max_discount=payload.max_discount,
        min_order_amount=payload.min_order_amount,
        is_active=True,
    )
    db.add(p)
    db.flush()
    log_audit(db, actor, "PROMO_CREATE", "Promotion", p.id, f"Tạo mã {code}")
    db.commit()
    db.refresh(p)
    return {"id": p.id, "code": p.code, "title": p.title}
