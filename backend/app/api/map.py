from fastapi import APIRouter

from app.models.map import RouteSummaryRequest, RouteSummaryResponse, StaticMapPreviewRequest, StaticMapPreviewResponse
from app.services.map_export_service import map_export_service
from app.services.route_service import route_service

router = APIRouter(prefix="/map", tags=["map"])


@router.post("/static-preview", response_model=StaticMapPreviewResponse)
def generate_static_map_preview(payload: StaticMapPreviewRequest) -> StaticMapPreviewResponse:
    return map_export_service.generate_static_preview(payload.points)


@router.post("/route-summary", response_model=RouteSummaryResponse)
def generate_route_summary(payload: RouteSummaryRequest) -> RouteSummaryResponse:
    return route_service.build_route_summary(payload.points)
