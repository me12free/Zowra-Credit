"""Phone normalize/validate (Kenya mobile 2547XXXXXXXX)."""

import pytest

from app.utils.validators import normalize_phone, validate_phone


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("254712345678", "254712345678"),
        ("+254712345678", "254712345678"),
        ("+254 712 345 678", "254712345678"),
        ("254 712 345 678", "254712345678"),
        ("0712345678", "254712345678"),
        ("07 123 456 78", "254712345678"),
        ("712345678", "254712345678"),
    ],
)
def test_normalize_phone_accepted_formats(raw, expected):
    assert normalize_phone(raw) == expected
    assert validate_phone(raw) is True


def test_validate_rejects_01_mobile_prefix():
    """Kenya GSM mobile uses 07… after 0; 01… is not a valid mobile MSISDN here."""
    assert validate_phone("0112345678") is False
    assert validate_phone("254112345678") is False


def test_validate_rejects_short_or_garbage():
    assert validate_phone("") is False
    assert validate_phone("123") is False
