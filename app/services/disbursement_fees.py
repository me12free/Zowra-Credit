"""Configurable disbursement fee bands (KES) and net payout rules."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger(__name__)

_DEFAULT_BANDS_JSON = (
    '[{"min_kes":1,"max_kes":100,"fee_kes":5},'
    '{"min_kes":101,"max_kes":500,"fee_kes":15},'
    '{"min_kes":501,"max_kes":999999999,"fee_kes":25}]'
)


@dataclass(frozen=True)
class FeeBand:
    min_kes: int
    max_kes: int
    fee_kes: int


def parse_fee_bands_json(raw: str) -> list[FeeBand]:
    if not raw or not raw.strip():
        raw = _DEFAULT_BANDS_JSON
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error("DISBURSEMENT_FEE_BANDS_JSON invalid JSON: %s", e)
        data = json.loads(_DEFAULT_BANDS_JSON)
    bands: list[FeeBand] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        bands.append(
            FeeBand(
                min_kes=int(row["min_kes"]),
                max_kes=int(row["max_kes"]),
                fee_kes=int(row["fee_kes"]),
            )
        )
    bands.sort(key=lambda b: b.min_kes)
    return bands


def disbursement_fee_for_amount(gross_kes: float, bands: Optional[list[FeeBand]] = None) -> int:
    """Fee in whole KES for a gross repayment amount. Raises ValueError if no band matches."""
    g = int(round(float(gross_kes)))
    if g <= 0:
        raise ValueError("gross amount must be positive")
    if bands is None:
        bands = parse_fee_bands_json(settings.disbursement_fee_bands_json)
    for b in bands:
        if b.min_kes <= g <= b.max_kes:
            return b.fee_kes
    raise ValueError(f"no fee band for gross_kes={g}")


def net_and_skip_reason(gross_kes: float, fee_kes: int, min_disbursement_kes: int) -> tuple[int, Optional[str]]:
    """
    Returns (net_amount, skip_reason).
    skip_reason is set when we must not run B2C (ledger repayment still valid).
    """
    net = int(round(float(gross_kes))) - int(fee_kes)
    if net <= 0:
        return net, "net_non_positive"
    if net < int(min_disbursement_kes):
        return net, "below_minimum_disbursement"
    return net, None
