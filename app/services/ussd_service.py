import logging
from typing import Tuple

from app.services.loan_service import (
    create_loan,
    list_loans_for_phone,
    list_repayable_loans_for_borrower,
)
from app.utils.validators import normalize_phone, parse_amount, validate_phone

logger = logging.getLogger(__name__)

MAX_LOANS_SHOWN = 8


def _role_label(loan, phone: str) -> str:
    n = normalize_phone(phone)
    if loan.borrower_phone == n:
        return "You BORROW"
    return "You LEND"


def _one_line_summary(loan, phone: str, idx: int) -> str:
    role = "Brw" if loan.borrower_phone == normalize_phone(phone) else "Lnd"
    bal = f"{loan.balance:.0f}" if loan.status != "pending" else "0"
    return f"{idx}.#{loan.id} {role} KES{loan.amount:.0f} b{bal} {loan.status[:4]}"


def _loans_for_menu(phone: str, db) -> list:
    return list_loans_for_phone(db, phone)[:MAX_LOANS_SHOWN]


def _loan_by_list_index(loans: list, idx: int):
    if idx < 1 or idx > len(loans):
        return None
    return loans[idx - 1]


def _repay_instructions(loan_id: int, amount: float) -> str:
    return (
        "END Pay via M-Pesa.\n"
        f"Amount: KES {amount:.2f}\n"
        f"Account ref: LOAN-{loan_id}\n"
        "Thank you for using Zowra Credit."
    )


def _main_menu() -> str:
    return (
        "CON Zowra Credit\n"
        "1. Create Credit\n"
        "2. My Loans\n"
        "3. Repay\n"
        "9. Exit"
    )


def handle_ussd(phone: str, text: str, db) -> Tuple[str, list[int]]:
    """
    Returns (ussd_text, loan_ids_to_stk_async).
    """
    stk_queue: list[int] = []
    if not validate_phone(phone):
        return "END Invalid phone.", stk_queue

    raw = (text or "").strip()
    if raw == "":
        return _main_menu(), stk_queue

    parts = raw.split("*")
    root = parts[0]

    if root == "1":
        return _flow_create_credit(phone, parts, db, stk_queue)

    if root == "2":
        return _flow_my_loans(phone, parts, db, stk_queue)

    if root == "3":
        return _flow_repay(phone, parts, db, stk_queue)

    if root == "9" and len(parts) == 1:
        return "END Goodbye. Thank you for using Zowra Credit.", stk_queue

    return "END Invalid option. Dial again.", stk_queue


def _flow_create_credit(phone: str, parts: list[str], db, stk_queue: list[int]) -> Tuple[str, list[int]]:
    if len(parts) == 1:
        return "CON Borrower phone (2547XXXXXXXX)\n0. Back", stk_queue
    if len(parts) == 2:
        if parts[1] == "0":
            return _main_menu(), stk_queue
        if not validate_phone(parts[1]):
            return "END Invalid borrower phone.", stk_queue
        return "CON Amount (KES)\n0. Back", stk_queue
    if len(parts) == 3:
        if parts[2] == "0":
            return "CON Borrower phone (2547XXXXXXXX)\n0. Back", stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue
        loan = create_loan(db, phone, borrower, amount)
        stk_queue.append(loan.id)
        return (
            "END Credit proposed (not debt until borrower accepts).\n"
            f"Loan #{loan.id} | Borrower {loan.borrower_phone}\n"
            f"Principal KES {loan.amount:.2f}\n"
            "Borrower receives M-Pesa STK (KES1) shortly.",
        ), stk_queue
    return "END Invalid input.", stk_queue


def _flow_my_loans(phone: str, parts: list[str], db, stk_queue: list[int]) -> Tuple[str, list[int]]:
    loans = _loans_for_menu(phone, db)

    if len(parts) == 1:
        if not loans:
            return "END No loans yet. Use option 1.", stk_queue
        lines = ["CON My Loans — pick number", "0. Main menu"]
        for i, loan in enumerate(loans, start=1):
            lines.append(_one_line_summary(loan, phone, i))
        return "\n".join(lines), stk_queue

    if len(parts) == 2:
        sel = parts[1]
        if sel == "0":
            return _main_menu(), stk_queue
        if not sel.isdigit():
            return "END Invalid choice.", stk_queue
        idx = int(sel)
        loan = _loan_by_list_index(loans, idx)
        if not loan:
            return "END Invalid loan number.", stk_queue
        return _loan_detail_con(phone, loan, idx), stk_queue

    # len >= 3 : 2 * list_idx * ...
    idx = int(parts[1]) if parts[1].isdigit() else -1
    loan = _loan_by_list_index(loans, idx)
    if not loan:
        return "END Invalid loan.", stk_queue

    if len(parts) == 3:
        act = parts[2]
        if act in ("0", "9"):
            return _list_loans_con(phone, db), stk_queue
        if act == "1":
            return _my_loan_action1(phone, loan, idx, db, stk_queue)
        return "END Invalid choice.", stk_queue

    if len(parts) == 4:
        # 2 * idx * 1 * sub
        if parts[2] != "1":
            return "END Invalid.", stk_queue
        sub = parts[3]
        if sub == "0":
            return _loan_detail_con(phone, loan, idx), stk_queue
        if sub == "1":
            return _repay_full_or_accept(phone, loan, stk_queue)
        if sub == "2":
            return (
                f"CON Partial pay Loan #{loan.id}\n"
                f"Max KES {loan.balance:.2f}\n"
                "Enter amount after *. Example: 2*1*1*2*100",
            ), stk_queue
        return "END Invalid.", stk_queue

    if len(parts) == 5:
        if parts[2] != "1" or parts[3] != "2":
            return "END Invalid.", stk_queue
        amount = parse_amount(parts[4])
        n = normalize_phone(phone)
        if loan.borrower_phone != n or loan.status != "confirmed" or loan.balance <= 0:
            return "END Cannot repay.", stk_queue
        if amount is None or amount <= 0 or amount > loan.balance + 0.01:
            return "END Invalid amount.", stk_queue
        return _repay_instructions(loan.id, amount), stk_queue

    return "END Invalid flow.", stk_queue


def _list_loans_con(phone: str, db) -> str:
    loans = _loans_for_menu(phone, db)
    if not loans:
        return "END No loans."
    lines = ["CON My Loans — pick number", "0. Main menu"]
    for i, loan in enumerate(loans, start=1):
        lines.append(_one_line_summary(loan, phone, i))
    return "\n".join(lines)


def _loan_detail_con(phone: str, loan, idx: int) -> str:
    n = normalize_phone(phone)
    role = _role_label(loan, phone)
    lines = [
        f"CON Loan #{loan.id} | {role}",
        f"Principal KES {loan.amount:.2f} | Bal KES {loan.balance:.2f}",
        f"Status: {loan.status}",
    ]
    if loan.borrower_phone == n and loan.status == "pending":
        lines.append("1. Accept (M-Pesa KES1)")
    elif loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        lines.append("1. Repay")
    elif loan.lender_phone == n:
        lines.append("(Awaiting borrower or paid)")
    elif loan.status == "repaid":
        lines.append("(Closed)")
    lines.append("0. Back to list")
    return "\n".join(lines)


def _my_loan_action1(phone: str, loan, idx: int, db, stk_queue: list[int]) -> Tuple[str, list[int]]:
    n = normalize_phone(phone)
    if loan.borrower_phone == n and loan.status == "pending":
        stk_queue.append(loan.id)
        return (
            "END Check your phone: M-Pesa STK KES1.\n"
            "Enter PIN to accept this loan.\n"
            f"Loan #{loan.id}",
        ), stk_queue
    if loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        return (
            f"CON Repay Loan #{loan.id}\n"
            f"Balance KES {loan.balance:.2f}\n"
            "1. Pay full\n"
            "2. Pay partial\n"
            "0. Back",
        ), stk_queue
    return "END Nothing to do here.", stk_queue


def _repay_full_or_accept(phone: str, loan, stk_queue: list[int]) -> Tuple[str, list[int]]:
    if loan.borrower_phone != normalize_phone(phone) or loan.status != "confirmed" or loan.balance <= 0:
        return "END Cannot repay.", stk_queue
    return _repay_instructions(loan.id, loan.balance), stk_queue


def _flow_repay(phone: str, parts: list[str], db, stk_queue: list[int]) -> Tuple[str, list[int]]:
    repayable = list_repayable_loans_for_borrower(db, phone)[:MAX_LOANS_SHOWN]

    if len(parts) == 1:
        if not repayable:
            return "END No loans to repay (accept loan first).", stk_queue
        lines = ["CON Repay — pick loan", "0. Main menu"]
        for i, loan in enumerate(repayable, start=1):
            lines.append(f"{i}.#{loan.id} bal KES{loan.balance:.2f}")
        return "\n".join(lines), stk_queue

    if len(parts) == 2:
        sel = parts[1]
        if sel == "0":
            return _main_menu(), stk_queue
        if not sel.isdigit():
            return "END Invalid.", stk_queue
        idx = int(sel)
        loan = _loan_by_list_index(repayable, idx)
        if not loan:
            return "END Invalid loan.", stk_queue
        return (
            f"CON Repay #{loan.id}\n"
            f"Balance KES {loan.balance:.2f}\n"
            "1. Pay full\n"
            "2. Pay partial\n"
            "0. Back",
        ), stk_queue

    if len(parts) == 3:
        idx = int(parts[1]) if parts[1].isdigit() else -1
        loan = _loan_by_list_index(repayable, idx)
        if not loan:
            return "END Invalid loan.", stk_queue
        sub = parts[2]
        if sub == "0":
            return _flow_repay(phone, ["3"], db, stk_queue)
        if sub == "1":
            return _repay_instructions(loan.id, loan.balance), stk_queue
        if sub == "2":
            return (
                f"CON Partial #{loan.id}\n"
                f"Max KES {loan.balance:.2f}\n"
                "Enter: 3*<same #>*2*<amount>\n"
                f"e.g. 3*{idx}*2*100",
            ), stk_queue
        return "END Invalid.", stk_queue

    if len(parts) == 4:
        idx = int(parts[1]) if parts[1].isdigit() else -1
        loan = _loan_by_list_index(repayable, idx)
        if not loan or parts[2] != "2":
            return "END Invalid.", stk_queue
        amount = parse_amount(parts[3])
        if amount is None or amount <= 0 or amount > loan.balance + 0.01:
            return "END Invalid amount.", stk_queue
        return _repay_instructions(loan.id, amount), stk_queue

    return "END Invalid flow.", stk_queue
