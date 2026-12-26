"""Bonus Feature D: Collaborative Group Ordering REST endpoints."""
from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Dish, GroupOrder, GroupOrderItem, Restaurant, User
from backend.schemas import GroupAddItemRequest, GroupCreateRequest
from backend.security import get_current_user
from backend.services import commerce

router = APIRouter(prefix="/api/groups", tags=["Group Orders (Bonus)"])


def _serialize_group(db: Session, g: GroupOrder) -> dict:
    rest = db.query(Restaurant).filter(Restaurant.id == g.restaurant_id).first()
    items_out = []
    subtotal = 0.0
    for it in g.items:
        dish = db.query(Dish).filter(Dish.id == it.dish_id).first()
        if not dish:
            continue
        line = round(float(dish.price) * it.quantity, 2)
        subtotal += line
        items_out.append({
            "id": it.id,
            "participant_name": it.participant_name,
            "dish_id": dish.id,
            "dish_name": dish.name,
            "veg_type": dish.veg_type,
            "quantity": it.quantity,
            "unit_price": round(float(dish.price), 2),
            "line_total": line,
        })
    return {
        "id": g.id,
        "share_code": g.share_code,
        "owner_id": g.owner_id,
        "title": g.title,
        "status": g.status,
        "placed_order_id": g.placed_order_id,
        "restaurant": {
            "id": rest.id,
            "name": rest.name,
            "city": rest.city,
            "cuisine": rest.cuisine,
            "is_open": bool(rest.is_open),
        } if rest else None,
        "items": items_out,
        "subtotal": round(subtotal, 2),
        "participant_count": len({i["participant_name"] for i in items_out}),
        "created_at": g.created_at.isoformat() if g.created_at else None,
    }


@router.get("")
def list_my_groups(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    groups = (
        db.query(GroupOrder)
        .filter(GroupOrder.owner_id == user.id)
        .order_by(GroupOrder.created_at.desc())
        .all()
    )
    return {"groups": [_serialize_group(db, g) for g in groups]}


@router.post("", status_code=201)
def create_group(
    payload: GroupCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rest = db.query(Restaurant).filter(Restaurant.id == payload.restaurant_id.upper()).first()
    if not rest:
        raise HTTPException(status_code=404, detail="Restaurant not found.")
    if not rest.is_open:
        raise HTTPException(status_code=400, detail="Cannot start a group order for a closed restaurant.")
    g = GroupOrder(
        id=str(uuid.uuid4()),
        share_code=secrets.token_hex(4).upper(),
        owner_id=user.id,
        restaurant_id=rest.id,
        title=payload.title.strip(),
        status="OPEN",
    )
    db.add(g)
    db.commit()
    db.refresh(g)
    return _serialize_group(db, g)


@router.get("/{share_code}")
def get_group(share_code: str, db: Session = Depends(get_db)):
    g = db.query(GroupOrder).filter(GroupOrder.share_code == share_code.strip().upper()).first()
    if not g:
        raise HTTPException(status_code=404, detail="Group order not found.")
    return _serialize_group(db, g)


@router.post("/{share_code}/items")
def add_group_item(
    share_code: str,
    payload: GroupAddItemRequest,
    db: Session = Depends(get_db),
):
    g = db.query(GroupOrder).filter(GroupOrder.share_code == share_code.strip().upper()).first()
    if not g:
        raise HTTPException(status_code=404, detail="Group order not found.")
    if g.status != "OPEN":
        raise HTTPException(status_code=400, detail="This group order is no longer open for additions.")
    dish = db.query(Dish).filter(Dish.id == payload.dish_id.strip().upper(), Dish.restaurant_id == g.restaurant_id).first()
    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found in the group's restaurant.")
    item = GroupOrderItem(
        group_id=g.id,
        participant_name=payload.participant_name.strip(),
        dish_id=dish.id,
        quantity=payload.quantity,
    )
    db.add(item)
    db.commit()
    db.refresh(g)
    return _serialize_group(db, g)


@router.post("/{share_code}/load-to-cart")
def load_group_into_owner_cart(
    share_code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Owner loads all group items into their personal cart so normal preview/confirmation applies."""
    g = db.query(GroupOrder).filter(GroupOrder.share_code == share_code.strip().upper()).first()
    if not g:
        raise HTTPException(status_code=404, detail="Group order not found.")
    if g.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the group owner can convert the group order to checkout.")
    if not g.items:
        raise HTTPException(status_code=400, detail="Group order has no items yet.")

    commerce.clear_cart(db, user)
    skipped = []
    for it in g.items:
        try:
            commerce.add_to_cart(db, user, it.dish_id, it.quantity)
        except commerce.CommerceError as exc:
            skipped.append({"dish_id": it.dish_id, "participant": it.participant_name, "reason": exc.message})
    cart = commerce.view_cart(db, user)
    return {"cart": cart, "skipped": skipped, "group_code": g.share_code}
