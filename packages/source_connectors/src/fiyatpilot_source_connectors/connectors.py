from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Protocol

from fiyatpilot_shared.models.analysis import AnalysisCreateRequest
from fiyatpilot_source_connectors.types import RawListing


class SourceConnector(Protocol):
    """
    Connector boundary:
    - Connectors only translate their source into `RawListing`.
    - They must not implement cross-source normalization or pricing/business logic.
    """

    source: str

    async def fetch_listings(
        self,
        *,
        query: AnalysisCreateRequest,
    ) -> Iterable[RawListing]:  # pragma: no cover
        raise NotImplementedError


@dataclass(frozen=True)
class FetchRawListingsResult:
    listings: list[RawListing]
    failures_by_source: dict[str, int]


async def fetch_raw_listings(
    *,
    connectors: Iterable[SourceConnector],
    query: AnalysisCreateRequest,
) -> FetchRawListingsResult:
    """
    Fetch listings from multiple sources.

    Robustness: if one connector fails, other connectors still run.
    """
    results: list[RawListing] = []
    failures_by_source: dict[str, int] = {}
    for connector in connectors:
        try:
            items = await connector.fetch_listings(query=query)
            results.extend(list(items))
        except Exception:
            # Intentionally swallow connector failures for resilience.
            # Admin routes can later expose per-source errors (future).
            failures_by_source[getattr(connector, "source", "unknown")] = (
                failures_by_source.get(getattr(connector, "source", "unknown"), 0) + 1
            )
            continue
    return FetchRawListingsResult(listings=results, failures_by_source=failures_by_source)

