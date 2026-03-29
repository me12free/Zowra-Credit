import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.utils import get_openapi
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.db_migrate import run_migrations
from app.models import disbursement_job, loan, payment, stk_checkout_session, user  # noqa: F401
from app.routes import admin, health, loans, mpesa, ussd, auth
from app.seed_default_admin import ensure_default_admin_user
from app.services import mpesa_service
from app.services.disbursement_service import process_pending_disbursement_jobs

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_migrations(engine)
    db = SessionLocal()
    try:
        ensure_default_admin_user(db)
    finally:
        db.close()
    logger.info("Database initialized successfully.")
    mpesa_service.warn_if_passkey_invalid()

    worker_task = None
    if settings.disbursement_worker_interval_sec > 0:

        async def _disbursement_worker_loop() -> None:
            while True:
                db = SessionLocal()
                try:
                    process_pending_disbursement_jobs(db, limit=10)
                except Exception:
                    logger.exception("Disbursement worker tick failed")
                finally:
                    db.close()
                await asyncio.sleep(settings.disbursement_worker_interval_sec)

        worker_task = asyncio.create_task(_disbursement_worker_loop())

    yield

    if worker_task:
        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Zowra Credit API",
    version="1.0.0",
    lifespan=lifespan,
    description=(
        "Public: `GET /health`, `POST /ussd`, Daraja `POST /mpesa/stk/callback` / C2B (no custom token). "
        "`POST /mpesa/webhook` uses `MPESA_WEBHOOK_TOKEN` when set. "
        "`/api/v1/*` and `POST /mpesa/stk-push` / `POST /mpesa/simulate` require `CLIENT_API_TOKEN` "
        "when set (`X-Client-Token` or `Authorization: Bearer`). Admin routes use `X-Admin-Token`. "
        "Web portal: `GET /portal/` (static) when `static/` is present."
    ),
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
    ],  # Frontend dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
        description=app.description,
    )
    schemes = openapi_schema.setdefault("components", {}).setdefault(
        "securitySchemes", {}
    )
    schemes["ClientApiToken"] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-Client-Token",
        "description": "Same value as `CLIENT_API_TOKEN` in `.env` (frontend/mobile). Optional if unset.",
    }
    schemes["MpesaWebhookToken"] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-Zowra-Webhook-Token",
        "description": "Same as `MPESA_WEBHOOK_TOKEN` — only for `POST /mpesa/webhook`, not Daraja STK/C2B.",
    }
    schemes["AdminToken"] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-Admin-Token",
        "description": "Same as `ADMIN_API_TOKEN`.",
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

app.include_router(health.router)
app.include_router(ussd.router)
app.include_router(mpesa.router)
app.include_router(loans.router)
app.include_router(admin.router)
app.include_router(auth.router)

_static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.isdir(_static_dir):
    app.mount("/portal", StaticFiles(directory=_static_dir, html=True), name="portal")
