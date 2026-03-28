import logging
from typing import Tuple

from app.services.loan_service import (
    create_loan,
    list_loans_for_phone,
    list_repayable_loans_for_borrower,
)
from app.utils.validators import normalize_phone, parse_amount, validate_phone

logger = logging.getLogger(__name__)

# Africa's Talking USSD body is often limited (~182 chars); keep menus short.
MAX_LOANS_SHOWN = 3


def _role_label(loan, phone: str) -> str:
    """Short headline: you are borrower or lender (no loan id)."""
    n = normalize_phone(phone)
    if loan.borrower_phone == n:
        return "You borrow"
    return "You lent"


def _status_short(loan, phone: str) -> str:
    """One short clause for list lines (matches detail wording)."""
    n = normalize_phone(phone)
    if loan.status == "pending":
        if loan.borrower_phone == n:
            return "Your STK"
        return "Their STK"
    if loan.status == "repaid":
        return "Settled"
    if loan.borrower_phone == n and loan.status == "confirmed":
        if loan.balance > 0:
            return f"Owe {loan.balance:.0f}"
        return "Settled"
    if loan.lender_phone == n:
        return "Active"
    return "Active"


def _one_line_summary(loan, phone: str, idx: int) -> str:
    n = normalize_phone(phone)
    role = "Borrow" if loan.borrower_phone == n else "Lend"
    st = _status_short(loan, phone)
    return f"{idx}. {role} KES{loan.amount:.0f} | {st}"


def _detail_status_line(loan, phone: str) -> str:
    """Detail screen: one line explaining state (no ids, no raw status)."""
    n = normalize_phone(phone)
    if loan.status == "repaid":
        return "Settled - paid in full"
    if loan.status == "pending":
        if loan.borrower_phone == n:
            return "STK KES 1 - accept to start"
        return "Waiting for borrower"
    if loan.borrower_phone == n and loan.balance > 0:
        return f"Owe KES {loan.balance:.2f}"
    if loan.borrower_phone == n:
        return "Nothing due"
    return "Borrower repaying" if loan.balance > 0 else "Paid to you"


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


def _strip_main_menu_back_prefix(parts: list[str]) -> list[str]:
    """
    AT keeps the full dial path. After '0. Back' to main the buffer is e.g. 1*0; the next
    menu key yields 1*0*1 instead of a fresh 1. Drop {1|2|3}*0* so routing matches intent.
    """
    out = list(parts)
    while len(out) >= 3 and out[0] in ("1", "2", "3") and out[1] == "0":
        out = out[2:]
    return out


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

    parts = _strip_main_menu_back_prefix(raw.split("*"))
    if not parts or parts == [""]:
        return _main_menu(), stk_queue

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
        return (
            "CON Borrower phone\n"
            "2547... or 07.../01...\n"
            "0. Back"
        ), stk_queue
    if len(parts) == 2:
        if parts[1] == "0":
            return _main_menu(), stk_queue
        bn = normalize_phone(parts[1])
        if not validate_phone(bn):
            return "END Invalid borrower phone.", stk_queue
        return "CON Amount (KES)\n0. Back", stk_queue
    if len(parts) == 3:
        if parts[2] == "0":
            return "CON Borrower phone (2547XXXXXXXX)\n0. Back", stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue
        borrower_norm = normalize_phone(borrower)
        if not validate_phone(borrower_norm):
            return "END Invalid borrower phone.", stk_queue
        loan = create_loan(db, phone, borrower_norm, amount)
        stk_queue.append(loan.id)
        # Short END: long bodies break some AT simulators. STK is sent to borrower, not lender.
        return (
            "END Loan created. Borrower gets M-Pesa STK (KES 1) to accept."
        ), stk_queue
    return "END Invalid input.", stk_queue


def _flow_my_loans(phone: str, parts: list[str], db, stk_queue: list[int]) -> Tuple[str, list[int]]:
    loans = _loans_for_menu(phone, db)

    if len(parts) == 1:
        if not loans:
            return "END No loans yet. Use option 1.", stk_queue
        lines = ["CON My loans | pick 1-3"]
        for i, loan in enumerate(loans, start=1):
            lines.append(_one_line_summary(loan, phone, i))
        lines.append("0 Main menu")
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

    # List after 2*idx*0 shows "0 Main menu"; next key is 2*idx*0*0 (AT appends *0).
    if len(parts) == 4 and parts[2] == "0" and parts[3] == "0":
        return _main_menu(), stk_queue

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
                "CON Partial pay\n"
                f"Max KES {loan.balance:.2f}\n"
                "Enter amount after *. Example: 2*1*1*2*100"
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
    lines = ["CON My loans | pick 1-3"]
    for i, loan in enumerate(loans, start=1):
        lines.append(_one_line_summary(loan, phone, i))
    lines.append("0 Main menu")
    return "\n".join(lines)


def _loan_detail_con(phone: str, loan, idx: int) -> str:
    n = normalize_phone(phone)
    headline = _role_label(loan, phone)
    lines = [
        f"CON {headline}",
        f"KES {loan.amount:.2f} | Bal KES {loan.balance:.2f}",
        _detail_status_line(loan, phone),
    ]
    if loan.borrower_phone == n and loan.status == "pending":
        lines.append("1. Accept STK")
    elif loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        lines.append("1. Repay")
    lines.append("0. Back")
    return "\n".join(lines)


def _my_loan_action1(phone: str, loan, idx: int, db, stk_queue: list[int]) -> Tuple[str, list[int]]:
    n = normalize_phone(phone)
    if loan.borrower_phone == n and loan.status == "pending":
        stk_queue.append(loan.id)
        return (
            "END STK sent. Check phone - enter M-Pesa PIN to accept."
        ), stk_queue
    if loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        return (
            "CON Repay\n"
            f"Balance KES {loan.balance:.2f}\n"
            "1. Pay full\n"
            "2. Pay partial\n"
            "0. Back"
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
        lines = ["CON Repay | pick loan"]
        for i, loan in enumerate(repayable, start=1):
            lines.append(f"{i}. Owe KES {loan.balance:.0f}")
        lines.append("0 Main menu")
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
            "CON Repay\n"
            f"Balance KES {loan.balance:.2f}\n"
            "1. Pay full\n"
            "2. Pay partial\n"
            "0. Back"
        ), stk_queue

    # Same as My loans: 3*idx*0 then 0 -> 3*idx*0*0 for main menu.
    if len(parts) == 4 and parts[2] == "0" and parts[3] == "0":
        return _main_menu(), stk_queue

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
                "CON Partial pay\n"
                f"Max KES {loan.balance:.2f}\n"
                "Enter: 3*<same #>*2*<amount>\n"
                f"e.g. 3*{idx}*2*100"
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
