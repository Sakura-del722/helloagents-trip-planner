import axios from "axios";
import type { MapPoint } from "../types/trip";

export interface StaticMapPreviewRequest {
  points: MapPoint[];
}

export interface StaticMapPreviewResponse {
  image_data_url: string;
  source: "amap_static" | "fallback_svg" | string;
  message: string;
}

const mapApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 15000,
});

export async function generateStaticMapPreview(points: MapPoint[]): Promise<StaticMapPreviewResponse> {
  const response = await mapApi.post<StaticMapPreviewResponse>("/map/static-preview", {
    points,
  } satisfies StaticMapPreviewRequest);
  return response.data;
}
