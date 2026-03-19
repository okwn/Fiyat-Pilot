from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.settings import get_settings
from app.api.routes.health import health_router
from app.core.db import close_db_pool, create_db_pool, ensure_schema
from app.core.logging import get_request_id, request_id_var, setup_logging
import logging
from app.core.seed import seed_demo_analyses


def create_app() -> FastAPI:
    settings = get_settings()

    setup_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix="/api/health", tags=["health"])
    app.include_router(api_router, prefix="/api", tags=["api"])

    @app.on_event("startup")
    async def _startup() -> None:
        pool = await create_db_pool()
        app.state.db_pool = pool
        await ensure_schema(pool)

        # Redis client for operational features (rate limiting, cache, admin data).
        import redis.asyncio as redis

        app.state.redis = redis.from_url(settings.redis_url, decode_responses=True)

        # Seed demo analyses on empty DB for a shareable MVP experience.
        try:
            await seed_demo_analyses(pool=pool)
        except Exception:
            logging.getLogger("api.seed").exception("Demo seed failed")

    @app.on_event("shutdown")
    async def _shutdown() -> None:
        pool = getattr(app.state, "db_pool", None)
        if pool is not None:
            await close_db_pool(pool)

        redis_client = getattr(app.state, "redis", None)
        if redis_client is not None:
            await redis_client.close()

    @app.middleware("http")
    async def _add_request_id(request, call_next):
        request_id = get_request_id(request.headers.get("x-request-id"))
        token = request_id_var.set(request_id)
        try:
            response = await call_next(request)
            response.headers["x-request-id"] = request_id
            logging.getLogger("api").info(
                "http_request",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                },
            )
            return response
        finally:
            request_id_var.reset(token)

    return app


app = create_app()

