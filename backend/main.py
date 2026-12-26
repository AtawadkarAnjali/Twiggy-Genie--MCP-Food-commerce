"""Main FastAPI entry point mounting REST API + Remote MCP Server at /mcp."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import SessionLocal, init_db
from backend.models import Restaurant
from backend.routers import agent_api, auth, cart, groups, orders, restaurants
from backend.security import (
    extract_bearer_token,
    get_client_ip,
    rate_limiter,
    resolve_user_from_token,
)
from backend.services.order_lifecycle import order_lifecycle_loop
from mcp_server.server import ALLOWED_TOOL_NAMES, create_mcp_http_app, mcp_server

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("twiggy.main")

# Construct MCP Streamable HTTP app BEFORE lifespan accesses session_manager
mcp_http_app = create_mcp_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Auto-seed from official dataset if DB is empty (great for fresh cloud deploys!)
    db: Session = SessionLocal()
    try:
        if db.query(Restaurant).count() == 0 and settings.DATASET_DIR.exists():
            from scripts.import_dataset import import_dataset
            logger.info("Database is empty; seeding from %s ...", settings.DATASET_DIR)
            report = import_dataset(settings.DATASET_DIR)
            logger.info(
                "Seeded %s restaurants and %s dishes.",
                report["restaurants_imported"],
                report["dishes_imported"],
            )
    except Exception as exc:
        logger.warning("Auto-seed skipped/failed: %s", exc)
    finally:
        db.close()

    stop_event = asyncio.Event()
    sim_task = asyncio.create_task(order_lifecycle_loop(stop_event))
    try:
        async with mcp_server.session_manager.run():
            yield
    finally:
        stop_event.set()
        sim_task.cancel()
        try:
            await sim_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Twiggy Genie API & Remote MCP Server",
    version=settings.VERSION,
    description=(
        "Complete food-ordering Commerce REST API, Genie conversational AI Agent, "
        "and Remote Streamable HTTP MCP Server exposing exactly 8 tools at `/mcp`."
    ),
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)


# Security middleware: Rate limiting + Bearer token validation on /mcp
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    path = request.url.path

    # Basic IP rate limiting (skip health check)
    if path not in {"/health", "/api/health"}:
        ip = get_client_ip(request)
        if not rate_limiter.check(ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please slow down and retry shortly."},
            )

    # Validate Bearer token on /mcp if Authorization header is present (always reject invalid tokens with 401!)
    if path.startswith("/mcp") and request.method != "OPTIONS":
        auth_header = request.headers.get("authorization")
        if auth_header:
            token = extract_bearer_token(auth_header)
            if not token:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid Authorization header format. Expected 'Bearer <token>'."},
                    headers={"WWW-Authenticate": "Bearer"},
                )
            db = SessionLocal()
            try:
                user = resolve_user_from_token(db, token)
            finally:
                db.close()
            if not user:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid or expired Bearer token."},
                    headers={"WWW-Authenticate": "Bearer"},
                )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


# Include REST routers
app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(agent_api.router)
app.include_router(groups.router)


@app.get("/health", tags=["System"])
@app.get("/api/health", tags=["System"])
def health_check():
    db = SessionLocal()
    try:
        r_count = db.query(Restaurant).count()
    finally:
        db.close()
    return {
        "status": "ok",
        "service": "Twiggy Genie",
        "version": settings.VERSION,
        "restaurants_loaded": r_count,
        "mcp_endpoint": "/mcp",
        "mcp_tools": list(ALLOWED_TOOL_NAMES),
        "mcp_tools_count": len(ALLOWED_TOOL_NAMES),
        "ai_mode": "gemini" if settings.GEMINI_API_KEY else "deterministic_fallback",
    }


@app.get("/", tags=["System"])
def root():
    return {
        "name": "Twiggy Genie — Order Food from Any AI Assistant Using MCP",
        "docs": "/docs",
        "health": "/health",
        "mcp_endpoint": "/mcp",
        "mcp_tools_count": len(ALLOWED_TOOL_NAMES),
    }


# Mount Remote MCP Server at /mcp (Streamable HTTP)
app.mount("/mcp", mcp_http_app)
