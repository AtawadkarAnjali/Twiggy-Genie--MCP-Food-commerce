"""Background simulator progressing active orders through the realistic lifecycle:

PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from backend.config import settings
from backend.database import SessionLocal
from backend.models import Order, OrderEvent
from backend.services.commerce import ORDER_STAGES

logger = logging.getLogger("twiggy.lifecycle")

STAGE_NOTES = {
    "ACCEPTED": "Restaurant accepted your order and is queuing it in the kitchen.",
    "PREPARING": "Chef is preparing your fresh meal now.",
    "OUT_FOR_DELIVERY": "Delivery partner picked up your order and is on the way.",
    "DELIVERED": "Order delivered! Enjoy your meal.",
}


def advance_orders_once() -> int:
    """Advance eligible active orders by at most one stage if interval has elapsed."""
    db = SessionLocal()
    advanced = 0
    try:
        now = datetime.now(timezone.utc)
        active = (
            db.query(Order)
            .filter(Order.status.in_(ORDER_STAGES[:-1]))
            .all()
        )
        interval = settings.ORDER_STAGE_INTERVAL_SECONDS
        for order in active:
            changed = order.status_changed_at
            if changed.tzinfo is None:
                changed = changed.replace(tzinfo=timezone.utc)
            if (now - changed).total_seconds() >= interval:
                idx = ORDER_STAGES.index(order.status)
                next_status = ORDER_STAGES[idx + 1]
                order.status = next_status
                order.status_changed_at = now
                order.updated_at = now
                if next_status == "DELIVERED":
                    order.delivered_at = now
                db.add(
                    OrderEvent(
                        order_id=order.id,
                        status=next_status,
                        note=STAGE_NOTES[next_status],
                        timestamp=now,
                    )
                )
                advanced += 1
        if advanced:
            db.commit()
    except Exception as exc:
        logger.warning("Order lifecycle tick failed: %s", exc)
        db.rollback()
    finally:
        db.close()
    return advanced


async def order_lifecycle_loop(stop_event: asyncio.Event) -> None:
    """Periodically advance active orders until stop_event is set."""
    if not settings.ORDER_SIMULATOR_ENABLED:
        return
    logger.info(
        "Order lifecycle simulator started (stage interval: %ss).",
        settings.ORDER_STAGE_INTERVAL_SECONDS,
    )
    while not stop_event.is_set():
        advance_orders_once()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=3.0)
        except asyncio.TimeoutError:
            continue
