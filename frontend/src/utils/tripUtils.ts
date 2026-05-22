import type { ItineraryDay, ItineraryItem, MapPoint, TripPlanResponse, WeatherInfo } from "../types/trip";

export function cloneItineraryItem(item: ItineraryItem): ItineraryItem {
  return {
    time: item.time,
    type: item.type,
    name: item.name,
    description: item.description,
    address: item.address,
    duration: item.duration,
    ticket_price: item.ticket_price,
    latitude: item.latitude,
    longitude: item.longitude,
  };
}

export function cloneWeatherInfo(weather: WeatherInfo): WeatherInfo {
  return {
    condition: weather.condition,
    temperature: weather.temperature,
    suggestion: weather.suggestion,
  };
}

export function cloneItineraryDays(days: ItineraryDay[]): ItineraryDay[] {
  return days.map((day) => ({
    day_index: day.day_index,
    date: day.date,
    title: day.title,
    weather: cloneWeatherInfo(day.weather),
    items: day.items.map(cloneItineraryItem),
  }));
}

export function cloneTripPlan(plan: TripPlanResponse): TripPlanResponse {
  return {
    trip_id: plan.trip_id,
    destination: plan.destination,
    start_date: plan.start_date,
    end_date: plan.end_date,
    people_count: plan.people_count,
    preferences: [...plan.preferences],
    days: cloneItineraryDays(plan.days),
    hotel: { ...plan.hotel },
    budget_summary: { ...plan.budget_summary },
    map_points: plan.map_points.map((point) => ({ ...point })),
  };
}

export function rebuildMapPoints(days: ItineraryDay[]): MapPoint[] {
  return days.flatMap((day) =>
    day.items
      .filter((item) => hasValidCoordinate(item.latitude, item.longitude))
      .map((item) => ({
        name: item.name,
        type: item.type,
        day_index: day.day_index,
        latitude: item.latitude as number,
        longitude: item.longitude as number,
        address: item.address,
      })),
  );
}

function hasValidCoordinate(latitude: number | null, longitude: number | null) {
  return typeof latitude === "number" && Number.isFinite(latitude) && typeof longitude === "number" && Number.isFinite(longitude);
}
