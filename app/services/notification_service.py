"""Optional email/SMS hooks after loan events (Resend, Africa's Talking SMS)."""

import logging

import requests
from sqlalchemy.orm import Session

from app.config import settings
from app.models.loan import Loan
from app.models.user import User
from app.utils.validators import normalize_phone

logger = logging.getLogger(__name__)


def _at_messaging_url() -> str:
    """Sandbox uses a different host; production uses api.africastalking.com."""
    if settings.at_sms_sandbox:
        return "https://api.sandbox.africastalking.com/version1/messaging"
    return "https://api.africastalking.com/version1/messaging"


def _at_send_sms(to_phone: str, message: str) -> None:
    if not settings.at_sms_enabled or not settings.at_api_key:
        return
    n = normalize_phone(to_phone)
    to = n if n.startswith("+") else f"+{n}"
    try:
        r = requests.post(
            _at_messaging_url(),
            headers={
                "Accept": "application/json",
                "apiKey": settings.at_api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "username": settings.at_username,
                "to": to,
                "message": message[:480],
            },
            timeout=15,
        )
        if not r.ok:
            logger.warning("AT SMS HTTP %s: %s", r.status_code, r.text[:200])
    except Exception:
        logger.exception("AT SMS failed to=%s", to)


def send_loan_activated_sms(db: Session, loan) -> None:
    if not settings.at_sms_enabled:
        return
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    msg_b = f"Zowra: Your credit is active. Total due KES {tr:.2f}. Repay via menu 3."
    msg_l = f"Zowra: A credit to your borrower is confirmed. Total due KES {tr:.2f}."
    _at_send_sms(loan.borrower_phone, msg_b)
    _at_send_sms(loan.lender_phone, msg_l)


def send_loan_activated_resend(db: Session, loan) -> None:
    """Notify lender/borrower by email if User.email is set. No-op without RESEND_* env."""
    if not settings.resend_api_key or not settings.resend_from_email:
        return
    try:
        import resend
    except ImportError:
        logger.warning("resend not installed; skip loan_id=%s email notify", loan.id)
        return

    lender = db.query(User).filter(User.id == loan.lender_id).first()
    borrower = db.query(User).filter(User.id == loan.borrower_id).first()
    if not lender or not borrower:
        return

    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    pd = int(getattr(loan, "repayment_period_days", 0) or 0)
    subject = "Zowra: credit activated"
    summary = f"Principal KES {loan.amount:.2f}, total due KES {tr:.2f}, {pd} days to repay."

    resend.api_key = settings.resend_api_key

    for role, user in (("Lender", lender), ("Borrower", borrower)):
        em = getattr(user, "email", None)
        if not em:
            continue
        try:
            resend.Emails.send(
                {
                    "from": settings.resend_from_email,
                    "to": [em],
                    "subject": subject,
                    "text": f"{role}: {summary}",
                }
            )
        except Exception:
            logger.exception("Resend failed role=%s loan_id=%s", role, loan.id)


def send_repayment_recorded_notifications(db: Session, loan: Loan, amount_paid: float) -> None:
    """SMS to borrower and lender after paybill/STK repayment is recorded."""
    if not settings.at_sms_enabled:
        return
    bal = float(loan.balance or 0)
    msg_b = (
        f"Zowra: Payment recorded KES {amount_paid:.2f}. "
        f"Balance KES {bal:.2f}.{' Settled.' if loan.status == 'repaid' else ''}"
    )
    msg_l = (
        f"Zowra: Borrower paid KES {amount_paid:.2f}. "
        f"Outstanding KES {bal:.2f}."
    )
    _at_send_sms(loan.borrower_phone, msg_b)
    _at_send_sms(loan.lender_phone, msg_l)


def send_disbursement_completed_notifications(db: Session, job) -> None:
    """SMS after B2C to lender (net payout)."""
    if not settings.at_sms_enabled:
        return
    loan = db.query(Loan).filter(Loan.id == job.loan_id).first()
    if not loan:
        return
    net = int(job.net_amount)
    fee = int(job.fee_kes)
    msg_l = (
        f"Zowra: Sent KES {net} to you. "
        f"Disbursement fee KES {fee}. Gross payment KES {job.gross_amount:.2f}."
    )
    _at_send_sms(loan.lender_phone, msg_l)
    msg_b = (
        f"Zowra: Lender payout KES {net} sent "
        f"(fee KES {fee} retained)."
    )
    _at_send_sms(loan.borrower_phone, msg_b)
