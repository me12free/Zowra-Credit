import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.services.loan_acceptance_copy import consent_stk_charge_shillings
from app.models.loan import Loan
from app.models.payment import Payment
from app.models.user import User
from app.utils.validators import normalize_phone

logger = logging.getLogger(__name__)

# Tolerance when comparing stored loan balances to sum(payments) ledger (float noise).
_LEDGER_RECONCILE_EPS = 0.02


def reconcile_loan_balances_from_payments(db: Session, loans: list[Loan]) -> None:
    """
    Recompute amount_repaid and balance from repayment rows (self-heal drift).
    Pending loans are unchanged. Idempotent when ledger already matches the loans table.
    """
    if not loans:
        return
    ids = [ln.id for ln in loans]
    sums = (
        db.query(Payment.loan_id, func.coalesce(func.sum(Payment.amount), 0.0))
        .filter(Payment.loan_id.in_(ids), Payment.payment_type == "repayment")
        .group_by(Payment.loan_id)
        .all()
    )
    repaid_by_id = {int(lid): float(s or 0.0) for lid, s in sums}
    now = datetime.now(timezone.utc)
    changed = False
    for loan in loans:
        if loan.status == "pending":
            continue
        if loan.status == "rejected":
            continue
        tr = float(loan.total_repayable)
        repaid = round(repaid_by_id.get(loan.id, 0.0), 2)
        expected_bal = max(round(tr - repaid, 2), 0.0)
        ar = float(loan.amount_repaid or 0.0)
        bal = float(loan.balance or 0.0)
        if abs(ar - repaid) <= _LEDGER_RECONCILE_EPS and abs(bal - expected_bal) <= _LEDGER_RECONCILE_EPS:
            continue
        loan.amount_repaid = repaid
        loan.balance = expected_bal
        changed = True
        if expected_bal <= 0 and loan.status == "confirmed":
            loan.status = "repaid"
            if getattr(loan, "repaid_at", None) is None:
                loan.repaid_at = now
        elif expected_bal > 0 and loan.status == "repaid":
            # Ledger shows outstanding again — keep repaid unless payments prove otherwise (admin fix)
            loan.status = "confirmed"
            loan.repaid_at = None
    if changed:
        db.commit()
        for loan in loans:
            db.refresh(loan)


def clamp_interest_rate_percent(ir: float) -> float:
    return max(0.0, min(float(ir), float(settings.max_interest_rate_percent)))


def min_partial_repayment_kes(loan: Loan) -> float:
    """
    Minimum amount for a partial installment (when not paying the full remaining balance).
    Floor = principal * (MIN_PARTIAL_REPAY_PERCENT_OF_PRINCIPAL / 100). If the remaining
    balance is below that floor, the minimum is the full balance (must clear remainder).
    """
    bal = float(loan.balance or 0.0)
    if bal <= 0:
        return 0.0
    pct = float(settings.min_partial_repay_percent_of_principal)
    principal = float(loan.amount)
    if pct <= 0:
        floor = 1.0
    else:
        floor = principal * (pct / 100.0)
    return round(min(bal, floor), 2)


def clamp_repayment_period_days(d: int) -> int:
    lo, hi = settings.min_repayment_period_days, settings.max_repayment_period_days
    return max(lo, min(int(d), hi))


def compute_total_repayable(principal: float, interest_rate_percent: float) -> float:
    """One-time flat interest on principal: total = principal * (1 + rate/100)."""
    p = max(0.0, float(principal))
    r = clamp_interest_rate_percent(interest_rate_percent)
    return round(p * (1.0 + r / 100.0), 2)


def get_or_create_user(db: Session, phone: str, role: str) -> User:
    """Idempotent per phone; handles concurrent creates with a savepoint (ACID)."""
    normalized = normalize_phone(phone)
    existing = db.query(User).filter(User.phone == normalized).first()
    if existing:
        return existing
    user = User(phone=normalized, role=role)
    db.add(user)
    try:
        with db.begin_nested():
            db.flush()
    except IntegrityError:
        found = db.query(User).filter(User.phone == normalized).one()
        return found
    return user


def create_loan(
    db: Session,
    lender_phone: str,
    borrower_phone: str,
    amount: float,
    interest_rate_percent: float = 0.0,
    repayment_period_days: Optional[int] = None,
) -> Loan:
    lender = get_or_create_user(db, lender_phone, "lender")
    borrower = get_or_create_user(db, borrower_phone, "borrower")

    ir = clamp_interest_rate_percent(float(interest_rate_percent))
    if repayment_period_days is None:
        rp = clamp_repayment_period_days(settings.default_repayment_period_days)
    else:
        rp = clamp_repayment_period_days(int(repayment_period_days))
    tr = compute_total_repayable(amount, ir)

    # Pending: balance 0 until borrower accepts (KES 1 STK). total_repayable fixed at offer time.
    loan = Loan(
        lender_id=lender.id,
        borrower_id=borrower.id,
        lender_phone=lender.phone,
        borrower_phone=borrower.phone,
        amount=float(amount),
        interest_rate_percent=ir,
        total_repayable=tr,
        repayment_period_days=rp,
        amount_repaid=0.0,
        balance=0.0,
        status="pending",
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    try:
        from app.services.notification_service import send_loan_offer_created_notifications

        send_loan_offer_created_notifications(db, loan)
    except Exception:
        logger.exception("send_loan_offer_created_notifications failed loan_id=%s", loan.id)
    return loan


def list_loans_for_phone(db: Session, phone: str) -> list[Loan]:
    normalized = normalize_phone(phone)
    loans = (
        db.query(Loan)
        .filter(or_(Loan.lender_phone == normalized, Loan.borrower_phone == normalized))
        .order_by(Loan.created_at.desc(), Loan.id.desc())
        .all()
    )
    reconcile_loan_balances_from_payments(db, loans)
    return loans


def list_active_loans_for_phone(db: Session, phone: str) -> list[Loan]:
    """USSD menu 2 (My loans): pending and confirmed only — excludes repaid and rejected."""
    normalized = normalize_phone(phone)
    loans = (
        db.query(Loan)
        .filter(
            or_(Loan.lender_phone == normalized, Loan.borrower_phone == normalized),
            Loan.status.in_(["pending", "confirmed"]),
        )
        .order_by(Loan.created_at.desc(), Loan.id.desc())
        .all()
    )
    reconcile_loan_balances_from_payments(db, loans)
    return [ln for ln in loans if ln.status in ("pending", "confirmed")]


def list_active_loans_as_lender(db: Session, phone: str) -> list[Loan]:
    """USSD My Loans → Loans I Gave."""
    normalized = normalize_phone(phone)
    loans = (
        db.query(Loan)
        .filter(
            Loan.lender_phone == normalized,
            Loan.status.in_(["pending", "confirmed"]),
        )
        .order_by(Loan.created_at.desc(), Loan.id.desc())
        .all()
    )
    reconcile_loan_balances_from_payments(db, loans)
    return [ln for ln in loans if ln.status in ("pending", "confirmed")]


def list_active_loans_as_borrower(db: Session, phone: str) -> list[Loan]:
    """USSD My Loans → Loans I Owe."""
    normalized = normalize_phone(phone)
    loans = (
        db.query(Loan)
        .filter(
            Loan.borrower_phone == normalized,
            Loan.status.in_(["pending", "confirmed"]),
        )
        .order_by(Loan.created_at.desc(), Loan.id.desc())
        .all()
    )
    reconcile_loan_balances_from_payments(db, loans)
    return [ln for ln in loans if ln.status in ("pending", "confirmed")]


def list_pending_incoming_for_borrower(db: Session, phone: str) -> list[Loan]:
    """Incoming offers for USSD menu 4 (Requests): borrower_phone match and status pending only.

    Excludes rejected, confirmed, and repaid. My loans (menu 2) shows only pending+confirmed active rows.
    """
    normalized = normalize_phone(phone)
    return (
        db.query(Loan)
        .filter(Loan.borrower_phone == normalized, Loan.status == "pending")
        .order_by(Loan.created_at.desc(), Loan.id.desc())
        .all()
    )


def reject_loan_by_borrower(db: Session, loan_id: int, borrower_phone: str) -> Optional[Loan]:
    """Borrower declines a pending offer."""
    normalized = normalize_phone(borrower_phone)
    loan = (
        db.query(Loan)
        .filter(
            Loan.id == loan_id,
            Loan.borrower_phone == normalized,
            Loan.status == "pending",
        )
        .first()
    )
    if not loan:
        return None
    loan.status = "rejected"
    loan.rejected_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(loan)
    try:
        from app.services.notification_service import send_loan_declined_notifications

        send_loan_declined_notifications(db, loan)
    except Exception:
        logger.exception("send_loan_declined_notifications failed loan_id=%s", loan.id)
    return loan


def list_repayable_loans_for_borrower(db: Session, phone: str) -> list[Loan]:
    """Confirmed loans with outstanding balance (borrower may repay)."""
    normalized = normalize_phone(phone)
    loans = (
        db.query(Loan)
        .filter(
            Loan.borrower_phone == normalized,
            Loan.status == "confirmed",
        )
        .order_by(Loan.created_at.desc(), Loan.id.desc())
        .all()
    )
    reconcile_loan_balances_from_payments(db, loans)
    return [ln for ln in loans if float(ln.balance or 0) > 0]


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
    loan = (
        db.query(Loan)
        .filter(
            Loan.id == loan_id,
            or_(Loan.lender_phone == normalized, Loan.borrower_phone == normalized),
        )
        .first()
    )
    if loan is not None:
        reconcile_loan_balances_from_payments(db, [loan])
    return loan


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
    db.flush()

    obligation = float(loan.total_repayable)
    now = datetime.now(timezone.utc)

    # Borrower acceptance STK (e.g. KES 1) is a consent token, not an installment toward principal+interest.
    # If we credited it as repayment, tiny loans (total_repayable <= 1) would flip to "repaid" on accept.
    if payment_type == "signature":
        if loan.status != "pending":
            db.commit()
            db.refresh(loan)
            return loan
        loan.status = "confirmed"
        loan.confirmed_at = now
        loan.amount_repaid = round(float(loan.amount_repaid), 2)
        loan.balance = max(round(obligation - float(loan.amount_repaid), 2), 0.0)
        pd = clamp_repayment_period_days(
            int(getattr(loan, "repayment_period_days", settings.default_repayment_period_days) or settings.default_repayment_period_days)
        )
        loan.maturity_date = loan.confirmed_at + timedelta(days=pd)
        db.commit()
        db.refresh(loan)
        return loan

    loan.amount_repaid = round(float(loan.amount_repaid) + amount, 2)
    loan.balance = max(round(obligation - float(loan.amount_repaid), 2), 0.0)

    if loan.balance <= 0:
        loan.status = "repaid"
        loan.repaid_at = now
    elif loan.status == "pending":
        loan.status = "confirmed"
        loan.confirmed_at = now
        pd = clamp_repayment_period_days(
            int(getattr(loan, "repayment_period_days", settings.default_repayment_period_days) or settings.default_repayment_period_days)
        )
        loan.maturity_date = loan.confirmed_at + timedelta(days=pd)

    db.flush()
    if payment_type == "repayment":
        from app.services.disbursement_service import try_enqueue_disbursement_job

        try_enqueue_disbursement_job(db, loan, payment)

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
    expected = float(consent_stk_charge_shillings(settings.consent_fee_kes))
    if abs(float(amount) - expected) > 0.05:
        logger.warning(
            "Reject loan signature: STK amount %s does not match CONSENT_FEE_KES %s",
            amount,
            expected,
        )
        return None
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
    # Align loan rows with payments ledger before aggregates (same as list views).
    list_loans_for_phone(db, phone)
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
            Loan.status.notin_(["repaid", "rejected"]),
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
    outstanding_borrower = (
        db.query(func.coalesce(func.sum(Loan.balance), 0.0))
        .filter(
            Loan.borrower_phone == normalized,
            Loan.status == "confirmed",
            Loan.balance > 0,
        )
        .scalar()
    )

    now = datetime.now(timezone.utc)
    overdue_borrower = (
        db.query(func.count(Loan.id))
        .filter(
            Loan.borrower_phone == normalized,
            Loan.status == "confirmed",
            Loan.balance > 0,
            Loan.maturity_date.isnot(None),
            Loan.maturity_date < now,
        )
        .scalar()
    )

    return {
        "phone": normalized,
        "lent_total": float(lent_total or 0.0),
        "borrowed_total": float(borrowed_total or 0.0),
        "repaid_total": float(repaid_total or 0.0),
        "outstanding_as_borrower": float(outstanding_borrower or 0.0),
        "overdue_loans_as_borrower": int(overdue_borrower or 0),
        "limits": {
            "max_interest_rate_percent": float(settings.max_interest_rate_percent),
            "min_repayment_period_days": int(settings.min_repayment_period_days),
            "max_repayment_period_days": int(settings.max_repayment_period_days),
            "default_repayment_period_days": int(settings.default_repayment_period_days),
        },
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
    signature_revenue = (
        db.query(func.coalesce(func.sum(Payment.amount), 0.0))
        .filter(Payment.payment_type == "signature")
        .scalar()
    ) or 0.0

    pending_count = db.query(func.count(Loan.id)).filter(Loan.status == "pending").scalar() or 0
    confirmed_count = db.query(func.count(Loan.id)).filter(Loan.status == "confirmed").scalar() or 0
    repaid_count = db.query(func.count(Loan.id)).filter(Loan.status == "repaid").scalar() or 0
    rejected_count = db.query(func.count(Loan.id)).filter(Loan.status == "rejected").scalar() or 0

    return {
        "total_users": int(total_users),
        "total_loans": int(total_loans),
        "total_payments": int(total_payments),
        "total_disbursed": float(total_disbursed),
        "total_repaid": float(total_repaid),
        "signature_revenue": float(signature_revenue),
        "loan_status": {
            "pending": int(pending_count),
            "confirmed": int(confirmed_count),
            "repaid": int(repaid_count),
            "rejected": int(rejected_count),
        },
    }


def list_users(db: Session, offset: int = 0, limit: int = 100) -> list[User]:
    return db.query(User).order_by(User.id.desc()).offset(offset).limit(limit).all()


def list_all_loans(db: Session, offset: int = 0, limit: int = 100) -> list[Loan]:
    return db.query(Loan).order_by(Loan.id.desc()).offset(offset).limit(limit).all()
