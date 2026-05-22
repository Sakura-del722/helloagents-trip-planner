from pydantic import BaseModel, Field


class StaticMapPoint(BaseModel):
    name: str = ""
    type: str = ""
    day_index: int = 0
    latitude: float | None = None
    longitude: float | None = None
    address: str = ""


class StaticMapPreviewRequest(BaseModel):
    points: list[StaticMapPoint] = Field(default_factory=list)


class StaticMapPreviewResponse(BaseModel):
    image_data_url: str
    source: str
    message: str


class RoutePoint(BaseModel):
    name: str
    type: str
    day_index: int
    latitude: float
    longitude: float
    address: str | None = None


class RouteSegment(BaseModel):
    from_name: str
    to_name: str
    day_index: int
    distance_meters: float
    duration_minutes: float
    transport_mode: str
    source: str
    suggestion: str


class DayRouteSummary(BaseModel):
    day_index: int
    segments: list[RouteSegment]
    total_distance_meters: float
    total_duration_minutes: float
    warning: str | None = None


class RouteSummaryRequest(BaseModel):
    points: list[RoutePoint] = Field(default_factory=list)


class RouteSummaryResponse(BaseModel):
    days: list[DayRouteSummary]
    total_distance_meters: float
    total_duration_minutes: float
    source: str
    message: str
