from fastapi import APIRouter

from app.controllers import health

router = APIRouter(prefix="/api/health", tags=["health"])

router.add_api_route("", health.get_health, methods=["GET"])
