"""Optional email/SMS hooks after loan events (Resend, Africa's Talking SMS)."""

import logging

import requests
from sqlalchemy.orm import Session

from app.config import settings
from app.models.loan import Loan
from app.models.user import User
from app.utils.validators import format_phone_ke_local, normalize_phone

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


def send_loan_offer_created_notifications(db: Session, loan: Loan) -> None:
    """SMS lender + borrower when a pending offer is created (USSD/API)."""
    if not settings.at_sms_enabled:
        return
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    bp = format_phone_ke_local(loan.borrower_phone)
    lp = format_phone_ke_local(loan.lender_phone)
    msg_lender = (
        "[You as LENDER]\n"
        f"You sent a loan offer of KES {tr:.0f} to {bp}.\n"
        "Wait for their response."
    )
    msg_borrower = (
        "[You as BORROWER]\n"
        f"You received a loan offer of KES {tr:.0f} from {lp}.\n"
        "Dial Zowra USSD → 4 Loan Requests to respond."
    )
    _at_send_sms(loan.lender_phone, msg_lender)
    _at_send_sms(loan.borrower_phone, msg_borrower)


def send_loan_declined_notifications(db: Session, loan: Loan) -> None:
    if not settings.at_sms_enabled:
        return
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    bp = format_phone_ke_local(loan.borrower_phone)
    lp = format_phone_ke_local(loan.lender_phone)
    msg_b = (
        "[You as BORROWER]\n"
        f"You declined the loan offer from {lp}."
    )
    msg_l = (
        "[You as LENDER]\n"
        f"{bp} declined your loan offer of KES {tr:.0f}."
    )
    _at_send_sms(loan.borrower_phone, msg_b)
    _at_send_sms(loan.lender_phone, msg_l)


def send_loan_activated_sms(db: Session, loan) -> None:
    if not settings.at_sms_enabled:
        return
    principal = float(loan.amount or 0)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    tr = float(getattr(loan, "total_repayable", principal) or principal)
    pd = int(getattr(loan, "repayment_period_days", 0) or 0)
    bal = float(loan.balance or 0)
    bp = format_phone_ke_local(loan.borrower_phone)
    lp = format_phone_ke_local(loan.lender_phone)
    due = "—"
    md = getattr(loan, "maturity_date", None)
    if md is not None and hasattr(md, "strftime"):
        due = md.strftime("%d/%m/%Y")
    signed = "—"
    ca = getattr(loan, "confirmed_at", None)
    if ca is not None and hasattr(ca, "strftime"):
        signed = ca.strftime("%d/%m/%Y")
    lid = int(getattr(loan, "id", 0) or 0)
    terms_block = (
        f"Principal: KES {principal:.0f}\n"
        f"Interest: {ir:.1f}% flat (one-time on principal)\n"
        f"Total due: KES {tr:.0f}\n"
        f"Terms: full amount by {pd} days from sign date\n"
        f"Due date: {due}\n"
        f"Balance owing: KES {bal:.0f}\n"
        f"Signed: {signed}\n"
        f"Loan ref: L{lid}"
    )
    msg_b = (
        "[You as BORROWER]\n"
        "Zowra: credit is active after your consent.\n"
        f"Credit from (lender): {lp}\n"
        f"You (borrower): {bp}\n"
        f"{terms_block}"
    )
    msg_l = (
        "[You as LENDER]\n"
        "Zowra: borrower accepted; loan is active.\n"
        f"Borrower: {bp}\n"
        f"You (lender): {lp}\n"
        f"{terms_block}"
    )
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
    principal = float(loan.amount or 0)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    tr = float(getattr(loan, "total_repayable", principal) or principal)
    paid_total = float(getattr(loan, "amount_repaid", 0) or 0)
    bal = float(loan.balance or 0)
    bp = format_phone_ke_local(loan.borrower_phone)
    lp = format_phone_ke_local(loan.lender_phone)
    due = "—"
    md = getattr(loan, "maturity_date", None)
    if md is not None and hasattr(md, "strftime"):
        due = md.strftime("%d/%m/%Y")
    common = (
        f"Lender: {lp}\n"
        f"Principal: KES {principal:.0f}\n"
        f"Interest: {ir:.1f}%\n"
        f"Total Due: KES {tr:.0f}\n"
        f"Paid This Txn: KES {amount_paid:.0f}\n"
        f"Paid So Far: KES {paid_total:.0f}\n"
        f"Remaining: KES {bal:.0f}\n"
        f"Due Date: {due}."
    )
    if loan.status == "repaid":
        msg_b = (
            "[You as BORROWER]\n"
            "Repayment received. Loan closed.\n"
            f"{common}"
        )
        msg_l = (
            "[You as LENDER]\n"
            f"Borrower {bp} paid. Loan closed.\n"
            f"{common}"
        )
    else:
        msg_b = (
            "[You as BORROWER]\n"
            "Repayment received.\n"
            f"{common}"
        )
        msg_l = (
            "[You as LENDER]\n"
            f"Borrower {bp} made a repayment.\n"
            f"{common}"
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
