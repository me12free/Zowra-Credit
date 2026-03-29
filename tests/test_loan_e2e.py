"""Loan lifecycle: caps, period, confirm → maturity, repay, overdue metrics."""

from datetime import datetime, timedelta, timezone

from app.config import settings
from app.loan_metrics import loan_lifecycle_metrics
from app.services.loan_service import (
    confirm_loan_by_signature,
    create_loan,
    get_user_dashboard_summary,
    list_pending_incoming_for_borrower,
    repay_loan,
)
from app.services.ussd_service import handle_ussd


def test_interest_clamped_to_config_max(db_session):
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=1000.0,
        interest_rate_percent=99.0,
    )
    assert loan.interest_rate_percent == settings.max_interest_rate_percent


def test_repayment_period_clamped(db_session):
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=500.0,
        interest_rate_percent=0.0,
        repayment_period_days=9999,
    )
    assert loan.repayment_period_days == settings.max_repayment_period_days


def test_signature_rejected_if_stk_amount_not_consent_fee(db_session):
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=500.0,
        interest_rate_percent=0.0,
        repayment_period_days=30,
    )
    bad = confirm_loan_by_signature(
        db_session,
        borrower_phone="254722222222",
        amount=50.0,
        mpesa_ref="BAD-AMT",
        loan_id=loan.id,
    )
    assert bad is None
    db_session.refresh(loan)
    assert loan.status == "pending"


def test_signature_does_not_close_micro_loan(db_session):
    """Acceptance KES 1 must not count as repaying principal (was: total 1 → instant repaid)."""
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=1.0,
        interest_rate_percent=0.0,
        repayment_period_days=7,
    )
    updated = confirm_loan_by_signature(
        db_session,
        borrower_phone="254722222222",
        amount=float(settings.consent_fee_kes),
        mpesa_ref="SIG-MICRO",
        loan_id=loan.id,
    )
    assert updated.status == "confirmed"
    assert updated.balance == 1.0
    assert float(updated.amount_repaid) == 0.0


def test_confirm_signature_sets_maturity_and_metrics(db_session):
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=1000.0,
        interest_rate_percent=10.0,
        repayment_period_days=14,
    )
    assert loan.status == "pending"
    updated = confirm_loan_by_signature(
        db_session,
        borrower_phone="254722222222",
        amount=float(settings.consent_fee_kes),
        mpesa_ref="SIG-001",
        loan_id=loan.id,
    )
    assert updated is not None
    assert updated.status == "confirmed"
    assert updated.maturity_date is not None
    assert updated.repayment_period_days == 14
    assert updated.confirmed_at is not None
    exp = updated.confirmed_at + timedelta(days=14)
    assert abs((updated.maturity_date - exp).total_seconds()) < 2

    m = loan_lifecycle_metrics(updated)
    assert m["status"] == "confirmed"
    assert m["days_remaining"] is not None
    assert m["is_overdue"] is False


def test_partial_then_full_repay(db_session):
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
        mpesa_ref="SIG-002",
        loan_id=loan.id,
    )
    db_session.refresh(loan)
    due = float(loan.total_repayable)
    mid = due / 2
    r1 = repay_loan(
        db_session,
        loan_id=loan.id,
        payer_phone="254722222222",
        amount=mid,
        mpesa_ref="PAY-01",
    )
    assert r1.status == "confirmed"
    assert r1.balance > 0
    r2 = repay_loan(
        db_session,
        loan_id=loan.id,
        payer_phone="254722222222",
        amount=r1.balance,
        mpesa_ref="PAY-02",
    )
    assert r2.status == "repaid"
    assert r2.balance == 0


def test_dashboard_overdue_count(db_session):
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254733333333",
        amount=200.0,
        interest_rate_percent=0.0,
        repayment_period_days=7,
    )
    confirm_loan_by_signature(
        db_session,
        borrower_phone="254733333333",
        amount=float(settings.consent_fee_kes),
        mpesa_ref="SIG-003",
        loan_id=loan.id,
    )
    db_session.refresh(loan)
    loan.maturity_date = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.add(loan)
    db_session.commit()
    db_session.refresh(loan)

    dash = get_user_dashboard_summary(db_session, "254733333333")
    assert dash["overdue_loans_as_borrower"] >= 1
    m = loan_lifecycle_metrics(loan)
    assert m["is_overdue"] is True


def test_ussd_my_loans_pagination_and_newest_first(db_session):
    """List shows latest first; only 3 per screen; 4 = More."""
    lender = "254799999001"
    borrower = "254799999002"
    for i in range(4):
        create_loan(
            db_session,
            lender_phone=lender,
            borrower_phone=borrower,
            amount=float(100 + i * 10),
            interest_rate_percent=0.0,
            repayment_period_days=30,
        )
    body, _ = handle_ussd(lender, "2", db_session)
    assert "1-3/4" in body
    assert "More" in body
    body2, _ = handle_ussd(lender, "2*4", db_session)
    assert "4-4/4" in body2
    assert "More" not in body2


def test_ussd_create_five_step_defers_stk(db_session):
    """Create stores pending; borrower signs consent from menu 4 Requests only."""
    text = "1*254722222222*1000*5*30"
    body, stk = handle_ussd("254711111111", text, db_session)
    assert body.startswith("END ")
    assert len(stk) == 0
    from app.models.loan import Loan

    row = (
        db_session.query(Loan)
        .filter(Loan.lender_phone == "254711111111", Loan.borrower_phone == "254722222222")
        .order_by(Loan.id.desc())
        .first()
    )
    assert row is not None
    assert row.repayment_period_days == 30
    assert row.interest_rate_percent == min(5.0, settings.max_interest_rate_percent)
    assert row.status == "pending"


def test_ussd_requests_accept_queues_stk(db_session):
    create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=500.0,
        interest_rate_percent=10.0,
        repayment_period_days=30,
    )
    pending = list_pending_incoming_for_borrower(db_session, "254722222222")
    assert len(pending) == 1
    body, stk = handle_ussd("254722222222", "4*1*1", db_session)
    assert body.startswith("END ")
    assert len(stk) == 1
    assert stk[0] == pending[0].id


def test_ussd_requests_reject(db_session):
    loan = create_loan(
        db_session,
        lender_phone="254711111111",
        borrower_phone="254722222222",
        amount=300.0,
        interest_rate_percent=0.0,
        repayment_period_days=14,
    )
    body, stk = handle_ussd("254722222222", "4*1*2", db_session)
    assert "declined" in body.lower()
    assert len(stk) == 0
    db_session.refresh(loan)
    assert loan.status == "rejected"


def test_api_loan_includes_metrics(client):
    r = client.post(
        "/api/v1/loans",
        json={
            "lender_phone": "254711111111",
            "borrower_phone": "254744444444",
            "amount": 100,
            "interest_rate_percent": 0,
            "repayment_period_days": 21,
        },
    )
    assert r.status_code == 200
    lid = r.json()["loan_id"]
    gr = client.get(f"/api/v1/loans/{lid}?phone=254711111111")
    assert gr.status_code == 200
    data = gr.json()
    assert data["metrics"]["repayment_period_days"] == 21
    assert "balance" in data["metrics"]


def test_api_invalid_repayment_period_rejected(client):
    r = client.post(
        "/api/v1/loans",
        json={
            "lender_phone": "254711111111",
            "borrower_phone": "254755555555",
            "amount": 50,
            "interest_rate_percent": 0,
            "repayment_period_days": 0,
        },
    )
    assert r.status_code == 400
