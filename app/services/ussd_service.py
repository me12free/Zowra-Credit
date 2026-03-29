import logging
from typing import Tuple

from app.config import settings
from app.services.loan_acceptance_copy import ussd_loan_created_end_message
from app.services.loan_acceptance_copy import mask_phone_for_display
from app.services.loan_service import (
    create_loan,
    list_active_loans_for_phone,
    list_pending_incoming_for_borrower,
    list_repayable_loans_for_borrower,
    min_partial_repayment_kes,
    reject_loan_by_borrower,
)
from app.utils.validators import (
    normalize_phone,
    parse_amount,
    parse_interest_percent,
    parse_repayment_period_days,
    validate_phone,
)

logger = logging.getLogger(__name__)

# Africa's Talking USSD body is often limited (~182 chars); keep menus short.
MY_LOANS_PAGE_SIZE = 3
# Repay shortcut menu: same page size; use "More" if extended later.
MAX_LOANS_SHOWN = MY_LOANS_PAGE_SIZE


def _parse_requests_prefix(parts: list[str]) -> tuple[int, list[str]]:
    """Path starts with 4 (Requests). Each extra 4 advances one page (More)."""
    if not parts or parts[0] != "4":
        return 0, parts[1:] if parts else []
    i = 1
    offset = 0
    while i < len(parts) and parts[i] == "4":
        offset += MY_LOANS_PAGE_SIZE
        i += 1
    return offset, parts[i:]


def _parse_my_loans_prefix(parts: list[str]) -> tuple[int, list[str]]:
    """
    Path starts with 2. Each '4' advances one page (see More). Remainder is loan pick + actions.
    Example: 2*4*4*1 → page 2 (offset 6), first loan on that page.
    """
    if not parts or parts[0] != "2":
        return 0, parts[1:] if parts else []
    i = 1
    offset = 0
    while i < len(parts) and parts[i] == "4":
        offset += MY_LOANS_PAGE_SIZE
        i += 1
    return offset, parts[i:]


def _partial_pay_con(loan) -> str:
    m = min_partial_repayment_kes(loan)
    return (
        "CON Partial pay\n"
        f"Max KES {float(loan.balance):.2f}\n"
        f"Min KES {m:.2f}\n"
        "Enter amount to repay"
    )


def _partial_repay_amount_allowed(loan, amount: float | None) -> bool:
    """Full payoff always allowed; partial must be >= configured min (capped by balance)."""
    if amount is None or amount <= 0:
        return False
    bal = float(loan.balance or 0)
    if amount > bal + 0.01:
        return False
    if amount >= bal - 0.01:
        return True
    return amount + 0.01 >= min_partial_repayment_kes(loan)


def _render_my_loans_list(phone: str, all_loans: list, offset: int) -> str:
    """Latest loans first (caller order). Shows one page + optional More."""
    total = len(all_loans)
    page = all_loans[offset : offset + MY_LOANS_PAGE_SIZE]
    if not page:
        return "END No more active loans."
    n = len(page)
    hi = offset + n
    lines = [f"CON Active loans {offset + 1}-{hi}/{total}"]
    for i, loan in enumerate(page, start=1):
        lines.append(_one_line_summary(loan, phone, i))
    if hi < total:
        lines.append(f"{n + 1}. More")
    lines.append("0 Main menu")
    return "\n".join(lines)


def _role_label(loan, phone: str) -> str:
    """Short headline: you are borrower or lender (no loan id)."""
    n = normalize_phone(phone)
    if loan.borrower_phone == n:
        return "You borrow"
    return "You lent"


def _status_short(loan, phone: str) -> str:
    """One short clause for list lines (matches detail wording)."""
    n = normalize_phone(phone)
    if loan.status == "rejected":
        return "Declined"
    if loan.status == "pending":
        if loan.borrower_phone == n:
            return "Pending"
        return "Waiting"
    if loan.status == "repaid":
        return "Settled"
    if loan.borrower_phone == n and loan.status == "confirmed":
        return "Active"
    if loan.lender_phone == n:
        return "Active"
    return "Active"


def _one_line_summary(loan, phone: str, idx: int) -> str:
    """List line: show outstanding balance when the credit is active (principal alone does not drop when repaying)."""
    n = normalize_phone(phone)
    role = "Borrow" if loan.borrower_phone == n else "Lend"
    st = _status_short(loan, phone)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    extra = f" +{ir:.0f}%" if ir > 0 else ""
    if loan.status == "pending":
        return f"{idx}. {role} KES{loan.amount:.0f}{extra} | {st}"
    bal = float(loan.balance or 0)
    if loan.borrower_phone == n:
        if bal > 0:
            return f"{idx}. {role} KES{bal:.0f} left{extra} | {st}"
        return f"{idx}. {role} KES{loan.amount:.0f}{extra} | {st}"
    if bal > 0:
        return f"{idx}. {role} KES{bal:.0f} due{extra} | {st}"
    return f"{idx}. {role} KES{loan.amount:.0f}{extra} | {st}"


def _detail_status_line(loan, phone: str) -> str:
    """Detail screen: one line explaining state (no ids, no raw status)."""
    n = normalize_phone(phone)
    if loan.status == "rejected":
        return "Borrower declined this offer"
    if loan.status == "repaid":
        return "Settled - paid in full"
    if loan.status == "pending":
        if loan.borrower_phone == n:
            ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
            if ir > 0:
                tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
                return f"Menu 4 Requests - total due KES {tr:.0f} (incl {ir:.0f}%)"
            return "Use menu 4 Requests to sign"
        return "Waiting for borrower"
    if loan.borrower_phone == n and loan.balance > 0:
        return f"Owe KES {loan.balance:.2f}"
    if loan.borrower_phone == n:
        return "Nothing due"
    return "Borrower repaying" if loan.balance > 0 else "Paid to you"


def _loan_by_list_index(loans: list, idx: int):
    if idx < 1 or idx > len(loans):
        return None
    return loans[idx - 1]


def _repay_instructions(_loan_id: int, amount: float) -> str:
    # M-Pesa account ref stays in Daraja metadata only; not shown in USSD copy.
    return (
        "END Pay via M-Pesa.\n"
        f"Amount: KES {amount:.2f}\n"
        "Use the account reference from your M-Pesa prompt or SMS.\n"
        "Thank you for using Zowra Credit."
    )


def _queue_repay_stk(
    loan_id: int,
    amount: float,
    stk_queue: list[int],
    repay_stk_queue: list[tuple[int, float]],
) -> Tuple[str, list[int], list[tuple[int, float]]]:
    """Queue Daraja STK for repayment; background task sends prompt to borrower."""
    repay_stk_queue.append((loan_id, float(amount)))
    return (
        "END M-Pesa payment sent. Enter PIN.\n"
        f"Amount KES {amount:.0f} — confirm on your phone."
    ), stk_queue, repay_stk_queue


def _main_menu() -> str:
    return (
        "CON Zowra Credit\n"
        "1. Create Credit\n"
        "2. My Loans\n"
        "3. Repay\n"
        "4. Requests\n"
        "9. Exit"
    )


def _strip_main_menu_back_prefix(parts: list[str]) -> list[str]:
    """
    AT keeps the full dial path. After '0. Back' to main the buffer is e.g. 1*0; the next
    menu key yields 1*0*1 instead of a fresh 1. Drop {1|2|3}*0* so routing matches intent.
    """
    out = list(parts)
    while len(out) >= 3 and out[0] in ("1", "2", "3", "4") and out[1] == "0":
        out = out[2:]
    return out


def handle_ussd(phone: str, text: str, db) -> Tuple[str, list[int], list[tuple[int, float]]]:
    """
    Returns (ussd_text, loan_ids_for_consent_stk_async, (loan_id, amount_kes) for repayment_stk_async).
    """
    stk_queue: list[int] = []
    repay_stk_queue: list[tuple[int, float]] = []
    if not validate_phone(phone):
        return "END Invalid phone.", stk_queue, repay_stk_queue

    raw = (text or "").strip()
    if raw == "":
        return _main_menu(), stk_queue, repay_stk_queue

    parts = _strip_main_menu_back_prefix(raw.split("*"))
    if not parts or parts == [""]:
        return _main_menu(), stk_queue, repay_stk_queue

    root = parts[0]

    if root == "1":
        return _flow_create_credit(phone, parts, db, stk_queue, repay_stk_queue)

    if root == "2":
        return _flow_my_loans(phone, parts, db, stk_queue, repay_stk_queue)

    if root == "3":
        return _flow_repay(phone, parts, db, stk_queue, repay_stk_queue)

    if root == "4":
        return _flow_credit_requests(phone, parts, db, stk_queue, repay_stk_queue)

    if root == "9" and len(parts) == 1:
        return "END Goodbye. Thank you for using Zowra Credit.", stk_queue, repay_stk_queue

    return "END Invalid option. Dial again.", stk_queue, repay_stk_queue


def _flow_create_credit(
    phone: str, parts: list[str], db, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]
) -> Tuple[str, list[int], list[tuple[int, float]]]:
    if len(parts) == 1:
        return (
            "CON Borrower phone\n"
            "2547... or 07... (spaces ok)\n"
            "0. Back"
        ), stk_queue, repay_stk_queue
    if len(parts) == 2:
        if parts[1] == "0":
            return _main_menu(), stk_queue, repay_stk_queue
        bn = normalize_phone(parts[1])
        if not validate_phone(bn):
            return "END Invalid no. Kenya mobile 07 or 2547.", stk_queue, repay_stk_queue
        return "CON Amount (KES)\n0. Back", stk_queue, repay_stk_queue
    if len(parts) == 3:
        if parts[2] == "0":
            return "CON Borrower phone (2547XXXXXXXX)\n0. Back", stk_queue, repay_stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue, repay_stk_queue
        borrower_norm = normalize_phone(borrower)
        if not validate_phone(borrower_norm):
            return "END Invalid no. Kenya mobile 07 or 2547.", stk_queue, repay_stk_queue
        mx = int(settings.max_interest_rate_percent)
        return (
            f"CON Int% max {mx}\n"
            "0=none 0. Back"
        ), stk_queue, repay_stk_queue
    if len(parts) == 4:
        if parts[3] == "0":
            return "CON Amount (KES)\n0. Back", stk_queue, repay_stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        ir = parse_interest_percent(parts[3])
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue, repay_stk_queue
        if ir is None:
            return "END Interest 0-100 or 0.", stk_queue, repay_stk_queue
        borrower_norm = normalize_phone(borrower)
        if not validate_phone(borrower_norm):
            return "END Invalid no. Kenya mobile 07 or 2547.", stk_queue, repay_stk_queue
        lo, hi = settings.min_repayment_period_days, settings.max_repayment_period_days
        return (
            f"CON Days {lo}-{hi}\n"
            "0. Back"
        ), stk_queue, repay_stk_queue
    if len(parts) == 5:
        if parts[4] == "0":
            mx = int(settings.max_interest_rate_percent)
            return (
                f"CON Int% max {mx}\n"
                "0=none 0. Back"
            ), stk_queue, repay_stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        ir = parse_interest_percent(parts[3])
        days = parse_repayment_period_days(
            parts[4],
            min_days=settings.min_repayment_period_days,
            max_days=settings.max_repayment_period_days,
        )
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue, repay_stk_queue
        if ir is None:
            return "END Interest 0-100 or 0.", stk_queue, repay_stk_queue
        if days is None:
            return "END Invalid days.", stk_queue, repay_stk_queue
        borrower_norm = normalize_phone(borrower)
        if not validate_phone(borrower_norm):
            return "END Invalid no. Kenya mobile 07 or 2547.", stk_queue, repay_stk_queue
        loan = create_loan(
            db,
            phone,
            borrower_norm,
            amount,
            interest_rate_percent=ir,
            repayment_period_days=days,
        )
        return ussd_loan_created_end_message(loan, consent_fee_kes=settings.consent_fee_kes), stk_queue, repay_stk_queue
    return "END Invalid input.", stk_queue, repay_stk_queue


def _flow_my_loans(phone: str, parts: list[str], db, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]) -> Tuple[str, list[int], list[tuple[int, float]]]:
    all_loans = list_active_loans_for_phone(db, phone)
    if not all_loans:
        return "END No active loans. Use option 1 or 4.", stk_queue, repay_stk_queue

    offset, tail = _parse_my_loans_prefix(parts)
    # Stale session: offset past end → show last page
    if offset >= len(all_loans):
        offset = max(0, ((len(all_loans) - 1) // MY_LOANS_PAGE_SIZE) * MY_LOANS_PAGE_SIZE)

    if not tail:
        return _render_my_loans_list(phone, all_loans, offset), stk_queue, repay_stk_queue

    if tail[0] == "0" and len(tail) == 1:
        return _main_menu(), stk_queue, repay_stk_queue

    # Deep back to main: …*0*0 (e.g. after Back twice)
    if len(parts) >= 4 and parts[-2] == "0" and parts[-1] == "0":
        return _main_menu(), stk_queue, repay_stk_queue

    if not tail[0].isdigit():
        return "END Invalid choice.", stk_queue, repay_stk_queue

    page = all_loans[offset : offset + MY_LOANS_PAGE_SIZE]
    n = len(page)
    sel = int(tail[0])
    more_key = n + 1 if offset + n < len(all_loans) else None

    if more_key is not None and sel == more_key:
        if len(tail) != 1:
            return "END Invalid.", stk_queue, repay_stk_queue
        nxt = offset + MY_LOANS_PAGE_SIZE
        if nxt >= len(all_loans):
            return _render_my_loans_list(phone, all_loans, offset), stk_queue, repay_stk_queue
        return _render_my_loans_list(phone, all_loans, nxt), stk_queue, repay_stk_queue

    if sel < 1 or sel > n:
        return "END Invalid loan number.", stk_queue, repay_stk_queue

    loan = all_loans[offset + sel - 1]
    rest = tail[1:]

    if not rest:
        return _loan_detail_con(phone, loan, sel), stk_queue, repay_stk_queue

    act = rest[0]
    if act in ("0", "9"):
        return _render_my_loans_list(phone, all_loans, offset), stk_queue, repay_stk_queue
    if act == "1":
        if len(rest) == 1:
            return _my_loan_action1(phone, loan, sel, db, stk_queue, repay_stk_queue)
        sub = rest[1]
        if sub == "0":
            return _loan_detail_con(phone, loan, sel), stk_queue, repay_stk_queue
        if sub == "1":
            return _repay_full_or_accept(phone, loan, stk_queue, repay_stk_queue)
        if sub == "2":
            if len(rest) >= 3:
                amount = parse_amount(rest[2])
                n = normalize_phone(phone)
                if loan.borrower_phone != n or loan.status != "confirmed" or loan.balance <= 0:
                    return "END Cannot repay.", stk_queue, repay_stk_queue
                if not _partial_repay_amount_allowed(loan, amount):
                    return "END Invalid amount.", stk_queue, repay_stk_queue
                return _queue_repay_stk(loan.id, amount, stk_queue, repay_stk_queue)
            return _partial_pay_con(loan), stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue

    return "END Invalid flow.", stk_queue, repay_stk_queue


def _requests_one_line(loan, idx: int) -> str:
    lm = mask_phone_for_display(loan.lender_phone)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    extra = f" +{ir:.0f}%" if ir > 0 else ""
    return f"{idx}. {lm} KES{loan.amount:.0f}{extra}"


def _render_requests_list(phone: str, all_incoming: list, offset: int) -> str:
    total = len(all_incoming)
    page = all_incoming[offset : offset + MY_LOANS_PAGE_SIZE]
    if not page:
        return "END No more pending offers."
    n = len(page)
    hi = offset + n
    lines = [f"CON Pending offers {offset + 1}-{hi}/{total}"]
    for i, loan in enumerate(page, start=1):
        lines.append(_requests_one_line(loan, i))
    if hi < total:
        lines.append(f"{n + 1}. More")
    lines.append("0 Main menu")
    return "\n".join(lines)


def _incoming_request_detail_con(phone: str, loan) -> str:
    lm = mask_phone_for_display(loan.lender_phone)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    pd = int(getattr(loan, "repayment_period_days", 0) or 0)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    lines = [
        "CON Offer",
        f"Lender {lm}",
        f"KES {loan.amount:.0f} @ {ir:.0f}% / {pd}d",
        f"Repay KES {tr:.0f} total",
        "1. Sign consent",
        "2. Decline",
        "0. Back",
    ]
    return "\n".join(lines)


def _flow_credit_requests(phone: str, parts: list[str], db, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]) -> Tuple[str, list[int], list[tuple[int, float]]]:
    all_incoming = list_pending_incoming_for_borrower(db, phone)
    if len(parts) == 1:
        if not all_incoming:
            return "END No pending offers.", stk_queue, repay_stk_queue
        return _render_requests_list(phone, all_incoming, 0), stk_queue, repay_stk_queue

    offset, tail = _parse_requests_prefix(parts)
    if offset >= len(all_incoming):
        offset = max(0, ((len(all_incoming) - 1) // MY_LOANS_PAGE_SIZE) * MY_LOANS_PAGE_SIZE)

    if not tail:
        return _render_requests_list(phone, all_incoming, offset), stk_queue, repay_stk_queue

    if tail[0] == "0" and len(tail) == 1:
        return _main_menu(), stk_queue, repay_stk_queue

    if len(parts) >= 4 and parts[-2] == "0" and parts[-1] == "0":
        return _main_menu(), stk_queue, repay_stk_queue

    if not tail[0].isdigit():
        return "END Invalid choice.", stk_queue, repay_stk_queue

    page = all_incoming[offset : offset + MY_LOANS_PAGE_SIZE]
    n = len(page)
    sel = int(tail[0])
    more_key = n + 1 if offset + n < len(all_incoming) else None

    if more_key is not None and sel == more_key:
        if len(tail) != 1:
            return "END Invalid.", stk_queue, repay_stk_queue
        nxt = offset + MY_LOANS_PAGE_SIZE
        if nxt >= len(all_incoming):
            return _render_requests_list(phone, all_incoming, offset), stk_queue, repay_stk_queue
        return _render_requests_list(phone, all_incoming, nxt), stk_queue, repay_stk_queue

    if sel < 1 or sel > n:
        return "END Invalid offer.", stk_queue, repay_stk_queue

    loan = all_incoming[offset + sel - 1]
    rest = tail[1:]

    if not rest:
        return _incoming_request_detail_con(phone, loan), stk_queue, repay_stk_queue

    act = rest[0]
    if act in ("0", "9"):
        return _render_requests_list(phone, all_incoming, offset), stk_queue, repay_stk_queue
    if act == "1":
        if len(rest) == 1:
            stk_queue.append(loan.id)
            return (
                "END M-Pesa prompt sent. Enter PIN to sign consent."
            ), stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue
    if act == "2":
        if len(rest) == 1:
            ok = reject_loan_by_borrower(db, loan.id, phone)
            if not ok:
                return "END Offer no longer available.", stk_queue, repay_stk_queue
            return "END Offer declined.", stk_queue, repay_stk_queue
    return "END Invalid flow.", stk_queue, repay_stk_queue


def _loan_detail_con(phone: str, loan, idx: int) -> str:
    n = normalize_phone(phone)
    headline = _role_label(loan, phone)
    lines = [
        f"CON {headline}",
        f"Principal KES {loan.amount:.2f} | Bal KES {loan.balance:.2f}",
    ]
    if loan.status in ("confirmed", "repaid"):
        ap = float(getattr(loan, "amount_repaid", 0) or 0)
        lines.append(f"Paid KES {ap:.2f}")
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    if ir > 0:
        tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
        lines.append(f"Total to repay KES {tr:.2f} ({ir:.0f}% on principal)")
    lines.append(_detail_status_line(loan, phone))
    if loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        lines.append("1. Repay")
    lines.append("0. Back")
    return "\n".join(lines)


def _my_loan_action1(phone: str, loan, idx: int, db, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]) -> Tuple[str, list[int], list[tuple[int, float]]]:
    n = normalize_phone(phone)
    if loan.borrower_phone == n and loan.status == "pending":
        return (
            "END Open menu 4 Requests to review and sign consent."
        ), stk_queue, repay_stk_queue
    if loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        return (
            "CON Repay\n"
            f"Balance KES {loan.balance:.2f}\n"
            "1. Pay full\n"
            "2. Pay partial\n"
            "0. Back"
        ), stk_queue, repay_stk_queue
    return "END Nothing to do here.", stk_queue, repay_stk_queue


def _repay_full_or_accept(phone: str, loan, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]) -> Tuple[str, list[int], list[tuple[int, float]]]:
    if loan.borrower_phone != normalize_phone(phone) or loan.status != "confirmed" or loan.balance <= 0:
        return "END Cannot repay.", stk_queue, repay_stk_queue
    return _queue_repay_stk(loan.id, loan.balance, stk_queue, repay_stk_queue)


def _flow_repay(phone: str, parts: list[str], db, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]) -> Tuple[str, list[int], list[tuple[int, float]]]:
    repayable = list_repayable_loans_for_borrower(db, phone)[:MAX_LOANS_SHOWN]

    if len(parts) == 1:
        if not repayable:
            return "END No loans to repay (menu 4 Requests first).", stk_queue, repay_stk_queue
        lines = ["CON Repay | pick loan"]
        for i, loan in enumerate(repayable, start=1):
            lines.append(f"{i}. Owe KES {loan.balance:.0f}")
        lines.append("0 Main menu")
        return "\n".join(lines), stk_queue, repay_stk_queue

    if len(parts) == 2:
        sel = parts[1]
        if sel == "0":
            return _main_menu(), stk_queue, repay_stk_queue
        if not sel.isdigit():
            return "END Invalid.", stk_queue, repay_stk_queue
        idx = int(sel)
        loan = _loan_by_list_index(repayable, idx)
        if not loan:
            return "END Invalid loan.", stk_queue, repay_stk_queue
        return (
            "CON Repay\n"
            f"Balance KES {loan.balance:.2f}\n"
            "1. Pay full\n"
            "2. Pay partial\n"
            "0. Back"
        ), stk_queue, repay_stk_queue

    # Same as My loans: 3*idx*0 then 0 -> 3*idx*0*0 for main menu.
    if len(parts) == 4 and parts[2] == "0" and parts[3] == "0":
        return _main_menu(), stk_queue, repay_stk_queue

    if len(parts) == 3:
        idx = int(parts[1]) if parts[1].isdigit() else -1
        loan = _loan_by_list_index(repayable, idx)
        if not loan:
            return "END Invalid loan.", stk_queue, repay_stk_queue
        sub = parts[2]
        if sub == "0":
            return _flow_repay(phone, ["3"], db, stk_queue, repay_stk_queue)
        if sub == "1":
            return _queue_repay_stk(loan.id, loan.balance, stk_queue, repay_stk_queue)
        if sub == "2":
            return _partial_pay_con(loan), stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue

    if len(parts) == 4:
        idx = int(parts[1]) if parts[1].isdigit() else -1
        loan = _loan_by_list_index(repayable, idx)
        if not loan or parts[2] != "2":
            return "END Invalid.", stk_queue, repay_stk_queue
        amount = parse_amount(parts[3])
        if not _partial_repay_amount_allowed(loan, amount):
            return "END Invalid amount.", stk_queue, repay_stk_queue
        return _queue_repay_stk(loan.id, amount, stk_queue, repay_stk_queue)

    return "END Invalid flow.", stk_queue, repay_stk_queue
