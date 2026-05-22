import type { TripPlanResponse } from "./trip";

export interface DayExplanation {
  day_index: number;
  title: string;
  route_logic: string;
  highlights: string[];
  food_suggestion: string;
  time_advice: string;
  optimization_tip: string;
}

export interface ItineraryExplanationRequest {
  trip_plan: TripPlanResponse;
}

export interface ItineraryExplanationResponse {
  overview: string;
  travel_style: string;
  suitable_for: string[];
  day_explanations: DayExplanation[];
  budget_advice: string;
  route_advice: string;
  weather_advice: string;
  packing_tips: string[];
  final_tips: string[];
  source: "llm" | "rule_fallback" | string;
}
