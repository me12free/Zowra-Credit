import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_client_token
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
from app.utils.validators import normalize_phone, parse_amount, validate_phone

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["loans"],
    dependencies=[Depends(require_client_token)],
)


def _loan_row_for_phone(loan, phone: str) -> dict:
    n = normalize_phone(phone)
    role = "borrower" if loan.borrower_phone == n else "lender"
    return {
        "id": loan.id,
        "lender_phone": loan.lender_phone,
        "borrower_phone": loan.borrower_phone,
        "amount": loan.amount,
        "amount_repaid": loan.amount_repaid,
        "balance": loan.balance,
        "status": loan.status,
        "created_at": loan.created_at,
        "confirmed_at": loan.confirmed_at,
        "repaid_at": loan.repaid_at,
        "your_role": role,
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
    if not lender_phone or not validate_phone(lender_phone):
        raise HTTPException(status_code=400, detail="Invalid lender_phone")
    if not borrower_phone or not validate_phone(borrower_phone):
        raise HTTPException(status_code=400, detail="Invalid borrower_phone")
    if amount is None:
        raise HTTPException(status_code=400, detail="Invalid amount")
    loan = create_loan(db, lender_phone=lender_phone, borrower_phone=borrower_phone, amount=amount)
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
    return {
        "message": "loan created; borrower must accept via M-Pesa STK (KES 1) before debt applies",
        "loan_id": loan.id,
        "status": loan.status,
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
    return {
        "loan_id": loan.id,
        "status": loan.status,
        "amount": loan.amount,
        "amount_repaid": loan.amount_repaid,
        "balance": loan.balance,
        "payments": [
            {
                "id": payment.id,
                "amount": payment.amount,
                "payment_type": payment.payment_type,
                "mpesa_ref": payment.mpesa_ref,
                "payer_phone": payment.payer_phone,
                "created_at": payment.created_at,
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
