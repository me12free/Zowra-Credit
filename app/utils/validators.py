import re
from typing import Optional

KENYA_PHONE_PATTERN = re.compile(r"^(?:254|0)?7\d{8}$")


def normalize_phone(phone: str) -> str:
    """Normalize to 2547XXXXXXXX (12 digits). Strips spaces/dashes/+ from pasted numbers."""
    if phone is None:
        return ""
    s = str(phone).strip()
    s = re.sub(r"[\s\-\(\)\u00a0]", "", s)
    if s.startswith("+"):
        s = s[1:]
    if not s:
        return ""
    if s.isdigit():
        if len(s) == 12 and s.startswith("254"):
            return s
        if len(s) == 10 and s.startswith("0"):
            return "254" + s[1:]
        if len(s) == 9 and s.startswith("7"):
            return "254" + s
    return s


def validate_phone(phone: str) -> bool:
    normalized = normalize_phone(phone)
    return bool(re.fullmatch(r"2547\d{8}", normalized))


def parse_amount(value) -> Optional[float]:
    try:
        parsed = float(str(value).strip())
    except (ValueError, TypeError):
        return None
    if parsed <= 0:
        return None
    return round(parsed, 2)


def parse_account_reference(account_ref: str) -> Optional[int]:
    # Supports references like LOAN-4 or LOAN4
    if not account_ref:
        return None
    cleaned = account_ref.strip().upper()
    match = re.fullmatch(r"LOAN-?(\d+)", cleaned)
    if not match:
        return None
    return int(match.group(1))


def parse_interest_percent(value) -> Optional[float]:
    """Flat interest % on principal (0–100). None if invalid. Allows 0."""
    if value is None:
        return 0.0
    if isinstance(value, str) and not value.strip():
        return 0.0
    try:
        parsed = float(str(value).strip())
    except (ValueError, TypeError):
        return None
    if parsed < 0 or parsed > 100:
        return None
    return round(parsed, 2)


def parse_repayment_period_days(value, *, min_days: int, max_days: int) -> Optional[int]:
    """Whole days between min_days and max_days inclusive."""
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        d = int(float(str(value).strip()))
    except (ValueError, TypeError):
        return None
    if d < min_days or d > max_days:
        return None
    return d


def parse_zowra_acceptance_reference(account_ref: str) -> Optional[int]:
    """STK/C2B account ref ZOWRA-{id} — borrower acceptance of proposed loan (KES 1)."""
    if not account_ref:
        return None
    cleaned = account_ref.strip().upper()
    match = re.fullmatch(r"ZOWRA-(\d+)", cleaned)
    if not match:
        return None
    return int(match.group(1))
