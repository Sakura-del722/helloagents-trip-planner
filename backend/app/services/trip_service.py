from app.agents.planner_agent import PlannerCoordinatorAgent
from app.models.trip import TripGenerateRequest, TripPlanResponse


def generate_mock_trip_plan(payload: TripGenerateRequest) -> TripPlanResponse:
    coordinator = PlannerCoordinatorAgent()
    return coordinator.generate(payload)
