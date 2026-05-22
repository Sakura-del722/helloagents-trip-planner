import axios from "axios";
import type { TripGenerateRequest, TripPlanResponse } from "../types/trip";

const tripApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 10000,
});

export async function generateTripPlan(payload: TripGenerateRequest): Promise<TripPlanResponse> {
  const response = await tripApi.post<TripPlanResponse>("/trip/generate", payload);
  return response.data;
}
