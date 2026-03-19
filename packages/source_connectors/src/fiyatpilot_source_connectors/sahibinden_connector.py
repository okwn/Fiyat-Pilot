from __future__ import annotations

from pathlib import Path
from typing import Iterable

from fiyatpilot_shared.models.analysis import AnalysisCreateRequest
from fiyatpilot_source_connectors.fixture_parser import _parse_bool, _parse_float, _parse_int, parse_listings_from_fixture_html
from fiyatpilot_source_connectors.types import RawListing


class SahibindenConnector:
    """
    Fixture-based connector stub for sahibinden.com.tr.

    Replace with real scraping/parsing later; keep normalization outside this module.
    """

    source = "sahibinden"

    def __init__(self, *, fixture_path: str | None = None) -> None:
        if fixture_path is None:
            fixture_path = str(
                Path(__file__).resolve().parent / "fixtures" / "sahibinden_fixture.html"
            )
        self._fixture_path = fixture_path

    async def fetch_listings(
        self,
        *,
        query: AnalysisCreateRequest,
    ) -> Iterable[RawListing]:
        html = Path(self._fixture_path).read_text(encoding="utf-8")
        attrs_list = parse_listings_from_fixture_html(html)

        results: list[RawListing] = []
        for attrs in attrs_list:
            # Optional filtering by brand/model if fixture provides them.
            fixture_brand = attrs.get("brand", "")
            fixture_model = attrs.get("model", "")
            if query.brand and fixture_brand and query.brand.lower() not in fixture_brand.lower():
                continue
            if query.model and fixture_model and query.model.lower() not in fixture_model.lower():
                continue

            results.append(
                RawListing(
                    source=self.source,
                    source_url=str(attrs.get("source_url", "")),
                    title=str(attrs.get("title", "")),
                    raw_price_text=str(attrs.get("raw_price_text", "")),
                    city=attrs.get("city") or None,
                    seller_type=attrs.get("seller_type") or None,
                    posted_at_text=attrs.get("posted_at_text") or None,
                    description=attrs.get("description") or None,
                    image_count=_parse_int(attrs.get("image_count")),
                    brand=attrs.get("brand") or None,
                    model=attrs.get("model") or None,
                    cpu=attrs.get("cpu") or None,
                    gpu=attrs.get("gpu") or None,
                    ram_gb=_parse_int(attrs.get("ram_gb")),
                    storage_gb=_parse_int(attrs.get("storage_gb")),
                    storage_type=attrs.get("storage_type") or None,
                    cosmetic_score_guess=_parse_float(attrs.get("cosmetic_score_guess")),
                    warranty_guess=_parse_bool(attrs.get("warranty_guess")),
                    invoice_guess=_parse_bool(attrs.get("invoice_guess")),
                    raw_source_payload=attrs,
                )
            )
        return results

