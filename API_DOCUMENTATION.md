# Twiggy Genie — API Documentation

Base URL (local): `http://localhost:8000`
Interactive OpenAPI Docs: `http://localhost:8000/docs`
Remote MCP Endpoint: `http://localhost:8000/mcp/` (Streamable HTTP)

---

## Authentication

All protected endpoints require the HTTP header:
```http
Authorization: Bearer <jwt_token>
```

### `POST /api/auth/register`
Create a new user account with dietary and allergen preferences.
```json
{
  "email": "priya@example.com",
  "password": "StrongPassword123",
  "name": "Priya Sharma",
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```
Response `201`: `{ "token": "...", "user": { ... } }`

### `POST /api/auth/login`
```json
{ "email": "priya@example.com", "password": "StrongPassword123" }
```
Response `200`: `{ "token": "...", "user": { ... } }`

### `POST /api/eval/token` (Mandatory Evaluation Endpoint)
Creates a fresh evaluation user with the supplied profile and returns a Bearer token usable on both REST and `/mcp`.
```json
{
  "profile": {
    "diet": "veg",
    "allergens": [],
    "city": "Mumbai",
    "budget": 500
  }
}
```
Supported `diet` values: `veg`, `jain`, `eggetarian`, `nonveg`.
Response `200`: `{ "token": "eyJ..." }`

### `GET /api/profile` / `PUT /api/profile`
Fetch or update the authenticated user's profile, preferences, preferred language, and addresses.

### `POST /api/profile/addresses` / `DELETE /api/profile/addresses/{address_id}`
Manage delivery addresses for the authenticated user.

---

## Restaurants & Menus

- `GET /api/meta/filters` — Available cities, cuisines, diets, allergens.
- `GET /api/restaurants` — Query params: `query`, `city`, `cuisine`, `diet`, `veg_only`, `max_price`, `price_band`, `min_rating`, `open_only`, `allergens`, `limit`, `offset`.
- `GET /api/restaurants/{restaurant_id}` — Single restaurant details (`R001`–`R120`).
- `GET /api/restaurants/{restaurant_id}/menu` — Query params: `query`, `category`, `diet`, `max_price`, `min_spice`, `max_spice`, `allergens`, `only_safe`.
- `GET /api/dishes/search` — Cross-restaurant dish discovery.

---

## Cart (Auth Required)

- `GET /api/cart` — Returns items, subtotal, 5% GST tax, distance-based delivery fee, total, ETA estimate, and warnings.
- `POST /api/cart/items` — `{ "dish_id": "D0001", "quantity": 1 }`. Enforces open restaurant, availability, dietary, allergen, and single-restaurant cart rules.
- `PATCH /api/cart/items/{dish_id}` — `{ "quantity": 2 }` (`0` removes item).
- `DELETE /api/cart/items/{dish_id}` — Remove single item.
- `DELETE /api/cart` — Clear cart.

---

## Orders (Auth Required)

- `POST /api/orders/preview` — Optional `{ "delivery_address": "..." }`. Returns full summary + single-use `confirmation_id` (`cnf_*`) and `requires_high_value_confirm`.
- `POST /api/orders` — `{ "confirmation_id": "cnf_...", "high_value_confirmed": false }`. Strictly rejects invalid, missing, expired, reused, cross-user, or cart-modified confirmations, and totals > ₹2,000 unless `high_value_confirmed: true`.
- `GET /api/orders` — Authenticated user's order history.
- `GET /api/orders/{order_id}` — Track status, timeline, and estimated remaining ETA.
- `POST /api/orders/{order_id}/cancel` — `{ "reason": "..." }`. Allowed only in `PLACED` or `ACCEPTED`.
- `GET /api/orders/{order_id}/stream?token=<jwt>` — SSE live status stream.

---

## Genie AI Agent & Bonus Endpoints

- `GET /api/agent/status` — Transparently reports `gemini` vs `deterministic_fallback` mode.
- `POST /api/agent/chat` — `{ "message": "...", "session_id": "default", "language": "en" }`.
- `GET /api/agent/history` / `DELETE /api/agent/history` — Conversation history.
- `GET /api/weather?city=Bengaluru` — Optional Open-Meteo weather food suggestions.
- `GET /api/eval/summary` — Latest M6 evaluation JSON metrics.
- `POST /api/groups`, `GET /api/groups/{share_code}`, `POST /api/groups/{share_code}/items`, `POST /api/groups/{share_code}/load-to-cart`.

---

## Error Responses

Errors return structured HTTP status codes (`400`, `401`, `403`, `404`, `409`, `422`, `429`):
```json
{
  "detail": {
    "message": "Dietary restriction blocked adding 'Chettinad Chicken'...",
    "code": "DIETARY_VIOLATION"
  }
}
```
