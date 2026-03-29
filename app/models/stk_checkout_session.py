from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, func

from app.database import Base


class StkCheckoutSession(Base):
    """Maps Daraja CheckoutRequestID (STK) to loan + purpose when callback omits AccountReference."""

    __tablename__ = "stk_checkout_sessions"

    id = Column(Integer, primary_key=True, index=True)
    checkout_request_id = Column(String(128), unique=True, nullable=False, index=True)
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False, index=True)
    purpose = Column(String(20), nullable=False)  # repayment | signature
    expected_amount = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
