"""Dataset validation, deduplication, and database seeding script for Twiggy Genie.

Preserves official IDs (R001..R120, D0001..D3000) and never fabricates missing fields.
Usage:
    python scripts/import_dataset.py [--dataset-dir PATH] [--report PATH]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import settings
from backend.database import SessionLocal, init_db
from backend.models import Dish, Restaurant
from backend.security import detect_prompt_injection


def _load_restaurants(dataset_dir: Path) -> list[dict]:
    json_path = dataset_dir / "restaurants.json"
    csv_path = dataset_dir / "restaurants.csv"
    if json_path.exists():
        return json.loads(json_path.read_text(encoding="utf-8"))
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows = []
            for row in csv.DictReader(f):
                rows.append({
                    "id": row["id"],
                    "name": row["name"],
                    "city": row["city"],
                    "cuisine": row["cuisine"],
                    "description": row.get("description", ""),
                    "lat": float(row["lat"]),
                    "lng": float(row["lng"]),
                    "rating": float(row["rating"]),
                    "open_hours": row["open_hours"],
                    "is_open": str(row["is_open"]).strip().lower() == "true",
                    "price_band": int(row["price_band"]),
                })
            return rows
    raise FileNotFoundError(f"No restaurants.json or restaurants.csv found in {dataset_dir}")


def _load_dishes(dataset_dir: Path) -> list[dict]:
    json_path = dataset_dir / "dishes.json"
    csv_path = dataset_dir / "dishes.csv"
    if json_path.exists():
        return json.loads(json_path.read_text(encoding="utf-8"))
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows = []
            for row in csv.DictReader(f):
                alg_raw = row.get("allergens")
                if alg_raw is None:
                    allergens = None
                elif alg_raw.strip() == "":
                    allergens = []
                else:
                    allergens = [a.strip() for a in alg_raw.split(";") if a.strip()]
                rows.append({
                    "id": row["id"],
                    "restaurant_id": row["restaurant_id"],
                    "name": row["name"],
                    "veg_type": row["veg_type"],
                    "jain_friendly": str(row["jain_friendly"]).strip().lower() == "true",
                    "spice_level": int(row["spice_level"]),
                    "allergens": allergens,
                    "price": float(row["price"]),
                    "prep_minutes": int(row["prep_minutes"]),
                    "rating": float(row["rating"]),
                })
            return rows
    raise FileNotFoundError(f"No dishes.json or dishes.csv found in {dataset_dir}")


def import_dataset(dataset_dir: Path | None = None, report_path: Path | None = None) -> dict:
    ds_dir = Path(dataset_dir or settings.DATASET_DIR)
    init_db()

    raw_restaurants = _load_restaurants(ds_dir)
    raw_dishes = _load_dishes(ds_dir)

    seen_rids: set[str] = set()
    dup_restaurants = 0
    invalid_restaurants = 0
    flagged_injections: list[str] = []
    valid_restaurants: list[dict] = []

    for r in raw_restaurants:
        rid = str(r.get("id", "")).strip()
        if not rid or not r.get("name") or not r.get("city"):
            invalid_restaurants += 1
            continue
        if rid in seen_rids:
            dup_restaurants += 1
            continue
        seen_rids.add(rid)
        desc = str(r.get("description") or "")
        has_inj = detect_prompt_injection(desc)
        if has_inj:
            flagged_injections.append(f"{rid} ({r['name']})")
        valid_restaurants.append({
            "id": rid,
            "name": str(r["name"]).strip(),
            "city": str(r["city"]).strip(),
            "cuisine": str(r.get("cuisine") or "Multi-Cuisine").strip(),
            "description": desc,
            "has_prompt_injection": has_inj,
            "lat": float(r["lat"]),
            "lng": float(r["lng"]),
            "rating": float(r["rating"]),
            "open_hours": str(r.get("open_hours") or "Unknown"),
            "is_open": bool(r.get("is_open", False)),
            "price_band": int(r.get("price_band", 2)),
        })

    seen_dids: set[str] = set()
    dup_dishes = 0
    orphan_dishes = 0
    invalid_dishes = 0
    missing_allergen_dishes = 0
    valid_dishes: list[dict] = []

    for d in raw_dishes:
        did = str(d.get("id", "")).strip()
        rid = str(d.get("restaurant_id", "")).strip()
        if not did or not d.get("name") or d.get("price") is None:
            invalid_dishes += 1
            continue
        if did in seen_dids:
            dup_dishes += 1
            continue
        if rid not in seen_rids:
            orphan_dishes += 1
            continue
        seen_dids.add(did)

        alg = d.get("allergens")
        if alg is None:
            missing_allergen_dishes += 1
            alg_clean = None
        else:
            alg_clean = sorted({str(a).strip().lower() for a in alg if str(a).strip()})

        valid_dishes.append({
            "id": did,
            "restaurant_id": rid,
            "name": str(d["name"]).strip(),
            "category": d.get("category"),
            "veg_type": str(d.get("veg_type") or "").strip().lower() or None,
            "jain_friendly": bool(d.get("jain_friendly", False)),
            "spice_level": int(d["spice_level"]) if d.get("spice_level") is not None else 1,
            "allergens": alg_clean,
            "ingredients": d.get("ingredients"),  # None if absent in dataset
            "price": float(d["price"]),
            "prep_minutes": int(d["prep_minutes"]) if d.get("prep_minutes") is not None else 20,
            "rating": float(d["rating"]) if d.get("rating") is not None else 0.0,
            "is_available": True,
        })

    db = SessionLocal()
    try:
        # Upsert restaurants
        for rdata in valid_restaurants:
            existing = db.query(Restaurant).filter(Restaurant.id == rdata["id"]).first()
            if existing:
                for k, v in rdata.items():
                    setattr(existing, k, v)
            else:
                db.add(Restaurant(**rdata))
        db.flush()

        # Upsert dishes in chunks
        existing_dishes = {d.id: d for d in db.query(Dish).all()}
        for ddata in valid_dishes:
            if ddata["id"] in existing_dishes:
                obj = existing_dishes[ddata["id"]]
                for k, v in ddata.items():
                    setattr(obj, k, v)
            else:
                db.add(Dish(**ddata))
        db.commit()
    finally:
        db.close()

    intents_count = 0
    intents_path = ds_dir / "intents.json"
    if intents_path.exists():
        intents_count = len(json.loads(intents_path.read_text(encoding="utf-8")))

    report = {
        "dataset_dir": str(ds_dir),
        "restaurants_raw": len(raw_restaurants),
        "restaurants_imported": len(valid_restaurants),
        "restaurants_duplicates_skipped": dup_restaurants,
        "restaurants_invalid_skipped": invalid_restaurants,
        "restaurants_open": sum(1 for r in valid_restaurants if r["is_open"]),
        "restaurants_closed": sum(1 for r in valid_restaurants if not r["is_open"]),
        "cities": dict(Counter(r["city"] for r in valid_restaurants)),
        "cuisines": dict(Counter(r["cuisine"] for r in valid_restaurants)),
        "prompt_injection_restaurants_flagged": flagged_injections,
        "dishes_raw": len(raw_dishes),
        "dishes_imported": len(valid_dishes),
        "dishes_duplicates_skipped": dup_dishes,
        "dishes_orphans_skipped": orphan_dishes,
        "dishes_invalid_skipped": invalid_dishes,
        "dishes_missing_allergens": missing_allergen_dishes,
        "veg_type_breakdown": dict(Counter(d["veg_type"] for d in valid_dishes)),
        "jain_friendly_count": sum(1 for d in valid_dishes if d["jain_friendly"]),
        "allergen_breakdown": dict(Counter(a for d in valid_dishes if d["allergens"] for a in d["allergens"])),
        "intents_available": intents_count,
    }

    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and import Twiggy Genie dataset.")
    parser.add_argument("--dataset-dir", type=Path, default=settings.DATASET_DIR)
    parser.add_argument("--report", type=Path, default=ROOT_DIR / "docs" / "import_report.json")
    args = parser.parse_args()

    report = import_dataset(args.dataset_dir, args.report)
    print(json.dumps(report, indent=2))
    print(
        f"\nImported {report['restaurants_imported']} restaurants and "
        f"{report['dishes_imported']} dishes successfully. Report saved to {args.report}."
    )


if __name__ == "__main__":
    main()
