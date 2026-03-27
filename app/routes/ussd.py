import logging

from fastapi import APIRouter, Depends, Form
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.ussd_service import handle_ussd
from app.utils.validators import validate_phone

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ussd"])


@router.post("/ussd", response_class=PlainTextResponse)
async def ussd_callback(
    sessionId: str = Form(...),
    serviceCode: str = Form(...),
    phoneNumber: str = Form(...),
    text: str = Form(""),
    db: Session = Depends(get_db),
) -> str:
    if not validate_phone(phoneNumber):
        logger.warning("Rejected USSD request with invalid phone: %s", phoneNumber)
        return "END Invalid phone format."

    logger.info("USSD request session=%s service=%s phone=%s", sessionId, serviceCode, phoneNumber)
    return handle_ussd(phone=phoneNumber, text=text, db=db)
