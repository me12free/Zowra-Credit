"""Persist STK CheckoutRequestID so callbacks route correctly when AccountReference is missing."""

import logging
from typing import Literal, Optional, Tuple

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.stk_checkout_session import StkCheckoutSession

logger = logging.getLogger(__name__)

Purpose = Literal["repayment", "signature"]


def record_stk_checkout_session(
    db: Session,
    *,
    checkout_request_id: str,
    loan_id: int,
    purpose: Purpose,
    expected_amount: float | None = None,
) -> None:
    if not checkout_request_id or not checkout_request_id.strip():
        return
    cid = checkout_request_id.strip()
    existing = db.query(StkCheckoutSession).filter(StkCheckoutSession.checkout_request_id == cid).first()
    if existing:
        return
    db.add(
        StkCheckoutSession(
            checkout_request_id=cid,
            loan_id=int(loan_id),
            purpose=purpose,
            expected_amount=expected_amount,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.debug("stk_checkout_session duplicate checkout_request_id=%s", cid)


def resolve_stk_checkout_session(db: Session, checkout_request_id: str | None) -> Optional[Tuple[int, Purpose]]:
    if not checkout_request_id or not str(checkout_request_id).strip():
        return None
    row = (
        db.query(StkCheckoutSession)
        .filter(StkCheckoutSession.checkout_request_id == str(checkout_request_id).strip())
        .first()
    )
    if not row:
        return None
    p = str(row.purpose).lower()
    if p not in ("repayment", "signature"):
        return None
    return (int(row.loan_id), p)  # type: ignore[return-value]
