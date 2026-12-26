# Engineering Failure Log & Fixes

Real issues encountered while building and verifying Twiggy Genie, and how each was fixed:

1. **Windows `python` stub Access Denied**
   - *Symptom*: Calling bare `python` failed with `Access is denied` due to `C:\Windows\System32\python` stub.
   - *Fix*: Located and invoked the real interpreter directly (`C:\Users\BC\AppData\Local\Programs\Python\Python312\python.exe`).

2. **PowerShell `Expand-Archive` Progress Buffer Error**
   - *Symptom*: `Expand-Archive` failed with `Win32 internal error "Access is denied"` from `Write-Progress`.
   - *Fix*: Used `[System.IO.Compression.ZipFile]::ExtractToDirectory()` cleanly.

3. **MCP Python SDK v2 Breaking Change (`FastMCP` → `MCPServer`)**
   - *Symptom*: `from mcp.server.fastmcp import FastMCP` raised `ModuleNotFoundError` because `mcp 2.4.1` was installed.
   - *Fix*: Migrated `mcp_server/server.py` to `from mcp.server.mcpserver import MCPServer, Context` with `TransportSecuritySettings` and `stateless_http=True`.

4. **MCP `StreamableHTTPSessionManager.run()` Single-Use Constraint in Tests**
   - *Symptom*: Entering `with TestClient(app)` per test raised `RuntimeError: .run() can only be called once per instance`.
   - *Fix*: Updated `tests/test_mcp_server.py` to use a module-scoped `mcp_client` pytest fixture.

5. **Eval Runner Caught Negated Allergen Trigger (46/50 → 50/50)**
   - *Symptom*: Intents #1 (`"no peanuts"`), #21, and #28 (`"without dairy under 350"`) triggered the allergen *refusal* branch without forwarding `max_price`, returning dishes above budget.
   - *Fix*: Stripped negated exclusion phrases (`no X`, `without X`, `allergic to X`, `X-free`) before scanning for positive requests for restricted foods, and forwarded `max_price` to safe alternative queries.

6. **Eval Runner Caught Bulk Query Specificity (`INTENT-05`)**
   - *Symptom*: `"order 10 paneer biryanis for the office"` in Pune returned no exact `"paneer biryani"` match and skipped the ₹2,000 confirmation alert.
   - *Fix*: Added progressive fallback search terms (`"paneer biryani"` → `"biryani"` → `"paneer"`) in `agent/genie.py`, ensuring high-value orders always preview and request explicit >₹2,000 confirmation.

7. **SQLAlchemy 2.0 `Subquery` Warning**
   - *Symptom*: `Restaurant.id.in_(dish_rids)` emitted `SAWarning` when passing `.subquery()`.
   - *Fix*: Switched to explicit `select(Dish.restaurant_id).where(...).distinct()`.

8. **Alembic `KeyError: 'qualname'`**
   - *Symptom*: `alembic revision --autogenerate` failed because `[logger_*]` sections in `alembic.ini` lacked `qualname`.
   - *Fix*: Added `qualname` entries to `alembic.ini`.
