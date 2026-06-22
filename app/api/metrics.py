from fastapi import APIRouter

from app.services.metrics_service import metrics_service

router = APIRouter()


@router.get("/api/metrics")
async def metrics():
    return {"success": True, "data": metrics_service.stats}
