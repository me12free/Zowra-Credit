"""Phone normalize/validate (2547XXXXXXXX or 25411XXXXXXX)."""

import pytest

from app.utils.validators import format_phone_ke_local, normalize_phone, validate_phone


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
        ("0114077400", "254114077400"),
        ("+254 114 077 400", "254114077400"),
        ("+254114077400", "254114077400"),
        ("254114077400", "254114077400"),
    ],
)
def test_normalize_phone_accepted_formats(raw, expected):
    assert normalize_phone(raw) == expected
    assert validate_phone(raw) is True


def test_format_phone_ke_local_011_prefix():
    assert format_phone_ke_local("254114077400") == "0114077400"
    assert format_phone_ke_local("0114077400") == "0114077400"


def test_validate_rejects_wrong_trunk_not_07_or_11():
    assert validate_phone("0123456789") is False
    assert validate_phone("254123456789") is False


def test_validate_rejects_short_or_garbage():
    assert validate_phone("") is False
    assert validate_phone("123") is False
