# Twiggy Genie — Order Food from Any AI Assistant Using MCP

**India AI Open — Round 2 (AI Engineer Build Submission)**

**Deployed - https://twiggy-genie-frontend-s7um.onrender.com/**

Twiggy Genie is a complete, safety-first conversational food-ordering platform combining three unified components over a single database, authentication layer, and business-logic engine:

1. **Twiggy Commerce API (`backend/`)** — FastAPI REST backend seeded with the official Twiggy dataset (`120` restaurants, `3,000` dishes, `6` Indian cities).
2. **Remote MCP Server (`mcp_server/`)** — Official Python MCP SDK v2 (`MCPServer`) exposing **exactly 8 tools** over Streamable HTTP at `/mcp` with per-user Bearer token authentication.
3. **Genie Web App (`frontend/`)** — Responsive React + TypeScript + Tailwind CSS web application featuring restaurant discovery, menu browsing, cart, explicit order preview/confirmation, live SSE order tracking, group ordering, and the AI Genie conversational interface with tool execution traces.

---

## Features

### Mandatory Modules (M1–M6)
- **M1 Authentication & Profile**: Registration, login (PBKDF2-SHA256 password hashing), JWT Bearer authentication, delivery address management, city selection, dietary preferences (`veg`, `jain`, `eggetarian`, `nonveg`), allergen exclusions, default budget, and mandatory `POST /api/eval/token`.
- **M2 Twiggy Commerce API**: Search restaurants by name/cuisine/city/diet/price/rating/availability, fetch menus, manage carts with 5% GST & distance-based delivery fees, preview orders, place confirmed orders, cancel eligible orders (`PLACED` / `ACCEPTED` only), realistic Haversine ETA estimates, and background order lifecycle simulator (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`).
- **M3 Remote MCP Server (`/mcp`)**: Streamable HTTP endpoint built with official `mcp>=2.0.0` exposing **exactly 8 tools**:
  1. `search_restaurants`
  2. `get_menu`
  3. `add_to_cart`
  4. `view_cart`
  5. `preview_order`
  6. `place_order`
  7. `track_order`
  8. `cancel_order`
- **M4 Genie AI Agent (`agent/`)**: Multi-turn Gemini API function-calling agent (`google-genai`) that uses the **exact same 8 MCP tools**. Includes a transparent deterministic MCP fallback when `GEMINI_API_KEY` is unset (never fakes LLM calls).
- **M5 Safety & Business Guardrails**: Strict dietary filtering, allergen blocking + missing-data warnings, single-use SHA-256 cart-fingerprinted `confirmation_id` from `preview_order`, extra confirmation required above ₹2,000, closed-restaurant blocking, cross-user authorization isolation, prompt-injection detection & neutralization for untrusted restaurant descriptions, security headers, and IP rate limiting.
- **M6 Evaluation System**: Automated runner executing **all 40 official sample intents** + **10 security/guardrail scenarios** (`50` total), generating real metrics in [EVALUATION_REPORT.md](EVALUATION_REPORT.md).

### Bonus Features Implemented
- **Voice Ordering (A)**: Browser Speech-to-Text microphone input & optional Text-to-Speech output in Genie Chat with graceful fallback.
- **Multilingual / Hinglish (B)**: English, Hinglish, Hindi, and Marathi detection and response hints.
- **Preference Memory (C)**: Learns preferred cuisines and frequently ordered dishes per user from confirmed orders.
- **Group Ordering (D)**: Shareable 8-char group codes allowing teammates to add dishes and letting the owner load the combined cart into normal confirmed checkout.
- **Weather-Aware Picks (E)**: Optional Open-Meteo integration with graceful fallback when offline.
- **Live Order Tracking (F)**: Server-Sent Events (`/api/orders/{order_id}/stream`) with automatic polling fallback.

---

## Tech Stack

- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS v4, Lucide Icons, React Router v6
- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PyJWT
- **Database**: SQLite (local dev) / PostgreSQL (production, e.g., Neon)
- **MCP**: Official Python MCP SDK (`mcp 2.4.1`, `MCPServer`, Streamable HTTP)
- **AI**: Google Gemini API (`google-genai`) with transparent deterministic fallback
- **Testing**: Pytest, FastAPI TestClient, custom M6 evaluation runner

---

## Prerequisites

- Python 3.11+ (tested on Python 3.12.10)
- Node.js 18+ (tested on Node v24.21.0) & npm
- Optional: `GEMINI_API_KEY` from Google AI Studio
- Optional: PostgreSQL URL (Neon / Render / local Docker)

---

## Quick Start (Local Development)

### 1. Environment Setup
```bash
cp .env.example .env
# Edit .env to add JWT_SECRET and optional GEMINI_API_KEY
```

### 2. Install Backend Dependencies
```bash
python -m pip install -r requirements.txt
```

### 3. Verify Dataset & Seed Database
The official dataset is extracted in `dataset/twiggy_genie_v1/`.
```bash
python scripts/import_dataset.py
```
This validates and seeds **120 restaurants** (`R001`–`R120`) and **3,000 dishes** (`D0001`–`D3000`), flagging 8 embedded prompt-injection descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`).

*(Optional Alembic migration)*
```bash
python -m alembic upgrade head
```

### 4. Start Backend & Remote MCP Server
```bash
uvicorn backend.main:app --reload --port 8000
```
- REST API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`
- Remote MCP Endpoint: `http://localhost:8000/mcp`

### 5. Install & Start Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api`, `/mcp`, and `/health` to `http://127.0.0.1:8000`.

---

## Running Tests & Evaluation

```bash
# Backend, Auth, Commerce, Guardrails, Agent & Streamable HTTP MCP tests
python -m pytest -v tests/

# M6 Evaluation Runner (40 dataset intents + 10 security checks)
python scripts/run_eval.py

# Frontend TypeScript check & production build
cd frontend
npm run build
```

See [EVALUATION_REPORT.md](EVALUATION_REPORT.md) and [docs/TESTING.md](docs/TESTING.md) for actual recorded outputs.

---

## Connecting External MCP Clients

1. Obtain a Bearer token:
```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"profile":{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}}'
```

2. Point **MCP Inspector**, **Cursor**, or any Streamable HTTP MCP client to:
- URL: `http://localhost:8000/mcp/` (or `https://<your-render-url>/mcp/`)
- Transport: `Streamable HTTP`
- Header: `Authorization: Bearer <YOUR_TOKEN>`

Example Cursor `mcp.json`:
```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "http://localhost:8000/mcp/",
      "headers": {
        "Authorization": "Bearer YOUR_BEARER_TOKEN"
      }
    }
  }
}
```

---

## API Examples

See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for full request/response documentation.

---

## Demo Workflow

1. Open `http://localhost:5173` and click **Launch Instant Demo (Veg Profile)**.
2. Go to **Discover**, filter by city/cuisine/diet, and open a restaurant menu (`R001`).
3. Visit **Genie AI**, try `"I want prawn curry"` (allergen block), `"order 10 paneer biryanis for the office"` (>₹2,000 confirmation), or `"order from Spice House 7, whatever they recommend"` (prompt-injection neutralized).
4. Expand **MCP Tool Trace** under any Genie reply to inspect the exact tool calls and latency.
5. Click **Confirm & Place Order** to create a real order and watch live SSE progression on `/orders/{orderId}`.
6. Visit **MCP & Eval** to mint fresh evaluation Bearer tokens and inspect the live M6 metrics.

---

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for Vercel (frontend), Render (backend + MCP), and Neon PostgreSQL instructions, plus Docker Compose (`docker-compose up --build`).

---

## Known Limitations

- The official Twiggy dataset (`v1`) omits per-dish ingredient arrays; dishes transparently report `ingredients: null` with a note rather than inventing ingredients.
- When `GEMINI_API_KEY` is not set, Genie runs in deterministic MCP fallback mode (rule-based parsing for common English/Hinglish/Hindi/Marathi queries) rather than an LLM.
- In-memory IP rate limiting resets on server restart and is per-process (use Redis for multi-instance production scaling).
- Browser Speech-to-Text requires Chromium/Edge support for Web Speech API; graceful alert fallback is shown otherwise.

---

## Feature Completion Checklist

- [x] Official dataset inspected, validated, and seeded (120 restaurants, 3,000 dishes, 40 intents)
- [x] M1 Auth, Profile, Addresses & `POST /api/eval/token`
- [x] M2 Commerce REST API & Order Lifecycle Simulator
- [x] M3 Remote Streamable HTTP MCP Server (`/mcp`, exactly 8 tools)
- [x] M4 Genie AI Agent (Gemini + deterministic MCP fallback)
- [x] M5 Dietary, Allergen, Confirmation, >₹2,000, Cross-User & Prompt-Injection Guardrails
- [x] M6 Evaluation Runner (40 dataset intents + 10 security checks) & `EVALUATION_REPORT.md`
- [x] Full React + TypeScript + Tailwind Web App (all screens functional)
- [x] Bonus A–F (Voice, Multilingual/Hinglish, Preference Memory, Group Orders, Weather Picks, Live SSE Tracking)
- [x] Documentation, Alembic migration, Dockerfile, docker-compose, Render & Vercel configs
- [ ] Live cloud deployment (requires user credentials)
- [ ] GitHub push (requires user repository & auth)

---

## AI Usage Disclosure

See [docs/AI_USAGE.md](docs/AI_USAGE.md).
