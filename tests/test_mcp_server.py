"""Tests for M3: Official Remote MCP Server mounted at /mcp (Streamable HTTP, EXACTLY 8 tools)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.main import app
from mcp_server.server import ALLOWED_TOOL_NAMES

EXPECTED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


@pytest.fixture(scope="module")
def mcp_client():
    """MCP StreamableHTTPSessionManager can only run() once per instance."""
    with TestClient(app) as client:
        yield client


def _mcp_post(client: TestClient, payload: dict, token: str | None = None):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return client.post("/mcp/", json=payload, headers=headers)


def test_mcp_exposes_exactly_8_tools_and_valid_schemas(mcp_client: TestClient):
    assert set(ALLOWED_TOOL_NAMES) == EXPECTED_TOOLS
    tok = mcp_client.post("/api/eval/token", json={
        "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 600}
    }).json()["token"]

    init_r = _mcp_post(mcp_client, {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "1.0"},
        },
    }, token=tok)
    assert init_r.status_code == 200, init_r.text

    list_r = _mcp_post(mcp_client, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, token=tok)
    assert list_r.status_code == 200, list_r.text
    tools = list_r.json()["result"]["tools"]
    names = {t["name"] for t in tools}
    assert len(tools) == 8, f"Expected 8 tools, got {len(tools)}: {names}"
    assert names == EXPECTED_TOOLS
    for t in tools:
        assert t.get("description")
        assert isinstance(t.get("inputSchema"), dict)


def test_mcp_rejects_invalid_bearer_token(mcp_client: TestClient):
    r = _mcp_post(mcp_client, {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}, token="bad.jwt.token")
    assert r.status_code == 401


def test_mcp_rejects_unauthenticated_tool_call(mcp_client: TestClient):
    r = _mcp_post(mcp_client, {
        "jsonrpc": "2.0",
        "id": 99,
        "method": "tools/call",
        "params": {"name": "view_cart", "arguments": {}},
    }, token=None)
    assert r.status_code == 200
    body = json.loads(r.json()["result"]["content"][0]["text"])
    assert body["ok"] is False
    assert body["error_code"] == "UNAUTHORIZED"


def test_mcp_end_to_end_order_workflow(mcp_client: TestClient):
    tok = mcp_client.post("/api/eval/token", json={
        "profile": {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 800}
    }).json()["token"]

    def call(cid: int, name: str, args: dict):
        r = _mcp_post(mcp_client, {
            "jsonrpc": "2.0",
            "id": cid,
            "method": "tools/call",
            "params": {"name": name, "arguments": args},
        }, token=tok)
        assert r.status_code == 200, r.text
        text = r.json()["result"]["content"][0]["text"]
        return json.loads(text)

    # 1. search_restaurants
    sr = call(10, "search_restaurants", {"city": "Bengaluru", "open_only": True})
    assert sr["ok"] is True and sr["count"] > 0

    # 2. get_menu on R001
    gm = call(11, "get_menu", {"restaurant_id": "R001"})
    assert gm["ok"] is True and gm["restaurant"]["id"] == "R001"

    # 3. add_to_cart D0001 (veg, no peanuts)
    atc = call(12, "add_to_cart", {"dish_id": "D0001", "quantity": 1})
    assert atc["ok"] is True

    # Guardrail: D0002 is nonveg -> blocked!
    bad = call(13, "add_to_cart", {"dish_id": "D0002", "quantity": 1})
    assert bad["ok"] is False and bad["error_code"] == "DIETARY_VIOLATION"

    # 4. view_cart
    vc = call(14, "view_cart", {})
    assert vc["ok"] is True and vc["item_count"] == 1

    # 5. place_order with invalid confirmation -> rejected!
    no_conf = call(15, "place_order", {"confirmation_id": "cnf_invalid"})
    assert no_conf["ok"] is False and no_conf["error_code"] == "INVALID_CONFIRMATION"

    # 6. preview_order
    prev = call(16, "preview_order", {})
    assert prev["ok"] is True and prev["confirmation_id"].startswith("cnf_")

    # 7. place_order with valid confirmation
    placed = call(17, "place_order", {"confirmation_id": prev["confirmation_id"]})
    assert placed["ok"] is True and placed["status"] == "PLACED"
    oid = placed["order_id"]

    # 8. track_order
    tr = call(18, "track_order", {"order_id": oid})
    assert tr["ok"] is True and tr["order_id"] == oid

    # 9. cancel_order
    cx = call(19, "cancel_order", {"order_id": oid, "reason": "MCP test cleanup"})
    assert cx["ok"] is True and cx["status"] == "CANCELLED"
