"""Authentication, Registration, Profile and RBAC endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    ROLE_LABELS,
    ROLE_PERMISSIONS,
    create_access_token,
    get_authenticated_user,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterCustomerRequest,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/auth", tags=["Auth & RBAC"])


def _serialize_user(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "full_name": u.full_name,
        "phone": u.phone,
        "email": u.email,
        "role": u.role,
        "role_label": ROLE_LABELS.get(u.role, u.role),
        "assigned_zone": u.assigned_zone,
        "is_active": u.is_active,
        "must_change_password": u.must_change_password,
        "permissions": ROLE_PERMISSIONS.get(u.role, []),
    }


@router.get("/demo-accounts")
def get_demo_accounts():
    return {
        "accounts": [
            {"username": "chuquan", "role": "OWNER", "role_label": "Chủ quán", "desc": "Toàn quyền, RBAC, tài chính, kho"},
            {"username": "quanly", "role": "MANAGER", "role_label": "Quản lý", "desc": "Điều phối ca, thực đơn, duyệt hủy & sự cố"},
            {"username": "phucvu1", "role": "WAITER", "role_label": "Nhân viên phục vụ", "desc": "Nhận bàn, gọi món, trả món, chăm sóc bàn"},
            {"username": "bepquay", "role": "KITCHEN_BAR", "role_label": "Nhân viên bếp / quầy bia", "desc": "KDS Bếp/Quầy, chế biến, báo hết món"},
            {"username": "thungan", "role": "CASHIER", "role_label": "Thu ngân", "desc": "Chốt hóa đơn, VietQR, tiền mặt, in PDF"},
            {"username": "khachhang", "role": "CUSTOMER", "role_label": "Khách hàng", "desc": "Đặt bàn, QR gọi món, gọi hỗ trợ, hóa đơn"},
        ],
        "default_password_hint": "123456",
    }


@router.get("/rbac-matrix")
def get_rbac_matrix(_user: User = Depends(get_current_user)):
    return {
        "roles": [{"role": k, "label": v, "permissions": ROLE_PERMISSIONS.get(k, [])} for k, v in ROLE_LABELS.items()]
    }


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tên đăng nhập hoặc mật khẩu không chính xác.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa. Vui lòng liên hệ Chủ quán.",
        )
    token = create_access_token(user.id, user.username, user.role)
    log_audit(db, user, "LOGIN", "User", user.id, f"Đăng nhập vai trò {user.role}")
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/register", status_code=201)
def register_customer(payload: RegisterCustomerRequest, db: Session = Depends(get_db)):
    uname = payload.username.strip().lower()
    if db.query(User).filter(User.username == uname).first():
        raise HTTPException(status_code=400, detail="Tên đăng nhập đã tồn tại.")
    user = User(
        username=uname,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        role="CUSTOMER",
        is_active=True,
        must_change_password=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.username, user.role)
    log_audit(db, user, "REGISTER_CUSTOMER", "User", user.id, f"Đăng ký khách hàng {uname}")
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_authenticated_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng.")
    current_user.password_hash = hash_password(payload.new_password)
    current_user.must_change_password = False
    log_audit(db, current_user, "CHANGE_PASSWORD", "User", current_user.id, "Đổi mật khẩu thành công")
    db.commit()
    return {"message": "Đổi mật khẩu thành công.", "user": _serialize_user(current_user)}


@router.get("/me")
def get_me(current_user: User = Depends(get_authenticated_user)):
    return _serialize_user(current_user)


@router.patch("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.email is not None:
        current_user.email = payload.email.strip()
    log_audit(db, current_user, "UPDATE_PROFILE", "User", current_user.id, "Cập nhật thông tin cá nhân")
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)
