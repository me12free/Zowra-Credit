from sqlalchemy import Column, DateTime, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(15), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=True)
    full_name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True, unique=True, index=True)
    role = Column(String(20), default="farmer", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    loans_as_lender = relationship(
        "Loan",
        back_populates="lender",
        foreign_keys="Loan.lender_id",
    )
    loans_as_borrower = relationship(
        "Loan",
        back_populates="borrower",
        foreign_keys="Loan.borrower_id",
    )
