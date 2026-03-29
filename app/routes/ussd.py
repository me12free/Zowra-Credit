import logging

from fastapi import APIRouter, BackgroundTasks, Depends, Form
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models.loan import Loan
from app.services.mpesa_service import DarajaRequestError, send_loan_acceptance_stk, send_repayment_stk
from app.services.stk_session_service import record_stk_checkout_session
from app.services.ussd_service import handle_ussd
from app.utils.validators import normalize_phone, validate_phone

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ussd"])


def _run_acceptance_stk(loan_id: int) -> None:
    db = SessionLocal()
    try:
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        if not loan:
            logger.warning("Acceptance STK skipped: loan_id=%s not found", loan_id)
            return
        if loan.status != "pending":
            logger.info("Acceptance STK skipped: loan_id=%s status=%s", loan_id, loan.status)
            return
        logger.info(
            "Acceptance STK running loan_id=%s borrower=%s (lender=%s)",
            loan.id,
            loan.borrower_phone,
            loan.lender_phone,
        )
        resp = send_loan_acceptance_stk(loan)
        if isinstance(resp, dict):
            cid = resp.get("CheckoutRequestID")
            if cid:
                record_stk_checkout_session(
                    db,
                    checkout_request_id=str(cid),
                    loan_id=int(loan.id),
                    purpose="signature",
                    expected_amount=None,
                )
    except DarajaRequestError as exc:
        logger.error(
            "Acceptance STK FAILED loan_id=%s daraja_step=%s http_status=%s body=%r",
            loan_id,
            getattr(exc, "step", "?"),
            exc.status_code,
            exc.body,
        )
        if isinstance(exc.body, dict) and exc.body.get("errorMessage") == "Wrong credentials":
            logger.warning(
                "Daraja Wrong credentials — check MPESA_CONSUMER_KEY/SECRET, shortcode+passkey "
                "for same app, sandbox vs production URLs. Set MPESA_DEBUG_LOG_CREDENTIALS=1 "
                "to log full values (rotate keys after)."
            )
    except Exception:
        logger.exception("Acceptance STK error loan_id=%s", loan_id)
    finally:
        db.close()


def _run_repayment_stk(loan_id: int, amount_kes: float) -> None:
    db = SessionLocal()
    try:
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        if not loan:
            logger.warning("Repayment STK skipped: loan_id=%s not found", loan_id)
            return
        if loan.status != "confirmed" or float(loan.balance or 0) <= 0:
            logger.info("Repayment STK skipped: loan_id=%s status=%s balance=%s", loan_id, loan.status, loan.balance)
            return
        logger.info(
            "Repayment STK loan_id=%s borrower=%s amount=%s",
            loan_id,
            loan.borrower_phone,
            amount_kes,
        )
        resp = send_repayment_stk(loan, amount_kes)
        if isinstance(resp, dict):
            cid = resp.get("CheckoutRequestID")
            if cid:
                amt = max(1, int(round(float(amount_kes))))
                record_stk_checkout_session(
                    db,
                    checkout_request_id=str(cid),
                    loan_id=int(loan.id),
                    purpose="repayment",
                    expected_amount=float(amt),
                )
    except DarajaRequestError as exc:
        logger.error(
            "Repayment STK FAILED loan_id=%s step=%s http=%s body=%r",
            loan_id,
            getattr(exc, "step", "?"),
            exc.status_code,
            exc.body,
        )
    except Exception:
        logger.exception("Repayment STK error loan_id=%s", loan_id)
    finally:
        db.close()


@router.post("/ussd", response_class=PlainTextResponse)
async def ussd_callback(
    background_tasks: BackgroundTasks,
    sessionId: str = Form(...),
    serviceCode: str = Form(...),
    phoneNumber: str = Form(...),
    text: str = Form(""),
    db: Session = Depends(get_db),
) -> str:
    phone = normalize_phone(phoneNumber)
    if not validate_phone(phone):
        logger.warning("Rejected USSD request with invalid phone: %s", phoneNumber)
        return "END Invalid phone format."

    raw_text = (text or "").strip()
    logger.info(
        "USSD session=%s phone=%s text=%r len=%s",
        sessionId,
        phone,
        raw_text,
        len(raw_text),
    )
    body, stk_loans, repay_stk_items = handle_ussd(phone=phone, text=text, db=db)
    preview = body[:220] + ("..." if len(body) > 220 else "")
    logger.info(
        "USSD response len=%s stk_queue=%s repay_stk=%s preview=%r",
        len(body),
        stk_loans,
        repay_stk_items,
        preview,
    )
    for lid in stk_loans:
        background_tasks.add_task(_run_acceptance_stk, lid)
    for lid, amt in repay_stk_items:
        background_tasks.add_task(_run_repayment_stk, lid, amt)
    return body
