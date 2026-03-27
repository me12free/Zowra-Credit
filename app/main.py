import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import Base, engine
from app.models import loan, payment, user  # noqa: F401
from app.routes import admin, health, loans, mpesa, ussd

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized successfully.")
    yield


app = FastAPI(title="Zowra Credit API", version="1.0.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(ussd.router)
app.include_router(mpesa.router)
app.include_router(loans.router)
app.include_router(admin.router)
