export interface TripGenerateRequest {
  destination: string;
  start_date: string;
  end_date: string;
  budget: number;
  people_count: number;
  preferences: string[];
}

export interface WeatherInfo {
  condition: string;
  temperature: string;
  suggestion: string;
}

export interface ItineraryItem {
  time: string;
  type: string;
  name: string;
  description: string;
  address: string;
  duration: string;
  ticket_price: number;
  latitude: number | null;
  longitude: number | null;
}

export interface ItineraryDay {
  day_index: number;
  date: string;
  title: string;
  items: ItineraryItem[];
  weather: WeatherInfo;
}

export interface Hotel {
  name: string;
  address: string;
  price_per_night: number;
  latitude: number | null;
  longitude: number | null;
}

export interface BudgetSummary {
  ticket_cost: number;
  hotel_cost: number;
  food_cost: number;
  transport_cost: number;
  other_cost: number;
  total_cost: number;
  budget_limit: number;
  is_over_budget: boolean;
}

export interface MapPoint {
  name: string;
  type: string;
  day_index: number;
  latitude: number;
  longitude: number;
  address: string;
}

export interface TripPlanResponse {
  trip_id: string;
  destination: string;
  start_date: string;
  end_date: string;
  people_count: number;
  preferences: string[];
  days: ItineraryDay[];
  hotel: Hotel;
  budget_summary: BudgetSummary;
  map_points: MapPoint[];
}

export interface SavedTripPlan {
  id: string;
  saved_at: string;
  title: string;
  trip_plan: TripPlanResponse;
}
