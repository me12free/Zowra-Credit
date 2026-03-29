import os
import secrets
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/zowra_credit",
    )
    mpesa_consumer_key: str = os.getenv("MPESA_CONSUMER_KEY", "")
    mpesa_consumer_secret: str = os.getenv("MPESA_CONSUMER_SECRET", "")
    mpesa_shortcode: str = os.getenv("MPESA_SHORTCODE", "")
    mpesa_passkey: str = os.getenv("MPESA_PASSKEY", "")
    mpesa_initiator_name: str = os.getenv("MPESA_INITIATOR_NAME", "")
    mpesa_initiator_password: str = os.getenv("MPESA_INITIATOR_PASSWORD", "")
    # Set true only while debugging Daraja locally — logs full key/secret/passkey to application logs.
    mpesa_debug_log_credentials: bool = os.getenv("MPESA_DEBUG_LOG_CREDENTIALS", "").lower() in (
        "1",
        "true",
        "yes",
    )
    # Must be the STK route Daraja calls after a push (not the generic JSON webhook).
    mpesa_callback_path: str = os.getenv("MPESA_CALLBACK_PATH", "/mpesa/stk/callback")
    mpesa_c2b_validation_path: str = os.getenv("MPESA_C2B_VALIDATION_PATH", "/mpesa/c2b/validation")
    mpesa_c2b_confirmation_path: str = os.getenv("MPESA_C2B_CONFIRMATION_PATH", "/mpesa/c2b/confirmation")
    at_api_key: str = os.getenv("AT_API_KEY", "")
    at_username: str = os.getenv("AT_USERNAME", "sandbox")
    base_url: str = os.getenv("BASE_URL", "http://localhost:8000")
    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    admin_api_token: str = os.getenv("ADMIN_API_TOKEN", "change-me-admin-token")
    mpesa_webhook_token: str = os.getenv("MPESA_WEBHOOK_TOKEN", "")
    # Frontend / mobile apps: send as X-Client-Token or Authorization: Bearer
    client_api_token: str = os.getenv("CLIENT_API_TOKEN", "")
    # Loan rules (lender offers cannot exceed these; USSD/API enforce the same caps)
    max_interest_rate_percent: float = float(os.getenv("MAX_INTEREST_RATE_PERCENT", "25"))
    min_repayment_period_days: int = int(os.getenv("MIN_REPAYMENT_PERIOD_DAYS", "1"))
    max_repayment_period_days: int = int(os.getenv("MAX_REPAYMENT_PERIOD_DAYS", "365"))
    default_repayment_period_days: int = int(os.getenv("DEFAULT_REPAYMENT_PERIOD_DAYS", "30"))
    # Borrower STK to seal pending loan (not a repayment); integer KES sent to Daraja
    consent_fee_kes: float = float(os.getenv("CONSENT_FEE_KES", "1"))
    # Set ZOWRA_TESTING=1 to allow sqlite in-memory DB (pytest only)
    zowra_testing: bool = os.getenv("ZOWRA_TESTING", "").lower() in ("1", "true", "yes")
    # Optional: Resend emails after loan activation (STK consent success); no-op if unset
    resend_api_key: str = os.getenv("RESEND_API_KEY", "")
    resend_from_email: str = os.getenv("RESEND_FROM_EMAIL", "")
    # Future: Africa's Talking SMS when implementing notify-by-SMS
    at_sms_enabled: bool = os.getenv("AT_SMS_ENABLED", "").lower() in ("1", "true", "yes")


settings = Settings()

_db = settings.database_url.lower()
if not settings.zowra_testing and not _db.startswith("postgresql"):
    raise ValueError("DATABASE_URL must use a PostgreSQL connection string (set ZOWRA_TESTING=1 for sqlite tests only).")

if settings.app_env.lower() == "production" and secrets.compare_digest(settings.admin_api_token, "change-me-admin-token"):
    raise ValueError("ADMIN_API_TOKEN must be changed in production.")
