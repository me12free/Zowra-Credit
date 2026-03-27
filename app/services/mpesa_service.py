import base64
import logging
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

import requests

from app.config import settings
from app.utils.validators import normalize_phone, parse_amount

if TYPE_CHECKING:
    from app.models.loan import Loan

logger = logging.getLogger(__name__)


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
    account_ref = metadata_map.get("AccountReference") or payload.get("AccountReference") or payload.get("account_ref")

    return {
        "phone": normalize_phone(str(phone)) if phone else None,
        "amount": parse_amount(amount_raw) if amount_raw is not None else None,
        "ref": str(ref).strip() if ref else None,
        "account_ref": str(account_ref).strip() if account_ref else "",
        "result_code": stk_callback.get("ResultCode"),
        "result_desc": stk_callback.get("ResultDesc", ""),
        "merchant_request_id": stk_callback.get("MerchantRequestID"),
        "checkout_request_id": stk_callback.get("CheckoutRequestID"),
        "raw": payload,
    }


def get_access_token() -> str:
    credentials = f"{settings.mpesa_consumer_key}:{settings.mpesa_consumer_secret}"
    encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
    headers = {"Authorization": f"Basic {encoded}"}
    response = requests.get(
        "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials",
        headers=headers,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["access_token"]


class DarajaRequestError(Exception):
    """Raised when Daraja returns a non-success response (body may be JSON or text)."""

    def __init__(self, status_code: int, body: Any):
        self.status_code = status_code
        self.body = body
        super().__init__(str(body))


def stk_push(phone: str, amount: float, account_reference: str, transaction_desc: str) -> dict[str, Any]:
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
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest",
        json=payload,
        headers=headers,
        timeout=30,
    )
    if response.ok:
        return response.json()
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text[:2000]
    # Daraja often returns HTTP 404 with errorMessage "Invalid Access Token" — the URL is fine;
    # the token is rejected (wrong consumer key/secret, wrong app, or missing API product).
    raise DarajaRequestError(response.status_code, body)


def send_loan_acceptance_stk(loan: "Loan") -> dict[str, Any]:
    """STK Push KES 1 to borrower so they enter M-Pesa PIN to accept recorded loan terms.

    Uses ZOWRA-{id} (not LOAN-{id}) so Daraja callbacks route to signature confirmation,
    not repayment mapping.
    """
    desc = f"Zowra L{loan.id} KES{int(loan.amount)}"
    if len(desc) > 20:
        desc = desc[:20]
    return stk_push(
        phone=loan.borrower_phone,
        amount=1,
        account_reference=f"ZOWRA-{loan.id}",
        transaction_desc=desc,
    )
