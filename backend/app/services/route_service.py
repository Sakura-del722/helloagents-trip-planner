import json
import math
from collections import defaultdict
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.config import settings
from app.models.map import DayRouteSummary, RoutePoint, RouteSegment, RouteSummaryResponse


class RouteService:
    """Estimates route distance and transport time without exposing API keys to the frontend."""

    road_factor = 1.25

    def build_route_summary(self, points: list[RoutePoint]) -> RouteSummaryResponse:
        grouped_points = self._group_valid_points(points)
        days: list[DayRouteSummary] = []
        used_amap = False

        for day_index in sorted(grouped_points):
            day_points = grouped_points[day_index]
            segments: list[RouteSegment] = []

            for index in range(len(day_points) - 1):
                segment = self._build_segment(day_points[index], day_points[index + 1], day_index)
                if segment.source == "amap_route":
                    used_amap = True
                segments.append(segment)

            total_distance = round(sum(segment.distance_meters for segment in segments), 2)
            total_duration = round(sum(segment.duration_minutes for segment in segments), 2)
            days.append(
                DayRouteSummary(
                    day_index=day_index,
                    segments=segments,
                    total_distance_meters=total_distance,
                    total_duration_minutes=total_duration,
                    warning=self._warning(total_distance, total_duration),
                )
            )

        total_distance = round(sum(day.total_distance_meters for day in days), 2)
        total_duration = round(sum(day.total_duration_minutes for day in days), 2)
        return RouteSummaryResponse(
            days=days,
            total_distance_meters=total_distance,
            total_duration_minutes=total_duration,
            source="amap_route" if used_amap else "fallback_distance",
            message="ok" if used_amap else "Route estimated with fallback distance",
        )

    def _group_valid_points(self, points: list[RoutePoint]) -> dict[int, list[RoutePoint]]:
        grouped_points: dict[int, list[RoutePoint]] = defaultdict(list)
        for point in points:
            if not (math.isfinite(point.latitude) and math.isfinite(point.longitude)):
                continue
            grouped_points[point.day_index].append(point)
        return grouped_points

    def _build_segment(self, origin: RoutePoint, destination: RoutePoint, day_index: int) -> RouteSegment:
        fallback_distance = self._fallback_distance(origin, destination)
        transport_mode = self._transport_mode(fallback_distance)

        if not settings.use_mock_tools and settings.amap_api_key:
            real_segment = self._try_amap_segment(origin, destination, day_index, transport_mode)
            if real_segment:
                return real_segment

        return self._fallback_segment(origin, destination, day_index, fallback_distance, transport_mode)

    def _try_amap_segment(
        self,
        origin: RoutePoint,
        destination: RoutePoint,
        day_index: int,
        transport_mode: str,
    ) -> RouteSegment | None:
        try:
            endpoint = "walking" if transport_mode == "walking" else "driving"
            params = urlencode(
                {
                    "key": settings.amap_api_key,
                    "origin": f"{origin.longitude},{origin.latitude}",
                    "destination": f"{destination.longitude},{destination.latitude}",
                    "extensions": "base",
                }
            )
            url = f"https://restapi.amap.com/v3/direction/{endpoint}?{params}"
            request = Request(url, headers={"User-Agent": "helloagents-trip-planner/1.0"})

            with urlopen(request, timeout=6) as response:
                data = json.loads(response.read().decode("utf-8"))

            if data.get("status") != "1":
                return None

            paths = data.get("route", {}).get("paths", [])
            if not paths:
                return None

            best_path = paths[0]
            distance_meters = float(best_path.get("distance", 0))
            duration_seconds = float(best_path.get("duration", 0))
            if distance_meters <= 0 or duration_seconds <= 0:
                return None

            return RouteSegment(
                from_name=origin.name,
                to_name=destination.name,
                day_index=day_index,
                distance_meters=round(distance_meters, 2),
                duration_minutes=round(duration_seconds / 60, 2),
                transport_mode=transport_mode,
                source="amap_route",
                suggestion=self._suggestion(transport_mode, "amap_route"),
            )
        except (OSError, URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            return None

    def _fallback_segment(
        self,
        origin: RoutePoint,
        destination: RoutePoint,
        day_index: int,
        distance_meters: float,
        transport_mode: str,
    ) -> RouteSegment:
        speed_kmh = self._speed_kmh(transport_mode)
        duration_minutes = (distance_meters / 1000) / speed_kmh * 60

        return RouteSegment(
            from_name=origin.name,
            to_name=destination.name,
            day_index=day_index,
            distance_meters=round(distance_meters, 2),
            duration_minutes=round(duration_minutes, 2),
            transport_mode=transport_mode,
            source="fallback_distance",
            suggestion=self._suggestion(transport_mode, "fallback_distance"),
        )

    def _fallback_distance(self, origin: RoutePoint, destination: RoutePoint) -> float:
        radius_meters = 6371000
        lat1 = math.radians(origin.latitude)
        lat2 = math.radians(destination.latitude)
        delta_lat = math.radians(destination.latitude - origin.latitude)
        delta_lng = math.radians(destination.longitude - origin.longitude)

        value = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lng / 2) ** 2
        straight_distance = radius_meters * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))
        return straight_distance * self.road_factor

    def _transport_mode(self, distance_meters: float) -> str:
        if distance_meters <= 1500:
            return "walking"
        return "driving"

    def _speed_kmh(self, transport_mode: str) -> float:
        if transport_mode == "walking":
            return 4.5
        if transport_mode == "driving":
            return 25
        return 18

    def _suggestion(self, transport_mode: str, source: str) -> str:
        source_text = "高德路线估算" if source == "amap_route" else "本地距离估算"
        if transport_mode == "walking":
            return f"距离较近，建议步行；当前为{source_text}。"
        if transport_mode == "driving":
            return f"距离较远，建议打车或驾车；当前为{source_text}。"
        return f"建议结合公共交通或打车；当前为{source_text}。"

    def _warning(self, total_distance_meters: float, total_duration_minutes: float) -> str | None:
        if total_duration_minutes > 180:
            return "当天交通时间较长，建议减少景点或调整住宿位置。"
        if total_distance_meters > 30000:
            return "当天路线跨度较大，建议优化路线。"
        return None


route_service = RouteService()
