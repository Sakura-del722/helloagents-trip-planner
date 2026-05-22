import type { TripPlanResponse } from "./trip";

export interface ReviewIssue {
  level: "info" | "warning" | "danger" | string;
  category: string;
  day_index: number | null;
  title: string;
  description: string;
  suggestion: string;
}

export interface DayReviewSummary {
  day_index: number;
  score: number;
  issue_count: number;
  warning_count: number;
  danger_count: number;
  summary: string;
}

export interface ItineraryReviewRequest {
  trip_plan: TripPlanResponse;
}

export interface ItineraryReviewResponse {
  overall_score: number;
  level: "excellent" | "good" | "needs_attention" | "risky" | string;
  summary: string;
  issues: ReviewIssue[];
  day_summaries: DayReviewSummary[];
  suggestions: string[];
}
