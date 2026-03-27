import re
from typing import Optional

KENYA_PHONE_PATTERN = re.compile(r"^(?:254|0)?7\d{8}$")


def normalize_phone(phone: str) -> str:
    stripped = str(phone).strip().replace("+", "")
    if stripped.startswith("0") and len(stripped) == 10:
        return "254" + stripped[1:]
    if stripped.startswith("7") and len(stripped) == 9:
        return "254" + stripped
    return stripped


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


def parse_zowra_acceptance_reference(account_ref: str) -> Optional[int]:
    """STK/C2B account ref ZOWRA-{id} — borrower acceptance of proposed loan (KES 1)."""
    if not account_ref:
        return None
    cleaned = account_ref.strip().upper()
    match = re.fullmatch(r"ZOWRA-(\d+)", cleaned)
    if not match:
        return None
    return int(match.group(1))
