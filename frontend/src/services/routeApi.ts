import axios from "axios";
import type { RouteSummaryRequest, RouteSummaryResponse } from "../types/route";
import type { MapPoint } from "../types/trip";

const routeApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 15000,
});

export async function getRouteSummary(points: MapPoint[]): Promise<RouteSummaryResponse> {
  const response = await routeApi.post<RouteSummaryResponse>("/map/route-summary", {
    points,
  } satisfies RouteSummaryRequest);
  return response.data;
}
