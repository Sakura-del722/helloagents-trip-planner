import type { SavedTripPlan, TripPlanResponse } from "../types/trip";
import { cloneTripPlan } from "./tripUtils";

const STORAGE_KEY = "helloagents_trip_plans";
const MAX_SAVED_TRIPS = 20;

export function saveTripPlan(tripPlan: TripPlanResponse): SavedTripPlan {
  const savedTrip: SavedTripPlan = {
    id: createSavedTripId(tripPlan),
    saved_at: new Date().toISOString(),
    title: buildTitle(tripPlan),
    trip_plan: cloneTripPlan(tripPlan),
  };

  const savedTrips = getSavedTripPlans().filter((item) => item.id !== savedTrip.id);
  writeSavedTripPlans([savedTrip, ...savedTrips].slice(0, MAX_SAVED_TRIPS));

  return savedTrip;
}

export function getSavedTripPlans(): SavedTripPlan[] {
  if (!canUseLocalStorage()) {
    return [];
  }

  try {
    const rawValue = window.localStorage.getItem(STORAGE_KEY);
    if (!rawValue) {
      return [];
    }

    const parsedValue: unknown = JSON.parse(rawValue);
    if (!Array.isArray(parsedValue)) {
      return [];
    }

    return parsedValue
      .filter(isSavedTripPlan)
      .sort((left, right) => new Date(right.saved_at).getTime() - new Date(left.saved_at).getTime())
      .slice(0, MAX_SAVED_TRIPS);
  } catch {
    return [];
  }
}

export function loadSavedTripPlan(id: string): SavedTripPlan | undefined {
  return getSavedTripPlans().find((item) => item.id === id);
}

export function deleteSavedTripPlan(id: string): void {
  writeSavedTripPlans(getSavedTripPlans().filter((item) => item.id !== id));
}

export function clearSavedTripPlans(): void {
  if (!canUseLocalStorage()) {
    return;
  }

  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore localStorage cleanup failures so the UI never crashes.
  }
}

function writeSavedTripPlans(savedTrips: SavedTripPlan[]) {
  if (!canUseLocalStorage()) {
    throw new Error("当前浏览器不支持 localStorage，无法保存历史行程");
  }

  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(savedTrips.slice(0, MAX_SAVED_TRIPS)));
}

function createSavedTripId(tripPlan: TripPlanResponse) {
  const randomPart = globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `${tripPlan.trip_id || "trip"}-${randomPart}`;
}

function buildTitle(tripPlan: TripPlanResponse) {
  const destination = tripPlan.destination || "未命名目的地";
  const startDate = tripPlan.start_date || "日期待定";
  return `${destination} ${startDate} 行程`;
}

function canUseLocalStorage() {
  return typeof window !== "undefined" && typeof window.localStorage !== "undefined";
}

function isSavedTripPlan(value: unknown): value is SavedTripPlan {
  if (!value || typeof value !== "object") {
    return false;
  }

  const item = value as Partial<SavedTripPlan>;
  return (
    typeof item.id === "string" &&
    typeof item.saved_at === "string" &&
    typeof item.title === "string" &&
    !!item.trip_plan &&
    typeof item.trip_plan === "object"
  );
}
