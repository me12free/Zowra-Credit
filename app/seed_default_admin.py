"""Idempotent default admin user for first-time / dev setup (see QUICKSTART.md)."""

import logging

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User

logger = logging.getLogger(__name__)

_pwd = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Earlier defaults / invalid TLD — same phone as DEFAULT_ADMIN_PHONE: migrate to current DEFAULT_ADMIN_EMAIL
LEGACY_SEED_ADMIN_EMAILS = frozenset(
    {
        "admin@example.com",
        "admin@zowra.local",
    }
)


def ensure_default_admin_user(db: Session) -> None:
    """Create configured admin if missing; migrate legacy seeded emails on the same seed phone."""
    if settings.zowra_testing:
        return
    if not settings.seed_default_admin:
        return

    email = settings.default_admin_email.strip().lower()
    if not email:
        logger.warning("Seed admin skipped: DEFAULT_ADMIN_EMAIL is empty")
        return

    if db.query(User).filter(User.email == email).first() is not None:
        return

    phone = settings.default_admin_phone.strip()
    by_phone = db.query(User).filter(User.phone == phone).first()

    if by_phone is not None:
        old_email = (by_phone.email or "").strip().lower()
        if old_email in LEGACY_SEED_ADMIN_EMAILS:
            by_phone.email = email
            by_phone.role = "admin"
            by_phone.hashed_password = _pwd.hash(settings.default_admin_password)
            if not (by_phone.full_name or "").strip():
                by_phone.full_name = settings.default_admin_full_name.strip() or "Zowra Admin"
            db.commit()
            logger.info(
                "Migrated seeded admin from %s to %s (password synced from DEFAULT_ADMIN_PASSWORD)",
                old_email,
                email,
            )
            return
        logger.warning(
            "Seed admin skipped: phone %s already registered with a different email (%s)",
            phone,
            by_phone.email,
        )
        return

    user = User(
        full_name=settings.default_admin_full_name.strip() or "Zowra Admin",
        email=email,
        phone=phone,
        hashed_password=_pwd.hash(settings.default_admin_password),
        role="admin",
    )
    db.add(user)
    db.commit()
    logger.info(
        "Seeded default admin user (email=%s). Change DEFAULT_ADMIN_PASSWORD after first login.",
        email,
    )
