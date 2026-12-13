from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.properties import router as properties_router
from app.api.v1.requests import router as requests_router
from app.api.v1.contractors import router as contractors_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.notifications import router as notifications_router

router = APIRouter()

router.include_router(auth_router, prefix="/auth", tags=["auth"])
router.include_router(properties_router, prefix="/properties", tags=["properties"])
router.include_router(requests_router, prefix="/requests", tags=["requests"])
router.include_router(contractors_router, prefix="/contractors", tags=["contractors"])
router.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
router.include_router(notifications_router, prefix="/notifications", tags=["notifications"])
