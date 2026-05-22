from pydantic import BaseModel

from app.models.trip import TripPlanResponse


class ReviewIssue(BaseModel):
    level: str
    category: str
    day_index: int | None
    title: str
    description: str
    suggestion: str


class DayReviewSummary(BaseModel):
    day_index: int
    score: int
    issue_count: int
    warning_count: int
    danger_count: int
    summary: str


class ItineraryReviewRequest(BaseModel):
    trip_plan: TripPlanResponse


class ItineraryReviewResponse(BaseModel):
    overall_score: int
    level: str
    summary: str
    issues: list[ReviewIssue]
    day_summaries: list[DayReviewSummary]
    suggestions: list[str]
