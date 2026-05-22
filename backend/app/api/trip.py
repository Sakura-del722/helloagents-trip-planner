from fastapi import APIRouter

from app.agents.chat_edit_agent import trip_chat_edit_agent
from app.agents.explanation_agent import itinerary_explanation_agent
from app.agents.review_agent import itinerary_review_agent
from app.models.chat_edit import TripChatEditRequest, TripChatEditResponse
from app.models.explanation import ItineraryExplanationRequest, ItineraryExplanationResponse
from app.models.review import ItineraryReviewRequest, ItineraryReviewResponse
from app.models.trip import TripGenerateRequest, TripPlanResponse
from app.services.trip_service import generate_mock_trip_plan

router = APIRouter(prefix="/trip", tags=["trip"])


@router.post("/generate", response_model=TripPlanResponse)
def generate_trip(payload: TripGenerateRequest) -> TripPlanResponse:
    return generate_mock_trip_plan(payload)


@router.post("/review", response_model=ItineraryReviewResponse)
def review_trip(payload: ItineraryReviewRequest) -> ItineraryReviewResponse:
    return itinerary_review_agent.review(payload.trip_plan)


@router.post("/explain", response_model=ItineraryExplanationResponse)
def explain_trip(payload: ItineraryExplanationRequest) -> ItineraryExplanationResponse:
    return itinerary_explanation_agent.explain(payload.trip_plan)


@router.post("/chat-edit", response_model=TripChatEditResponse)
def chat_edit_trip(payload: TripChatEditRequest) -> TripChatEditResponse:
    return trip_chat_edit_agent.edit(payload.trip_plan, payload.instruction)
