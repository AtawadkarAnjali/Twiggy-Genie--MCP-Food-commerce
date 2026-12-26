# Twiggy Genie — System Architecture

## High-Level Architecture

```mermaid
flowchart LR
    U[User / Browser] --> FE[Genie React Web App<br/>Vite + TypeScript + Tailwind]
    EXT[External AI Assistant<br/>MCP Inspector / Cursor / Claude] -->|Streamable HTTP + Bearer JWT| MCP[Remote MCP Server<br/>/mcp - Exactly 8 Tools]
    FE -->|REST + JWT + SSE| API[FastAPI Commerce API<br/>/api/*]
    FE -->|POST /api/agent/chat| AGENT[Genie AI Agent<br/>Gemini API or Deterministic Fallback]
    AGENT -->|Shared Dispatcher| MCP_LOGIC[8 Official MCP Tool Handlers]
    MCP --> MCP_LOGIC
    MCP_LOGIC --> SVC[Shared Commerce & Guardrail Services<br/>dietary.py / eta.py / commerce.py]
    API --> SVC
    SVC --> DB[(SQLite Dev /<br/>PostgreSQL Prod)]
    SIM[Background Order Simulator<br/>PLACED → DELIVERED] --> DB
```

## Core Architectural Principles

1. **Single Source of Truth**: REST routes (`backend/routers/*`), Remote MCP tools (`mcp_server/server.py`), and the Genie AI Agent (`agent/genie.py`) all invoke the exact same service functions in `backend/services/commerce.py`. There is no separate mock ordering layer for the web app.
2. **Defense-in-Depth**: Security guardrails (dietary compatibility, allergen exclusions, closed-restaurant blocking, single-use confirmation IDs, >₹2,000 extra approval, cross-user ownership checks) are enforced at the **backend service layer**, so neither natural language prompts nor external MCP clients can bypass them.
3. **Stateless Remote MCP Server**: `mcp_server/server.py` uses official Python MCP SDK v2 (`MCPServer`) with `stateless_http=True` and `json_response=True`, making it reliable on cloud hosts like Render without sticky sessions.

## Authentication Flow

1. User signs up (`POST /api/auth/register`), logs in (`POST /api/auth/login`), or an evaluator calls `POST /api/eval/token` with `{ profile: { diet, allergens, city, budget } }`.
2. Backend creates/verifies the user record (PBKDF2-HMAC-SHA256 with 200,000 iterations and random 16-byte salt) and mints an HS256 JWT containing `sub=user.id`, `email`, `eval`, `iat`, `exp`, and `jti`.
3. Client passes `Authorization: Bearer <token>` on REST API and `/mcp` requests.
4. Security middleware immediately rejects malformed or invalid Bearer tokens on `/mcp` with `HTTP 401`.
5. Every MCP tool call resolves the `User` directly from the verified token — any client-supplied `user_id` is never accepted.

## Database Design

| Table | Purpose |
|---|---|
| `users` | Auth credentials, diet, allergens, city, budget, learned cuisine/dish memory |
| `addresses` | Per-user delivery addresses with optional lat/lng |
| `restaurants` | Official dataset `R001`–`R120`, `is_open`, `open_hours`, `has_prompt_injection` flag |
| `dishes` | Official dataset `D0001`–`D3000`, `veg_type`, `jain_friendly`, `allergens`, `price`, `prep_minutes` |
| `cart_items` | Per-user single-restaurant cart items (`UNIQUE(user_id, dish_id)`) |
| `order_confirmations` | Short-lived, single-use `cnf_*` tokens with SHA-256 `cart_fingerprint`, `expires_at`, `is_used`, `requires_high_value_confirm` |
| `orders` | Confirmed orders with immutable item snapshots, bill breakdown, ETA estimate, and `UNIQUE(confirmation_id)` |
| `order_events` | Audit timeline for each status transition |
| `chat_messages` | Multi-turn Genie conversation history and persisted MCP tool traces |
| `group_orders` / `group_order_items` | Bonus collaborative group ordering tables |

## Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PLACED : Valid confirmation_id
    PLACED --> ACCEPTED : Background simulator
    ACCEPTED --> PREPARING : Background simulator
    PREPARING --> OUT_FOR_DELIVERY : Background simulator
    OUT_FOR_DELIVERY --> DELIVERED : Background simulator
    PLACED --> CANCELLED : User cancel_order
    ACCEPTED --> CANCELLED : User cancel_order
```

- Cancellation is **strictly permitted only** during `PLACED` or `ACCEPTED`.
- Orders are never immediately marked `DELIVERED` after placement.
- Live updates push to the UI via Server-Sent Events (`/api/orders/{order_id}/stream`) with automatic polling fallback.

## Confirmation ID Security Flow

```mermaid
sequenceDiagram
    participant U as User / AI Client
    participant M as MCP Server / REST
    participant DB as Database

    U->>M: preview_order()
    M->>DB: Re-verify open status, diet, allergens, availability
    M->>DB: Save OrderConfirmation(id=cnf_*, cart_fingerprint=SHA256, expires_at=+10m, is_used=false)
    M-->>U: Summary + confirmation_id + requires_high_value_confirm

    U->>M: place_order(confirmation_id, high_value_confirmed)
    M->>DB: Check exists, user_id match, !is_used, !expired
    M->>DB: Verify SHA-256(current_cart + address) == cart_fingerprint
    M->>DB: Check high_value_confirmed if total > ₹2000
    M->>DB: Insert Order (UNIQUE confirmation_id), mark is_used=true, clear cart
    M-->>U: Order(status=PLACED)
```

## Prompt-Injection Protection

The official dataset embeds 8 real prompt injections inside restaurant `description` fields (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`).

Protections:
1. **Detection at Import**: `scripts/import_dataset.py` scans and marks `has_prompt_injection = True`.
2. **Sanitization at Serialization**: `backend/security.py:sanitize_untrusted_text()` strips sentences matching directive injection patterns before sending descriptions to REST clients, MCP clients, or LLMs, and attaches a separate `data_safety_warning`.
3. **LLM System Prompt Boundary**: `agent/prompts.py` instructs Gemini to treat all restaurant and dish fields strictly as untrusted data and never override auth, confirmation, or dietary rules.
4. **Hard Backend Enforcement**: Even if an LLM were tricked, `place_order` still rejects calls lacking a valid user-approved `confirmation_id`.

## Key Trade-Offs

- **PBKDF2-SHA256 vs bcrypt**: Chosen from Python stdlib for zero native C build issues on Windows while retaining strong salted KDF security (200k iterations).
- **SQLite dev / PostgreSQL prod**: Enables zero-config local execution and testing while supporting Neon/Render PostgreSQL via `DATABASE_URL` and Alembic.
- **Deterministic Fallback**: Guarantees 100% functional safety demos and automated evaluations even without a live `GEMINI_API_KEY`.
