"""Pydantic v2 schemas for user-related requests and responses."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserBase(BaseModel):
    """Base fields shared across user schemas."""

    name: str = Field(..., min_length=2, max_length=100, description="Full name of the user")
    email: EmailStr = Field(..., description="Unique email address")


class UserCreate(UserBase):
    """Payload for registering a new user."""

    password: str = Field(..., min_length=8, max_length=100, description="Plain-text password (will be hashed)")


class UserLogin(BaseModel):
    """Payload for authenticating an existing user."""

    email: EmailStr = Field(..., description="Registered email address")
    password: str = Field(..., description="Plain-text password")


class UserResponse(UserBase):
    """Public representation of a user (returned by the API)."""

    id: int
    role: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    """Payload for updating the current user's profile."""

    name: str | None = Field(None, min_length=2, max_length=100, description="Updated name")
    email: EmailStr | None = Field(None, description="Updated email address")


class RoleUpdate(BaseModel):
    """Payload for changing a user's role (admin only)."""

    role: str = Field(..., description="New role: viewer, analyst, or admin")

    @field_validator("role")
    @classmethod
    def role_must_be_valid(cls, v: str) -> str:
        allowed = {"viewer", "analyst", "admin"}
        if v not in allowed:
            raise ValueError("Role must be viewer, analyst, or admin")
        return v


class StatusUpdate(BaseModel):
    """Payload for activating / deactivating a user (admin only)."""

    is_active: bool = Field(..., description="Set to false to deactivate the user")


class TokenResponse(BaseModel):
    """JWT token returned after successful login."""

    access_token: str = Field(..., description="Signed JWT access token")
    token_type: str = "bearer"
