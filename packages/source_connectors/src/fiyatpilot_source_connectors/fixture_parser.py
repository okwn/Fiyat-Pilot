from __future__ import annotations

import re
from typing import Any, Optional


_ATTR_RE = re.compile(r'data-(?P<key>[a-zA-Z0-9_\-]+)="(?P<value>[^"]*)"')


def _parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return int(value)
    except Exception:
        return None


def _parse_float(value: str | None) -> float | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _parse_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    v = value.strip().lower()
    if v in ("true", "1", "yes", "y"):
        return True
    if v in ("false", "0", "no", "n"):
        return False
    return None


def parse_listings_from_fixture_html(html: str) -> list[dict[str, Any]]:
    """
    Parse fixture HTML with repeated blocks like:
      <div class="listing" data-key="value" ...></div>
    """
    blocks = re.findall(r'<div\s+class="listing"[^>]*>', html)
    items: list[dict[str, Any]] = []
    for block in blocks:
        attrs = dict((m.group("key"), m.group("value")) for m in _ATTR_RE.finditer(block))
        items.append(attrs)
    return items


def read_data_attr(attrs: dict[str, Any], key: str) -> Optional[str]:
    value = attrs.get(key)
    if value is None:
        return None
    return str(value)

