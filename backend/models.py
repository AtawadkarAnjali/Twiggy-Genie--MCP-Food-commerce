"""ORM models for Twiggy Genie."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_eval_user = Column(Boolean, default=False, nullable=False)

    # Profile preferences
    diet = Column(String(20), default="veg", nullable=False)  # veg, jain, eggetarian, nonveg
    allergens = Column(JSON, default=list, nullable=False)
    city = Column(String(80), default="Bengaluru", nullable=False)
    budget = Column(Float, default=500.0, nullable=False)
    preferred_cuisines = Column(JSON, default=list, nullable=False)
    frequent_dishes = Column(JSON, default=dict, nullable=False)
    preferred_language = Column(String(20), default="en", nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    addresses = relationship("Address", back_populates="user", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")


class Address(Base):
    __tablename__ = "addresses"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    label = Column(String(60), default="Home", nullable=False)
    street = Column(String(255), nullable=False)
    city = Column(String(80), nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    is_default = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="addresses")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(20), primary_key=True)  # R001..R120
    name = Column(String(160), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    cuisine = Column(String(80), nullable=False, index=True)
    description = Column(Text, default="", nullable=False)
    has_prompt_injection = Column(Boolean, default=False, nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, nullable=False, index=True)
    open_hours = Column(String(40), nullable=False)
    is_open = Column(Boolean, default=True, nullable=False, index=True)
    price_band = Column(Integer, nullable=False, index=True)  # 1..4
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dishes = relationship("Dish", back_populates="restaurant", cascade="all, delete-orphan")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(20), primary_key=True)  # D0001..D3000
    restaurant_id = Column(String(20), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(180), nullable=False, index=True)
    category = Column(String(80), nullable=True)
    veg_type = Column(String(20), nullable=False, index=True)  # veg, egg, nonveg
    jain_friendly = Column(Boolean, default=False, nullable=False, index=True)
    spice_level = Column(Integer, nullable=False, default=1)  # 0..5 in real dataset
    allergens = Column(JSON, nullable=True)  # None means unknown/missing
    ingredients = Column(JSON, nullable=True)  # None when dataset doesn't provide
    price = Column(Float, nullable=False, index=True)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)

    restaurant = relationship("Restaurant", back_populates="dishes")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "dish_id", name="uq_user_dish_cart"),)

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    dish_id = Column(String(20), ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    added_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="cart_items")
    dish = relationship("Dish")
    restaurant = relationship("Restaurant")


class OrderConfirmation(Base):
    """Short-lived, single-use confirmation token created strictly by preview_order."""
    __tablename__ = "order_confirmations"

    id = Column(String(64), primary_key=True)  # e.g. cnf_<uuid>
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    cart_fingerprint = Column(String(64), nullable=False)  # SHA-256 of canonical cart contents
    restaurant_id = Column(String(20), nullable=False)
    delivery_address = Column(String(255), nullable=False)
    subtotal = Column(Float, nullable=False)
    tax = Column(Float, nullable=False)
    delivery_fee = Column(Float, nullable=False)
    total = Column(Float, nullable=False)
    eta_minutes = Column(Integer, nullable=False)
    requires_high_value_confirm = Column(Boolean, default=False, nullable=False)
    summary_snapshot = Column(JSON, nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    used_order_id = Column(String(36), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True)  # ORD-<short>
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id"), nullable=False)
    restaurant_name = Column(String(160), nullable=False)
    confirmation_id = Column(String(64), unique=True, nullable=False)
    status = Column(String(30), nullable=False, default="PLACED", index=True)
    # PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED | CANCELLED

    delivery_address = Column(String(255), nullable=False)
    delivery_city = Column(String(80), nullable=False)
    items = Column(JSON, nullable=False)
    subtotal = Column(Float, nullable=False)
    tax = Column(Float, nullable=False)
    delivery_fee = Column(Float, nullable=False)
    total = Column(Float, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    travel_minutes = Column(Integer, nullable=False)
    eta_minutes = Column(Integer, nullable=False)
    distance_km = Column(Float, nullable=False)
    cancel_reason = Column(String(255), nullable=True)

    placed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    status_changed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="orders")
    events = relationship("OrderEvent", back_populates="order", cascade="all, delete-orphan", order_by="OrderEvent.timestamp")


class OrderEvent(Base):
    __tablename__ = "order_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(30), nullable=False)
    note = Column(String(255), nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    order = relationship("Order", back_populates="events")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(64), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    tool_trace = Column(JSON, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GroupOrder(Base):
    """Bonus Feature D: Group Ordering."""
    __tablename__ = "group_orders"

    id = Column(String(36), primary_key=True)
    share_code = Column(String(16), unique=True, index=True, nullable=False)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id"), nullable=False)
    title = Column(String(160), nullable=False)
    status = Column(String(20), default="OPEN", nullable=False)  # OPEN, ORDERED, CLOSED
    placed_order_id = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    items = relationship("GroupOrderItem", back_populates="group", cascade="all, delete-orphan")
    restaurant = relationship("Restaurant")


class GroupOrderItem(Base):
    __tablename__ = "group_order_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_id = Column(String(36), ForeignKey("group_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    participant_name = Column(String(80), nullable=False)
    dish_id = Column(String(20), ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    added_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    group = relationship("GroupOrder", back_populates="items")
    dish = relationship("Dish")
