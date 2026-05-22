import type { TripPlanResponse } from "./trip";

export interface TripChatEditRequest {
  trip_plan: TripPlanResponse;
  instruction: string;
}

export interface TripChatEditResponse {
  trip_plan: TripPlanResponse;
  change_summary: string;
  applied_actions: string[];
  warnings: string[];
  source: "llm" | "rule_fallback" | string;
}
