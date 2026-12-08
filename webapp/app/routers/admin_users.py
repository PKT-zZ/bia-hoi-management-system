"""Owner User Management, RBAC Administration & Audit Logs."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ROLE_LABELS, hash_password, require_roles
from app.models.user import AuditLog, User
from app.routers.auth import _serialize_user
from app.schemas.auth import UserCreateRequest, UserUpdateRequest
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/users", tags=["Users & RBAC Admin"])


@router.get("")
def list_users(
    role: str | None = None,
    _actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(User.id.asc()).all()
    return {"users": [_serialize_user(u) for u in users]}


@router.post("", status_code=201)
def create_user(
    payload: UserCreateRequest,
    actor: User = Depends(require_roles(["OWNER"])),
    db: Session = Depends(get_db),
):
    uname = payload.username.strip().lower()
    if db.query(User).filter(User.username == uname).first():
        raise HTTPException(status_code=400, detail="Tên đăng nhập đã tồn tại trong hệ thống.")
    u = User(
        username=uname,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        role=payload.role,
        assigned_zone=payload.assigned_zone.strip(),
        is_active=True,
        must_change_password=payload.must_change_password,
    )
    db.add(u)
    db.flush()
    log_audit(db, actor, "USER_CREATE", "User", u.id, f"Tạo tài khoản {u.username} ({ROLE_LABELS.get(u.role)})")
    db.commit()
    db.refresh(u)
    return _serialize_user(u)


@router.patch("/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    actor: User = Depends(require_roles(["OWNER"])),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản.")
    if payload.is_active is False and u.id == actor.id:
        raise HTTPException(status_code=400, detail="Không thể tự khóa tài khoản đang đăng nhập.")
    if payload.full_name is not None:
        u.full_name = payload.full_name.strip()
    if payload.phone is not None:
        u.phone = payload.phone.strip()
    if payload.email is not None:
        u.email = payload.email.strip()
    if payload.role is not None:
        u.role = payload.role
    if payload.assigned_zone is not None:
        u.assigned_zone = payload.assigned_zone.strip()
    if payload.is_active is not None:
        u.is_active = payload.is_active

    log_audit(db, actor, "USER_UPDATE", "User", u.id, f"Cập nhật {u.username}: role={u.role}, active={u.is_active}")
    db.commit()
    db.refresh(u)
    return _serialize_user(u)


@router.post("/{user_id}/reset-password")
def reset_password(
    user_id: int,
    actor: User = Depends(require_roles(["OWNER"])),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản.")
    u.password_hash = hash_password("123456")
    u.must_change_password = True
    log_audit(db, actor, "USER_RESET_PW", "User", u.id, f"Đặt lại mật khẩu mặc định cho {u.username}")
    db.commit()
    return {"message": f"Đã đặt lại mật khẩu mặc định '123456' cho {u.username} (bắt buộc đổi khi đăng nhập)."}


@router.get("/audit-logs/list")
def list_audit_logs(
    limit: int = 80,
    _actor: User = Depends(require_roles(["OWNER", "MANAGER"])),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 200)).all()
    return {
        "logs": [
            {
                "id": l.id,
                "actor_name": l.actor_name,
                "actor_role": l.actor_role,
                "action": l.action,
                "target_type": l.target_type,
                "target_id": l.target_id,
                "detail": l.detail,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }
