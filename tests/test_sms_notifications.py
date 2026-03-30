from __future__ import annotations

from types import SimpleNamespace

from app.config import settings as app_settings
from app.services.loan_service import confirm_loan_by_signature, create_loan, repay_loan
from app.services import notification_service as ns


def test_simulate_signature_sends_activation_sms_to_both(client, db_session, monkeypatch):
    """
    Ensure /mpesa/simulate("signature") triggers the same lender+borrower SMS
    as the real Daraja STK callback flow.
    """

    lender = "254711111111"
    borrower = "254722222222"

    # Prevent "offer created" SMS during setup by disabling SMS before creating the loan.
    dummy_settings = SimpleNamespace(
        at_sms_enabled=False,
        at_api_key="DUMMY_AT_API_KEY",
        at_username="sandbox",
        at_sms_sandbox=True,
        resend_api_key="",
        resend_from_email="",
    )
    monkeypatch.setattr(ns, "settings", dummy_settings)

    loan = create_loan(
        db_session,
        lender_phone=lender,
        borrower_phone=borrower,
        amount=500.0,
        interest_rate_percent=0.0,
        repayment_period_days=30,
    )

    calls: list[dict] = []

    def fake_post(url, headers=None, data=None, timeout=None):  # noqa: ANN001
        calls.append(
            {
                "url": url,
                "headers": headers,
                "data": data or {},
                "timeout": timeout,
            }
        )

        class FakeResponse:
            ok = True
            status_code = 200
            text = ""

        return FakeResponse()

    monkeypatch.setattr(ns.requests, "post", fake_post)

    # Enable SMS for the activation stage.
    dummy_settings.at_sms_enabled = True

    # Acceptance amount must equal consent fee (KES 1 by default in tests).
    consent_fee_amount = max(1, int(round(float(app_settings.consent_fee_kes))))
    resp = client.post(
        "/mpesa/simulate",
        json={
            "phone": borrower,
            "amount": consent_fee_amount,
            "action": "signature",
            "loan_id": loan.id,
            "ref": "TEST-SIG",
        },
    )
    assert resp.status_code == 200

    # Loan activation should notify both borrower and lender.
    assert len(calls) == 2
    assert all("api.sandbox.africastalking.com/version1/messaging" in c["url"] for c in calls)
    sent_to = {c["data"]["to"] for c in calls}
    assert sent_to == {f"+{lender}", f"+{borrower}"}

    by_to = {c["data"]["to"]: c["data"]["message"] for c in calls}

    bmsg = by_to[f"+{borrower}"]
    lmsg = by_to[f"+{lender}"]
    assert "credit is active" in bmsg
    assert "Credit from (lender): 0711111111" in bmsg
    assert "You (borrower): 0722222222" in bmsg
    assert "Principal: KES 500" in bmsg
    assert "Interest: 0.0% flat" in bmsg
    assert "Total due: KES 500" in bmsg
    assert "Terms: full amount by 30 days" in bmsg
    assert "Due date:" in bmsg
    assert "Loan ref:" in bmsg
    assert "borrower accepted" in lmsg
    assert "Borrower: 0722222222" in lmsg
    assert "You (lender): 0711111111" in lmsg
    assert "Principal: KES 500" in lmsg


def test_repayment_sms_contains_comprehensive_loan_details(db_session, monkeypatch):
    lender = "254711111111"
    borrower = "254722222222"
    dummy_settings = SimpleNamespace(
        at_sms_enabled=True,
        at_api_key="DUMMY_AT_API_KEY",
        at_username="sandbox",
        at_sms_sandbox=True,
        resend_api_key="",
        resend_from_email="",
    )
    monkeypatch.setattr(ns, "settings", dummy_settings)

    calls: list[dict] = []

    def fake_post(url, headers=None, data=None, timeout=None):  # noqa: ANN001
        calls.append({"url": url, "data": data or {}})

        class FakeResponse:
            ok = True
            status_code = 200
            text = ""

        return FakeResponse()

    monkeypatch.setattr(ns.requests, "post", fake_post)

    loan = create_loan(
        db_session,
        lender_phone=lender,
        borrower_phone=borrower,
        amount=1000.0,
        interest_rate_percent=10.0,
        repayment_period_days=30,
    )
    # Confirm loan first, then apply one repayment.
    confirm_loan_by_signature(
        db_session,
        borrower_phone=borrower,
        amount=float(app_settings.consent_fee_kes),
        mpesa_ref="SIG-REP-001",
        loan_id=loan.id,
    )
    updated = repay_loan(
        db_session,
        loan_id=loan.id,
        payer_phone=borrower,
        amount=200.0,
        mpesa_ref="REP-001",
    )
    assert updated is not None

    # Keep only repayment notification calls (ignore offer/activation SMS).
    calls.clear()
    ns.send_repayment_recorded_notifications(db_session, updated, 200.0)

    assert len(calls) == 2
    sent_to = {c["data"]["to"] for c in calls}
    assert sent_to == {f"+{lender}", f"+{borrower}"}
    by_to = {c["data"]["to"]: c["data"]["message"] for c in calls}

    for msg in by_to.values():
        assert "Lender: 0711111111" in msg
        assert "Principal: KES 1000" in msg
        assert "Interest: 10.0%" in msg
        assert "Paid This Txn: KES 200" in msg
        assert "Remaining: KES 900" in msg
        assert "Due Date:" in msg

