from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.loan import Loan
from app.models.payment import Payment
from app.models.user import User
from app.utils.validators import normalize_phone


def get_or_create_user(db: Session, phone: str, role: str) -> User:
    normalized = normalize_phone(phone)
    existing = db.query(User).filter(User.phone == normalized).first()
    if existing:
        return existing
    user = User(phone=normalized, role=role)
    db.add(user)
    db.flush()
    return user


def create_loan(db: Session, lender_phone: str, borrower_phone: str, amount: float) -> Loan:
    lender = get_or_create_user(db, lender_phone, "lender")
    borrower = get_or_create_user(db, borrower_phone, "borrower")

    # Pending = proposal only: no principal is owed until the borrower accepts (KES 1 STK / signature).
    loan = Loan(
        lender_id=lender.id,
        borrower_id=borrower.id,
        lender_phone=lender.phone,
        borrower_phone=borrower.phone,
        amount=float(amount),
        amount_repaid=0.0,
        balance=0.0,
        status="pending",
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan


def list_loans_for_phone(db: Session, phone: str) -> list[Loan]:
    normalized = normalize_phone(phone)
    return (
        db.query(Loan)
        .filter(or_(Loan.lender_phone == normalized, Loan.borrower_phone == normalized))
        .order_by(Loan.id.desc())
        .all()
    )


def list_repayable_loans_for_borrower(db: Session, phone: str) -> list[Loan]:
    """Confirmed loans with outstanding balance (borrower may repay)."""
    normalized = normalize_phone(phone)
    return (
        db.query(Loan)
        .filter(
            Loan.borrower_phone == normalized,
            Loan.status == "confirmed",
            Loan.balance > 0,
        )
        .order_by(Loan.id.desc())
        .all()
    )


def get_loans_grouped_for_phone(db: Session, phone: str) -> dict:
    normalized = normalize_phone(phone)
    loans = list_loans_for_phone(db, phone)
    as_borrower = [l for l in loans if l.borrower_phone == normalized]
    as_lender = [l for l in loans if l.lender_phone == normalized]
    pending_borrow = [l for l in as_borrower if l.status == "pending"]
    pending_lend = [l for l in as_lender if l.status == "pending"]
    active_debt = [l for l in as_borrower if l.status in ("confirmed", "pending")]
    owed_to_you = [l for l in as_lender if l.status in ("confirmed", "pending", "repaid")]
    return {
        "phone": normalized,
        "as_borrower": as_borrower,
        "as_lender": as_lender,
        "pending_acceptance_as_borrower": pending_borrow,
        "pending_acceptance_as_lender": pending_lend,
        "active_as_borrower": active_debt,
        "all_involving_you": loans,
    }


def get_loan_by_id_for_phone(db: Session, loan_id: int, phone: str) -> Optional[Loan]:
    normalized = normalize_phone(phone)
    return (
        db.query(Loan)
        .filter(
            Loan.id == loan_id,
            or_(Loan.lender_phone == normalized, Loan.borrower_phone == normalized),
        )
        .first()
    )


def apply_payment(
    db: Session,
    loan: Loan,
    amount: float,
    mpesa_ref: str,
    payer_phone: str,
    payment_type: str = "repayment",
) -> Loan:
    existing_ref = db.query(Payment).filter(Payment.mpesa_ref == mpesa_ref).first()
    if existing_ref:
        return loan

    amount = float(amount)
    payment = Payment(
        loan_id=loan.id,
        amount=amount,
        payment_type=payment_type,
        mpesa_ref=mpesa_ref,
        payer_phone=normalize_phone(payer_phone),
    )
    db.add(payment)

    loan.amount_repaid = float(loan.amount_repaid) + amount
    loan.balance = max(float(loan.amount) - float(loan.amount_repaid), 0.0)

    if loan.status == "pending" and payment_type == "signature":
        loan.status = "confirmed"
        loan.confirmed_at = datetime.now(timezone.utc)
    elif loan.balance <= 0:
        loan.status = "repaid"
        loan.repaid_at = datetime.now(timezone.utc)
    elif loan.status == "pending":
        loan.status = "confirmed"
        loan.confirmed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(loan)
    return loan


def confirm_loan_by_signature(
    db: Session,
    borrower_phone: str,
    amount: float,
    mpesa_ref: str,
    loan_id: Optional[int] = None,
) -> Optional[Loan]:
    normalized = normalize_phone(borrower_phone)
    q = db.query(Loan).filter(Loan.borrower_phone == normalized, Loan.status == "pending")
    if loan_id is not None:
        loan = q.filter(Loan.id == loan_id).first()
    else:
        # Most recent pending first (matches latest STK if AccountReference was missing).
        loan = q.order_by(Loan.id.desc()).first()
    if not loan:
        return None

    return apply_payment(
        db=db,
        loan=loan,
        amount=amount,
        mpesa_ref=mpesa_ref,
        payer_phone=borrower_phone,
        payment_type="signature",
    )


def repay_loan(
    db: Session,
    loan_id: int,
    payer_phone: str,
    amount: float,
    mpesa_ref: str,
) -> Optional[Loan]:
    loan = get_loan_by_id_for_phone(db, loan_id, payer_phone)
    if not loan:
        return None
    if loan.status == "pending":
        return None
    if loan.status == "repaid":
        return None
    return apply_payment(
        db=db,
        loan=loan,
        amount=amount,
        mpesa_ref=mpesa_ref,
        payer_phone=payer_phone,
        payment_type="repayment",
    )


def list_payments_for_loan(db: Session, loan_id: int) -> list[Payment]:
    return db.query(Payment).filter(Payment.loan_id == loan_id).order_by(Payment.id.desc()).all()


def get_user_dashboard_summary(db: Session, phone: str) -> dict:
    normalized = normalize_phone(phone)
    # Principal counts as lent/borrowed only after borrower accepts (confirmed or repaid).
    lent_total = (
        db.query(func.coalesce(func.sum(Loan.amount), 0.0))
        .filter(Loan.lender_phone == normalized, Loan.status.in_(["confirmed", "repaid"]))
        .scalar()
    )
    borrowed_total = (
        db.query(func.coalesce(func.sum(Loan.amount), 0.0))
        .filter(Loan.borrower_phone == normalized, Loan.status.in_(["confirmed", "repaid"]))
        .scalar()
    )
    repaid_total = (
        db.query(func.coalesce(func.sum(Payment.amount), 0.0))
        .filter(Payment.payer_phone == normalized)
        .scalar()
    )
    open_loans = (
        db.query(func.count(Loan.id))
        .filter(
            or_(Loan.lender_phone == normalized, Loan.borrower_phone == normalized),
            Loan.status != "repaid",
        )
        .scalar()
    )
    pending_as_borrower = (
        db.query(func.count(Loan.id))
        .filter(Loan.borrower_phone == normalized, Loan.status == "pending")
        .scalar()
    )
    pending_as_lender = (
        db.query(func.count(Loan.id))
        .filter(Loan.lender_phone == normalized, Loan.status == "pending")
        .scalar()
    )
    return {
        "phone": normalized,
        "lent_total": float(lent_total or 0.0),
        "borrowed_total": float(borrowed_total or 0.0),
        "repaid_total": float(repaid_total or 0.0),
        "open_loans": int(open_loans or 0),
        "pending_acceptance_as_borrower": int(pending_as_borrower or 0),
        "pending_acceptance_as_lender": int(pending_as_lender or 0),
    }


def get_admin_dashboard_summary(db: Session) -> dict:
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_loans = db.query(func.count(Loan.id)).scalar() or 0
    total_payments = db.query(func.count(Payment.id)).scalar() or 0
    total_disbursed = db.query(func.coalesce(func.sum(Loan.amount), 0.0)).scalar() or 0.0
    total_repaid = db.query(func.coalesce(func.sum(Payment.amount), 0.0)).scalar() or 0.0

    pending_count = db.query(func.count(Loan.id)).filter(Loan.status == "pending").scalar() or 0
    confirmed_count = db.query(func.count(Loan.id)).filter(Loan.status == "confirmed").scalar() or 0
    repaid_count = db.query(func.count(Loan.id)).filter(Loan.status == "repaid").scalar() or 0

    return {
        "total_users": int(total_users),
        "total_loans": int(total_loans),
        "total_payments": int(total_payments),
        "total_disbursed": float(total_disbursed),
        "total_repaid": float(total_repaid),
        "loan_status": {
            "pending": int(pending_count),
            "confirmed": int(confirmed_count),
            "repaid": int(repaid_count),
        },
    }


def list_users(db: Session, offset: int = 0, limit: int = 100) -> list[User]:
    return db.query(User).order_by(User.id.desc()).offset(offset).limit(limit).all()


def list_all_loans(db: Session, offset: int = 0, limit: int = 100) -> list[Loan]:
    return db.query(Loan).order_by(Loan.id.desc()).offset(offset).limit(limit).all()
