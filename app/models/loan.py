from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class Loan(Base):
    __tablename__ = "loans"

    id = Column(Integer, primary_key=True, index=True)
    lender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    borrower_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    lender_phone = Column(String(15), index=True, nullable=False)
    borrower_phone = Column(String(15), index=True, nullable=False)
    amount = Column(Float, nullable=False)
    amount_repaid = Column(Float, default=0.0, nullable=False)
    balance = Column(Float, nullable=False)
    status = Column(String(20), default="pending", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    repaid_at = Column(DateTime(timezone=True), nullable=True)

    lender = relationship("User", back_populates="loans_as_lender", foreign_keys=[lender_id])
    borrower = relationship("User", back_populates="loans_as_borrower", foreign_keys=[borrower_id])
    payments = relationship("Payment", back_populates="loan", cascade="all, delete-orphan")
