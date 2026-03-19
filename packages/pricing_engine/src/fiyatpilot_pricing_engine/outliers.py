from __future__ import annotations

import math
from decimal import Decimal
from statistics import median as _py_median
from typing import Iterable


def percentile(sorted_values: list[Decimal], percentile_value: float) -> Decimal:
    """
    Deterministic percentile for small lists.
    percentile_value in [0, 100].
    """
    if not sorted_values:
        raise ValueError("Cannot compute percentile of empty list")
    if percentile_value <= 0:
        return sorted_values[0]
    if percentile_value >= 100:
        return sorted_values[-1]

    k = (len(sorted_values) - 1) * (percentile_value / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_values[int(k)]
    d0 = sorted_values[int(f)]
    d1 = sorted_values[int(c)]
    return d0 + (d1 - d0) * Decimal(str(k - f))


def filter_prices_iqr_trim(
    prices: list[Decimal],
    *,
    min_allowed_price: Decimal,
    iqr_multiplier: float,
    trim_percent: float,
) -> tuple[list[Decimal], dict[str, object]]:
    """
    Median + IQR filter, then trimmed clipping.

    Steps:
    - Sort prices, compute Q1/Q3 and IQR
    - Keep values within [Q1 - iqr_multiplier*IQR, Q3 + iqr_multiplier*IQR]
    - After IQR filtering, trim bottom/top `trim_percent` (if enough points remain)
    """
    valid = [p for p in prices if p is not None and p >= min_allowed_price]
    if not valid:
        raise ValueError("No valid prices after minimum threshold")

    sorted_values = sorted(valid)
    p50 = _py_median(sorted_values)

    q1 = percentile(sorted_values, 25)
    q3 = percentile(sorted_values, 75)
    iqr = q3 - q1

    lower = q1 - (Decimal(str(iqr_multiplier)) * iqr)
    upper = q3 + (Decimal(str(iqr_multiplier)) * iqr)

    iqr_filtered = [p for p in sorted_values if p >= lower and p <= upper]
    removed_iqr = len(sorted_values) - len(iqr_filtered)

    n = len(iqr_filtered)
    trim_n = int(math.floor(n * trim_percent))
    if trim_n > 0 and n - 2 * trim_n >= 1:
        trimmed = iqr_filtered[trim_n : n - trim_n]
    else:
        trimmed = iqr_filtered

    removed_trim = len(iqr_filtered) - len(trimmed)

    meta = {
        "median": p50,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "iqr_bounds": {"lower": lower, "upper": upper},
        "removed_iqr": removed_iqr,
        "trim_percent": trim_percent,
        "removed_trim": removed_trim,
    }
    return trimmed, meta

