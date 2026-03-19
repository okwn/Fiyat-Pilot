from __future__ import annotations

import re
from typing import Optional


def parse_posted_age_days(posted_at_text: Optional[str]) -> float:
    """
    Parse simple Turkish relative time phrases into days.
    Returns 999.0 if unknown.
    """
    if not posted_at_text:
        return 999.0

    t = posted_at_text.strip().lower()
    if "bugün" in t or "today" in t:
        return 0.2
    if "dün" in t or "yesterday" in t:
        return 1.0

    # e.g., "3 gün önce"
    m = re.search(r"(\d+(?:[\,\.]\d+)?)\s*g[iı]n", t)
    if m:
        return float(m.group(1).replace(",", "."))

    # e.g., "1 hafta önce"
    m = re.search(r"(\d+(?:[\,\.]\d+)?)\s*hafta", t)
    if m:
        return float(m.group(1).replace(",", ".")) * 7.0

    # e.g., "2 ay önce"
    m = re.search(r"(\d+(?:[\,\.]\d+)?)\s*ay", t)
    if m:
        return float(m.group(1).replace(",", ".")) * 30.0

    return 999.0

