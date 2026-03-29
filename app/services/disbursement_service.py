"""Enqueue and process lender disbursement jobs (B2C) after repayments."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.models.disbursement_job import DisbursementJob
from app.models.loan import Loan
from app.models.payment import Payment
from app.services.disbursement_fees import disbursement_fee_for_amount, net_and_skip_reason
from app.services.mpesa_service import DarajaRequestError, b2c_payment_request

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


def try_enqueue_disbursement_job(db: Session, loan: Loan, payment: Payment) -> Optional[DisbursementJob]:
    """Create a disbursement job for a repayment payment. Idempotent on payment_id."""
    existing = (
        db.query(DisbursementJob).filter(DisbursementJob.payment_id == payment.id).first()
    )
    if existing:
        return existing

    try:
        fee_kes = disbursement_fee_for_amount(float(payment.amount))
    except ValueError as e:
        job = DisbursementJob(
            loan_id=loan.id,
            payment_id=payment.id,
            gross_amount=float(payment.amount),
            fee_kes=0,
            net_amount=0,
            lender_phone=loan.lender_phone,
            status="failed",
            error_message=f"fee band error: {e}",
        )
        db.add(job)
        db.flush()
        logger.warning("Disbursement job failed at enqueue: %s", e)
        return job

    net, skip_reason = net_and_skip_reason(
        float(payment.amount), fee_kes, settings.min_disbursement_kes
    )
    if skip_reason:
        status = "skipped"
    elif not settings.mpesa_b2c_enabled:
        status = "skipped"
        skip_reason = "b2c_disabled"
    else:
        status = "pending"

    job = DisbursementJob(
        loan_id=loan.id,
        payment_id=payment.id,
        gross_amount=float(payment.amount),
        fee_kes=int(fee_kes),
        net_amount=int(net),
        lender_phone=loan.lender_phone,
        status=status,
        skip_reason=skip_reason,
    )
    db.add(job)
    db.flush()
    logger.info(
        "Disbursement job loan_id=%s payment_id=%s status=%s net=%s fee=%s",
        loan.id,
        payment.id,
        job.status,
        net,
        fee_kes,
    )
    return job


def process_pending_disbursement_jobs(db: Session, *, limit: int = 10) -> int:
    """Run B2C for pending jobs. Returns number of jobs attempted."""
    if not settings.mpesa_b2c_enabled:
        return 0

    jobs = (
        db.query(DisbursementJob)
        .filter(DisbursementJob.status == "pending")
        .order_by(DisbursementJob.id.asc())
        .limit(limit)
        .all()
    )
    n = 0
    for job in jobs:
        n += 1
        job.status = "processing"
        job.retry_count = int(job.retry_count or 0) + 1
        db.commit()
        try:
            if not settings.mpesa_b2c_security_credential:
                raise ValueError("MPESA_B2C_SECURITY_CREDENTIAL not set")
            if job.net_amount <= 0 or job.net_amount < settings.min_disbursement_kes:
                job.status = "skipped"
                job.skip_reason = job.skip_reason or "below_minimum_disbursement"
                db.commit()
                continue
            data = b2c_payment_request(
                phone=job.lender_phone,
                amount_kes=job.net_amount,
                remarks=f"Loan {job.loan_id} payout",
            )
            conv = None
            if isinstance(data, dict):
                conv = data.get("ConversationID") or data.get("OriginatorConversationID")
            job.status = "completed"
            job.mpesa_conversation_id = str(conv)[:64] if conv else None
            job.error_message = None
            db.commit()
            logger.info("B2C completed job_id=%s conversation=%s", job.id, conv)
            from app.services.notification_service import send_disbursement_completed_notifications

            send_disbursement_completed_notifications(db, job)
        except DarajaRequestError as exc:
            job.status = "failed"
            job.error_message = str(exc.body)[:2000]
            db.commit()
            logger.error("B2C failed job_id=%s: %s", job.id, exc)
        except ValueError as exc:
            job.status = "failed"
            job.error_message = str(exc)[:2000]
            db.commit()
            logger.error("B2C config job_id=%s: %s", job.id, exc)
        except Exception:
            job.status = "failed"
            job.error_message = "unexpected error"
            db.commit()
            logger.exception("B2C unexpected job_id=%s", job.id)
    return n
