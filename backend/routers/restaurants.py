"""Restaurant and dish discovery REST endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Restaurant
from backend.security import extract_bearer_token, resolve_user_from_token
from backend.services import commerce

router = APIRouter(tags=["Restaurants & Menus"])


def _optional_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    token = extract_bearer_token(authorization)
    if not token:
        return None
    return resolve_user_from_token(db, token)


@router.get("/api/meta/filters")
def get_filter_metadata(db: Session = Depends(get_db)):
    cities = sorted({r[0] for r in db.query(Restaurant.city).distinct().all()})
    cuisines = sorted({r[0] for r in db.query(Restaurant.cuisine).distinct().all()})
    return {
        "cities": cities,
        "cuisines": cuisines,
        "diets": ["veg", "jain", "eggetarian", "nonveg"],
        "allergens": ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"],
    }


@router.get("/api/restaurants")
def list_restaurants(
    query: str | None = Query(default=None),
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    diet: str | None = Query(default=None),
    veg_only: bool = Query(default=False),
    max_price: float | None = Query(default=None, ge=0),
    price_band: int | None = Query(default=None, ge=1, le=4),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    open_only: bool = Query(default=False),
    allergens: str | None = Query(default=None, description="Comma-separated allergens to exclude"),
    limit: int = Query(default=24, ge=1, le=120),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user=Depends(_optional_user),
):
    alg_list = [a.strip() for a in allergens.split(",") if a.strip()] if allergens else None
    try:
        return commerce.search_restaurants(
            db=db,
            user=user,
            query=query,
            city=city,
            cuisine=cuisine,
            diet=diet,
            veg_only=veg_only,
            max_price=max_price,
            price_band=price_band,
            min_rating=min_rating,
            open_only=open_only,
            exclude_allergens=alg_list,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/restaurants/{restaurant_id}")
def get_restaurant_detail(
    restaurant_id: str,
    db: Session = Depends(get_db),
    user=Depends(_optional_user),
):
    try:
        data = commerce.get_menu(db=db, restaurant_id=restaurant_id, user=user)
        return data["restaurant"]
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/api/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(
    restaurant_id: str,
    query: str | None = Query(default=None),
    category: str | None = Query(default=None),
    diet: str | None = Query(default=None),
    max_price: float | None = Query(default=None, ge=0),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    allergens: str | None = Query(default=None),
    only_safe: bool = Query(default=False),
    db: Session = Depends(get_db),
    user=Depends(_optional_user),
):
    alg_list = [a.strip() for a in allergens.split(",") if a.strip()] if allergens else None
    try:
        return commerce.get_menu(
            db=db,
            restaurant_id=restaurant_id,
            user=user,
            query=query,
            category=category,
            diet=diet,
            max_price=max_price,
            max_spice=max_spice,
            min_spice=min_spice,
            exclude_allergens=alg_list,
            only_safe=only_safe,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/dishes/search")
def search_dishes(
    query: str | None = Query(default=None),
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    diet: str | None = Query(default=None),
    max_price: float | None = Query(default=None, ge=0),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    allergens: str | None = Query(default=None),
    open_only: bool = Query(default=True),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    user=Depends(_optional_user),
):
    alg_list = [a.strip() for a in allergens.split(",") if a.strip()] if allergens else None
    try:
        return commerce.search_dishes(
            db=db,
            user=user,
            query=query,
            city=city,
            cuisine=cuisine,
            diet=diet,
            max_price=max_price,
            min_spice=min_spice,
            max_spice=max_spice,
            exclude_allergens=alg_list,
            open_only=open_only,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
