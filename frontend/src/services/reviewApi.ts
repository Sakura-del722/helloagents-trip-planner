import axios from "axios";
import type { ItineraryReviewRequest, ItineraryReviewResponse } from "../types/review";
import type { TripPlanResponse } from "../types/trip";

const reviewApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 15000,
});

export async function reviewTripPlan(tripPlan: TripPlanResponse): Promise<ItineraryReviewResponse> {
  const response = await reviewApi.post<ItineraryReviewResponse>("/trip/review", {
    trip_plan: tripPlan,
  } satisfies ItineraryReviewRequest);
  return response.data;
}
