"""Inventory deduction, restoration, low-stock alerts and NV06 auto-sync."""
from __future__ import annotations

from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.menu_inventory import Ingredient, MenuItem, RecipeItem, StockTransaction
from app.services.audit_service import push_notification


def deduct_stock_for_menu_item(db: Session, menu_item: MenuItem, quantity: int, actor_name: str) -> None:
    recipes = db.query(RecipeItem).filter(RecipeItem.menu_item_id == menu_item.id).all()
    for rec in recipes:
        ing = db.query(Ingredient).filter(Ingredient.id == rec.ingredient_id).first()
        if not ing:
            continue
        needed = round(rec.quantity_needed * quantity, 3)
        if ing.stock_qty < needed:
            raise HTTPException(
                status_code=400,
                detail=f"Món '{menu_item.name}' hiện không đủ nguyên liệu ({ing.name} chỉ còn {ing.stock_qty} {ing.unit}). Vui lòng chọn món khác (NV06).",
            )
        ing.stock_qty = round(ing.stock_qty - needed, 3)
        ing.updated_at = datetime.utcnow()
        db.add(
            StockTransaction(
                ingredient_id=ing.id,
                tx_type="ORDER_DEDUCT",
                delta_qty=-needed,
                note=f"Xuất bán {quantity}x {menu_item.name}",
                created_by=actor_name,
            )
        )
        if ing.stock_qty < rec.quantity_needed:
            menu_item.is_available = False
            push_notification(
                db,
                "WAITER",
                "Hết nguyên liệu tự động (NV06)",
                f"'{menu_item.name}' tạm hết do '{ing.name}' vừa cạn.",
                level="URGENT",
            )
        elif ing.stock_qty <= ing.min_threshold:
            push_notification(
                db,
                "OWNER",
                "Cảnh báo tồn kho thấp",
                f"'{ing.name}' chỉ còn {ing.stock_qty} {ing.unit} (ngưỡng {ing.min_threshold}).",
                level="WARNING",
            )
            push_notification(
                db,
                "MANAGER",
                "Cảnh báo tồn kho thấp",
                f"'{ing.name}' chỉ còn {ing.stock_qty} {ing.unit} (ngưỡng {ing.min_threshold}).",
                level="WARNING",
            )


def restore_stock_for_menu_item(db: Session, menu_item_id: int, quantity: int, actor_name: str, reason: str) -> None:
    menu_item = db.query(MenuItem).filter(MenuItem.id == menu_item_id).first()
    if not menu_item:
        return
    recipes = db.query(RecipeItem).filter(RecipeItem.menu_item_id == menu_item.id).all()
    for rec in recipes:
        ing = db.query(Ingredient).filter(Ingredient.id == rec.ingredient_id).first()
        if not ing:
            continue
        restored = round(rec.quantity_needed * quantity, 3)
        ing.stock_qty = round(ing.stock_qty + restored, 3)
        ing.updated_at = datetime.utcnow()
        db.add(
            StockTransaction(
                ingredient_id=ing.id,
                tx_type="ORDER_RESTORE",
                delta_qty=restored,
                note=f"Hoàn kho {quantity}x {menu_item.name} ({reason})",
                created_by=actor_name,
            )
        )
        if ing.stock_qty >= rec.quantity_needed and not menu_item.is_available:
            menu_item.is_available = True


def adjust_ingredient_stock(
    db: Session,
    ing: Ingredient,
    delta_qty: float,
    tx_type: str,
    note: str,
    actor_name: str,
) -> Ingredient:
    new_qty = round(ing.stock_qty + delta_qty, 3)
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Số lượng tồn kho sau điều chỉnh không được âm.")
    ing.stock_qty = new_qty
    ing.updated_at = datetime.utcnow()
    db.add(
        StockTransaction(
            ingredient_id=ing.id,
            tx_type=tx_type,
            delta_qty=delta_qty,
            note=note or f"Điều chỉnh kho ({tx_type})",
            created_by=actor_name,
        )
    )
    # Sync availability for linked menu items
    linked_recipes = db.query(RecipeItem).filter(RecipeItem.ingredient_id == ing.id).all()
    for rec in linked_recipes:
        mi = db.query(MenuItem).filter(MenuItem.id == rec.menu_item_id).first()
        if mi and ing.stock_qty >= rec.quantity_needed and delta_qty > 0:
            mi.is_available = True
    return ing
