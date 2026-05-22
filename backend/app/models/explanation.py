from pydantic import BaseModel

from app.models.trip import TripPlanResponse


class DayExplanation(BaseModel):
    day_index: int
    title: str
    route_logic: str
    highlights: list[str]
    food_suggestion: str
    time_advice: str
    optimization_tip: str


class ItineraryExplanationRequest(BaseModel):
    trip_plan: TripPlanResponse


class ItineraryExplanationResponse(BaseModel):
    overview: str
    travel_style: str
    suitable_for: list[str]
    day_explanations: list[DayExplanation]
    budget_advice: str
    route_advice: str
    weather_advice: str
    packing_tips: list[str]
    final_tips: list[str]
    source: str
