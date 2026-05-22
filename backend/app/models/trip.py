from pydantic import BaseModel, Field


class TripGenerateRequest(BaseModel):
    destination: str = Field(..., min_length=1)
    start_date: str = Field(..., min_length=1)
    end_date: str = Field(..., min_length=1)
    budget: float = Field(..., ge=0)
    people_count: int = Field(..., ge=1)
    preferences: list[str] = Field(default_factory=list)


class WeatherInfo(BaseModel):
    condition: str
    temperature: str
    suggestion: str


class ItineraryItem(BaseModel):
    time: str
    type: str
    name: str
    description: str
    address: str
    duration: str
    ticket_price: float
    latitude: float | None = None
    longitude: float | None = None


class ItineraryDay(BaseModel):
    day_index: int
    date: str
    title: str
    items: list[ItineraryItem]
    weather: WeatherInfo


class Hotel(BaseModel):
    name: str
    address: str
    price_per_night: float
    latitude: float | None = None
    longitude: float | None = None


class BudgetSummary(BaseModel):
    ticket_cost: float
    hotel_cost: float
    food_cost: float
    transport_cost: float
    other_cost: float
    total_cost: float
    budget_limit: float
    is_over_budget: bool


class MapPoint(BaseModel):
    name: str
    type: str
    day_index: int
    latitude: float
    longitude: float
    address: str


class TripPlanResponse(BaseModel):
    trip_id: str
    destination: str
    start_date: str
    end_date: str
    people_count: int
    preferences: list[str]
    days: list[ItineraryDay]
    hotel: Hotel
    budget_summary: BudgetSummary
    map_points: list[MapPoint]
