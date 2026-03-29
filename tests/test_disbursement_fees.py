"""Disbursement fee bands and net payout rules."""

import pytest

from app.config import settings
from app.services.disbursement_fees import (
    disbursement_fee_for_amount,
    net_and_skip_reason,
    parse_fee_bands_json,
)


def test_default_bands_cover_ranges():
    bands = parse_fee_bands_json("")
    assert len(bands) >= 1
    assert disbursement_fee_for_amount(50.0, bands=bands) == 5
    assert disbursement_fee_for_amount(100.0, bands=bands) == 5
    assert disbursement_fee_for_amount(200.0, bands=bands) == 15
    assert disbursement_fee_for_amount(600.0, bands=bands) == 25


def test_net_skip_non_positive():
    net, reason = net_and_skip_reason(3.0, 5, min_disbursement_kes=10)
    assert reason == "net_non_positive"
    assert net <= 0


def test_net_skip_below_minimum():
    net, reason = net_and_skip_reason(50.0, 5, min_disbursement_kes=10)
    assert reason is None
    assert net == 45


def test_net_skip_below_min_disbursement_floor():
    net, reason = net_and_skip_reason(12.0, 5, min_disbursement_kes=10)
    assert reason == "below_minimum_disbursement"
    assert net == 7


def test_disbursement_job_on_repay(db_session):
    from app.models.disbursement_job import DisbursementJob
    from app.services.loan_service import confirm_loan_by_signature, create_loan, repay_loan

    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=1000.0,
        interest_rate_percent=0.0,
        repayment_period_days=30,
    )
    confirm_loan_by_signature(
        db_session,
        borrower_phone="254722222222",
        amount=float(settings.consent_fee_kes),
        mpesa_ref="SIG-X",
        loan_id=loan.id,
    )
    db_session.refresh(loan)
    repay_loan(
        db_session,
        loan_id=loan.id,
        payer_phone="254722222222",
        amount=100.0,
        mpesa_ref="PAY-001",
    )
    job = db_session.query(DisbursementJob).filter(DisbursementJob.loan_id == loan.id).first()
    assert job is not None
    assert job.status in ("skipped", "pending", "failed")
    assert job.gross_amount == 100.0
