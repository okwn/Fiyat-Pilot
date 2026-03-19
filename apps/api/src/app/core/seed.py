from __future__ import annotations

import logging
from typing import Sequence

from asyncpg import Pool

from app.core.settings import get_settings
from app.repositories.analysis_repo import create_analysis
from app.services.analyses.analysis_enqueue_service import enqueue_analysis_job
from fiyatpilot_shared.models.analysis import (
    AnalysisCreateRequest,
    AnalysisStorageType,
)


DEMO_REQUESTS: Sequence[AnalysisCreateRequest] = [
    AnalysisCreateRequest(
        category="laptop",
        brand="Apple",
        model="MacBook Pro 14 M1",
        cpu="Apple M1",
        gpu="8-core GPU",
        ram_gb=16,
        storage_gb=512,
        storage_type=AnalysisStorageType.ssd,
        cosmetic_score=8.5,
        battery_health=92,
        warranty=True,
        invoice=True,
        box=True,
        city="Istanbul",
        issue_notes=None,
        free_text_description="Hafif kullanım izleri var; kutu ve evraklar mevcut.",
    ),
    AnalysisCreateRequest(
        category="laptop",
        brand="Apple",
        model="MacBook Pro 14 M1",
        cpu="Apple M1",
        gpu="8-core GPU",
        ram_gb=8,
        storage_gb=256,
        storage_type=AnalysisStorageType.ssd,
        cosmetic_score=5.0,
        battery_health=74,
        warranty=False,
        invoice=False,
        box=False,
        city="Ankara",
        issue_notes="Küçük çizikler mevcut.",
        free_text_description=None,
    ),
    AnalysisCreateRequest(
        category="laptop",
        brand="Apple",
        model="MacBook Pro 14 M1",
        cpu="Apple M1",
        gpu="8-core GPU",
        ram_gb=16,
        storage_gb=1024,
        storage_type=AnalysisStorageType.ssd,
        cosmetic_score=7.2,
        battery_health=86,
        warranty=False,
        invoice=True,
        box=True,
        city="Izmir",
        issue_notes=None,
        free_text_description="Fatura var, kutu mevcut.",
    ),
]


async def seed_demo_analyses(*, pool: Pool) -> None:
    settings = get_settings()
    if not settings.demo_seed_enabled:
        return

    # Seed only on an empty DB to keep restarts idempotent for demos.
    existing = await pool.fetchval("SELECT COUNT(*) FROM analyses")
    if existing and int(existing) > 0:
        return

    logger = logging.getLogger("api.seed")
    limit = int(settings.demo_seed_analysis_count)

    for i, req in enumerate(DEMO_REQUESTS[:limit]):
        created = await create_analysis(pool=pool, request=req)
        await enqueue_analysis_job(analysis_id=created.id, attempt=0)
        logger.info(
            "Seeded demo analysis idx=%s id=%s status=%s",
            i,
            str(created.id),
            created.status.value,
        )

