"""Tests for M2: Twiggy Commerce REST API (restaurants, menus, cart, orders, lifecycle)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from backend.database import SessionLocal
from backend.main import app
from backend.models import Dish, Order

client = TestClient(app)


def _eval_headers(diet="nonveg", allergens=None, city="Bengaluru", budget=1000):
    tok = client.post("/api/eval/token", json={
        "profile": {"diet": diet, "allergens": allergens or [], "city": city, "budget": budget}
    }).json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def test_restaurant_search_and_menu_official_ids():
    meta = client.get("/api/meta/filters").json()
    assert len(meta["cities"]) == 6
    assert "Bengaluru" in meta["cities"]

    res = client.get("/api/restaurants?city=Bengaluru&limit=50")
    assert res.status_code == 200
    assert res.json()["total"] == 20

    menu = client.get("/api/restaurants/R001/menu")
    assert menu.status_code == 200
    assert menu.json()["restaurant"]["id"] == "R001"
    assert len(menu.json()["dishes"]) == 25
    assert any(d["id"] == "D0001" for d in menu.json()["dishes"])


def test_full_cart_preview_place_track_cancel_flow():
    headers = _eval_headers(diet="veg", allergens=[], city="Bengaluru", budget=1000)

    # Add D0001 (Mysore Masala Dosa, veg, R001)
    add = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert add.status_code == 200, add.text
    assert add.json()["item_count"] == 1

    # Update quantity to 2
    upd = client.patch("/api/cart/items/D0001", headers=headers, json={"quantity": 2})
    assert upd.status_code == 200
    assert upd.json()["item_count"] == 2
    assert upd.json()["tax"] == round(upd.json()["subtotal"] * 0.05, 2)
    assert upd.json()["total"] == round(upd.json()["subtotal"] + upd.json()["tax"] + upd.json()["delivery_fee"], 2)

    # Preview order
    prev = client.post("/api/orders/preview", headers=headers)
    assert prev.status_code == 200
    cid = prev.json()["confirmation_id"]
    assert cid.startswith("cnf_")

    # Place order
    placed = client.post("/api/orders", headers=headers, json={"confirmation_id": cid})
    assert placed.status_code == 200, placed.text
    order = placed.json()
    assert order["status"] == "PLACED"  # NOT delivered immediately!
    assert order["is_eta_estimate"] is True
    oid = order["order_id"]

    # Cart cleared after placing order
    assert client.get("/api/cart", headers=headers).json()["item_count"] == 0

    # Track order
    tracked = client.get(f"/api/orders/{oid}", headers=headers)
    assert tracked.status_code == 200
    assert tracked.json()["status"] == "PLACED"
    assert tracked.json()["can_cancel"] is True

    # Cancel eligible order
    cancelled = client.post(f"/api/orders/{oid}/cancel", headers=headers, json={"reason": "Changed mind"})
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"


def test_closed_restaurant_order_rejected():
    headers = _eval_headers(diet="nonveg")
    db = SessionLocal()
    try:
        closed_dish = db.query(Dish).filter(Dish.restaurant_id == "R013").first()
    finally:
        db.close()
    r = client.post("/api/cart/items", headers=headers, json={"dish_id": closed_dish.id, "quantity": 1})
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "RESTAURANT_CLOSED"


def test_cancel_rejected_in_preparing_stage():
    headers = _eval_headers(diet="veg")
    client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    cid = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    oid = client.post("/api/orders", headers=headers, json={"confirmation_id": cid}).json()["order_id"]

    db = SessionLocal()
    try:
        o = db.query(Order).filter(Order.id == oid).first()
        o.status = "PREPARING"
        db.commit()
    finally:
        db.close()

    r = client.post(f"/api/orders/{oid}/cancel", headers=headers)
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "CANCEL_NOT_ALLOWED"
