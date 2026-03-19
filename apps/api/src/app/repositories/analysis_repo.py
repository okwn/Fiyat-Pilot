from __future__ import annotations

import json
from typing import Any, Optional
from uuid import UUID, uuid4
from asyncpg import Pool
from fiyatpilot_shared.models.analysis import (
    AnalysisCreateRequest,
    AnalysisCreateResponse,
    AnalysisGetResponse,
    AnalysisListItem,
    AnalysisResult,
    AnalysisStatus,
)
from fiyatpilot_shared.models.relevance import (
    AnalysisRelevance,
    ListingRelevance,
    ListingRelevanceExplanation,
    MatchTier,
)


async def create_analysis(pool: Pool, request: AnalysisCreateRequest) -> AnalysisCreateResponse:
    analysis_id = uuid4()
    await pool.execute(
        """
        INSERT INTO analyses (id, status, request_json, result_json, error_message)
        VALUES ($1, $2, $3::jsonb, NULL, NULL)
        """,
        analysis_id,
        AnalysisStatus.queued.value,
        json.dumps(request.model_dump(mode="json")),
    )
    return AnalysisCreateResponse(id=analysis_id, status=AnalysisStatus.queued)


async def get_analysis(pool: Pool, *, analysis_id: UUID) -> Optional[AnalysisGetResponse]:
    row = await pool.fetchrow(
        """
        SELECT id, status, created_at, request_json, result_json, error_message
        FROM analyses
        WHERE id = $1
        """,
        analysis_id,
    )
    if row is None:
        return None

    status = AnalysisStatus(row["status"])
    result: Optional[AnalysisResult] = None
    if row["result_json"] is not None:
        # result_json is stored as JSON; pydantic will parse decimals from strings.
        result = AnalysisResult.model_validate(row["result_json"])

    relevance: Optional[AnalysisRelevance] = None
    request: Optional[AnalysisCreateRequest] = None
    if row["request_json"] is not None:
        request = AnalysisCreateRequest.model_validate(row["request_json"])
    try:
        relevance_rows = await pool.fetch(
            """
            SELECT
              r.normalized_listing_id,
              nl.source,
              nl.source_url,
              nl.title,
              nl.price_try,
              r.relevance_score,
              r.match_tier,
              r.explanation_json
            FROM normalized_listing_relevance r
            JOIN normalized_listings nl ON nl.id = r.normalized_listing_id
            WHERE r.analysis_id = $1
            ORDER BY r.relevance_score DESC, nl.created_at DESC
            """,
            analysis_id,
        )
    except Exception:
        relevance_rows = []

    if relevance_rows:
        included: list[ListingRelevance] = []
        excluded: list[ListingRelevance] = []
        for rel_row in relevance_rows:
            explanation = ListingRelevanceExplanation.model_validate(
                rel_row["explanation_json"]
            )
            rel = ListingRelevance(
                normalized_listing_id=rel_row["normalized_listing_id"],
                source=rel_row["source"],
                source_url=rel_row["source_url"],
                title=rel_row["title"],
                price_try=rel_row["price_try"],
                relevance_score=float(rel_row["relevance_score"]),
                match_tier=MatchTier(rel_row["match_tier"]),
                explanation=explanation,
            )
            if rel.match_tier in (MatchTier.exact_match, MatchTier.near_match):
                included.append(rel)
            else:
                excluded.append(rel)

        relevance = AnalysisRelevance(included=included, excluded=excluded)

    return AnalysisGetResponse(
        id=row["id"],
        status=status,
        created_at=row["created_at"].isoformat() if row["created_at"] is not None else None,
        request=request,
        error_message=row["error_message"],
        result=result,
        relevance=relevance,
    )


async def list_analyses(
    pool: Pool,
    *,
    limit: int,
    offset: int,
) -> list["AnalysisListItem"]:
    rows = await pool.fetch(
        """
        SELECT
          id,
          created_at,
          status,
          error_message,
          result_json
        FROM analyses
        ORDER BY created_at DESC
        LIMIT $1 OFFSET $2
        """,
        limit,
        offset,
    )

    results: list["AnalysisListItem"] = []
    for row in rows:
        status = AnalysisStatus(row["status"])
        result: Optional[AnalysisResult] = None
        if row["result_json"] is not None:
            result = AnalysisResult.model_validate(row["result_json"])

        # Included/excluded counts are optional but useful for history.
        rel_counts = await pool.fetchrow(
            """
            SELECT
              COUNT(*) FILTER (
                WHERE r.match_tier IN ('exact_match','near_match')
              ) AS included_count,
              COUNT(*) FILTER (
                WHERE r.match_tier IN ('weak_match','rejected')
              ) AS excluded_count
            FROM normalized_listing_relevance r
            WHERE r.analysis_id = $1
            """,
            row["id"],
        )

        results.append(
            {
                "id": row["id"],
                "created_at": row["created_at"].isoformat(),
                "status": status,
                "error_message": row["error_message"],
                "result": result.model_dump(mode="json") if result is not None else None,
                "included_count": rel_counts["included_count"] if rel_counts else None,
                "excluded_count": rel_counts["excluded_count"] if rel_counts else None,
            }
        )

    return [AnalysisListItem.model_validate(item) for item in results]


async def get_analysis_request_json(pool: Pool, *, analysis_id: UUID) -> dict[str, Any]:
    row = await pool.fetchrow(
        """
        SELECT request_json
        FROM analyses
        WHERE id = $1
        """,
        analysis_id,
    )
    if row is None:
        raise KeyError(f"analysis_id not found: {analysis_id}")
    return row["request_json"]


async def update_analysis_status(
    pool: Pool,
    *,
    analysis_id: UUID,
    status: AnalysisStatus,
    result_json: Optional[dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> None:
    await pool.execute(
        """
        UPDATE analyses
        SET
          status = $2,
          updated_at = now(),
          result_json = $3::jsonb,
          error_message = $4
        WHERE id = $1
        """,
        analysis_id,
        status.value,
        json.dumps(result_json) if result_json is not None else None,
        error_message,
    )

