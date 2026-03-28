import logging
from uuid import uuid4

import requests
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.services.loan_acceptance_copy import consent_stk_charge_shillings, consent_stk_log_line
from app.database import get_db
from app.dependencies import require_client_token
from app.loan_metrics import loan_lifecycle_metrics
from app.services.loan_service import (
    create_loan,
    get_loan_by_id_for_phone,
    get_loans_grouped_for_phone,
    get_user_dashboard_summary,
    list_loans_for_phone,
    list_payments_for_loan,
    list_repayable_loans_for_borrower,
    repay_loan,
)
from app.services.mpesa_service import DarajaRequestError, send_loan_acceptance_stk
from app.utils.validators import (
    normalize_phone,
    parse_amount,
    parse_interest_percent,
    parse_repayment_period_days,
    validate_phone,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["loans"],
    dependencies=[Depends(require_client_token)],
)


def _loan_row_for_phone(loan, phone: str) -> dict:
    n = normalize_phone(phone)
    role = "borrower" if loan.borrower_phone == n else "lender"
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    md = loan.maturity_date
    return {
        "id": loan.id,
        "lender_phone": loan.lender_phone,
        "borrower_phone": loan.borrower_phone,
        "principal": loan.amount,
        "interest_rate_percent": ir,
        "total_repayable": tr,
        "amount": loan.amount,
        "amount_repaid": loan.amount_repaid,
        "balance": loan.balance,
        "status": loan.status,
        "repayment_period_days": int(getattr(loan, "repayment_period_days", 0) or 0),
        "maturity_date": md.isoformat() if md else None,
        "created_at": loan.created_at,
        "confirmed_at": loan.confirmed_at,
        "repaid_at": loan.repaid_at,
        "your_role": role,
        "metrics": loan_lifecycle_metrics(loan),
    }


@router.get("/loans")
def get_loans(phone: str, db: Session = Depends(get_db)) -> list[dict]:
    if not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    loans = list_loans_for_phone(db, phone)
    return [_loan_row_for_phone(loan, phone) for loan in loans]


@router.get("/loans/grouped")
def get_loans_grouped(phone: str, db: Session = Depends(get_db)) -> dict:
    """Loans split by role for dashboard UIs (borrow vs lend, pending acceptance)."""
    if not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    grouped = get_loans_grouped_for_phone(db, phone)
    return {
        "phone": grouped["phone"],
        "as_borrower": [_loan_row_for_phone(l, phone) for l in grouped["as_borrower"]],
        "as_lender": [_loan_row_for_phone(l, phone) for l in grouped["as_lender"]],
        "pending_acceptance_as_borrower": [
            _loan_row_for_phone(l, phone) for l in grouped["pending_acceptance_as_borrower"]
        ],
        "pending_acceptance_as_lender": [
            _loan_row_for_phone(l, phone) for l in grouped["pending_acceptance_as_lender"]
        ],
    }


@router.get("/loans/repayable")
def get_repayable_loans(phone: str, db: Session = Depends(get_db)) -> list[dict]:
    """Confirmed loans with balance > 0 (borrower may repay)."""
    if not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    loans = list_repayable_loans_for_borrower(db, phone)
    return [_loan_row_for_phone(loan, phone) for loan in loans]


@router.post("/loans")
def create_loan_record(payload: dict, db: Session = Depends(get_db)) -> dict:
    lender_phone = payload.get("lender_phone")
    borrower_phone = payload.get("borrower_phone")
    amount = parse_amount(payload.get("amount"))
    ir = parse_interest_percent(payload.get("interest_rate_percent", 0))
    rp_raw = payload.get("repayment_period_days")
    rp = None
    if rp_raw is not None and str(rp_raw).strip() != "":
        rp = parse_repayment_period_days(
            rp_raw,
            min_days=settings.min_repayment_period_days,
            max_days=settings.max_repayment_period_days,
        )
        if rp is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"repayment_period_days must be between "
                    f"{settings.min_repayment_period_days} and {settings.max_repayment_period_days}"
                ),
            )
    if not lender_phone or not validate_phone(lender_phone):
        raise HTTPException(status_code=400, detail="Invalid lender_phone")
    if not borrower_phone or not validate_phone(borrower_phone):
        raise HTTPException(status_code=400, detail="Invalid borrower_phone")
    if amount is None:
        raise HTTPException(status_code=400, detail="Invalid amount")
    if ir is None:
        raise HTTPException(status_code=400, detail="Invalid interest_rate_percent (0-100)")
    loan = create_loan(
        db,
        lender_phone=lender_phone,
        borrower_phone=borrower_phone,
        amount=amount,
        interest_rate_percent=ir,
        repayment_period_days=rp,
    )
    stk_sent = False
    try:
        send_loan_acceptance_stk(loan)
        stk_sent = True
    except DarajaRequestError as exc:
        logger.warning(
            "Acceptance STK skipped after loan create: daraja_step=%s status=%s body=%r",
            getattr(exc, "step", "?"),
            exc.status_code,
            exc.body,
        )
    except requests.RequestException as exc:
        logger.warning("Acceptance STK failed after loan create (network/upstream): %s", exc)
    fee = consent_stk_charge_shillings(settings.consent_fee_kes)
    return {
        "message": (
            f"Loan offer created (pending). Borrower must complete consent STK KES {fee} "
            "(seals agreement only; not a repayment). Debt applies after successful PIN."
        ),
        "loan_id": loan.id,
        "status": loan.status,
        "consent_fee_kes_charged": fee,
        "borrower_offer_summary": consent_stk_log_line(loan, consent_fee_kes=settings.consent_fee_kes),
        "borrower_acceptance_stk_sent": stk_sent,
    }


@router.get("/loans/{loan_id}")
def get_loan(loan_id: int, phone: str, db: Session = Depends(get_db)) -> dict:
    if not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    loan = get_loan_by_id_for_phone(db, loan_id=loan_id, phone=phone)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return _loan_row_for_phone(loan, phone)


@router.get("/loans/{loan_id}/ledger")
def get_loan_ledger(loan_id: int, phone: str, db: Session = Depends(get_db)) -> dict:
    if not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    loan = get_loan_by_id_for_phone(db, loan_id=loan_id, phone=phone)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    payments = list_payments_for_loan(db, loan_id=loan.id)

    def _mask_ref(ref: str) -> str:
        s = (ref or "").strip()
        if len(s) <= 4:
            return "****"
        return f"****{s[-4:]}"

    return {
        "status": loan.status,
        "principal": loan.amount,
        "interest_rate_percent": float(getattr(loan, "interest_rate_percent", 0) or 0),
        "total_repayable": float(getattr(loan, "total_repayable", loan.amount) or loan.amount),
        "repayment_period_days": int(getattr(loan, "repayment_period_days", 0) or 0),
        "maturity_date": loan.maturity_date.isoformat() if loan.maturity_date else None,
        "amount_repaid": loan.amount_repaid,
        "balance": loan.balance,
        "metrics": loan_lifecycle_metrics(loan),
        "payments": [
            {
                "amount": payment.amount,
                "payment_type": payment.payment_type,
                "mpesa_ref_masked": _mask_ref(payment.mpesa_ref),
                "payer_phone": payment.payer_phone,
                "created_at": payment.created_at.isoformat() if payment.created_at else None,
            }
            for payment in payments
        ],
    }


@router.post("/loans/{loan_id}/repay")
def repay_loan_record(loan_id: int, payload: dict, db: Session = Depends(get_db)) -> dict:
    phone = payload.get("phone")
    amount = parse_amount(payload.get("amount"))
    ref = str(payload.get("ref") or f"API-{uuid4().hex[:12].upper()}")
    if not phone or not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    if amount is None:
        raise HTTPException(status_code=400, detail="Invalid amount")
    existing = get_loan_by_id_for_phone(db, loan_id=loan_id, phone=phone)
    if not existing:
        raise HTTPException(status_code=404, detail="Loan not found")
    if existing.status == "pending":
        raise HTTPException(
            status_code=400,
            detail="Loan not yet accepted by borrower; repayment is blocked until M-Pesa confirmation (KES 1).",
        )
    if existing.status == "repaid":
        raise HTTPException(status_code=400, detail="Loan already repaid")
    updated = repay_loan(db, loan_id=loan_id, payer_phone=phone, amount=amount, mpesa_ref=ref)
    if not updated:
        raise HTTPException(status_code=404, detail="Loan not found")
    return {
        "message": "repayment recorded",
        "loan_id": updated.id,
        "status": updated.status,
        "balance": updated.balance,
        "amount_repaid": updated.amount_repaid,
        "ref": ref,
    }


@router.get("/dashboard/summary")
def dashboard_summary(phone: str, db: Session = Depends(get_db)) -> dict:
    if not validate_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone")
    return get_user_dashboard_summary(db, phone)
