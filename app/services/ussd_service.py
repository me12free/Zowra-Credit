import logging
from datetime import timedelta
from typing import Tuple

from app.config import settings
from app.services.loan_service import (
    create_loan,
    list_active_loans_as_borrower,
    list_active_loans_as_lender,
    list_pending_incoming_for_borrower,
    list_repayable_loans_for_borrower,
    min_partial_repayment_kes,
    reject_loan_by_borrower,
)
from app.utils.validators import (
    format_phone_ke_local,
    normalize_phone,
    parse_amount,
    parse_interest_percent,
    parse_repayment_period_days,
    validate_phone,
)

logger = logging.getLogger(__name__)

# Africa's Talking USSD body is often limited (~182 chars); keep menus short.
MY_LOANS_PAGE_SIZE = 3
_CREATE_LOAN_ENTER_BORROWER = (
    "CON Give a Loan\n"
    "Enter Borrower Phone Number:\n"
    "0. Back"
)
# Repay shortcut menu: same page size; use "More" if extended later.
MAX_LOANS_SHOWN = MY_LOANS_PAGE_SIZE


def _loan_due_date_display(loan, *, as_lender: bool) -> str:
    """Maturity from DB, or pending copy, or confirmed_at + period if maturity missing."""
    md = getattr(loan, "maturity_date", None)
    if md is not None and hasattr(md, "strftime"):
        return md.strftime("%d/%m/%Y")
    st = getattr(loan, "status", None) or ""
    if st == "pending":
        return "After borrower accepts" if as_lender else "After you consent"
    if st == "confirmed":
        ca = getattr(loan, "confirmed_at", None)
        pd_days = int(getattr(loan, "repayment_period_days", 0) or 0)
        if ca is not None and pd_days > 0:
            due = ca + timedelta(days=pd_days)
            if hasattr(due, "strftime"):
                return due.strftime("%d/%m/%Y")
    return "—"


def _confirm_loan_offer_con(borrower_norm: str, amount: float, ir: float, days: int) -> str:
    to = format_phone_ke_local(borrower_norm)
    return (
        "CON Confirm Loan Offer\n"
        f"To: {to}\n"
        f"Amount: KES {amount:.0f}\n"
        f"Interest: {ir:.0f}%\n"
        f"Repay in {days} days\n"
        "1. Send Offer\n"
        "2. Cancel\n"
        "0. Back"
    )


def _my_loans_submenu_con() -> str:
    return (
        "CON My Loans\n"
        "1. Loans I Gave\n"
        "2. Loans I Owe\n"
        "0. Back"
    )


def _total_gave(loans: list) -> float:
    t = 0.0
    for ln in loans:
        if ln.status == "pending":
            t += float(ln.amount)
        else:
            t += float(ln.balance or 0)
    return t


def _total_owe(loans: list) -> float:
    t = 0.0
    for ln in loans:
        if ln.status == "pending":
            t += float(getattr(ln, "total_repayable", ln.amount) or ln.amount)
        else:
            t += float(ln.balance or 0)
    return t


def _list_line_gave_owe(loan, idx: int, as_lender: bool) -> str:
    other = loan.borrower_phone if as_lender else loan.lender_phone
    p = format_phone_ke_local(other)
    if as_lender:
        show = float(loan.amount) if loan.status == "pending" else float(loan.balance or 0)
    else:
        show = (
            float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
            if loan.status == "pending"
            else float(loan.balance or 0)
        )
    line = f"{idx}. {p} - KES {show:.0f}"
    if loan.status == "pending":
        line += " (pending)"
    return line


def _render_my_loans_mode_list(
    phone: str, loans: list, offset: int, *, as_lender: bool, title: str
) -> str:
    total = _total_gave(loans) if as_lender else _total_owe(loans)
    page = loans[offset : offset + MY_LOANS_PAGE_SIZE]
    if not page:
        return "END No more loans."
    n = len(page)
    hi = offset + n
    lines = [f"CON {title}", f"Total: KES {total:.0f}"]
    for i, loan in enumerate(page, start=1):
        lines.append(_list_line_gave_owe(loan, i, as_lender))
    if hi < len(loans):
        lines.append(f"{n + 1}. More")
    lines.append("0. Back")
    return "\n".join(lines)


def _loan_detail_con_v2(phone: str, loan, as_lender: bool) -> str:
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    principal = float(loan.amount or 0)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    paid = float(getattr(loan, "amount_repaid", 0) or 0)
    bal = float(loan.balance or 0)
    st = getattr(loan, "status", "")
    due = _loan_due_date_display(loan, as_lender=as_lender)
    # Pending loans keep balance=0 until borrower accepts; show full obligation as remaining.
    remaining = tr if st == "pending" else bal
    if as_lender:
        lines = [
            "CON Loan Details",
            f"Borrower: {format_phone_ke_local(loan.borrower_phone)}",
            f"Principal: KES {principal:.0f}",
            f"Interest: {ir:.0f}%",
            f"Total due: KES {tr:.0f}",
            f"Paid: KES {paid:.0f}",
            f"Remaining: KES {remaining:.0f}",
            f"Due date: {due}",
        ]
    else:
        lines = [
            "CON Loan Details",
            f"Lender: {format_phone_ke_local(loan.lender_phone)}",
            f"Principal: KES {principal:.0f}",
            f"Interest: {ir:.0f}%",
            f"Total due: KES {tr:.0f}",
            f"Paid: KES {paid:.0f}",
            f"Remaining: KES {remaining:.0f}",
            f"Due date: {due}",
        ]
    if st == "pending":
        lines.insert(2, "Status: Awaiting borrower" if as_lender else "Status: Awaiting consent")
    n = normalize_phone(phone)
    if loan.borrower_phone == n and loan.status == "confirmed" and bal > 0:
        lines.append("1. Repay")
    lines.append("0. Back")
    return "\n".join(lines)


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


def _parse_my_loans_mode(parts: list[str]) -> tuple[str | None, int, list[str]]:
    """After 2*1|2: mode gave|owe, page offset (via 4), tail."""
    if not parts or parts[0] != "2" or len(parts) < 2:
        return None, 0, parts
    sub = parts[1]
    if sub == "0":
        return "back_main", 0, []
    if sub not in ("1", "2"):
        return None, 0, parts[1:]
    i = 2
    offset = 0
    while i < len(parts) and parts[i] == "4":
        offset += MY_LOANS_PAGE_SIZE
        i += 1
    mode = "gave" if sub == "1" else "owe"
    return mode, offset, parts[i:]


def _partial_pay_con(loan) -> str:
    m = min_partial_repayment_kes(loan)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    return (
        "CON Partial Payment\n"
        f"Total Loan: KES {tr:.0f}\n"
        f"Minimum: KES {m:.0f}\n"
        "Enter Amount:"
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
        f"KES {amount:.0f} — confirm on your phone."
    ), stk_queue, repay_stk_queue


def _main_menu() -> str:
    return (
        "CON Zowra Credit Menu\n"
        "1. Give a Loan\n"
        "2. My Loans\n"
        "3. Repay\n"
        "4. Loan Requests\n"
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
        return _CREATE_LOAN_ENTER_BORROWER, stk_queue, repay_stk_queue
    if len(parts) == 2:
        if parts[1] == "0":
            return _main_menu(), stk_queue, repay_stk_queue
        bn = normalize_phone(parts[1])
        if not validate_phone(bn):
            return "END Invalid phone number.", stk_queue, repay_stk_queue
        return "CON Amount (KES):\n0. Back", stk_queue, repay_stk_queue
    if len(parts) == 3:
        if parts[2] == "0":
            return _CREATE_LOAN_ENTER_BORROWER, stk_queue, repay_stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue, repay_stk_queue
        borrower_norm = normalize_phone(borrower)
        if not validate_phone(borrower_norm):
            return "END Invalid phone number.", stk_queue, repay_stk_queue
        mx = int(settings.max_interest_rate_percent)
        return (
            f"CON Interest Rate (%)\n"
            f"max {mx} 0=none\n"
            "0. Back"
        ), stk_queue, repay_stk_queue
    if len(parts) == 4:
        if parts[3] == "0":
            return "CON Amount (KES):\n0. Back", stk_queue, repay_stk_queue
        borrower = parts[1]
        amount = parse_amount(parts[2])
        ir = parse_interest_percent(parts[3])
        if amount is None or amount <= 0:
            return "END Invalid amount.", stk_queue, repay_stk_queue
        if ir is None:
            return "END Interest 0-100 or 0.", stk_queue, repay_stk_queue
        borrower_norm = normalize_phone(borrower)
        if not validate_phone(borrower_norm):
            return "END Invalid phone number.", stk_queue, repay_stk_queue
        lo, hi = settings.min_repayment_period_days, settings.max_repayment_period_days
        return (
            f"CON Repayment Period (Days)\n"
            f"{lo}-{hi}\n"
            "0. Back"
        ), stk_queue, repay_stk_queue
    if len(parts) == 5:
        if parts[4] == "0":
            mx = int(settings.max_interest_rate_percent)
            return (
                f"CON Interest Rate (%)\n"
                f"max {mx} 0=none\n"
                "0. Back"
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
            return "END Invalid phone number.", stk_queue, repay_stk_queue
        return _confirm_loan_offer_con(borrower_norm, amount, ir, days), stk_queue, repay_stk_queue
    if len(parts) == 6:
        borrower = parts[1]
        amount = parse_amount(parts[2])
        ir = parse_interest_percent(parts[3])
        days = parse_repayment_period_days(
            parts[4],
            min_days=settings.min_repayment_period_days,
            max_days=settings.max_repayment_period_days,
        )
        borrower_norm = normalize_phone(borrower)
        act = parts[5]
        if act == "0":
            if amount is None or ir is None or days is None:
                return "END Invalid input.", stk_queue, repay_stk_queue
            lo, hi = settings.min_repayment_period_days, settings.max_repayment_period_days
            return (
                f"CON Repayment Period (Days)\n"
                f"{lo}-{hi}\n"
                "0. Back"
            ), stk_queue, repay_stk_queue
        if amount is None or amount <= 0 or ir is None or days is None:
            return "END Invalid input.", stk_queue, repay_stk_queue
        if not validate_phone(borrower_norm):
            return "END Invalid phone number.", stk_queue, repay_stk_queue
        if act == "2":
            return "END Cancelled.", stk_queue, repay_stk_queue
        if act == "1":
            create_loan(
                db,
                phone,
                borrower_norm,
                amount,
                interest_rate_percent=ir,
                repayment_period_days=days,
            )
            return "END Loan offer sent successfully.", stk_queue, repay_stk_queue
        return "END Invalid input.", stk_queue, repay_stk_queue
    return "END Invalid input.", stk_queue, repay_stk_queue


def _flow_my_loans(phone: str, parts: list[str], db, stk_queue: list[int], repay_stk_queue: list[tuple[int, float]]) -> Tuple[str, list[int], list[tuple[int, float]]]:
    if len(parts) == 1:
        return _my_loans_submenu_con(), stk_queue, repay_stk_queue

    if len(parts) == 2:
        if parts[1] == "0":
            return _main_menu(), stk_queue, repay_stk_queue
        if parts[1] == "1":
            loans = list_active_loans_as_lender(db, phone)
            if not loans:
                return "END No loans you gave yet.", stk_queue, repay_stk_queue
            return (
                _render_my_loans_mode_list(phone, loans, 0, as_lender=True, title="Loans I Gave"),
                stk_queue,
                repay_stk_queue,
            )
        if parts[1] == "2":
            loans = list_active_loans_as_borrower(db, phone)
            if not loans:
                return "END No loans you owe yet.", stk_queue, repay_stk_queue
            return (
                _render_my_loans_mode_list(phone, loans, 0, as_lender=False, title="Loans I Owe"),
                stk_queue,
                repay_stk_queue,
            )
        return "END Invalid.", stk_queue, repay_stk_queue

    mode, offset, tail = _parse_my_loans_mode(parts)
    if mode == "back_main":
        return _main_menu(), stk_queue, repay_stk_queue
    if mode not in ("gave", "owe"):
        return "END Invalid.", stk_queue, repay_stk_queue

    as_lender = mode == "gave"
    loans = list_active_loans_as_lender(db, phone) if as_lender else list_active_loans_as_borrower(db, phone)
    title = "Loans I Gave" if as_lender else "Loans I Owe"

    if not loans:
        return "END No loans in this list.", stk_queue, repay_stk_queue

    if offset >= len(loans):
        offset = max(0, ((len(loans) - 1) // MY_LOANS_PAGE_SIZE) * MY_LOANS_PAGE_SIZE)

    if not tail:
        return _render_my_loans_mode_list(phone, loans, offset, as_lender=as_lender, title=title), stk_queue, repay_stk_queue

    if tail[0] == "0" and len(tail) == 1:
        return _my_loans_submenu_con(), stk_queue, repay_stk_queue

    if len(parts) >= 5 and parts[-2] == "0" and parts[-1] == "0":
        return _main_menu(), stk_queue, repay_stk_queue

    if not tail[0].isdigit():
        return "END Invalid choice.", stk_queue, repay_stk_queue

    page = loans[offset : offset + MY_LOANS_PAGE_SIZE]
    n = len(page)
    sel = int(tail[0])
    more_key = n + 1 if offset + n < len(loans) else None

    if more_key is not None and sel == more_key:
        if len(tail) != 1:
            return "END Invalid.", stk_queue, repay_stk_queue
        nxt = offset + MY_LOANS_PAGE_SIZE
        if nxt >= len(loans):
            return (
                _render_my_loans_mode_list(phone, loans, offset, as_lender=as_lender, title=title),
                stk_queue,
                repay_stk_queue,
            )
        return (
            _render_my_loans_mode_list(phone, loans, nxt, as_lender=as_lender, title=title),
            stk_queue,
            repay_stk_queue,
        )

    if sel < 1 or sel > n:
        return "END Invalid loan number.", stk_queue, repay_stk_queue

    loan = page[sel - 1]
    rest = tail[1:]

    if not rest:
        return _loan_detail_con_v2(phone, loan, as_lender), stk_queue, repay_stk_queue

    act = rest[0]
    if act in ("0", "9"):
        return (
            _render_my_loans_mode_list(phone, loans, offset, as_lender=as_lender, title=title),
            stk_queue,
            repay_stk_queue,
        )
    if act == "1":
        if len(rest) == 1:
            return _my_loan_action1(phone, loan, 0, db, stk_queue, repay_stk_queue, as_lender=as_lender)
        sub = rest[1]
        if sub == "0":
            return _loan_detail_con_v2(phone, loan, as_lender), stk_queue, repay_stk_queue
        if sub == "1":
            return _repay_full_or_accept(phone, loan, stk_queue, repay_stk_queue)
        if sub == "2":
            if len(rest) >= 3:
                amount = parse_amount(rest[2])
                nph = normalize_phone(phone)
                if loan.borrower_phone != nph or loan.status != "confirmed" or loan.balance <= 0:
                    return "END Cannot repay.", stk_queue, repay_stk_queue
                if not _partial_repay_amount_allowed(loan, amount):
                    return "END Invalid amount.", stk_queue, repay_stk_queue
                return _queue_repay_stk(loan.id, amount, stk_queue, repay_stk_queue)
            return _partial_pay_con(loan), stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue

    return "END Invalid flow.", stk_queue, repay_stk_queue


def _requests_one_line(loan, idx: int) -> str:
    lm = format_phone_ke_local(loan.lender_phone)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    return f"{idx}. {lm} - KES {tr:.0f}"


def _render_requests_list(phone: str, all_incoming: list, offset: int) -> str:
    total = len(all_incoming)
    page = all_incoming[offset : offset + MY_LOANS_PAGE_SIZE]
    if not page:
        return "END No more pending offers."
    n = len(page)
    hi = offset + n
    lines = [f"CON My Loan Requests {offset + 1}-{hi}/{total}"]
    for i, loan in enumerate(page, start=1):
        lines.append(_requests_one_line(loan, i))
    if hi < total:
        lines.append(f"{n + 1}. More")
    lines.append("0. Back")
    return "\n".join(lines)


def _incoming_request_detail_con(phone: str, loan) -> str:
    lm = format_phone_ke_local(loan.lender_phone)
    ir = float(getattr(loan, "interest_rate_percent", 0) or 0)
    pd = int(getattr(loan, "repayment_period_days", 0) or 0)
    tr = float(getattr(loan, "total_repayable", loan.amount) or loan.amount)
    lines = [
        "CON Loan Offer Details",
        f"From: {lm}",
        f"Amount: KES {loan.amount:.0f}",
        f"Interest: {ir:.0f}%",
        f"Repay in: {pd} days",
        "1. Accept Offer",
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
        fee = int(round(float(settings.consent_fee_kes)))
        if len(rest) == 1:
            # Offer detail already shows amount, interest, repay period; go to consent STK.
            return (
                "CON Seal the offer\n"
                "with your lender.\n"
                f"A one-time consent fee of\n"
                f"KES {fee} will be charged from your\n"
                "M-Pesa.\n"
                "1. Continue\n"
                "2. Cancel\n"
                "0. Back"
            ), stk_queue, repay_stk_queue
        if len(rest) == 2 and rest[1] == "0":
            return _incoming_request_detail_con(phone, loan), stk_queue, repay_stk_queue
        if len(rest) == 2 and rest[1] == "1":
            stk_queue.append(loan.id)
            return "END M-Pesa prompt sent. Enter PIN.", stk_queue, repay_stk_queue
        if len(rest) == 2 and rest[1] == "2":
            return "END Cancelled.", stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue
    if act == "2":
        if len(rest) == 1:
            return (
                "CON Decline this offer?\n"
                "1. Yes\n"
                "2. No\n"
                "0. Back"
            ), stk_queue, repay_stk_queue
        if len(rest) == 2 and rest[1] == "0":
            return _incoming_request_detail_con(phone, loan), stk_queue, repay_stk_queue
        if len(rest) == 2 and rest[1] == "1":
            ok = reject_loan_by_borrower(db, loan.id, phone)
            if not ok:
                return "END Offer no longer available.", stk_queue, repay_stk_queue
            return "END Offer declined.", stk_queue, repay_stk_queue
        if len(rest) == 2 and rest[1] == "2":
            return _incoming_request_detail_con(phone, loan), stk_queue, repay_stk_queue
    return "END Invalid flow.", stk_queue, repay_stk_queue


def _my_loan_action1(
    phone: str,
    loan,
    idx: int,
    db,
    stk_queue: list[int],
    repay_stk_queue: list[tuple[int, float]],
    *,
    as_lender: bool,
) -> Tuple[str, list[int], list[tuple[int, float]]]:
    n = normalize_phone(phone)
    if loan.borrower_phone == n and loan.status == "pending":
        return (
            "END Open menu 4 Loan Requests to accept."
        ), stk_queue, repay_stk_queue
    if loan.borrower_phone == n and loan.status == "confirmed" and loan.balance > 0:
        return (
            "CON Repay a Loan\n"
            f"Balance: KES {loan.balance:.0f}\n"
            "1. Pay Full Amount\n"
            "2. Pay Part of Amount\n"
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
            if list_pending_incoming_for_borrower(db, phone):
                return (
                    "END No repayments yet. Finish accepting "
                    "in 4 Loan Requests (consent fee), "
                    "then use Repay."
                ), stk_queue, repay_stk_queue
            return "END No loans to repay.", stk_queue, repay_stk_queue
        lines = ["CON Repay a Loan", "Select Loan:"]
        for i, loan in enumerate(repayable, start=1):
            lp = format_phone_ke_local(loan.lender_phone)
            lines.append(f"{i}. {lp} - KES {loan.balance:.0f}")
        lines.append("0. Back")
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
            "CON Repay a Loan\n"
            f"Balance: KES {loan.balance:.0f}\n"
            "1. Pay Full Amount\n"
            "2. Pay Part of Amount\n"
            "0. Back"
        ), stk_queue, repay_stk_queue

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
            return (
                "CON Confirm full payment\n"
                f"of KES {loan.balance:.0f}\n"
                "1. Confirm\n"
                "2. Cancel\n"
                "0. Back"
            ), stk_queue, repay_stk_queue
        if sub == "2":
            return _partial_pay_con(loan), stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue

    if len(parts) == 4:
        idx = int(parts[1]) if parts[1].isdigit() else -1
        loan = _loan_by_list_index(repayable, idx)
        if not loan:
            return "END Invalid loan.", stk_queue, repay_stk_queue
        if parts[2] == "1":
            if parts[3] == "0":
                return _flow_repay(phone, ["3", parts[1]], db, stk_queue, repay_stk_queue)
            if parts[3] == "1":
                return _queue_repay_stk(loan.id, loan.balance, stk_queue, repay_stk_queue)
            if parts[3] == "2":
                return "END Cancelled.", stk_queue, repay_stk_queue
        if parts[2] == "2":
            amount = parse_amount(parts[3])
            if not _partial_repay_amount_allowed(loan, amount):
                return "END Invalid amount.", stk_queue, repay_stk_queue
            return (
                "CON Confirm payment\n"
                f"KES {amount:.0f}\n"
                "1. Confirm\n"
                "2. Cancel\n"
                "0. Back"
            ), stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue

    if len(parts) == 5:
        idx = int(parts[1]) if parts[1].isdigit() else -1
        loan = _loan_by_list_index(repayable, idx)
        if not loan or parts[2] != "2":
            return "END Invalid.", stk_queue, repay_stk_queue
        amount = parse_amount(parts[3])
        if not _partial_repay_amount_allowed(loan, amount):
            return "END Invalid amount.", stk_queue, repay_stk_queue
        act = parts[4]
        if act == "0":
            return _partial_pay_con(loan), stk_queue, repay_stk_queue
        if act == "1":
            return _queue_repay_stk(loan.id, amount, stk_queue, repay_stk_queue)
        if act == "2":
            return "END Cancelled.", stk_queue, repay_stk_queue
        return "END Invalid.", stk_queue, repay_stk_queue

    return "END Invalid flow.", stk_queue, repay_stk_queue
