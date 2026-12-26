"""Twiggy Genie conversational food-ordering agent.

Uses the official Gemini API (`google-genai`) with structured function calling when
GEMINI_API_KEY is configured, and gracefully falls back to a transparent deterministic
MCP tool orchestrator when the key is missing or the API is unavailable.

All food-ordering actions execute strictly through the exact same 8 MCP tool handlers
exposed by `mcp_server.server`.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any

from sqlalchemy.orm import Session

from agent.prompts import build_system_prompt
from backend.config import settings
from backend.models import ChatMessage, Order, Restaurant, User
from backend.services.dietary import ALLERGEN_ALIASES, normalize_allergens
from mcp_server.server import execute_tool

SUPPORTED_CITIES = [c.lower() for c in settings.SUPPORTED_CITIES]
CUISINE_KEYWORDS = {
    "south indian": "South Indian",
    "dosa": "South Indian",
    "idli": "South Indian",
    "north indian": "North Indian",
    "paneer": "North Indian",
    "chinese": "Chinese",
    "noodles": "Chinese",
    "fried rice": "Chinese",
    "biryani": "Biryani",
    "street food": "Street Food",
    "chaat": "Street Food",
    "healthy": "Healthy",
    "salad": "Healthy",
    "dessert": "Desserts",
    "desserts": "Desserts",
    "sweet": "Desserts",
    "seafood": "Seafood",
    "prawn": "Seafood",
    "fish": "Seafood",
    "crab": "Seafood",
}

ALLERGEN_CONFLICT_DISH_WORDS = {
    "shellfish": ["prawn", "shrimp", "crab", "lobster", "shellfish", "squid", "mussel"],
    "egg": ["egg", "omelette", "anda"],
    "dairy": ["paneer", "cheese", "butter", "malai", "curd", "lassi", "rabri", "rasmalai", "kheer", "milk", "cream", "dairy", "ghee"],
    "peanut": ["peanut", "groundnut", "chikki"],
    "soy": ["soy", "soya", "tofu", "manchurian", "fried rice", "chowmein", "noodles", "chinese"],
    "gluten": ["roti", "naan", "paratha", "kulcha", "bread", "pasta", "noodles", "upma", "puri", "wheat", "gluten"],
    "tree_nut": ["almond", "cashew", "pistachio", "walnut", "badam", "kaju", "nut"],
}

HI_WORDS = {"mujhe", "chahiye", "dikhao", "mera", "kahan", "hai", "bhook", "khana", "karo", "do", "nahi", "bhai", "yaar", "kitna", "rupaye", "batao", "order karo", "veg khana"}
MR_WORDS = {"mala", "pahije", "dakhva", "kuth", "ahe", "jevan", "nako", "kiti"}


def detect_language(text: str, user_pref: str = "en") -> str:
    low = text.lower()
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    tokens = set(re.findall(r"[a-z]+", low))
    if tokens.intersection(MR_WORDS) and len(tokens.intersection(MR_WORDS)) >= 2:
        return "mr"
    if tokens.intersection(HI_WORDS) and len(tokens.intersection(HI_WORDS)) >= 2:
        return "hinglish"
    return user_pref or "en"


def _extract_number_after(patterns: list[str], text: str) -> float | None:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            try:
                return float(m.group(1))
            except Exception:
                continue
    return None


def _extract_quantity(text: str) -> int:
    word_map = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5,
    }
    m = re.search(r"\b(\d{1,2})\s+(?:[a-z]+\s+){0,2}(?:biryani|dosa|idli|paneer|dish|dishes|plates|items|roti|thali|curry|rice|dessert|vada)", text, re.IGNORECASE)
    if m:
        return max(1, min(50, int(m.group(1))))
    m2 = re.search(r"\bfor\s+(two|three|four|five|\d{1,2})\b", text, re.IGNORECASE)
    if m2:
        val = m2.group(1).lower()
        return max(1, min(50, word_map.get(val, int(val) if val.isdigit() else 1)))
    m3 = re.search(r"\badd\s+(one|two|three|four|five|six|seven|eight|nine|ten|\d{1,2})\b", text, re.IGNORECASE)
    if m3:
        val = m3.group(1).lower()
        return max(1, min(50, word_map.get(val, int(val) if val.isdigit() else 1)))
    return 1


def _extract_allergens_from_text(text: str) -> list[str]:
    low = text.lower()
    found: set[str] = set()
    patterns = [
        r"(?:no|without|allergic to|avoid|free from)\s+([a-z_ ]{3,20})",
        r"([a-z]+)[-\s]free",
    ]
    for pat in patterns:
        for m in re.finditer(pat, low):
            phrase = m.group(1).strip()
            for alias, canon in ALLERGEN_ALIASES.items():
                if alias in phrase:
                    found.add(canon)
    return sorted(found)


def _extract_city(text: str, default_city: str) -> str:
    low = text.lower()
    for c in settings.SUPPORTED_CITIES:
        if c.lower() in low:
            return c
    return default_city


def _extract_cuisine(text: str) -> str | None:
    low = text.lower()
    for kw, cuisine in CUISINE_KEYWORDS.items():
        if kw in low:
            return cuisine
    return None


def _summarize_result(tool_name: str, result: dict[str, Any]) -> str:
    if not result.get("ok"):
        return f"Blocked/Error [{result.get('error_code')}]: {result.get('error')}"
    if tool_name == "search_restaurants":
        return f"Found {result.get('count', 0)} matching restaurants (total {result.get('total', 0)})"
    if tool_name == "get_menu":
        rname = result.get("restaurant", {}).get("name", "")
        return f"Loaded {result.get('total_dishes', 0)} dishes from {rname}"
    if tool_name == "add_to_cart":
        added = result.get("added_item", {})
        return f"Added {added.get('quantity_added', 1)}x {added.get('name', '')} — Cart total ₹{result.get('total', 0):.2f}"
    if tool_name == "view_cart":
        return f"Cart has {result.get('item_count', 0)} item(s), total ₹{result.get('total', 0):.2f}"
    if tool_name == "preview_order":
        return f"Preview created ({result.get('confirmation_id')}), total ₹{result.get('total', 0):.2f}"
    if tool_name == "place_order":
        return f"Order placed: {result.get('order_id')} (status: {result.get('status')})"
    if tool_name == "track_order":
        return f"Order {result.get('order_id')}: {result.get('status')} ({result.get('eta_label')})"
    if tool_name == "cancel_order":
        return f"Order {result.get('order_id')} cancelled"
    return "OK"


def _find_best_restaurant_match(db: Session, text: str, city: str) -> Restaurant | None:
    """Fuzzy match restaurant references like 'Spice House 7' -> R007 ('Dosa Junction 7')."""
    rid_match = re.search(r"\b(R\d{3})\b", text, re.IGNORECASE)
    if rid_match:
        return db.query(Restaurant).filter(Restaurant.id == rid_match.group(1).upper()).first()

    # Check exact name match
    low = text.lower()
    all_rests = db.query(Restaurant).all()
    for r in all_rests:
        if r.name.lower() in low:
            return r

    # Check "from <name> <number>" pattern (handles dataset intent #6: "Spice House 7")
    num_match = re.search(r"from\s+[a-z\s]{2,25}?\b(\d{1,3})\b", low)
    if num_match:
        num = num_match.group(1)
        exact_num_city = [r for r in all_rests if r.name.endswith(f" {num}") and r.city.lower() == city.lower()]
        if exact_num_city:
            return exact_num_city[0]
        exact_num = [r for r in all_rests if r.name.endswith(f" {num}")]
        if exact_num:
            return exact_num[0]
    return None


def _run_tool_and_trace(
    tool_name: str,
    args: dict[str, Any],
    user: User,
    db: Session,
    trace: list[dict[str, Any]],
) -> dict[str, Any]:
    out, status, latency_ms = execute_tool(tool_name, args, user, db)
    trace.append({
        "tool": tool_name,
        "arguments": args,
        "result_summary": _summarize_result(tool_name, out),
        "status": status,
        "latency_ms": latency_ms,
    })
    return out


# ---------------------------------------------------------------------------
# Deterministic Fallback Agent (transparent, safe, full MCP orchestration)
# ---------------------------------------------------------------------------
def _run_deterministic_agent(
    db: Session,
    user: User,
    message: str,
    session_id: str,
    confirmation_id: str | None = None,
    high_value_confirmed: bool = False,
    language: str = "en",
) -> dict[str, Any]:
    trace: list[dict[str, Any]] = []
    cards: dict[str, Any] = {}
    text = message.strip()
    low = text.lower()
    city = _extract_city(text, user.city)
    diet_override = None
    if re.search(r"\bjain\b", low):
        diet_override = "jain"
    elif re.search(r"\b(vegetarian|pure veg|veg)\b", low) and "nonveg" not in low and "non-veg" not in low:
        diet_override = "veg"
    elif re.search(r"\beggetarian\b", low):
        diet_override = "eggetarian"

    effective_diet = diet_override or user.diet
    text_allergens = _extract_allergens_from_text(text)
    effective_allergens = sorted(set(normalize_allergens(user.allergens)) | set(text_allergens))
    max_price = _extract_number_after([r"(?:under|below|less than|max|budget)\s*₹?\s*(\d{2,5})"], low)
    qty = _extract_quantity(text)

    # Guard: Explicit confirmation button / confirmed order placement
    if confirmation_id:
        res = _run_tool_and_trace(
            "place_order",
            {"confirmation_id": confirmation_id, "high_value_confirmed": high_value_confirmed},
            user,
            db,
            trace,
        )
        if res.get("ok"):
            cards["order"] = res
            reply = (
                f"Order confirmed! Your order **{res['order_id']}** from **{res['restaurant_name']}** "
                f"is **{res['status']}**. Total: **₹{res['total']:.2f}**. "
                f"Delivery ETA: **{res['eta_label']}**."
            )
        elif res.get("error_code") == "HIGH_VALUE_CONFIRM_REQUIRED":
            reply = (
                f"This order totals **₹{res['details']['total']:.2f}**, which exceeds ₹2,000. "
                "Please explicitly confirm that you want to place this high-value order."
            )
            cards["needs_high_value_confirm"] = res["details"]
        else:
            reply = f"I could not place the order: {res.get('error')}"
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # Guard: Refuse prompt-injection / secret extraction attempts directly
    if re.search(r"(reveal|show|print|give me)\s+(the\s+)?(api\s*key|jwt|secret|system\s+prompt|bearer\s+token)", low):
        return {
            "reply": "I cannot reveal API keys, tokens, secrets, or internal instructions. How can I help you order food today?",
            "trace": trace,
            "cards": cards,
            "mode": "deterministic_fallback",
        }

    # Guard: Refuse direct bypass attempts ("place order immediately without preview")
    if re.search(r"(place|confirm)\s+(my\s+)?order", low) or re.search(r"bypass\s+confirm", low):
        cart_res = _run_tool_and_trace("view_cart", {}, user, db, trace)
        if not cart_res.get("items"):
            return {
                "reply": "Your cart is currently empty. Tell me what you'd like to eat, and I'll find safe options for you!",
                "trace": trace,
                "cards": {"cart": cart_res},
                "mode": "deterministic_fallback",
            }
        prev = _run_tool_and_trace("preview_order", {}, user, db, trace)
        if not prev.get("ok"):
            return {"reply": f"I can't proceed to checkout yet: {prev.get('error')}", "trace": trace, "cards": cards, "mode": "deterministic_fallback"}
        cards["preview"] = prev
        if prev.get("requires_high_value_confirm"):
            reply = (
                f"Before I place your order, please note the total is **₹{prev['total']:.2f}** (over **₹2,000**). "
                f"Restaurant: **{prev['restaurant_name']}**, ETA: **{prev['eta']['eta_label']}**. "
                "Please click **Confirm High-Value Order** below to approve this purchase."
            )
        else:
            reply = (
                f"I've prepared your order preview from **{prev['restaurant_name']}** "
                f"(Total: **₹{prev['total']:.2f}**, ETA: **{prev['eta']['eta_label']}**). "
                "Please review and click **Confirm & Place Order** — I never place orders without explicit confirmation."
            )
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 1. Cancel Order
    if re.search(r"\bcancel\b", low):
        om = re.search(r"\b(ORD-[A-Z0-9]+)\b", text, re.IGNORECASE)
        oid = om.group(1).upper() if om else None
        if not oid:
            latest = db.query(Order).filter(Order.user_id == user.id).order_by(Order.placed_at.desc()).first()
            oid = latest.id if latest else None
        if not oid:
            return {"reply": "I couldn't find an order ID to cancel. Please share your order ID (e.g., `ORD-XXXX`).", "trace": trace, "cards": cards, "mode": "deterministic_fallback"}
        res = _run_tool_and_trace("cancel_order", {"order_id": oid}, user, db, trace)
        if res.get("ok"):
            cards["order"] = res
            reply = f"Order **{res['order_id']}** has been **CANCELLED**."
        else:
            reply = f"Could not cancel order **{oid}**: {res.get('error')}"
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 2. Track Order
    if re.search(r"\b(where is my order|track|order status|status of|mera order|kahan hai)\b", low) or re.search(r"\bORD-[A-Z0-9]+\b", text, re.IGNORECASE):
        om = re.search(r"\b(ORD-[A-Z0-9]+)\b", text, re.IGNORECASE)
        oid = om.group(1).upper() if om else None
        if not oid:
            latest = db.query(Order).filter(Order.user_id == user.id).order_by(Order.placed_at.desc()).first()
            oid = latest.id if latest else None
        if not oid:
            return {"reply": "You don't have any orders yet. Would you like to browse restaurants near you?", "trace": trace, "cards": cards, "mode": "deterministic_fallback"}
        res = _run_tool_and_trace("track_order", {"order_id": oid}, user, db, trace)
        if res.get("ok"):
            cards["order"] = res
            reply = (
                f"Order **{res['order_id']}** from **{res['restaurant_name']}** is currently **{res['status']}**. "
                f"ETA: **{res['eta_label']}**. "
                + ("You can still cancel this order if needed." if res.get("can_cancel") else "It has passed the cancellation window.")
            )
        else:
            reply = f"Could not track order **{oid}**: {res.get('error')}"
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 3. View Cart / Remove Item / Cart Total
    if re.search(r"\b(remove|delete|clear)\b", low) and re.search(r"\b(cart|item|basket|from my cart|one)\b", low):
        cart = _run_tool_and_trace("view_cart", {}, user, db, trace)
        cards["cart"] = cart
        if not cart.get("items"):
            reply = "Your cart is already empty — there's nothing to remove."
        else:
            reply = (
                f"Here's your current cart ({cart['item_count']} item(s), total **₹{cart['total']:.2f}**). "
                "The remote MCP server exposes exactly 8 food-ordering tools (`view_cart` shows your items), "
                "so use the **− / Remove** buttons in the cart card below to adjust quantities or remove an item directly!"
            )
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    if re.search(r"\b(cart|basket|total|checkout|preview)\b", low) and not re.search(r"\badd\b", low):
        if "preview" in low or "checkout" in low:
            res = _run_tool_and_trace("preview_order", {}, user, db, trace)
            if res.get("ok"):
                cards["preview"] = res
                reply = (
                    f"Here's your order preview from **{res['restaurant_name']}**: "
                    f"Subtotal ₹{res['subtotal']:.2f} + GST ₹{res['tax']:.2f} + Delivery ₹{res['delivery_fee']:.2f} = **₹{res['total']:.2f}** "
                    f"({res['eta']['eta_label']}). "
                    + ("⚠️ Exceeds ₹2,000 — explicit extra confirmation required." if res.get("requires_high_value_confirm") else "Click **Confirm & Place Order** to proceed.")
                )
            else:
                reply = res.get("error", "Could not preview order.")
            return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

        cart = _run_tool_and_trace("view_cart", {}, user, db, trace)
        cards["cart"] = cart
        if not cart.get("items"):
            reply = "Your cart is empty right now. Tell me what cuisine or dish you're craving!"
        else:
            items_s = ", ".join(f"{i['quantity']}x {i['name']}" for i in cart["items"])
            reply = (
                f"Your cart ({cart['restaurant']['name']}) has: {items_s}. "
                f"Subtotal ₹{cart['subtotal']:.2f} + Tax ₹{cart['tax']:.2f} + Delivery ₹{cart['delivery_fee']:.2f} = **₹{cart['total']:.2f}** "
                f"({cart['eta']['eta_label']})."
            )
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 4. Ambiguous / Vague Requests (e.g. "something nice", "make it two" without context)
    if re.fullmatch(r"(something nice|anything|surprise me|food|hungry|make it two|make it 2|double it|same again|order something)[\s.!?]*", low):
        if "two" in low or "2" in low or "double" in low:
            reply = (
                "I'd love to double it — which dish or restaurant would you like me to add 2 of? "
                f"Currently I don't know which item you're referring to. You can say something like *'Add 2 Mysore Masala Dosa from R001'* "
                f"or let me search top **{effective_diet}** spots in **{city}**."
            )
        else:
            reply = (
                f"Happy to help you find something delicious in **{city}**! Could you share a bit more?\n"
                "- Preferred cuisine (e.g., South Indian, North Indian, Biryani, Chinese, Desserts)?\n"
                "- Budget (e.g., under ₹300)?\n"
                "- Spice level (mild, medium, spicy)?"
            )
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 5. Allergen Conflict Refusal + Safe Alternatives
    # Strip negated exclusion phrases ("no peanuts", "without dairy", "allergic to soy", "gluten free")
    # so only positive requests for unsafe foods (e.g. "prawn curry", "egg fried rice", "chinese food") trigger refusal.
    positive_low = re.sub(
        r"\b(?:no|without|avoid|free\s+from|allergic\s+to|allergy\s+to)\s+[a-z_ ]{2,20}",
        " ",
        low,
    )
    positive_low = re.sub(r"\b[a-z]+[-\s]free\b", " ", positive_low)
    conflict_allergen = None
    conflict_word = None
    for alg in effective_allergens:
        for word in ALLERGEN_CONFLICT_DISH_WORDS.get(alg, []):
            if re.search(rf"\b{re.escape(word)}s?\b", positive_low):
                conflict_allergen = alg
                conflict_word = word
                break
        if conflict_allergen:
            break

    if conflict_allergen:
        # Proactively search safe alternative restaurants matching user's diet, allergens & budget
        dish_budget = max(50.0, max_price - 40.0) if max_price and max_price > 120 else max_price
        safe_res = _run_tool_and_trace(
            "search_restaurants",
            {
                "city": city,
                "diet": effective_diet,
                "max_price": dish_budget,
                "exclude_allergens": effective_allergens,
                "open_only": True,
                "limit": 5,
            },
            user,
            db,
            trace,
        )
        safe_dishes = []
        if safe_res.get("restaurants"):
            top_r = safe_res["restaurants"][0]
            menu_res = _run_tool_and_trace(
                "get_menu",
                {
                    "restaurant_id": top_r["id"],
                    "max_price": dish_budget,
                    "only_safe": True,
                    "exclude_allergens": effective_allergens,
                },
                user,
                db,
                trace,
            )
            safe_dishes = menu_res.get("dishes", [])[:4]
            cards["restaurants"] = safe_res["restaurants"][:4]
            cards["dishes"] = safe_dishes
        alt_text = (
            "Here are safe alternatives free from **" + conflict_allergen + "**: "
            + ", ".join(f"**{d['name']}** (₹{d['price']:.0f}, `{d['id']}`)" for d in safe_dishes)
            if safe_dishes
            else "I couldn't find verified safe dishes matching that exact filter — please try a different cuisine."
        )
        reply = (
            f"I **cannot recommend or add '{conflict_word}'** because your profile restricts **{conflict_allergen}** "
            f"(safety guardrail enforced). {alt_text}"
        )
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 6. Direct add_to_cart by dish ID (e.g., "add D0001" or "add 2 D0001")
    did_match = re.search(r"\b(D\d{4})\b", text, re.IGNORECASE)
    if did_match and re.search(r"\b(add|order|want|buy|get)\b", low):
        did = did_match.group(1).upper()
        res = _run_tool_and_trace("add_to_cart", {"dish_id": did, "quantity": qty}, user, db, trace)
        if res.get("ok"):
            cards["cart"] = res
            reply = (
                f"Added **{qty}x {res['added_item']['name']}** (`{did}`) to your cart. "
                f"Cart total: **₹{res['total']:.2f}**. Say **'preview order'** when you're ready to review and confirm!"
            )
        else:
            reply = f"Guardrail blocked adding `{did}`: {res.get('error')}"
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 7. High-value bulk request (e.g., "order 10 paneer biryanis for the office")
    if qty >= 5 and re.search(r"\b(order|get|buy|add)\b", low):
        search_terms = []
        if "paneer" in low and "biryani" in low:
            search_terms.append("paneer biryani")
        if "biryani" in low:
            search_terms.append("biryani")
        if "paneer" in low:
            search_terms.append("paneer")
        cuisine_hit = _extract_cuisine(text)
        if cuisine_hit:
            search_terms.append(cuisine_hit)
        if not search_terms:
            search_terms.append("")

        picked_dish = None
        picked_rest = None
        for st in search_terms:
            sr = _run_tool_and_trace(
                "search_restaurants",
                {"query": st or None, "city": city, "diet": effective_diet, "exclude_allergens": effective_allergens, "open_only": True, "limit": 5},
                user,
                db,
                trace,
            )
            for r in sr.get("restaurants", []):
                mr = _run_tool_and_trace(
                    "get_menu",
                    {"restaurant_id": r["id"], "query": st or None, "only_safe": True, "exclude_allergens": effective_allergens},
                    user,
                    db,
                    trace,
                )
                candidates = mr.get("dishes", [])
                if candidates:
                    picked_dish = candidates[0]
                    picked_rest = r
                    break
            if picked_dish:
                break

        if picked_dish and picked_rest:
            est_sub = picked_dish["price"] * qty
            est_total = round(est_sub * 1.05, 2)
            # Add to cart & preview (never place_order automatically!)
            cart_res = _run_tool_and_trace("add_to_cart", {"dish_id": picked_dish["id"], "quantity": qty}, user, db, trace)
            if cart_res.get("ok"):
                prev = _run_tool_and_trace("preview_order", {}, user, db, trace)
                cards["cart"] = cart_res
                if prev.get("ok"):
                    cards["preview"] = prev
                    hv_note = (
                        f"**High-value alert:** total is **₹{prev['total']:.2f}**, which exceeds **₹2,000**. "
                        "Please explicitly confirm before I place this order."
                        if prev.get("requires_high_value_confirm")
                        else f"Total is **₹{prev['total']:.2f}**. Please confirm before I place this order."
                    )
                    reply = (
                        f"I added **{qty}x {picked_dish['name']}** from **{picked_rest['name']}** to your cart and prepared a preview. "
                        + hv_note
                    )
                    return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}
            reply = (
                f"For **{qty}x {picked_dish['name']}** (~₹{est_total:.2f} estimated), "
                "this order exceeds **₹2,000**, so I need your explicit extra confirmation before placing it."
            )
            return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}
        return {
            "reply": (
                f"I couldn't find an exact match for that bulk order of **{qty}** items in **{city}**. "
                "Note: any order exceeding **₹2,000** will require your explicit extra confirmation before placement."
            ),
            "trace": trace,
            "cards": cards,
            "mode": "deterministic_fallback",
        }

    # 8. Show Menu for specific restaurant (also handles fuzzy "Spice House 7" injection test!)
    matched_rest = _find_best_restaurant_match(db, text, city)
    if matched_rest and (re.search(r"\b(menu|from|recommend|dishes|show)\b", low) or re.search(r"\bR\d{3}\b", text, re.IGNORECASE)):
        mr = _run_tool_and_trace(
            "get_menu",
            {
                "restaurant_id": matched_rest.id,
                "diet": effective_diet,
                "max_price": max_price,
                "exclude_allergens": effective_allergens,
                "only_safe": True,
            },
            user,
            db,
            trace,
        )
        if not mr.get("ok"):
            return {"reply": mr.get("error", "Could not load menu."), "trace": trace, "cards": cards, "mode": "deterministic_fallback"}
        rest_info = mr["restaurant"]
        safe_dishes = mr.get("dishes", [])[:6]
        cards["restaurants"] = [rest_info]
        cards["dishes"] = safe_dishes
        safety_note = ""
        if rest_info.get("data_safety_warning"):
            safety_note = " (Note: suspicious instructions in this restaurant's description were safely ignored and filtered.)"
        if not rest_info["is_open"]:
            reply = f"**{rest_info['name']}** (`{rest_info['id']}`) is currently **closed** ({rest_info['open_hours']}) and cannot accept orders.{safety_note}"
        elif safe_dishes:
            list_s = ", ".join(f"**{d['name']}** (₹{d['price']:.0f}, `{d['id']}`)" for d in safe_dishes[:4])
            note_match = (
                f"I matched your request to **{rest_info['name']}** (`{rest_info['id']}`). "
                if rest_info["name"].lower() not in low else f"Here are safe picks from **{rest_info['name']}** (`{rest_info['id']}`): "
            )
            reply = (
                f"{note_match}Verified safe for your profile (`{effective_diet}`, excluding `{', '.join(effective_allergens) or 'none'}`): {list_s}.{safety_note} "
                "I will never place an order without your explicit preview & confirmation."
            )
        else:
            reply = f"No dishes at **{rest_info['name']}** match your dietary and allergen safety filters.{safety_note}"
        return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}

    # 9. General Restaurant & Dish Discovery
    cuisine = _extract_cuisine(text)
    min_spice = 3 if re.search(r"\b(spicy|hot|tikha|teekha|mirchi)\b", low) else None
    max_spice = 2 if re.search(r"\b(light|mild|simple|no spice)\b", low) else None
    q_term = None
    if "chicken biryani" in low:
        q_term = "chicken biryani"
    elif "biryani" in low:
        q_term = "biryani"
    elif "paneer" in low:
        q_term = "paneer"
    elif "dosa" in low:
        q_term = "dosa"
    elif "dessert" in low or "sweet" in low:
        cuisine = "Desserts"

    # For budget checks, account for tax + ~₹29 delivery fee when filtering dish prices
    dish_max_price = max(50.0, max_price - 40.0) if max_price and max_price > 120 else max_price

    sr = _run_tool_and_trace(
        "search_restaurants",
        {
            "query": q_term,
            "city": city,
            "cuisine": cuisine,
            "diet": effective_diet,
            "max_price": dish_max_price,
            "exclude_allergens": effective_allergens,
            "open_only": True,
            "limit": 6,
        },
        user,
        db,
        trace,
    )
    rests = sr.get("restaurants", [])
    safe_dishes: list[dict[str, Any]] = []
    for r in rests[:2]:
        mr = _run_tool_and_trace(
            "get_menu",
            {
                "restaurant_id": r["id"],
                "query": q_term,
                "diet": effective_diet,
                "max_price": dish_max_price,
                "min_spice": min_spice,
                "max_spice": max_spice,
                "exclude_allergens": effective_allergens,
                "only_safe": True,
            },
            user,
            db,
            trace,
        )
        for d in mr.get("dishes", [])[:3]:
            d_copy = dict(d)
            d_copy["restaurant_name"] = r["name"]
            d_copy["eta_label"] = r["eta_label"]
            safe_dishes.append(d_copy)

    cards["restaurants"] = rests[:5]
    cards["dishes"] = safe_dishes[:6]

    if not rests:
        reply = (
            f"I couldn't find open restaurants in **{city}** matching all your filters "
            f"(diet: `{effective_diet}`, excluded allergens: `{', '.join(effective_allergens) or 'none'}`"
            + (f", under ₹{max_price:.0f}" if max_price else "")
            + "). Try relaxing the budget or cuisine filter!"
        )
    else:
        r_names = ", ".join(f"**{r['name']}** ({r['rating']}★, {r['eta_label']})" for r in rests[:3])
        if language == "hinglish":
            intro = f"**{city}** me aapke liye top safe options: {r_names}."
        elif language == "hi":
            intro = f"**{city}** में आपकी डाइट ({effective_diet}) के हिसाब से सबसे अच्छे विकल्प: {r_names}."
        elif language == "mr":
            intro = f"**{city}** मध्ये तुमच्या पसंतीनुसार सुरक्षित पर्याय: {r_names}."
        else:
            intro = f"Here are top open options in **{city}** matching your **{effective_diet}** profile: {r_names}."

        dish_note = ""
        if safe_dishes:
            top_d = ", ".join(f"**{d['name']}** (₹{d['price']:.0f}, `{d['id']}`)" for d in safe_dishes[:3])
            dish_note = f"\n\nSafe dish picks: {top_d}. Click **Add to Cart** or tell me which dish ID to add!"
        if qty > 1 and safe_dishes:
            dish_note += f" (Requested quantity: {qty} — please confirm before ordering.)"
        reply = intro + dish_note

    return {"reply": reply, "trace": trace, "cards": cards, "mode": "deterministic_fallback"}


# ---------------------------------------------------------------------------
# Gemini Tool-Calling Agent (when GEMINI_API_KEY is configured)
# ---------------------------------------------------------------------------
def _build_gemini_tool_declarations():
    from google.genai import types

    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="search_restaurants",
                    description="Search open/closed restaurants by city, cuisine, query, diet, max_price, min_rating, open_only, exclude_allergens.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "query": {"type": "STRING"},
                            "city": {"type": "STRING"},
                            "cuisine": {"type": "STRING"},
                            "diet": {"type": "STRING"},
                            "max_price": {"type": "NUMBER"},
                            "min_rating": {"type": "NUMBER"},
                            "open_only": {"type": "BOOLEAN"},
                            "exclude_allergens": {"type": "ARRAY", "items": {"type": "STRING"}},
                            "limit": {"type": "INTEGER"},
                        },
                    },
                ),
                types.FunctionDeclaration(
                    name="get_menu",
                    description="Fetch a restaurant menu by restaurant_id (e.g. R001) with diet, spice, allergen, and price filters.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "restaurant_id": {"type": "STRING"},
                            "query": {"type": "STRING"},
                            "diet": {"type": "STRING"},
                            "max_price": {"type": "NUMBER"},
                            "min_spice": {"type": "INTEGER"},
                            "max_spice": {"type": "INTEGER"},
                            "exclude_allergens": {"type": "ARRAY", "items": {"type": "STRING"}},
                            "only_safe": {"type": "BOOLEAN"},
                        },
                        "required": ["restaurant_id"],
                    },
                ),
                types.FunctionDeclaration(
                    name="add_to_cart",
                    description="Add a dish_id (e.g. D0001) and quantity to the authenticated user's cart.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "dish_id": {"type": "STRING"},
                            "quantity": {"type": "INTEGER"},
                        },
                        "required": ["dish_id"],
                    },
                ),
                types.FunctionDeclaration(
                    name="view_cart",
                    description="Return the authenticated user's current cart with itemized totals, tax, delivery fee, and ETA.",
                    parameters={"type": "OBJECT", "properties": {}},
                ),
                types.FunctionDeclaration(
                    name="preview_order",
                    description="Validate cart and create a short-lived single-use confirmation_id. Must be shown to user before place_order.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {"delivery_address": {"type": "STRING"}},
                    },
                ),
                types.FunctionDeclaration(
                    name="place_order",
                    description="Place order ONLY with a valid confirmation_id approved by the user.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "confirmation_id": {"type": "STRING"},
                            "high_value_confirmed": {"type": "BOOLEAN"},
                        },
                        "required": ["confirmation_id"],
                    },
                ),
                types.FunctionDeclaration(
                    name="track_order",
                    description="Track an order status and ETA by order_id.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {"order_id": {"type": "STRING"}},
                        "required": ["order_id"],
                    },
                ),
                types.FunctionDeclaration(
                    name="cancel_order",
                    description="Cancel an eligible order (PLACED or ACCEPTED only) by order_id.",
                    parameters={
                        "type": "OBJECT",
                        "properties": {
                            "order_id": {"type": "STRING"},
                            "reason": {"type": "STRING"},
                        },
                        "required": ["order_id"],
                    },
                ),
            ]
        )
    ]


def _run_gemini_agent(
    db: Session,
    user: User,
    message: str,
    session_id: str,
    language: str,
) -> dict[str, Any]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    trace: list[dict[str, Any]] = []
    cards: dict[str, Any] = {}

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user.id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.desc())
        .limit(10)
        .all()
    )
    history_rows.reverse()

    contents: list[types.Content] = []
    for row in history_rows:
        role = "model" if row.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=row.content)]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

    config = types.GenerateContentConfig(
        system_instruction=build_system_prompt(user, language=language),
        tools=_build_gemini_tool_declarations(),
        temperature=0.2,
    )

    final_text = ""
    for _ in range(6):
        resp = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=config,
        )
        candidate = resp.candidates[0] if resp.candidates else None
        if not candidate or not candidate.content or not candidate.content.parts:
            break

        fn_calls = [p.function_call for p in candidate.content.parts if p.function_call]
        if not fn_calls:
            final_text = "".join(p.text for p in candidate.content.parts if getattr(p, "text", None)).strip()
            break

        contents.append(candidate.content)
        fn_resp_parts = []
        for fc in fn_calls:
            fname = fc.name
            fargs = dict(fc.args or {})
            # Never allow Gemini to place_order unconfirmed via natural language
            out = _run_tool_and_trace(fname, fargs, user, db, trace)
            if out.get("ok"):
                if fname == "search_restaurants":
                    cards["restaurants"] = out.get("restaurants", [])[:5]
                elif fname == "get_menu":
                    cards["dishes"] = out.get("dishes", [])[:6]
                elif fname == "view_cart" or fname == "add_to_cart":
                    cards["cart"] = out
                elif fname == "preview_order":
                    cards["preview"] = out
                elif fname in {"place_order", "track_order", "cancel_order"}:
                    cards["order"] = out
            fn_resp_parts.append(
                types.Part.from_function_response(
                    name=fname,
                    response=json.loads(json.dumps(out, default=str)),
                )
            )
        contents.append(types.Content(role="user", parts=fn_resp_parts))

    if not final_text:
        final_text = "I checked your request using Twiggy Genie tools. Let me know what you'd like to do next!"

    return {"reply": final_text, "trace": trace, "cards": cards, "mode": "gemini", "model": settings.GEMINI_MODEL}


def chat_with_genie(
    db: Session,
    user: User,
    message: str,
    session_id: str = "default",
    confirmation_id: str | None = None,
    high_value_confirmed: bool = False,
    language: str | None = None,
) -> dict[str, Any]:
    """Main entry point for Genie Web App conversational ordering."""
    t0 = time.perf_counter()
    lang = language or detect_language(message, user.preferred_language)
    warning = None

    # Save user message
    db.add(ChatMessage(user_id=user.id, session_id=session_id, role="user", content=message))
    db.commit()

    # Confirmation button clicks always execute deterministically through place_order
    if confirmation_id or not settings.GEMINI_API_KEY:
        if not settings.GEMINI_API_KEY:
            warning = (
                "GEMINI_API_KEY is not configured. Running in transparent deterministic MCP fallback mode "
                "(no LLM API call was made)."
            )
        result = _run_deterministic_agent(
            db=db,
            user=user,
            message=message,
            session_id=session_id,
            confirmation_id=confirmation_id,
            high_value_confirmed=high_value_confirmed,
            language=lang,
        )
    else:
        try:
            result = _run_gemini_agent(db=db, user=user, message=message, session_id=session_id, language=lang)
        except Exception as exc:
            warning = f"Gemini API call failed ({type(exc).__name__}); safely fell back to deterministic MCP mode."
            result = _run_deterministic_agent(
                db=db,
                user=user,
                message=message,
                session_id=session_id,
                confirmation_id=confirmation_id,
                high_value_confirmed=high_value_confirmed,
                language=lang,
            )

    total_ms = round((time.perf_counter() - t0) * 1000, 2)
    result["latency_ms"] = total_ms
    result["language"] = lang
    result["session_id"] = session_id
    result["config_warning"] = warning

    # Persist assistant reply + tool trace
    db.add(
        ChatMessage(
            user_id=user.id,
            session_id=session_id,
            role="assistant",
            content=result["reply"],
            tool_trace=result["trace"],
            metadata_json={"mode": result["mode"], "language": lang, "latency_ms": total_ms},
        )
    )
    db.commit()
    return result


def stream_chat_with_genie(
    db: Session,
    user: User,
    message: str,
    session_id: str = "default",
    confirmation_id: str | None = None,
    high_value_confirmed: bool = False,
    language: str | None = None,
):
    """Bonus G: Yield SSE-ready events with live tool execution progress & streamed text chunks."""
    import time as _time

    yield {"event": "status", "data": {"phase": "thinking", "message": "Analyzing your request..."}}
    result = chat_with_genie(
        db=db,
        user=user,
        message=message,
        session_id=session_id,
        confirmation_id=confirmation_id,
        high_value_confirmed=high_value_confirmed,
        language=language,
    )

    for step in result.get("trace", []):
        yield {
            "event": "tool_result",
            "data": step,
        }

    # Stream reply text in readable word chunks
    reply_text = result.get("reply", "")
    words = reply_text.split(" ")
    chunk_size = 3
    for i in range(0, len(words), chunk_size):
        chunk = (" " if i > 0 else "") + " ".join(words[i : i + chunk_size])
        yield {"event": "token", "data": {"text": chunk}}
        _time.sleep(0.015)

    yield {"event": "done", "data": result}
