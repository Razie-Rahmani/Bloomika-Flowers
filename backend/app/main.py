"""
Entrypoint. Deliberately thin — everything with actual logic lives in
config/db/models/api/bot; this file just composes them.

Run with: uvicorn app.main:app  (from the backend/ directory)
"""
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import check_required_env, SHOP_FRONTEND_URL, USING_DEV_DB
from .security import harden
from .db import init_db
from .bot.setup import lifespan, router as webhook_router

# Imported for their side effect: each of these modules registers its
# handlers on the shared `dp` (from bot.setup) via @dp.message /
# @dp.callback_query decorators at import time. Nothing here calls into
# them directly — if either import is removed, the bot silently stops
# responding to that category of update.
from .bot import customer, admin  # noqa: F401

from .api.products import router as products_router
from .api.orders import router as orders_router
from .admin_panel import mount_admin

check_required_env()  # fail loudly at boot if a required env var is missing
init_db()              # safe to run every boot — only creates what's missing
if USING_DEV_DB:
    from .seed import seed
    seed()

_frontend = urlsplit(SHOP_FRONTEND_URL)

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
harden(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"{_frontend.scheme}://{_frontend.netloc}"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(webhook_router)
app.include_router(products_router)
app.include_router(orders_router)
mount_admin(app)