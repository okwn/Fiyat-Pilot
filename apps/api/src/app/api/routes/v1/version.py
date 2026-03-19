from fastapi import APIRouter

from app.core.settings import get_settings

version_router = APIRouter()


@version_router.get("")
async def get_version() -> dict:
    settings = get_settings()
    return {"app_name": settings.app_name, "app_version": settings.app_version}

