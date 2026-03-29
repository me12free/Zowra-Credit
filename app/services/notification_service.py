"""Optional email/SMS hooks after loan events (Resend, future AT SMS)."""

import logging

from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User

logger = logging.getLogger(__name__)


def send_loan_activated_sms(db: Session, loan) -> None:
    """Placeholder for Africa's Talking SMS; wire when AT_SMS_ENABLED and templates exist."""
    if not settings.at_sms_enabled:
        return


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
    subject = f"Zowra loan #{loan.id} activated"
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
