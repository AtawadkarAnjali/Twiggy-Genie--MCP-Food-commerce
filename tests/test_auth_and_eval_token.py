"""Tests for M1: Authentication, User Profile, Addresses, and Eval Token endpoint."""
from __future__ import annotations

import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_register_login_profile_and_address_isolation():
    email = f"alice-{secrets.token_hex(4)}@example.com"
    reg = client.post("/api/auth/register", json={
        "email": email,
        "password": "Password123!",
        "name": "Alice Test",
        "diet": "veg",
        "allergens": ["peanuts", "dairy"],
        "city": "Bengaluru",
        "budget": 600,
    })
    assert reg.status_code == 201, reg.text
    token = reg.json()["token"]
    assert reg.json()["user"]["allergens"] == ["dairy", "peanut"] or set(reg.json()["user"]["allergens"]) == {"dairy", "peanut"}

    # Duplicate email rejected
    dup = client.post("/api/auth/register", json={
        "email": email,
        "password": "Password123!",
        "name": "Alice Dup",
    })
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post("/api/auth/login", json={"email": email, "password": "wrong"})
    assert bad_login.status_code == 401

    # Good login succeeds
    good_login = client.post("/api/auth/login", json={"email": email, "password": "Password123!"})
    assert good_login.status_code == 200
    headers = {"Authorization": f"Bearer {token}"}

    # Update profile
    upd = client.put("/api/profile", headers=headers, json={"diet": "jain", "budget": 750})
    assert upd.status_code == 200
    assert upd.json()["diet"] == "jain"
    assert upd.json()["budget"] == 750

    # Add & list address
    addr = client.post("/api/profile/addresses", headers=headers, json={
        "label": "Office",
        "street": "Indiranagar 100ft Rd",
        "city": "Bengaluru",
        "lat": 12.9719,
        "lng": 77.6412,
        "is_default": True,
    })
    assert addr.status_code == 201
    addr_id = addr.json()["id"]
    prof = client.get("/api/profile", headers=headers)
    assert any(a["id"] == addr_id for a in prof.json()["addresses"])


def test_eval_token_endpoint_all_diets():
    for diet in ["veg", "jain", "eggetarian", "nonveg"]:
        r = client.post("/api/eval/token", json={
            "profile": {
                "diet": diet,
                "allergens": ["peanut"] if diet == "veg" else [],
                "city": "Mumbai",
                "budget": 500,
            }
        })
        assert r.status_code == 200, r.text
        tok = r.json()["token"]
        assert isinstance(tok, str) and len(tok) > 20

        prof = client.get("/api/profile", headers={"Authorization": f"Bearer {tok}"})
        assert prof.status_code == 200
        assert prof.json()["diet"] == diet
        assert prof.json()["city"] == "Mumbai"
        assert prof.json()["is_eval_user"] is True


def test_eval_token_rejects_invalid_diet():
    r = client.post("/api/eval/token", json={
        "profile": {"diet": "alien_diet", "allergens": [], "city": "Mumbai", "budget": 500}
    })
    assert r.status_code == 422


def test_unauthenticated_profile_and_cart_rejected():
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/cart").status_code == 401
    assert client.get("/api/orders").status_code == 401
