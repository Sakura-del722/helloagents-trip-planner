from pydantic import BaseModel, Field

from app.models.trip import TripPlanResponse


class TripChatEditRequest(BaseModel):
    trip_plan: TripPlanResponse
    instruction: str = Field(..., min_length=1)


class TripChatEditResponse(BaseModel):
    trip_plan: TripPlanResponse
    change_summary: str
    applied_actions: list[str]
    warnings: list[str]
    source: str
