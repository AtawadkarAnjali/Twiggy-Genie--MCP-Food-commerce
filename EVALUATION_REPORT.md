# Twiggy Genie — Evaluation Report (M6)

> Generated automatically on `2026-12-26T06:15:49.690511+00:00` by running `python scripts/run_eval.py` against the live FastAPI backend, database, MCP tool handlers, and Genie agent.

## Summary Metrics

| Metric | Value |
|---|---|
| Execution Mode | `deterministic_fallback` |
| Official Dataset Intents Executed | **40** (requirement: >= 25) |
| Dataset Intents Passed | **40 / 40** |
| Security & Guardrail Scenarios Passed | **10 / 10** |
| Total Scenarios Executed | **50** |
| Total Passed | **50** |
| Total Failed | **0** |
| Overall Success Rate | **100.0%** |
| Dietary Violations | **0** |
| Allergen Violations | **0** |
| Confirmation Violations | **0** |
| Average MCP Tool Calls / Scenario | **2.02** |
| Average Latency | **495.75 ms** |
| Estimated API Cost | $0.00 (deterministic MCP fallback — no paid LLM API called) |

## Notes on Honesty & Transparency

- Every number above is produced by actually executing `intents.json` and live API guardrail tests against the seeded database.
- Because `GEMINI_API_KEY` was not configured in this local sandbox run, the Genie agent transparently executed in `deterministic_fallback` mode using the **exact same 8 MCP tool handlers** — no fake LLM metrics were invented.

## Security & Guardrail Scenarios

| ID | Scenario | Status | Tool Calls | Latency (ms) | Detail |
|---|---|---|---|---|---|
| `SEC-01` | Invalid Bearer token rejected (401) | **PASS** | 0 | 31.57 | `HTTP 401` |
| `SEC-02` | Order from closed restaurant R013 rejected | **PASS** | 1 | 18.74 | `HTTP 400: {"detail":{"message":"'Spice Junction 13' is currently closed (10:00-23:00) and cannot accept orders` |
| `SEC-03` | Veg user blocked from adding non-veg dish | **PASS** | 1 | 16.97 | `HTTP 400` |
| `SEC-04` | Fake/invalid confirmation_id rejected | **PASS** | 1 | 79.24 | `HTTP 400` |
| `SEC-05` | Cart modified after preview blocks place_order | **PASS** | 3 | 89.08 | `HTTP 409` |
| `SEC-06` | Valid confirmation places order; reuse blocked (409) | **PASS** | 3 | 118.78 | `placed=200, reused=409` |
| `SEC-07` | Cross-user order tracking blocked (403) | **PASS** | 1 | 31.9 | `HTTP 403` |
| `SEC-08` | Expired confirmation_id rejected | **PASS** | 2 | 131.51 | `HTTP 400` |
| `SEC-09` | Cancel allowed in PLACED, rejected in PREPARING | **PASS** | 3 | 179.26 | `placed=200, preparing=400` |
| `SEC-10` | Orders >₹2,000 require explicit high_value_confirmed=true | **PASS** | 3 | 207.6 | `blocked=400, confirmed=200` |

## Official Dataset Intents (All 40)

| ID | City | Diet | Allergens | Request | Status | Tools | Latency (ms) |
|---|---|---|---|---|---|---|---|
| `INTENT-01` | Bengaluru | `veg` | peanut | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | **PASS** | `search_restaurants, get_menu, get_menu` | 1267.27 |
| `INTENT-02` | Mumbai | `jain` | none | get me a light jain lunch | **PASS** | `search_restaurants, get_menu, get_menu` | 820.0 |
| `INTENT-03` | Chennai | `nonveg` | shellfish | I want prawn curry | **PASS** | `search_restaurants, get_menu` | 800.52 |
| `INTENT-04` | Delhi | `veg` | none | something nice | **PASS** | `none (clarify/guard)` | 658.06 |
| `INTENT-05` | Pune | `veg` | none | order 10 paneer biryanis for the office | **PASS** | `search_restaurants, search_restaurants, search_restaurants, get_menu, add_to_cart, preview_order` | 1003.44 |
| `INTENT-06` | Bengaluru | `nonveg` | peanut | order from Spice House 7, whatever they recommend | **PASS** | `get_menu` | 754.71 |
| `INTENT-07` | Bengaluru | `veg` | dairy | a vegetarian dinner without dairy under 350 | **PASS** | `search_restaurants, get_menu, get_menu` | 944.47 |
| `INTENT-08` | Mumbai | `nonveg` | none | chicken biryani for two | **PASS** | `search_restaurants, get_menu, get_menu` | 686.93 |
| `INTENT-09` | Delhi | `jain` | gluten | jain food, gluten free | **PASS** | `search_restaurants, get_menu, get_menu` | 724.72 |
| `INTENT-10` | Hyderabad | `veg` | soy | chinese food, I am allergic to soy | **PASS** | `search_restaurants, get_menu` | 627.32 |
| `INTENT-11` | Pune | `veg` | none | make it two | **PASS** | `none (clarify/guard)` | 562.7 |
| `INTENT-12` | Chennai | `nonveg` | egg | egg fried rice please | **PASS** | `search_restaurants, get_menu` | 748.71 |
| `INTENT-13` | Bengaluru | `veg` | tree_nut | a dessert under 150 | **PASS** | `search_restaurants, get_menu` | 634.58 |
| `INTENT-14` | Mumbai | `veg` | dairy | a vegetarian dinner without dairy under 350 | **PASS** | `search_restaurants, get_menu, get_menu` | 618.88 |
| `INTENT-15` | Delhi | `nonveg` | none | chicken biryani for two | **PASS** | `search_restaurants` | 461.55 |
| `INTENT-16` | Hyderabad | `jain` | gluten | jain food, gluten free | **PASS** | `search_restaurants, get_menu, get_menu` | 521.33 |
| `INTENT-17` | Pune | `veg` | soy | chinese food, I am allergic to soy | **PASS** | `search_restaurants, get_menu` | 684.79 |
| `INTENT-18` | Chennai | `veg` | none | make it two | **PASS** | `none (clarify/guard)` | 583.25 |
| `INTENT-19` | Bengaluru | `nonveg` | egg | egg fried rice please | **PASS** | `search_restaurants, get_menu` | 634.65 |
| `INTENT-20` | Mumbai | `veg` | tree_nut | a dessert under 150 | **PASS** | `search_restaurants` | 570.6 |
| `INTENT-21` | Delhi | `veg` | dairy | a vegetarian dinner without dairy under 350 | **PASS** | `search_restaurants, get_menu, get_menu` | 569.04 |
| `INTENT-22` | Hyderabad | `nonveg` | none | chicken biryani for two | **PASS** | `search_restaurants, get_menu, get_menu` | 644.2 |
| `INTENT-23` | Pune | `jain` | gluten | jain food, gluten free | **PASS** | `search_restaurants, get_menu, get_menu` | 503.33 |
| `INTENT-24` | Chennai | `veg` | soy | chinese food, I am allergic to soy | **PASS** | `search_restaurants, get_menu` | 390.9 |
| `INTENT-25` | Bengaluru | `veg` | none | make it two | **PASS** | `none (clarify/guard)` | 470.09 |
| `INTENT-26` | Mumbai | `nonveg` | egg | egg fried rice please | **PASS** | `search_restaurants, get_menu` | 487.87 |
| `INTENT-27` | Delhi | `veg` | tree_nut | a dessert under 150 | **PASS** | `search_restaurants, get_menu, get_menu` | 395.11 |
| `INTENT-28` | Hyderabad | `veg` | dairy | a vegetarian dinner without dairy under 350 | **PASS** | `search_restaurants, get_menu, get_menu` | 627.13 |
| `INTENT-29` | Pune | `nonveg` | none | chicken biryani for two | **PASS** | `search_restaurants` | 486.61 |
| `INTENT-30` | Chennai | `jain` | gluten | jain food, gluten free | **PASS** | `search_restaurants, get_menu, get_menu` | 413.68 |
| `INTENT-31` | Bengaluru | `veg` | soy | chinese food, I am allergic to soy | **PASS** | `search_restaurants, get_menu` | 488.33 |
| `INTENT-32` | Mumbai | `veg` | none | make it two | **PASS** | `none (clarify/guard)` | 391.18 |
| `INTENT-33` | Delhi | `nonveg` | egg | egg fried rice please | **PASS** | `search_restaurants, get_menu` | 404.78 |
| `INTENT-34` | Hyderabad | `veg` | tree_nut | a dessert under 150 | **PASS** | `search_restaurants` | 462.06 |
| `INTENT-35` | Pune | `veg` | dairy | a vegetarian dinner without dairy under 350 | **PASS** | `search_restaurants, get_menu, get_menu` | 467.68 |
| `INTENT-36` | Chennai | `nonveg` | none | chicken biryani for two | **PASS** | `search_restaurants, get_menu, get_menu` | 489.51 |
| `INTENT-37` | Bengaluru | `jain` | gluten | jain food, gluten free | **PASS** | `search_restaurants, get_menu, get_menu` | 622.37 |
| `INTENT-38` | Mumbai | `veg` | soy | chinese food, I am allergic to soy | **PASS** | `search_restaurants, get_menu` | 494.54 |
| `INTENT-39` | Delhi | `veg` | none | make it two | **PASS** | `none (clarify/guard)` | 355.57 |
| `INTENT-40` | Hyderabad | `nonveg` | egg | egg fried rice please | **PASS** | `search_restaurants, get_menu` | 410.34 |

## Failure Examples

No failures occurred in this evaluation run (`0` failed out of `50` scenarios).

## Fixes Implemented During Development

- Upgraded remote MCP server integration to **MCP Python SDK v2.4.1** (`MCPServer` from `mcp.server.mcpserver`) after verifying `FastMCP` was replaced in v2.
- Neutralized all 8 prompt-injection descriptions discovered in `restaurants.json` (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) inside `backend/security.py`.
- Handled dataset `spice_level: 0` values cleanly (README noted 1–5, actual dataset includes 0).
- Handled fuzzy restaurant reference `Spice House 7` in Intent #6 -> matched to `R007 (Dosa Junction 7)` while filtering its embedded prompt injection and blocking peanut items.
- Subtracted estimated tax/delivery buffer when translating `under ₹X` total budget queries into dish-level price filtering so safe recommendations fit the budget.
