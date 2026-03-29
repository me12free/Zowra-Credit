from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.payment import Payment
from app.services.loan_service import get_admin_dashboard_summary, list_all_loans, list_users
from app.utils.security import is_admin_token_valid

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(x_admin_token: str = Header(default="", alias="X-Admin-Token")) -> None:
    if not x_admin_token or not is_admin_token_valid(x_admin_token):
        raise HTTPException(status_code=401, detail="Unauthorized admin access")


@router.get("/summary", dependencies=[Depends(require_admin)])
def admin_summary(db: Session = Depends(get_db)) -> dict:
    return get_admin_dashboard_summary(db)


@router.get("/users", dependencies=[Depends(require_admin)])
def admin_users(offset: int = 0, limit: int = 100, db: Session = Depends(get_db)) -> list[dict]:
    users = list_users(db, offset=offset, limit=limit)
    return [
        {
            "id": user.id,
            "phone": user.phone,
            "role": user.role,
            "created_at": user.created_at,
        }
        for user in users
    ]


@router.get("/loans", dependencies=[Depends(require_admin)])
def admin_loans(offset: int = 0, limit: int = 100, db: Session = Depends(get_db)) -> list[dict]:
    loans = list_all_loans(db, offset=offset, limit=limit)
    return [
        {
            "id": loan.id,
            "lender_phone": loan.lender_phone,
            "borrower_phone": loan.borrower_phone,
            "amount": loan.amount,
            "interest_rate_percent": float(getattr(loan, "interest_rate_percent", 0) or 0),
            "total_repayable": float(getattr(loan, "total_repayable", loan.amount) or loan.amount),
            "amount_repaid": loan.amount_repaid,
            "balance": loan.balance,
            "status": loan.status,
            "created_at": loan.created_at,
            "confirmed_at": loan.confirmed_at,
            "repaid_at": loan.repaid_at,
            "repayment_period_days": int(getattr(loan, "repayment_period_days", 0) or 0),
            "maturity_date": loan.maturity_date.isoformat() if loan.maturity_date else None,
        }
        for loan in loans
    ]


@router.get("/payments", dependencies=[Depends(require_admin)])
def admin_payments(offset: int = 0, limit: int = 100, db: Session = Depends(get_db)) -> list[dict]:
    payments = db.query(Payment).order_by(Payment.id.desc()).offset(offset).limit(limit).all()
    return [
        {
            "id": p.id,
            "loan_id": p.loan_id,
            "amount": p.amount,
            "payment_type": p.payment_type,
            "mpesa_ref": p.mpesa_ref,
            "payer_phone": p.payer_phone,
            "created_at": p.created_at,
        }
        for p in payments
    ]
