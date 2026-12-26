# Testing Guide & Recorded Verification

## Test Suites

1. **`tests/test_auth_and_eval_token.py`** — Registration, duplicate check, login, profile updates, addresses, `POST /api/eval/token` across all 4 diets, invalid diet rejection, 401 enforcement.
2. **`tests/test_commerce_api.py`** — Metadata, official ID preservation (`R001`/`D0001`), cart CRUD, GST & total math, preview/place/track/cancel flow, closed restaurant rejection (`R013`), late cancellation rejection (`PREPARING`).
3. **`tests/test_mcp_server.py`** — Real Streamable HTTP MCP protocol handshake (`initialize`, `tools/list`, `tools/call`) verifying **exactly 8 tools**, valid JSON input schemas, 401 on invalid Bearer token, and full end-to-end order workflow with dietary blocking.
4. **`tests/test_guardrails_and_security.py`** — Missing veg/allergen safety, real prompt-injection neutralization (`R007`, `R023`), peanut allergen blocking (`D0010`), confirmation replay/expiry/cart-modification/cross-user rejection, >₹2,000 extra confirmation enforcement.
5. **`tests/test_agent_and_eval.py`** — Transparent agent status, allergen refusal + alternatives, clarifying question on vague input, secret-extraction refusal, and injection-resistant ordering.

## Commands

```bash
python -m pytest -v tests/
python scripts/run_eval.py
cd frontend && npm run build
```

## Recorded Results

- **Pytest**: `19 passed in 14.95s` across all 5 test files (`test_auth_and_eval_token.py`, `test_commerce_api.py`, `test_mcp_server.py`, `test_guardrails_and_security.py`, `test_agent_and_eval.py`).
- **M6 Eval**: `50/50` passed (`100.0%`), `0` dietary violations, `0` allergen violations, `0` confirmation violations, avg MCP tool calls `2.02`, avg latency `524.25 ms` (deterministic fallback mode).
- **Frontend Build**: `tsc -b && vite build` passed with zero errors (`dist/assets/index-DB0GJoBi.js 272.49 kB | gzip: 77.99 kB`).
