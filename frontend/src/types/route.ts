export interface RoutePoint {
  name: string;
  type: string;
  day_index: number;
  latitude: number;
  longitude: number;
  address?: string | null;
}

export interface RouteSegment {
  from_name: string;
  to_name: string;
  day_index: number;
  distance_meters: number;
  duration_minutes: number;
  transport_mode: string;
  source: string;
  suggestion: string;
}

export interface DayRouteSummary {
  day_index: number;
  segments: RouteSegment[];
  total_distance_meters: number;
  total_duration_minutes: number;
  warning: string | null;
}

export interface RouteSummaryRequest {
  points: RoutePoint[];
}

export interface RouteSummaryResponse {
  days: DayRouteSummary[];
  total_distance_meters: number;
  total_duration_minutes: number;
  source: string;
  message: string;
}
