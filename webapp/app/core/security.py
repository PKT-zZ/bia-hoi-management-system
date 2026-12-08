"""
Authentication & Role-Based Access Control (RBAC) for 6 roles:
OWNER, MANAGER, WAITER, KITCHEN_BAR, CASHIER, CUSTOMER.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Iterable, Optional

from fastapi import Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import SECRET_KEY, TOKEN_EXPIRE_HOURS
from app.core.database import get_db


ROLE_LABELS = {
    "OWNER": "Chủ quán",
    "MANAGER": "Quản lý",
    "WAITER": "Nhân viên phục vụ",
    "KITCHEN_BAR": "Nhân viên bếp / quầy bia",
    "CASHIER": "Thu ngân",
    "CUSTOMER": "Khách hàng",
}

# Explicit RBAC Permission Matrix (used for both API documentation & Owner matrix screen)
ROLE_PERMISSIONS = {
    "OWNER": [
        "users:manage", "rbac:view", "reports:financial", "inventory:manage",
        "menu:manage", "promotions:manage", "tables:manage", "shifts:manage",
        "orders:override_cancel", "issues:resolve", "audit:view",
    ],
    "MANAGER": [
        "reports:operational", "inventory:manage", "menu:manage", "promotions:manage",
        "tables:manage", "shifts:manage", "orders:override_cancel", "issues:resolve",
        "reservations:manage",
    ],
    "WAITER": [
        "shifts:checkin", "shifts:handover", "tables:seat", "tables:clean",
        "orders:create", "orders:add_items", "orders:serve", "orders:cancel_ordered",
        "calls:handle", "issues:report", "billing:request",
    ],
    "KITCHEN_BAR": [
        "kds:view", "kds:update_status", "kds:report_out_of_stock",
        "inventory:view", "menu:toggle_available",
    ],
    "CASHIER": [
        "shifts:checkin", "shifts:handover", "billing:view", "billing:apply_promo",
        "billing:pay", "billing:pdf", "tables:finish_service",
    ],
    "CUSTOMER": [
        "menu:view", "reservations:create_own", "orders:self_order",
        "calls:create_own", "billing:request_own", "billing:history_own", "issues:report",
    ],
}


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256$120000${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        alg, iter_s, salt, hex_digest = stored_hash.split("$", 3)
        if alg != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iter_s))
        return hmac.compare_digest(digest.hex(), hex_digest)
    except Exception:
        return False


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64_decode(txt: str) -> bytes:
    pad = "=" * ((4 - len(txt) % 4) % 4)
    return base64.urlsafe_b64decode(txt + pad)


def create_access_token(user_id: int, username: str, role: str) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "iat": now,
        "exp": now + TOKEN_EXPIRE_HOURS * 3600,
    }
    h_b64 = _b64_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64_encode(sig)}"


def decode_access_token(token: str) -> dict:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token structure")
        h_b64, p_b64, s_b64 = parts
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        expected_sig = hmac.new(SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64_encode(expected_sig), s_b64):
            raise ValueError("Invalid token signature")
        payload = json.loads(_b64_decode(p_b64))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Phiên đăng nhập không hợp lệ hoặc đã hết hạn ({exc}).",
        )


def _extract_token(request: Request, token_q: Optional[str] = Query(default=None, alias="token")) -> str:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    if token_q:
        return token_q.strip()
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Vui lòng đăng nhập để truy cập chức năng này.",
    )


def get_authenticated_user(
    request: Request,
    token_q: Optional[str] = Query(default=None, alias="token"),
    db: Session = Depends(get_db),
):
    from app.models.user import User

    token = _extract_token(request, token_q)
    payload = decode_access_token(token)
    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tài khoản không tồn tại.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản của bạn đang bị khóa. Vui lòng liên hệ Chủ quán.")
    return user


def get_current_user(user=Depends(get_authenticated_user)):
    if user.must_change_password:
        raise HTTPException(status_code=403, detail="Vui lòng đổi mật khẩu trước khi sử dụng hệ thống.")
    return user


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _dependency(current_user=Depends(get_current_user)):
        if current_user.role not in allowed:
            role_vn = ROLE_LABELS.get(current_user.role, current_user.role)
            allowed_vn = ", ".join(ROLE_LABELS.get(r, r) for r in sorted(allowed))
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Vai trò '{role_vn}' không có quyền thực hiện thao tác này (Yêu cầu: {allowed_vn}).",
            )
        return current_user

    return _dependency
