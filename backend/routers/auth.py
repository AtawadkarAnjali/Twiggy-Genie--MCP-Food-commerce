"""Authentication, User Profile, Address, and mandatory Eval Token endpoints."""
from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Address, User
from backend.schemas import (
    AddressCreateRequest,
    EvalTokenRequest,
    EvalTokenResponse,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
)
from backend.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(tags=["Auth & Profile"])


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "diet": user.diet,
        "allergens": list(user.allergens or []),
        "city": user.city,
        "budget": float(user.budget),
        "preferred_cuisines": list(user.preferred_cuisines or []),
        "frequent_dishes": dict(user.frequent_dishes or {}),
        "preferred_language": user.preferred_language,
        "is_eval_user": bool(user.is_eval_user),
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _serialize_address(a: Address) -> dict:
    return {
        "id": a.id,
        "label": a.label,
        "street": a.street,
        "city": a.city,
        "lat": a.lat,
        "lng": a.lng,
        "is_default": bool(a.is_default),
    }


@router.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        id=str(uuid.uuid4()),
        email=payload.email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city.strip(),
        budget=float(payload.budget),
        preferred_language=payload.preferred_language,
        is_eval_user=False,
    )
    db.add(user)
    db.flush()

    # Seed a default placeholder address for the chosen city
    default_addr = Address(
        id=str(uuid.uuid4()),
        user_id=user.id,
        label="Home",
        street=f"MG Road Area, {user.city}",
        city=user.city,
        is_default=True,
    )
    db.add(default_addr)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, is_eval=False)
    return {"token": token, "user": _serialize_user(user)}


@router.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token(user.id, user.email, is_eval=bool(user.is_eval_user))
    return {"token": token, "user": _serialize_user(user)}


@router.post("/api/eval/token", response_model=EvalTokenResponse)
def create_eval_token(payload: EvalTokenRequest, db: Session = Depends(get_db)):
    """Mandatory evaluation endpoint creating a fresh user with the supplied profile."""
    prof = payload.profile
    uid = str(uuid.uuid4())
    email = f"eval-{secrets.token_hex(6)}@twiggy-eval.local"
    user = User(
        id=uid,
        email=email,
        name=f"Eval User ({prof.diet}, {prof.city})",
        password_hash=hash_password(secrets.token_urlsafe(24)),
        diet=prof.diet,
        allergens=prof.allergens,
        city=prof.city.strip(),
        budget=float(prof.budget),
        is_eval_user=True,
    )
    db.add(user)
    db.flush()
    db.add(
        Address(
            id=str(uuid.uuid4()),
            user_id=user.id,
            label="Eval Default",
            street=f"Central Avenue, {user.city}",
            city=user.city,
            is_default=True,
        )
    )
    db.commit()

    token = create_access_token(user.id, user.email, is_eval=True)
    return EvalTokenResponse(token=token)


@router.get("/api/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    addrs = db.query(Address).filter(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.created_at.asc()).all()
    data = _serialize_user(user)
    data["addresses"] = [_serialize_address(a) for a in addrs]
    return data


@router.put("/api/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.diet is not None:
        user.diet = payload.diet
    if payload.allergens is not None:
        user.allergens = payload.allergens
    if payload.city is not None:
        user.city = payload.city.strip()
    if payload.budget is not None:
        user.budget = float(payload.budget)
    if payload.preferred_cuisines is not None:
        user.preferred_cuisines = payload.preferred_cuisines[:10]
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language.strip()[:20]

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.get("/api/profile/addresses")
def list_addresses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    addrs = db.query(Address).filter(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.created_at.asc()).all()
    return {"addresses": [_serialize_address(a) for a in addrs]}


@router.post("/api/profile/addresses", status_code=status.HTTP_201_CREATED)
def add_address(
    payload: AddressCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.is_default:
        db.query(Address).filter(Address.user_id == user.id).update({"is_default": False})
    has_any = db.query(Address).filter(Address.user_id == user.id).count() > 0
    addr = Address(
        id=str(uuid.uuid4()),
        user_id=user.id,
        label=payload.label.strip(),
        street=payload.street.strip(),
        city=payload.city.strip(),
        lat=payload.lat,
        lng=payload.lng,
        is_default=payload.is_default or (not has_any),
    )
    db.add(addr)
    db.commit()
    db.refresh(addr)
    return _serialize_address(addr)


@router.delete("/api/profile/addresses/{address_id}")
def delete_address(
    address_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    addr = db.query(Address).filter(Address.id == address_id, Address.user_id == user.id).first()
    if not addr:
        raise HTTPException(status_code=404, detail="Address not found.")
    db.delete(addr)
    db.commit()
    return {"deleted": True, "id": address_id}
