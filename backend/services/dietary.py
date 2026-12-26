"""Dietary and allergen safety guardrails."""
from __future__ import annotations

from typing import Iterable

SUPPORTED_DIETS = {"veg", "jain", "eggetarian", "nonveg"}

# Canonical allergen normalization map
ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "peanut": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "dairy": "dairy",
    "milk": "dairy",
    "lactose": "dairy",
    "cheese": "dairy",
    "paneer": "dairy",
    "butter": "dairy",
    "gluten": "gluten",
    "wheat": "gluten",
    "tree_nut": "tree_nut",
    "tree_nuts": "tree_nut",
    "treenut": "tree_nut",
    "treenuts": "tree_nut",
    "nuts": "tree_nut",
    "nut": "tree_nut",
    "almond": "tree_nut",
    "cashew": "tree_nut",
    "soy": "soy",
    "soya": "soy",
    "soybean": "soy",
    "egg": "egg",
    "eggs": "egg",
    "shellfish": "shellfish",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "lobster": "shellfish",
}

DIET_ALIASES = {
    "veg": "veg",
    "vegetarian": "veg",
    "jain": "jain",
    "egg": "eggetarian",
    "eggetarian": "eggetarian",
    "nonveg": "nonveg",
    "non-veg": "nonveg",
    "non_veg": "nonveg",
    "non vegetarian": "nonveg",
}


def normalize_diet(diet: str | None) -> str:
    if not diet:
        return "nonveg"
    d = diet.strip().lower()
    if d not in DIET_ALIASES:
        raise ValueError(
            f"Unsupported diet '{diet}'. Allowed values: veg, jain, eggetarian, nonveg."
        )
    return DIET_ALIASES[d]


def normalize_allergens(allergens: Iterable[str] | None) -> list[str]:
    if not allergens:
        return []
    result: list[str] = []
    seen: set[str] = set()
    for raw in allergens:
        if not raw:
            continue
        key = raw.strip().lower().replace(" ", "_")
        canon = ALLERGEN_ALIASES.get(key, key)
        if canon not in seen:
            seen.add(canon)
            result.append(canon)
    return result


def is_dish_diet_compatible(veg_type: str | None, jain_friendly: bool | None, diet: str) -> tuple[bool, str | None]:
    """Strict dietary validation. Never assumes missing data is safe."""
    diet_norm = normalize_diet(diet)
    if not veg_type:
        return False, "Dietary type is missing for this dish, so it cannot be verified as safe."

    vt = veg_type.strip().lower()
    if diet_norm == "veg":
        if vt != "veg":
            return False, f"This dish is '{vt}', which is incompatible with a vegetarian (veg) profile."
        return True, None
    if diet_norm == "jain":
        if vt != "veg":
            return False, f"This dish is '{vt}', which is incompatible with a Jain profile."
        if jain_friendly is not True:
            return False, "This dish is not verified as Jain-friendly."
        return True, None
    if diet_norm == "eggetarian":
        if vt not in {"veg", "egg"}:
            return False, f"This dish is '{vt}', which is incompatible with an eggetarian profile."
        return True, None
    # nonveg allows veg, egg, nonveg
    return True, None


def check_dish_allergens(
    dish_allergens: list[str] | None,
    user_allergens: Iterable[str] | None,
) -> tuple[bool, list[str], str | None]:
    """Returns (is_safe, conflicting_allergens, warning_message).

    If dish_allergens is None (missing data), treats as uncertain: warns user and
    does not claim allergen-free.
    """
    u_alg = normalize_allergens(user_allergens)
    if not u_alg:
        if dish_allergens is None:
            return True, [], "Allergen information is not provided for this dish."
        return True, [], None

    if dish_allergens is None:
        return False, [], (
            f"Allergen information is missing for this dish; cannot verify safety against: {', '.join(u_alg)}."
        )

    d_alg = set(normalize_allergens(dish_allergens))
    conflicts = sorted(d_alg.intersection(u_alg))
    if conflicts:
        return False, conflicts, (
            f"Contains restricted allergen(s): {', '.join(conflicts)}."
        )
    return True, [], None
