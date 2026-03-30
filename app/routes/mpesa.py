import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_client_token
from app.services.loan_service import confirm_loan_by_signature, repay_loan
from app.services.stk_session_service import resolve_stk_checkout_session
from app.services.notification_service import (
    send_loan_activated_resend,
    send_loan_activated_sms,
    send_repayment_recorded_notifications,
)
from app.services.mpesa_service import (
    DarajaRequestError,
    extract_c2b_fields,
    extract_stk_callback_fields,
    stk_callback_result_is_success,
    extract_webhook_fields,
    stk_push,
)
from app.utils.security import has_required_json_fields, is_safe_content_type, is_valid_webhook_token
from app.utils.validators import parse_account_reference, parse_amount, parse_zowra_acceptance_reference, validate_phone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/mpesa", tags=["mpesa"])


def _notify_loan_activated(db: Session, loan) -> None:
    """Do not fail M-Pesa callback if optional notifications error."""
    try:
        send_loan_activated_resend(db, loan)
    except Exception:
        logger.exception("Resend post-activation failed loan_id=%s", getattr(loan, "id", None))
    try:
        send_loan_activated_sms(db, loan)
    except Exception:
        logger.exception("SMS post-activation failed loan_id=%s", getattr(loan, "id", None))


def _process_payment_from_payload(
    *,
    db: Session,
    phone: str | None,
    amount: float | None,
    ref: str | None,
    account_ref: str = "",
) -> dict:
    """Return Daraja-friendly dict (ResultCode/ResultDesc). Do not raise HTTPException (STK/C2B callbacks)."""
    if not phone or not validate_phone(phone):
        return {"ResultCode": 1, "ResultDesc": "Invalid phone"}
    if amount is None or amount <= 0:
        return {"ResultCode": 1, "ResultDesc": "Invalid amount"}
    if not ref:
        return {"ResultCode": 1, "ResultDesc": "Missing transaction reference"}

    accept_loan_id = parse_zowra_acceptance_reference(account_ref)
    if accept_loan_id is not None:
        updated = confirm_loan_by_signature(
            db,
            borrower_phone=phone,
            amount=amount,
            mpesa_ref=ref,
            loan_id=accept_loan_id,
        )
        if not updated:
            logger.warning("No pending loan for accept ref=%s phone=%s", account_ref, phone)
            return {"ResultCode": 1, "ResultDesc": "No pending loan for acceptance"}
        logger.info("Loan signature confirmed loan_id=%s ref=%s account_ref=%s", updated.id, ref, account_ref)
        _notify_loan_activated(db, updated)
        return {"ResultCode": 0, "ResultDesc": "Accepted"}

    loan_id = parse_account_reference(account_ref)

    if loan_id is not None:
        updated = repay_loan(db, loan_id=loan_id, payer_phone=phone, amount=amount, mpesa_ref=ref)
        if not updated:
            return {"ResultCode": 1, "ResultDesc": "Loan not found for repayment"}
        logger.info("Repayment processed loan_id=%s ref=%s amount=%s", updated.id, ref, amount)
        try:
            send_repayment_recorded_notifications(db, updated, float(amount))
        except Exception:
            logger.exception("repayment SMS failed loan_id=%s", updated.id)
        return {"ResultCode": 0, "ResultDesc": "Repayment processed"}

    logger.error(
        "Unroutable payment: expected LOAN-/ZOWRA- in account ref or stk_checkout_sessions row. "
        "phone=%s amount=%s ref=%s account_ref=%r",
        phone,
        amount,
        ref,
        account_ref,
    )
    # Acknowledge to Daraja; do not guess a loan (1 KES repay was mistaken for consent before).
    return {"ResultCode": 0, "ResultDesc": "Received; not posted — missing route"}


@router.post("/webhook")
async def mpesa_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    if not is_safe_content_type(request):
        raise HTTPException(status_code=415, detail="Unsupported content type")
    if not is_valid_webhook_token(request):
        raise HTTPException(status_code=401, detail="Unauthorized webhook source")

    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid payload")

    if has_required_json_fields(payload, ["phone", "amount", "ref"]):
        phone = payload.get("phone")
        amount = parse_amount(payload.get("amount"))
        ref = str(payload.get("ref")).strip()
        account_ref = str(payload.get("account_ref") or "").strip()
    else:
        phone, amount, ref = extract_webhook_fields(payload)
        account_ref = str(payload.get("AccountReference") or payload.get("BillRefNumber") or "").strip()

    result = _process_payment_from_payload(
        db=db,
        phone=phone,
        amount=amount,
        ref=ref,
        account_ref=account_ref,
    )
    if result.get("ResultCode") not in (0, "0", None):
        raise HTTPException(status_code=400, detail=result.get("ResultDesc", "Payment rejected"))
    return result


@router.post("/c2b/validation")
async def c2b_validation(request: Request) -> dict:
    if not is_safe_content_type(request):
        raise HTTPException(status_code=415, detail="Unsupported content type")
    # Daraja does not send MPESA_WEBHOOK_TOKEN; do not gate official M-Pesa callbacks on it.
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid payload")
    parsed = extract_c2b_fields(payload)
    if not parsed["phone"] or parsed["amount"] is None:
        return {"ResultCode": "C2B00012", "ResultDesc": "Rejected"}
    return {"ResultCode": "0", "ResultDesc": "Accepted"}


@router.post("/c2b/confirmation")
async def c2b_confirmation(request: Request, db: Session = Depends(get_db)) -> dict:
    if not is_safe_content_type(request):
        raise HTTPException(status_code=415, detail="Unsupported content type")
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid payload")

    parsed = extract_c2b_fields(payload)
    return _process_payment_from_payload(
        db=db,
        phone=parsed["phone"],
        amount=parsed["amount"],
        ref=parsed["ref"],
        account_ref=parsed["account_ref"],
    )


@router.post("/stk/callback")
async def stk_callback(request: Request, db: Session = Depends(get_db)) -> dict:
    if not is_safe_content_type(request):
        raise HTTPException(status_code=415, detail="Unsupported content type")
    # Safaricom STK callback has no custom auth header; MPESA_WEBHOOK_TOKEN is for /mpesa/webhook only.
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid payload")

    parsed = extract_stk_callback_fields(payload)
    account_ref = str(parsed.get("account_ref") or "").strip()
    checkout_id = parsed.get("checkout_request_id")
    if checkout_id:
        resolved = resolve_stk_checkout_session(db, str(checkout_id))
        if resolved:
            lid, purpose = resolved
            if purpose == "repayment":
                account_ref = f"LOAN-{lid}"
            else:
                account_ref = f"ZOWRA-{lid}"
            logger.info(
                "STK routed via CheckoutRequestID %s -> %s loan_id=%s",
                checkout_id,
                purpose,
                lid,
            )
    logger.info(
        "STK callback parsed phone=%s amount=%s account_ref=%r result_code=%r",
        parsed.get("phone"),
        parsed.get("amount"),
        account_ref,
        parsed.get("result_code"),
    )
    if not stk_callback_result_is_success(parsed.get("result_code")):
        logger.warning("STK callback failed result_code=%s desc=%s", parsed.get("result_code"), parsed.get("result_desc"))
        return {"ResultCode": 0, "ResultDesc": "Received failed STK callback"}

    return _process_payment_from_payload(
        db=db,
        phone=parsed["phone"],
        amount=parsed["amount"],
        ref=parsed["ref"],
        account_ref=account_ref,
    )


@router.post("/stk-push", dependencies=[Depends(require_client_token)])
async def trigger_stk_push(payload: dict) -> dict:
    phone = payload.get("phone")
    amount = parse_amount(payload.get("amount"))
    loan_id = payload.get("loan_id")
    account_reference = str(payload.get("account_reference") or "").strip()
    transaction_desc = str(payload.get("transaction_desc") or "Zowra Credit repayment").strip()

    if not phone or not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    if amount is None:
        raise HTTPException(status_code=400, detail="Invalid amount")
    if not account_reference:
        account_reference = f"LOAN-{loan_id}" if isinstance(loan_id, int) else "ZOWRA-CREDIT"

    try:
        response = stk_push(
            phone=phone,
            amount=amount,
            account_reference=account_reference,
            transaction_desc=transaction_desc,
        )
    except DarajaRequestError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Daraja STK Push failed",
                "daraja_step": getattr(exc, "step", None),
                "upstream_status": exc.status_code,
                "upstream": exc.body,
                "hint": (
                    "If upstream shows Invalid Access Token, verify MPESA_CONSUMER_KEY/SECRET "
                    "match your sandbox app and that the Lipa na M-Pesa Sandbox product is active."
                ),
            },
        ) from exc
    return {"message": "STK push initiated", "data": response}


@router.post("/simulate", dependencies=[Depends(require_client_token)])
async def simulate_mpesa_payload(payload: dict, db: Session = Depends(get_db)) -> dict:
    phone = payload.get("phone")
    amount = parse_amount(payload.get("amount"))
    action = str(payload.get("action", "signature")).strip().lower()
    ref = str(payload.get("ref") or f"SIM-{uuid4().hex[:10].upper()}")

    if not phone or not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    if amount is None or amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid amount")

    if action == "repayment":
        loan_id = payload.get("loan_id")
        if not isinstance(loan_id, int):
            raise HTTPException(status_code=400, detail="loan_id must be an integer")
        updated = repay_loan(db, loan_id=loan_id, payer_phone=phone, amount=amount, mpesa_ref=ref)
        if not updated:
            raise HTTPException(status_code=404, detail="Loan not found")
        try:
            send_repayment_recorded_notifications(db, updated, float(amount))
        except Exception:
            logger.exception("simulate repayment SMS failed loan_id=%s", updated.id)
        return {
            "message": "repayment recorded",
            "loan_id": updated.id,
            "status": updated.status,
            "balance": updated.balance,
            "amount_repaid": updated.amount_repaid,
            "ref": ref,
        }

    sig_loan_id = payload.get("loan_id")
    if sig_loan_id is not None and not isinstance(sig_loan_id, int):
        raise HTTPException(status_code=400, detail="loan_id must be an integer when provided")
    updated = confirm_loan_by_signature(
        db,
        borrower_phone=phone,
        amount=amount,
        mpesa_ref=ref,
        loan_id=sig_loan_id,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="No pending loan found")
    # Keep /mpesa/simulate("signature") behavior consistent with the real
    # Daraja STK callback path: consent success confirms the loan and triggers
    # lender/borrower activation notifications.
    _notify_loan_activated(db, updated)
    return {
        "message": "signature recorded",
        "loan_id": updated.id,
        "status": updated.status,
        "balance": updated.balance,
        "amount_repaid": updated.amount_repaid,
        "ref": ref,
    }


@router.post("/b2c/queue-timeout")
async def b2c_queue_timeout(request: Request) -> dict:
    """Daraja calls when B2C request times out in the queue."""
    try:
        payload = await request.json()
    except Exception:
        payload = {}
    logger.warning("B2C queue timeout payload keys=%s", list(payload.keys()) if isinstance(payload, dict) else None)
    return {"ResultCode": 0, "ResultDesc": "Received"}


@router.post("/b2c/result")
async def b2c_result(request: Request) -> dict:
    """Daraja asynchronous result for B2C (final transaction outcome)."""
    try:
        payload = await request.json()
    except Exception:
        payload = {}
    logger.info("B2C result callback: %s", payload)
    return {"ResultCode": 0, "ResultDesc": "Received"}
