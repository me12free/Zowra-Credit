from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class DisbursementJob(Base):
    """One row per repayment Payment: paybill in, optional B2C net to lender."""

    __tablename__ = "disbursement_jobs"

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=False, unique=True, index=True)
    gross_amount = Column(Float, nullable=False)
    fee_kes = Column(Integer, nullable=False)
    net_amount = Column(Integer, nullable=False)
    lender_phone = Column(String(15), nullable=False)
    status = Column(String(20), nullable=False, default="pending", index=True)
    # pending | processing | completed | failed | skipped
    skip_reason = Column(String(64), nullable=True)
    mpesa_conversation_id = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    loan = relationship("Loan", backref="disbursement_jobs")
    payment = relationship("Payment", backref="disbursement_job", uselist=False)
