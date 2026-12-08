"""Pydantic schemas for Authentication, Users and RBAC."""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=3, max_length=128)


class RegisterCustomerRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=120)


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=3)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(default="123456", min_length=4, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=120)
    role: str = Field(..., pattern="^(OWNER|MANAGER|WAITER|KITCHEN_BAR|CASHIER|CUSTOMER)$")
    assigned_zone: str = Field(default="", max_length=80)
    must_change_password: bool = True


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = Field(default=None, pattern="^(OWNER|MANAGER|WAITER|KITCHEN_BAR|CASHIER|CUSTOMER)$")
    assigned_zone: Optional[str] = None
    is_active: Optional[bool] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
