"""Authenticated Order REST endpoints including SSE live order tracking."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.database import SessionLocal, get_db
from backend.models import User
from backend.schemas import CancelOrderRequest, PlaceOrderRequest, PreviewOrderRequest
from backend.security import get_current_user, resolve_user_from_token
from backend.services import commerce

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("/preview")
def preview_order(
    payload: PreviewOrderRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        addr = payload.delivery_address if payload else None
        return commerce.preview_order(db, user, delivery_address=addr)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"message": exc.message, "code": exc.code, **exc.details})


@router.post("")
def place_order(
    payload: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.place_order(
            db,
            user,
            confirmation_id=payload.confirmation_id,
            high_value_confirmed=payload.high_value_confirmed,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"message": exc.message, "code": exc.code, **exc.details})


@router.get("")
def get_order_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"orders": commerce.list_orders(db, user)}


@router.get("/{order_id}")
def get_order(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.track_order(db, user, order_id)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"message": exc.message, "code": exc.code})


@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    payload: CancelOrderRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        reason = payload.reason if payload else "Cancelled by user"
        return commerce.cancel_order(db, user, order_id, reason=reason)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"message": exc.message, "code": exc.code, **exc.details})


@router.get("/{order_id}/stream")
async def stream_order_updates(
    order_id: str,
    token: str | None = Query(default=None, description="Bearer token for EventSource clients"),
):
    """Bonus F: Server-Sent Events live order tracking stream."""
    db_check = SessionLocal()
    try:
        user = resolve_user_from_token(db_check, token)
        if not user:
            raise HTTPException(status_code=401, detail="Valid token query parameter required for SSE stream.")
        user_id = user.id
        # Verify ownership upfront
        commerce.track_order(db_check, user, order_id)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    finally:
        db_check.close()

    async def event_gen():
        last_status = None
        last_events_len = -1
        for _ in range(120):  # up to ~6 minutes per stream connection
            s = SessionLocal()
            try:
                u = s.query(User).filter(User.id == user_id).first()
                if not u:
                    break
                data = commerce.track_order(s, u, order_id)
            except Exception:
                break
            finally:
                s.close()

            if data["status"] != last_status or len(data["timeline"]) != last_events_len:
                last_status = data["status"]
                last_events_len = len(data["timeline"])
                yield f"data: {json.dumps(data)}\n\n"
            if data["status"] in {"DELIVERED", "CANCELLED"}:
                break
            await asyncio.sleep(3.0)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )
