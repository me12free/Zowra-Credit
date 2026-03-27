import logging

from app.services.loan_service import create_loan, get_loan_by_id_for_phone, list_loans_for_phone
from app.services.mpesa_service import DarajaRequestError, send_loan_acceptance_stk
from app.utils.validators import parse_amount, validate_phone

logger = logging.getLogger(__name__)


def _render_loans_menu(phone: str, db) -> str:
    loans = list_loans_for_phone(db, phone)
    if not loans:
        return "END No loans found."

    lines = []
    for loan in loans[:5]:
        lines.append(f"{loan.id}. KES {loan.amount:.2f} | {loan.status} | Bal {loan.balance:.2f}")
    return "END Loans:\n" + "\n".join(lines)


def handle_ussd(phone: str, text: str, db) -> str:
    if text == "":
        return "CON Welcome to Zowra Credit\n1. Create Credit\n2. View My Loans\n3. Repay Loan"

    data = text.split("*")
    option = data[0]

    if option == "1":
        if len(data) == 1:
            return "CON Enter borrower phone (2547XXXXXXXX)"
        if len(data) == 2:
            if not validate_phone(data[1]):
                return "END Invalid borrower phone format."
            return "CON Enter amount (KES)"
        if len(data) == 3:
            borrower = data[1]
            amount = parse_amount(data[2])
            if amount is None or amount <= 0:
                return "END Invalid amount."
            loan = create_loan(db, phone, borrower, amount)
            stk_sent = False
            try:
                send_loan_acceptance_stk(loan)
                stk_sent = True
            except DarajaRequestError as exc:
                logger.warning("Acceptance STK not sent loan_id=%s: %s", loan.id, exc.body)
            except Exception:
                logger.exception("Acceptance STK failed loan_id=%s", loan.id)
            lines = [
                "END Credit proposed (not debt until borrower accepts).",
                f"Loan ID: {loan.id}",
                f"Borrower: {loan.borrower_phone}",
                f"Principal: KES {loan.amount:.2f}",
                "Status: pending acceptance",
            ]
            if stk_sent:
                lines.append("Borrower: check phone for M-Pesa — enter PIN to accept terms (KES 1).")
            else:
                lines.append("Borrower must complete M-Pesa STK (KES 1) to accept; retry from dashboard if needed.")
            return "\n".join(lines)
        return "END Invalid flow input."

    if option == "2":
        return _render_loans_menu(phone, db)

    if option == "3":
        if len(data) == 1:
            return "CON Enter loan ID"
        if len(data) == 2:
            if not data[1].isdigit():
                return "END Loan ID must be numeric."
            return "CON Enter repayment amount (KES)"
        if len(data) == 3:
            if not data[1].isdigit():
                return "END Loan ID must be numeric."
            amount = parse_amount(data[2])
            if amount is None or amount <= 0:
                return "END Invalid amount."
            loan_id = int(data[1])
            loan = get_loan_by_id_for_phone(db, loan_id=loan_id, phone=phone)
            if not loan:
                return "END Loan not found or you are not part of this loan."
            if loan.status == "pending":
                return "END Loan not accepted yet. Borrower must confirm via M-Pesa STK (KES 1) first."
            if loan.status == "repaid":
                return "END This loan is already repaid."
            # In demo mode we prompt for manual M-Pesa payment using loan ID as account reference.
            return (
                "END Repayment request noted.\n"
                f"Pay KES {amount:.2f} via M-Pesa.\n"
                f"Use Account Ref: LOAN-{loan_id}"
            )
        return "END Invalid flow input."

    return "END Invalid option."
