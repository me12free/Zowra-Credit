"""Computed lifecycle metrics for loans (portal / API; keep USSD minimal)."""

from datetime import datetime, timezone
from typing import Any

from app.models.loan import Loan


def loan_lifecycle_metrics(loan: Loan) -> dict[str, Any]:
    """Full metrics for member portal; no duplicate of ORM fields beyond convenience."""
    now = datetime.now(timezone.utc)
    md = loan.maturity_date
    rp = int(getattr(loan, "repayment_period_days", 0) or 0)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)

    days_remaining: int | None = None
    is_overdue = False
    if md and loan.status == "confirmed" and loan.balance > 0:
        md_utc = md if md.tzinfo else md.replace(tzinfo=timezone.utc)
        d0 = now.date()
        d1 = md_utc.astimezone(timezone.utc).date()
        days_remaining = (d1 - d0).days
        is_overdue = now > md_utc
    elif md and loan.status == "repaid":
        days_remaining = 0

    return {
        "principal": float(loan.amount),
        "interest_rate_percent": ir,
        "interest_amount": round(tr - float(loan.amount), 2),
        "total_repayable": tr,
        "amount_repaid": float(loan.amount_repaid),
        "balance": float(loan.balance),
        "repayment_period_days": rp,
        "maturity_date": md.isoformat() if md else None,
        "days_remaining": days_remaining,
        "is_overdue": is_overdue,
        "status": loan.status,
        "confirmed_at": loan.confirmed_at.isoformat() if loan.confirmed_at else None,
        "repaid_at": loan.repaid_at.isoformat() if loan.repaid_at else None,
        "rejected_at": loan.rejected_at.isoformat() if getattr(loan, "rejected_at", None) else None,
    }
