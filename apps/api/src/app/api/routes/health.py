from fastapi import APIRouter

from app.core.settings import get_settings

health_router = APIRouter()


@health_router.get("/live")
async def liveness() -> dict:
    return {"status": "ok"}


@health_router.get("/ready")
async def readiness() -> dict:
    settings = get_settings()

    if not settings.check_db_on_ready:
        return {"status": "ok", "db": "skipped"}

    # Optional readiness check (scaffold). In future this should be expanded
    # into proper DB + dependency probes.
    import asyncpg

    try:
        conn = await asyncpg.connect(settings.database_url)
        await conn.close()
        return {"status": "ok", "db": "connected"}
    except Exception as e:  # pragma: no cover (scaffold)
        return {"status": "degraded", "db": "unavailable", "error": str(e)}

