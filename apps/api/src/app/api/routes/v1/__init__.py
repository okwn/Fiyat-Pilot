from fastapi import APIRouter

from app.api.routes.v1.analyses import analyses_router
from app.api.routes.v1.admin.normalized_listings import admin_router
from app.api.routes.v1.admin.operational import admin_operational_router
from app.api.routes.v1.version import version_router

v1_router = APIRouter()
v1_router.include_router(version_router, prefix="/version")
v1_router.include_router(analyses_router, prefix="/analyses")
v1_router.include_router(admin_router, prefix="/admin")
v1_router.include_router(admin_operational_router, prefix="/admin")

