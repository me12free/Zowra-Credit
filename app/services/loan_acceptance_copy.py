"""Human-readable copy for loan offers and consent STK (USSD, logs, API)."""

from typing import TYPE_CHECKING

from app.utils.validators import normalize_phone

if TYPE_CHECKING:
    from app.models.loan import Loan

# Safaricom STK TransactionDesc is typically max 13 characters.
MPESA_STK_TRANSACTION_DESC_MAX_LEN = 13


def consent_stk_charge_shillings(consent_fee_kes: float) -> int:
    """Whole KES charged on STK (Daraja uses integer amount; min 1)."""
    return max(1, int(round(float(consent_fee_kes))))


def mask_phone_for_display(phone: str) -> str:
    """Kenya MSISDN: show start + last 2 digits, mask middle."""
    n = normalize_phone(str(phone).strip())
    if len(n) < 8:
        return "****"
    return f"{n[:4]}***{n[-2:]}"


def stk_transaction_desc(loan_id: int) -> str:
    """Short string for Daraja TransactionDesc (length-capped)."""
    tail = str(int(loan_id))[-6:]
    s = f"Zowra L{tail}"
    return s[:MPESA_STK_TRANSACTION_DESC_MAX_LEN]


def consent_stk_log_line(loan: "Loan", *, consent_fee_kes: float) -> str:
    """Full line for logs (and portal hints); not shown on STK phone UI."""
    lender_m = mask_phone_for_display(loan.lender_phone)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    pd = int(getattr(loan, "repayment_period_days", 0) or 0)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    return (
        f"Offer L{loan.id}: lender {lender_m} → borrower {mask_phone_for_display(loan.borrower_phone)} | "
        f"principal KES {loan.amount:.2f} → repay KES {tr:.2f} @ {ir:.2g}% flat | "
        f"{pd}d to repay | consent STK KES {consent_fee_kes:g} (seals only, not repayment)"
    )


def ussd_loan_created_end_message(loan: "Loan", *, consent_fee_kes: float) -> str:
    """Short END text after USSD create (Africa's Talking length limits)."""
    lm = mask_phone_for_display(loan.lender_phone)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    pd = int(getattr(loan, "repayment_period_days", 0) or 0)
    fee = int(round(consent_fee_kes)) if consent_fee_kes >= 1 else consent_fee_kes
    return (
        f"END Sent. Borrower STK KES{fee}: {lm} lends KES{loan.amount:.0f} @ {ir:.0f}%/{pd}d. "
        f"Fee seals deal only. PIN=accept. "
        f"Phone STK shows Paybill name+amt+ZOWRA-{loan.id} (M-Pesa UI, not our full text)."
    )
