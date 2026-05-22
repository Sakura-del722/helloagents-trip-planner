import axios from "axios";
import type { TripChatEditRequest, TripChatEditResponse } from "../types/chatEdit";
import type { TripPlanResponse } from "../types/trip";

const chatEditApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 20000,
});

export async function chatEditTripPlan(
  tripPlan: TripPlanResponse,
  instruction: string,
): Promise<TripChatEditResponse> {
  const response = await chatEditApi.post<TripChatEditResponse>("/trip/chat-edit", {
    trip_plan: tripPlan,
    instruction,
  } satisfies TripChatEditRequest);
  return response.data;
}
