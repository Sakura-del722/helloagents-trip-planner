import axios from "axios";
import type { ItineraryExplanationRequest, ItineraryExplanationResponse } from "../types/explanation";
import type { TripPlanResponse } from "../types/trip";

const explanationApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 20000,
});

export async function explainTripPlan(tripPlan: TripPlanResponse): Promise<ItineraryExplanationResponse> {
  const response = await explanationApi.post<ItineraryExplanationResponse>("/trip/explain", {
    trip_plan: tripPlan,
  } satisfies ItineraryExplanationRequest);
  return response.data;
}
