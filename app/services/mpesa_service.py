import base64
import json
import logging
import re
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

import requests

from app.config import settings
from app.utils.validators import normalize_phone, parse_amount

if TYPE_CHECKING:
    from app.models.loan import Loan

logger = logging.getLogger(__name__)

DARAJA_OAUTH_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
DARAJA_STK_PUSH_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

# STK Password = base64(BusinessShortCode + Passkey + Timestamp). Placeholder passkey → HTTP 500 Wrong credentials.
_PASSKEY_PLACEHOLDERS = frozenset(
    {"your_passkey", "your_passkey_here", "changeme", "change-me", "xxx", ""},
)


def warn_if_passkey_invalid() -> None:
    """Log once at startup if MPESA_PASSKEY will break STK (OAuth can still succeed)."""
    pk = (settings.mpesa_passkey or "").strip()
    if not pk or pk.lower() in {p.lower() for p in _PASSKEY_PLACEHOLDERS if p} or len(pk) < 32:
        logger.warning(
            "MPESA_PASSKEY is missing or still a placeholder (len=%s). STK Push fails with "
            "'Wrong credentials' even when OAuth works — set the Lipa na M-Pesa sandbox passkey from "
            "developer.safaricom.co.ke for the same app as MPESA_CONSUMER_KEY/SECRET.",
            len(pk),
        )


def _credential_preview() -> str:
    """Redacted snapshot for logs (set MPESA_DEBUG_LOG_CREDENTIALS=1 for full values)."""
    s = settings
    k, sec = s.mpesa_consumer_key or "", s.mpesa_consumer_secret or ""
    key_hint = (k[:8] + "…") if len(k) > 8 else (k or "(empty)")
    sec_hint = f"len={len(sec)}" if sec else "(empty)"
    if s.mpesa_debug_log_credentials:
        return (
            f"FULL_CREDS key={k!r} secret={sec!r} shortcode={s.mpesa_shortcode!r} passkey={s.mpesa_passkey!r}"
        )
    return (
        f"key_prefix={key_hint!r} secret_{sec_hint} "
        f"shortcode={s.mpesa_shortcode!r} passkey_len={len(s.mpesa_passkey or '')}"
    )


def _log_mpesa_diagnostics(label: str) -> None:
    """Endpoints, redacted creds, lengths; full secrets only if MPESA_DEBUG_LOG_CREDENTIALS is set."""
    s = settings
    logger.info(
        "M-Pesa [%s] %s | urls: oauth=%s stk=%s | base_url=%s callback=%s",
        label,
        _credential_preview(),
        DARAJA_OAUTH_URL,
        DARAJA_STK_PUSH_URL,
        s.base_url,
        build_callback_url(),
    )
    if not s.mpesa_debug_log_credentials:
        logger.info(
            "M-Pesa [%s] lengths: shortcode=%s passkey=%s key=%s secret=%s",
            label,
            len(s.mpesa_shortcode or ""),
            len(s.mpesa_passkey or ""),
            len(s.mpesa_consumer_key or ""),
            len(s.mpesa_consumer_secret or ""),
        )
    else:
        logger.warning(
            "M-Pesa [%s] MPESA_DEBUG_LOG_CREDENTIALS=1 — rotate keys after debugging",
            label,
        )


def build_callback_url() -> str:
    return f"{settings.base_url.rstrip('/')}{settings.mpesa_callback_path}"


def extract_webhook_fields(payload: dict[str, Any]) -> tuple[Optional[str], Optional[float], Optional[str]]:
    phone = payload.get("phone") or payload.get("msisdn") or payload.get("PhoneNumber")
    amount_raw = payload.get("amount") or payload.get("Amount") or payload.get("TransAmount")
    ref = payload.get("ref") or payload.get("MpesaReceiptNumber") or payload.get("mpesa_ref")
    amount = parse_amount(amount_raw) if amount_raw is not None else None
    if phone:
        phone = normalize_phone(str(phone))
    if ref:
        ref = str(ref).strip()
    return phone, amount, ref


def extract_c2b_fields(payload: dict[str, Any]) -> dict[str, Any]:
    phone = payload.get("MSISDN") or payload.get("Msisdn") or payload.get("phone")
    amount_raw = payload.get("TransAmount") or payload.get("Amount") or payload.get("amount")
    ref = payload.get("TransID") or payload.get("ref") or payload.get("MpesaReceiptNumber")
    account_ref = payload.get("BillRefNumber") or payload.get("AccountReference") or payload.get("account_ref")
    return {
        "phone": normalize_phone(str(phone)) if phone else None,
        "amount": parse_amount(amount_raw) if amount_raw is not None else None,
        "ref": str(ref).strip() if ref else None,
        "account_ref": str(account_ref).strip() if account_ref else "",
        "raw": payload,
    }


def stk_callback_result_is_success(result_code: Any) -> bool:
    """Daraja sends ResultCode as 0 or '0' on success; treat None as success (same as prior behavior)."""
    if result_code is None:
        return True
    return str(result_code).strip() == "0"


def _zowra_ref_from_payload_blob(payload: dict[str, Any]) -> str:
    """If AccountReference is missing from metadata, Safaricom still echoes ZOWRA-{id} somewhere in JSON."""
    try:
        blob = json.dumps(payload, default=str)
    except TypeError:
        blob = str(payload)
    m = re.search(r"ZOWRA-(\d+)", blob, re.IGNORECASE)
    return f"ZOWRA-{m.group(1)}" if m else ""


def _loan_ref_from_payload_blob(payload: dict[str, Any]) -> str:
    """Same idea as ZOWRA: sandbox callbacks sometimes omit Item AccountReference but LOAN-{id} appears in raw JSON."""
    try:
        blob = json.dumps(payload, default=str)
    except TypeError:
        blob = str(payload)
    m = re.search(r"LOAN-?(\d+)", blob, re.IGNORECASE)
    return f"LOAN-{m.group(1)}" if m else ""


def extract_stk_callback_fields(payload: dict[str, Any]) -> dict[str, Any]:
    stk_callback = payload.get("Body", {}).get("stkCallback", {})
    metadata_items = stk_callback.get("CallbackMetadata", {}).get("Item", []) or []
    metadata_map: dict[str, Any] = {}
    for item in metadata_items:
        name = item.get("Name")
        if name:
            metadata_map[name] = item.get("Value")

    phone = metadata_map.get("PhoneNumber") or payload.get("phone")
    amount_raw = metadata_map.get("Amount") or payload.get("amount")
    ref = metadata_map.get("MpesaReceiptNumber") or payload.get("ref")
    account_ref = (
        metadata_map.get("AccountReference")
        or metadata_map.get("BillRefNumber")
        or payload.get("AccountReference")
        or payload.get("account_ref")
    )
    if account_ref is not None:
        account_ref = str(account_ref).strip()
    if not account_ref:
        account_ref = _zowra_ref_from_payload_blob(payload)
    if not account_ref:
        account_ref = _loan_ref_from_payload_blob(payload)

    return {
        "phone": normalize_phone(str(phone)) if phone else None,
        "amount": parse_amount(amount_raw) if amount_raw is not None else None,
        "ref": str(ref).strip() if ref else None,
        "account_ref": account_ref or "",
        "result_code": stk_callback.get("ResultCode"),
        "result_desc": stk_callback.get("ResultDesc", ""),
        "merchant_request_id": stk_callback.get("MerchantRequestID"),
        "checkout_request_id": stk_callback.get("CheckoutRequestID"),
        "raw": payload,
    }


def get_access_token() -> str:
    _log_mpesa_diagnostics("step1_oauth_before")
    logger.info("[Daraja 1/2] GET OAuth token %s", DARAJA_OAUTH_URL)
    credentials = f"{settings.mpesa_consumer_key}:{settings.mpesa_consumer_secret}"
    encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
    headers = {"Authorization": f"Basic {encoded}"}
    response = requests.get(
        DARAJA_OAUTH_URL,
        headers=headers,
        timeout=30,
    )
    if not response.ok:
        try:
            body: Any = response.json()
        except ValueError:
            body = response.text[:2000]
        logger.error(
            "[Daraja 1/2 FAILED] OAuth HTTP status=%s body=%r | %s",
            response.status_code,
            body,
            _credential_preview(),
        )
        _log_mpesa_diagnostics("step1_oauth_http_error")
        raise DarajaRequestError(response.status_code, body, step="oauth_http")
    data = response.json()
    token = data.get("access_token")
    if not token:
        logger.error(
            "[Daraja 1/2 FAILED] OAuth JSON missing access_token: %r | %s",
            data,
            _credential_preview(),
        )
        _log_mpesa_diagnostics("step1_oauth_body_missing_token")
        raise DarajaRequestError(response.status_code, data, step="oauth_no_token_in_body")
    logger.info("[Daraja 1/2 OK] access_token len=%s", len(token))
    return str(token)


class DarajaRequestError(Exception):
    """Raised when Daraja returns a non-success response (body may be JSON or text)."""

    def __init__(self, status_code: int, body: Any, *, step: str = "daraja"):
        self.status_code = status_code
        self.body = body
        self.step = step
        super().__init__(str(body))


def stk_push(phone: str, amount: float, account_reference: str, transaction_desc: str) -> dict[str, Any]:
    _log_mpesa_diagnostics("step2_stk_before")
    logger.info("[Daraja 2/2] STK push starting → %s", DARAJA_STK_PUSH_URL)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    password_raw = f"{settings.mpesa_shortcode}{settings.mpesa_passkey}{timestamp}"
    password = base64.b64encode(password_raw.encode("utf-8")).decode("utf-8")
    token = get_access_token()

    payload = {
        "BusinessShortCode": settings.mpesa_shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(float(amount)),
        "PartyA": normalize_phone(phone),
        "PartyB": settings.mpesa_shortcode,
        "PhoneNumber": normalize_phone(phone),
        "CallBackURL": build_callback_url(),
        "AccountReference": account_reference,
        "TransactionDesc": transaction_desc,
    }
    logger.info(
        "[Daraja 2/2] STK POST body (no secrets): phone=%s amount=%s AccountReference=%s "
        "TransactionDesc=%s PartyB(shortcode)=%s Timestamp=%s",
        normalize_phone(phone),
        amount,
        account_reference,
        transaction_desc,
        settings.mpesa_shortcode,
        timestamp,
    )
    logger.debug("STK Authorization: Bearer <token len=%s>", len(token))
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        DARAJA_STK_PUSH_URL,
        json=payload,
        headers=headers,
        timeout=30,
    )
    raw_text = response.text[:4000]
    if response.ok:
        try:
            data = response.json()
        except ValueError:
            logger.error(
                "[Daraja 2/2 FAILED] STK HTTP %s but body is not JSON: %s | %s",
                response.status_code,
                raw_text,
                _credential_preview(),
            )
            _log_mpesa_diagnostics("step2_stk_non_json_body")
            raise DarajaRequestError(response.status_code, raw_text, step="stk_non_json_body")
        # Daraja sometimes returns HTTP 200 with { errorCode, errorMessage } (e.g. Wrong credentials).
        if isinstance(data, dict) and (
            data.get("errorMessage") is not None
            or (data.get("errorCode") is not None and data.get("ResponseCode") is None)
        ):
            logger.error(
                "[Daraja 2/2 FAILED] STK error envelope HTTP %s: %r | %s",
                response.status_code,
                data,
                _credential_preview(),
            )
            _log_mpesa_diagnostics("step2_stk_error_envelope_200")
            raise DarajaRequestError(response.status_code, data, step="stk_error_envelope_http200")
        rc = data.get("ResponseCode")
        if rc not in (0, "0", None):
            logger.error(
                "[Daraja 2/2 FAILED] STK business ResponseCode=%s ResponseDescription=%s full=%r | %s",
                rc,
                data.get("ResponseDescription"),
                data,
                _credential_preview(),
            )
            _log_mpesa_diagnostics("step2_stk_business_error")
            raise DarajaRequestError(response.status_code, data, step="stk_business_error")
        logger.info(
            "[Daraja 2/2 OK] STK accepted phone=%s amount=%s ref=%s response=%s",
            normalize_phone(phone),
            amount,
            account_reference,
            {k: data.get(k) for k in ("MerchantRequestID", "CheckoutRequestID", "ResponseCode", "ResponseDescription") if k in data},
        )
        return data
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text[:2000]
    logger.error(
        "[Daraja 2/2 FAILED] STK HTTP status=%s body=%r raw_prefix=%r | %s",
        response.status_code,
        body,
        raw_text[:500],
        _credential_preview(),
    )
    _log_mpesa_diagnostics("step2_stk_http_error")
    # 404 + Invalid Access Token = bad OAuth app; 403 + Wrong credentials = often bad token/secret pair.
    raise DarajaRequestError(response.status_code, body, step="stk_http_error")


def send_loan_acceptance_stk(loan: "Loan") -> dict[str, Any]:
    """STK Push consent fee to borrower — PIN seals the offer; amount is not loan repayment.

    Uses ZOWRA-{id} (not LOAN-{id}) so callbacks route to signature confirmation, not repayment.
    **Safaricom controls the on-phone STK text** (Paybill business name + amount + account ref).
    TransactionDesc is short and often not shown as a full sentence — see docs/REFERENCE.md §1 (M-Pesa phone UI).
    """
    from app.services.loan_acceptance_copy import consent_stk_charge_shillings, consent_stk_log_line, stk_transaction_desc

    fee = float(settings.consent_fee_kes)
    amt = consent_stk_charge_shillings(fee)
    desc = stk_transaction_desc(int(loan.id))
    logger.info("%s", consent_stk_log_line(loan, consent_fee_kes=fee))
    logger.info(
        "Acceptance STK initiating loan_id=%s to_borrower=%s amount=%s callback=%s desc=%r",
        loan.id,
        loan.borrower_phone,
        amt,
        build_callback_url(),
        desc,
    )
    return stk_push(
        phone=loan.borrower_phone,
        amount=float(amt),
        account_reference=f"ZOWRA-{loan.id}",
        transaction_desc=desc,
    )


def _repay_desc(loan_id: int) -> str:
    from app.services.loan_acceptance_copy import MPESA_STK_TRANSACTION_DESC_MAX_LEN

    tail = str(int(loan_id))[-6:]
    s = f"Zowra R{tail}"
    return s[:MPESA_STK_TRANSACTION_DESC_MAX_LEN]


def send_repayment_stk(loan: "Loan", amount_kes: float) -> dict[str, Any]:
    """STK Push for loan repayment — AccountReference LOAN-{id} routes callback to repay_loan."""
    desc = _repay_desc(int(loan.id))
    amt = max(1, int(round(float(amount_kes))))
    logger.info(
        "Repayment STK loan_id=%s borrower=%s amount=%s",
        loan.id,
        loan.borrower_phone,
        amt,
    )
    return stk_push(
        phone=loan.borrower_phone,
        amount=float(amt),
        account_reference=f"LOAN-{loan.id}",
        transaction_desc=desc,
    )


def b2c_payment_request(phone: str, amount_kes: int, remarks: str) -> dict[str, Any]:
    """Business Payment (B2C) to lender phone. Requires MPESA_B2C_SECURITY_CREDENTIAL and initiator."""
    s = settings
    url = s.mpesa_b2c_url
    base = s.base_url.rstrip("/")
    timeout_url = s.mpesa_b2c_queue_timeout_url or f"{base}/mpesa/b2c/queue-timeout"
    result_url = s.mpesa_b2c_result_url or f"{base}/mpesa/b2c/result"
    token = get_access_token()
    payload = {
        "InitiatorName": s.mpesa_initiator_name,
        "SecurityCredential": s.mpesa_b2c_security_credential,
        "CommandID": s.mpesa_b2c_command_id,
        "Amount": str(int(amount_kes)),
        "PartyA": s.mpesa_shortcode,
        "PartyB": normalize_phone(phone),
        "Remarks": (remarks or "Zowra payout")[:100],
        "QueueTimeOutURL": timeout_url,
        "ResultURL": result_url,
        "Occasion": (remarks or "Zowra")[:100],
    }
    logger.info(
        "B2C request PartyB=%s Amount=%s",
        payload["PartyB"],
        payload["Amount"],
    )
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    response = requests.post(url, json=payload, headers=headers, timeout=45)
    raw_text = response.text[:4000]
    if response.ok:
        try:
            data = response.json()
        except ValueError:
            raise DarajaRequestError(response.status_code, raw_text, step="b2c_non_json")
        rc = data.get("ResponseCode")
        if rc not in (0, "0", None):
            raise DarajaRequestError(response.status_code, data, step="b2c_business_error")
        return data
    try:
        body: Any = response.json()
    except ValueError:
        body = raw_text
    raise DarajaRequestError(response.status_code, body, step="b2c_http_error")
