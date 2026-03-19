from __future__ import annotations

from typing import Any

from fiyatpilot_source_connectors.dolap_connector import DolapConnector
from fiyatpilot_source_connectors.letgo_connector import LetgoConnector
from fiyatpilot_source_connectors.sahibinden_connector import SahibindenConnector
from fiyatpilot_source_connectors.types import RawListing


def get_enabled_connectors(*, settings: Any) -> list[Any]:
    """
    Build the connector list based on runtime configuration.

    Uses duck-typing so we don't tightly couple packages to app config classes.
    """
    connectors: list[Any] = []
    if getattr(settings, "sahibinden_enabled", True):
        connectors.append(SahibindenConnector())
    if getattr(settings, "letgo_enabled", True):
        connectors.append(LetgoConnector())
    if getattr(settings, "dolap_enabled", True):
        connectors.append(DolapConnector())
    return connectors

