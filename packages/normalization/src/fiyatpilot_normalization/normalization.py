from __future__ import annotations

import re
from decimal import Decimal
from typing import Any, Iterable

from fiyatpilot_shared.models.normalized_listing import NormalizedListing
from fiyatpilot_source_connectors.types import RawListing


def _parse_try_price(raw_price_text: str | None) -> Decimal | None:
    if not raw_price_text:
        return None

    # Extract first number-like token; support "1.250,50" and "1250,50" styles.
    match = re.search(r"(\d[\d\.\,]*)", raw_price_text)
    if not match:
        return None

    token = match.group(1)
    # Heuristic:
    # - '.' is thousands separator in Turkish formatting
    # - ',' is decimal separator
    token = token.replace(".", "")
    token = token.replace(",", ".")

    try:
        return Decimal(token)
    except Exception:
        return None


def normalize_raw_listing(raw: RawListing) -> NormalizedListing:
    """
    Convert connector-specific raw listing into the shared canonical schema.

    For this phase, connectors provide most structured fields already; normalization
    mainly parses price text into `price_try` and ensures consistent types.
    """
    raw_source_payload = raw.raw_source_payload
    return NormalizedListing(
        source=raw.source,
        source_url=raw.source_url,
        title=raw.title,
        raw_price_text=raw.raw_price_text,
        price_try=_parse_try_price(raw.raw_price_text),
        city=raw.city,
        seller_type=raw.seller_type,
        posted_at_text=raw.posted_at_text,
        description=raw.description,
        image_count=raw.image_count,
        brand=raw.brand,
        model=raw.model,
        cpu=raw.cpu,
        gpu=raw.gpu,
        ram_gb=raw.ram_gb,
        storage_gb=raw.storage_gb,
        storage_type=raw.storage_type,
        cosmetic_score_guess=raw.cosmetic_score_guess,
        warranty_guess=raw.warranty_guess,
        invoice_guess=raw.invoice_guess,
        raw_source_payload=raw_source_payload,
    )


def normalize_raw_listings(raw_listings: Iterable[RawListing]) -> list[NormalizedListing]:
    return [normalize_raw_listing(raw) for raw in raw_listings]


def normalize_listing(listing: dict[str, Any]) -> NormalizedListing:
    """
    Backwards-compatible wrapper for older scaffold calls.
    Accepts a plain dict and treats it as RawListing payload.
    """
    return normalize_raw_listing(RawListing.model_validate(listing))

