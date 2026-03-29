import os
import secrets
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _env_seed_default_admin() -> bool:
    """When unset: enabled in non-production, disabled in production unless explicitly turned on."""
    raw = os.getenv("SEED_DEFAULT_ADMIN", "").strip().lower()
    if raw in ("1", "true", "yes"):
        return True
    if raw in ("0", "false", "no"):
        return False
    return os.getenv("APP_ENV", "development").lower() != "production"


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
    # HS256 signing for `/auth/*` JWTs — must be strong and unique (not `ADMIN_API_TOKEN`)
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-me")
    mpesa_webhook_token: str = os.getenv("MPESA_WEBHOOK_TOKEN", "")
    # Frontend / mobile apps: send as X-Client-Token or Authorization: Bearer
    client_api_token: str = os.getenv("CLIENT_API_TOKEN", "")
    # Loan rules (lender offers cannot exceed these; USSD/API enforce the same caps)
    max_interest_rate_percent: float = float(os.getenv("MAX_INTEREST_RATE_PERCENT", "25"))
    min_repayment_period_days: int = int(os.getenv("MIN_REPAYMENT_PERIOD_DAYS", "1"))
    max_repayment_period_days: int = int(os.getenv("MAX_REPAYMENT_PERIOD_DAYS", "365"))
    default_repayment_period_days: int = int(os.getenv("DEFAULT_REPAYMENT_PERIOD_DAYS", "30"))
    # USSD partial repay: min installment = min(remaining balance, principal * this % / 100). Use 0 for 1 KES floor only.
    min_partial_repay_percent_of_principal: float = float(
        os.getenv("MIN_PARTIAL_REPAY_PERCENT_OF_PRINCIPAL", "10")
    )
    # Borrower STK to seal pending loan (not a repayment); integer KES sent to Daraja
    consent_fee_kes: float = float(os.getenv("CONSENT_FEE_KES", "1"))
    # Set ZOWRA_TESTING=1 to allow sqlite in-memory DB (pytest only)
    zowra_testing: bool = os.getenv("ZOWRA_TESTING", "").lower() in ("1", "true", "yes")
    # Optional: Resend emails after loan activation (STK consent success); no-op if unset
    resend_api_key: str = os.getenv("RESEND_API_KEY", "")
    resend_from_email: str = os.getenv("RESEND_FROM_EMAIL", "")
    # Future: Africa's Talking SMS when implementing notify-by-SMS
    at_sms_enabled: bool = os.getenv("AT_SMS_ENABLED", "").lower() in ("1", "true", "yes")
    # Use sandbox SMS endpoint (https://api.sandbox.africastalking.com/...). If unset, enabled when AT_USERNAME is "sandbox".
    at_sms_sandbox: bool = (
        os.getenv("AT_SMS_SANDBOX", "").lower() in ("1", "true", "yes")
        or os.getenv("AT_USERNAME", "").strip().lower() == "sandbox"
    )
    # Disbursement: fee bands JSON array of {min_kes, max_kes, fee_kes}; empty = built-in defaults
    disbursement_fee_bands_json: str = os.getenv("DISBURSEMENT_FEE_BANDS_JSON", "")
    # B2C not run if net < this (whole KES)
    min_disbursement_kes: int = int(os.getenv("MIN_DISBURSEMENT_KES", "10"))
    # Run background disbursement tick in API lifespan (set 0 to disable; use standalone worker)
    disbursement_worker_interval_sec: int = int(os.getenv("DISBURSEMENT_WORKER_INTERVAL_SEC", "30"))
    # Daraja B2C (Business Payment) — optional; worker skips/fails if unset
    mpesa_b2c_enabled: bool = os.getenv("MPESA_B2C_ENABLED", "").lower() in ("1", "true", "yes")
    mpesa_b2c_url: str = os.getenv(
        "MPESA_B2C_URL",
        "https://sandbox.safaricom.co.ke/mpesa/b2c/v1/paymentrequest",
    )
    # Encrypted initiator password from Daraja (security credential)
    mpesa_b2c_security_credential: str = os.getenv("MPESA_B2C_SECURITY_CREDENTIAL", "")
    mpesa_b2c_queue_timeout_url: str = os.getenv("MPESA_B2C_QUEUE_TIMEOUT_URL", "")
    mpesa_b2c_result_url: str = os.getenv("MPESA_B2C_RESULT_URL", "")
    mpesa_b2c_command_id: str = os.getenv("MPESA_B2C_COMMAND_ID", "BusinessPayment")
    # Optional first-login admin (PostgreSQL only; see app/seed_default_admin.py)
    # Must pass Pydantic EmailStr on /auth/login (.local is rejected by email-validator)
    default_admin_email: str = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@zowra.com")
    default_admin_password: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "ChangeMe_Admin123!")
    default_admin_phone: str = os.getenv("DEFAULT_ADMIN_PHONE", "254700000001")
    default_admin_full_name: str = os.getenv("DEFAULT_ADMIN_FULL_NAME", "Zowra Admin")
    seed_default_admin: bool = field(default_factory=_env_seed_default_admin)


settings = Settings()

_db = settings.database_url.lower()
if not settings.zowra_testing and not _db.startswith("postgresql"):
    raise ValueError("DATABASE_URL must use a PostgreSQL connection string (set ZOWRA_TESTING=1 for sqlite tests only).")

if settings.app_env.lower() == "production" and secrets.compare_digest(settings.admin_api_token, "change-me-admin-token"):
    raise ValueError("ADMIN_API_TOKEN must be changed in production.")

if settings.app_env.lower() == "production" and secrets.compare_digest(
    settings.jwt_secret_key, "dev-jwt-secret-change-me"
):
    raise ValueError("JWT_SECRET_KEY must be set to a strong random value in production.")

if (
    settings.app_env.lower() == "production"
    and settings.seed_default_admin
    and secrets.compare_digest(settings.default_admin_password, "ChangeMe_Admin123!")
):
    raise ValueError(
        "DEFAULT_ADMIN_PASSWORD must be set to a strong value when SEED_DEFAULT_ADMIN is enabled in production."
    )
