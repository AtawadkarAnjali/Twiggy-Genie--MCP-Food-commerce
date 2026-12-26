"""Pydantic request and response schemas for REST API and MCP integration."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator

from backend.services.dietary import normalize_allergens, normalize_diet


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    name: str = Field(..., min_length=1, max_length=120)
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    budget: float = Field(default=500.0, ge=50, le=50000)
    preferred_language: str = "en"

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        s = v.strip().lower()
        if "@" not in s or "." not in s.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return s

    @field_validator("diet")
    @classmethod
    def check_diet(cls, v: str) -> str:
        return normalize_diet(v)

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, v: list[str]) -> list[str]:
        return normalize_allergens(v)


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        return v.strip().lower()


class EvalProfileInput(BaseModel):
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Mumbai"
    budget: float = Field(default=500.0, ge=1, le=100000)

    @field_validator("diet")
    @classmethod
    def check_diet(cls, v: str) -> str:
        return normalize_diet(v)

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, v: list[str]) -> list[str]:
        return normalize_allergens(v)


class EvalTokenRequest(BaseModel):
    profile: EvalProfileInput


class EvalTokenResponse(BaseModel):
    token: str


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    diet: str | None = None
    allergens: list[str] | None = None
    city: str | None = None
    budget: float | None = Field(default=None, ge=50, le=50000)
    preferred_cuisines: list[str] | None = None
    preferred_language: str | None = None

    @field_validator("diet")
    @classmethod
    def check_diet(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return normalize_diet(v)

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return normalize_allergens(v)


class AddressCreateRequest(BaseModel):
    label: str = Field(default="Home", min_length=1, max_length=60)
    street: str = Field(..., min_length=3, max_length=255)
    city: str = Field(..., min_length=2, max_length=80)
    lat: float | None = None
    lng: float | None = None
    is_default: bool = False


class AddToCartRequest(BaseModel):
    dish_id: str = Field(..., min_length=1, max_length=20)
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=50)


class PreviewOrderRequest(BaseModel):
    delivery_address: str | None = None


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=4, max_length=64)
    high_value_confirmed: bool = False


class CancelOrderRequest(BaseModel):
    reason: str = Field(default="Cancelled by user", max_length=255)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="default", max_length=64)
    high_value_confirmed: bool = False
    confirmation_id: str | None = None
    language: str | None = None


class GroupCreateRequest(BaseModel):
    restaurant_id: str
    title: str = Field(..., min_length=2, max_length=160)


class GroupAddItemRequest(BaseModel):
    participant_name: str = Field(..., min_length=1, max_length=80)
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class UserProfileResponse(BaseModel):
    id: str
    email: str
    name: str
    diet: str
    allergens: list[str]
    city: str
    budget: float
    preferred_cuisines: list[str] = Field(default_factory=list)
    frequent_dishes: dict[str, int] = Field(default_factory=dict)
    preferred_language: str = "en"
    is_eval_user: bool = False
    created_at: datetime | None = None


class ToolCallTrace(BaseModel):
    tool: str
    arguments: dict[str, Any]
    result_summary: str
    status: str  # ok, error, blocked
    latency_ms: float
