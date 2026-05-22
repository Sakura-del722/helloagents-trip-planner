import base64
import math
from html import escape
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.config import settings
from app.models.map import StaticMapPoint, StaticMapPreviewResponse


class MapExportService:
    """Builds export-only static map previews without exposing API keys to the frontend."""

    def generate_static_preview(self, points: list[StaticMapPoint]) -> StaticMapPreviewResponse:
        valid_points = self._normalize_points(points)

        if settings.use_mock_tools or not settings.amap_api_key:
            return self._fallback_response(valid_points, "Amap static map unavailable, fallback svg generated")

        if not valid_points:
            return self._fallback_response(valid_points, "No valid map points, fallback svg generated")

        try:
            # Amap static map is most reliable with a compact marker set; fallback SVG still keeps up to 20 points.
            image_data = self._request_amap_static_map(valid_points[:10])
            if image_data:
                return StaticMapPreviewResponse(
                    image_data_url=f"data:image/png;base64,{base64.b64encode(image_data).decode('ascii')}",
                    source="amap_static",
                    message="ok",
                )
        except (OSError, URLError, TimeoutError, ValueError):
            pass

        return self._fallback_response(valid_points, "Amap static map unavailable, fallback svg generated")

    def _normalize_points(self, points: list[StaticMapPoint]) -> list[StaticMapPoint]:
        indexed_points = []
        for index, point in enumerate(points):
            latitude = point.latitude
            longitude = point.longitude
            if latitude is None or longitude is None:
                continue
            if not (math.isfinite(latitude) and math.isfinite(longitude)):
                continue
            indexed_points.append((index, point))

        indexed_points.sort(key=lambda item: (item[1].day_index, item[0]))
        return [point for _, point in indexed_points[:20]]

    def _request_amap_static_map(self, points: list[StaticMapPoint]) -> bytes | None:
        center = self._center(points)
        marker_labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        marker_parts = []
        for index, point in enumerate(points):
            label = marker_labels[index] if index < len(marker_labels) else ""
            marker_parts.append(f"mid,,{label}:{point.longitude},{point.latitude}")

        path_points = ";".join(f"{point.longitude},{point.latitude}" for point in points)
        params = {
            "key": settings.amap_api_key,
            "location": f"{center[0]},{center[1]}",
            "zoom": "12",
            "size": "900*520",
            "markers": "|".join(marker_parts),
        }
        if len(points) >= 2:
            params["paths"] = f"5,0x12796f,0.85,,:{path_points}"

        url = f"https://restapi.amap.com/v3/staticmap?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "helloagents-trip-planner/1.0"})

        with urlopen(request, timeout=8) as response:
            content_type = response.headers.get("Content-Type", "")
            data = response.read()

        if not content_type.lower().startswith("image/") or not data:
            return None

        return data

    def _center(self, points: list[StaticMapPoint]) -> tuple[float, float]:
        longitude = sum(point.longitude or 0 for point in points) / len(points)
        latitude = sum(point.latitude or 0 for point in points) / len(points)
        return round(longitude, 6), round(latitude, 6)

    def _fallback_response(self, points: list[StaticMapPoint], message: str) -> StaticMapPreviewResponse:
        svg = self._build_fallback_svg(points)
        data_url = f"data:image/svg+xml;base64,{base64.b64encode(svg.encode('utf-8')).decode('ascii')}"
        return StaticMapPreviewResponse(
            image_data_url=data_url,
            source="fallback_svg",
            message=message,
        )

    def _build_fallback_svg(self, points: list[StaticMapPoint]) -> str:
        width = 900
        height = 520
        padding = 72
        title_y = 42
        footer_y = height - 24

        if not points:
            return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="{width / 2}" y="{title_y}" text-anchor="middle" font-size="26" font-weight="700" fill="#1d1d1f">行程路线示意图</text>
  <rect x="90" y="130" width="720" height="220" rx="18" fill="#f6f8f7" stroke="#d8e2df"/>
  <text x="{width / 2}" y="248" text-anchor="middle" font-size="20" fill="#68635c">暂无可视化地图点位</text>
  <text x="{width / 2}" y="{footer_y}" text-anchor="middle" font-size="14" fill="#68635c">地图服务不可用时生成的简化路线图</text>
</svg>"""

        longitudes = [point.longitude for point in points]
        latitudes = [point.latitude for point in points]
        min_lng, max_lng = min(longitudes), max(longitudes)
        min_lat, max_lat = min(latitudes), max(latitudes)
        lng_span = max(max_lng - min_lng, 0.000001)
        lat_span = max(max_lat - min_lat, 0.000001)
        chart_top = 80
        chart_bottom = height - 70
        chart_height = chart_bottom - chart_top
        chart_width = width - padding * 2

        def project(point: StaticMapPoint) -> tuple[float, float]:
            x = padding + (((point.longitude or 0) - min_lng) / lng_span) * chart_width
            y = chart_bottom - (((point.latitude or 0) - min_lat) / lat_span) * chart_height
            return round(x, 2), round(y, 2)

        projected = [(point, *project(point)) for point in points]
        path_data = " ".join(f"{x},{y}" for _, x, y in projected)
        line = f'<polyline points="{path_data}" fill="none" stroke="#12796f" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'

        point_nodes = []
        for index, (point, x, y) in enumerate(projected, start=1):
            label_x = min(x + 12, width - 220)
            label_y = y - 12 if y > chart_top + 30 else y + 28
            name = escape(point.name or f"点位 {index}")
            point_nodes.append(
                f"""<g>
  <circle cx="{x}" cy="{y}" r="12" fill="#12796f" stroke="#ffffff" stroke-width="4"/>
  <text x="{x}" y="{y + 5}" text-anchor="middle" font-size="12" font-weight="700" fill="#ffffff">{index}</text>
  <text x="{label_x}" y="{label_y}" font-size="14" font-weight="700" fill="#1d1d1f">{index}. {name}</text>
</g>"""
            )

        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="{width / 2}" y="{title_y}" text-anchor="middle" font-size="26" font-weight="700" fill="#1d1d1f">行程路线示意图</text>
  <rect x="32" y="64" width="{width - 64}" height="{height - 118}" rx="20" fill="#f8fbfa" stroke="#d8e2df"/>
  {line}
  {"".join(point_nodes)}
  <text x="{width / 2}" y="{footer_y}" text-anchor="middle" font-size="14" fill="#68635c">地图服务不可用时生成的简化路线图</text>
</svg>"""


map_export_service = MapExportService()
