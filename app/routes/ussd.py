import logging

from fastapi import APIRouter, BackgroundTasks, Depends, Form
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models.loan import Loan
from app.services.mpesa_service import DarajaRequestError, send_loan_acceptance_stk
from app.services.ussd_service import handle_ussd
from app.utils.validators import normalize_phone, validate_phone

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ussd"])


def _run_acceptance_stk(loan_id: int) -> None:
    db = SessionLocal()
    try:
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        if loan and loan.status == "pending":
            send_loan_acceptance_stk(loan)
    except DarajaRequestError as exc:
        logger.warning("Acceptance STK failed loan_id=%s: %s", loan_id, exc.body)
    except Exception:
        logger.exception("Acceptance STK error loan_id=%s", loan_id)
    finally:
        db.close()


@router.post("/ussd", response_class=PlainTextResponse)
async def ussd_callback(
    background_tasks: BackgroundTasks,
    sessionId: str = Form(...),
    serviceCode: str = Form(...),
    phoneNumber: str = Form(...),
    text: str = Form(""),
    db: Session = Depends(get_db),
) -> str:
    phone = normalize_phone(phoneNumber)
    if not validate_phone(phone):
        logger.warning("Rejected USSD request with invalid phone: %s", phoneNumber)
        return "END Invalid phone format."

    logger.info("USSD request session=%s service=%s phone=%s", sessionId, serviceCode, phone)
    body, stk_loans = handle_ussd(phone=phone, text=text, db=db)
    for lid in stk_loans:
        background_tasks.add_task(_run_acceptance_stk, lid)
    return body
