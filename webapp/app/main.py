"""Main FastAPI Application for QuanLyQuanBiaHoi POS & Management Portal."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.database import SessionLocal, engine
from app.routers import admin_users, auth, billing, menu_inventory, orders, reports, tables_shifts
from app.seed import init_db_and_seed

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(APP_DIR, "static")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db = SessionLocal()
    try:
        init_db_and_seed(db, engine)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Bia Hơi Phố Cổ — Hệ thống Quản lý & Phục vụ Bàn (OOAD)",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(admin_users.router)
app.include_router(tables_shifts.router)
app.include_router(menu_inventory.router)
app.include_router(orders.router)
app.include_router(billing.router)
app.include_router(reports.router)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "system": "Bia Hoi Pho Co POS & RBAC Portal"}


@app.get("/")
def serve_spa():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))
