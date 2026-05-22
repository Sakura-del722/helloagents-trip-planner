import json
from datetime import date, timedelta
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from app.config import settings


class WeatherTool:
    """Weather query wrapper — real Amap weather API with deterministic mock fallback."""

    def __init__(self, use_mock: bool | None = None) -> None:
        self.use_mock = settings.use_mock_tools if use_mock is None else use_mock
        self.last_mode = "not_started"
        self.last_error: str | None = None

    def get_weather(self, destination: str, start_date: str, end_date: str) -> list[dict]:
        if self.use_mock or not settings.amap_api_key:
            self.last_mode = "mock"
            self.last_error = "USE_MOCK_TOOLS=true or AMAP_API_KEY missing"
            return self._mock_weather(destination, start_date, end_date)

        try:
            real_result = self._real_weather(destination, start_date, end_date)
            if real_result:
                self.last_mode = "real"
                self.last_error = None
                return real_result
        except (OSError, URLError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            pass

        self.last_mode = "mock_fallback"
        self.last_error = "Real weather API unavailable, fallback to mock"
        return self._mock_weather(destination, start_date, end_date)

    def _real_weather(self, destination: str, start_date: str, end_date: str) -> list[dict] | None:
        adcode = self._get_adcode(destination)
        if not adcode:
            self.last_error = "Cannot resolve adcode for destination"
            return None

        forecast_data = self._fetch_weather(adcode, extensions="all")
        if not forecast_data:
            return None

        forecasts = forecast_data.get("forecasts", [])
        if not forecasts:
            return None

        casts = forecasts[0].get("casts", [])
        if casts:
            return self._match_forecasts(casts, start_date, end_date)

        live_data = self._fetch_weather(adcode, extensions="base")
        if live_data and live_data.get("lives"):
            return self._build_from_live(live_data["lives"][0], start_date, end_date)

        return None

    def _get_adcode(self, destination: str) -> str:
        from app.tools.amap_tool import AmapTool

        amap = AmapTool(api_key=settings.amap_api_key, use_mock=self.use_mock)
        result = amap.geocode(destination)
        if result and result.get("adcode"):
            return result["adcode"]
        return ""

    def _fetch_weather(self, adcode: str, extensions: str) -> dict | None:
        try:
            params = urlencode({
                "key": settings.amap_api_key,
                "city": adcode,
                "extensions": extensions,
            })
            with urlopen(
                f"https://restapi.amap.com/v3/weather/weatherInfo?{params}",
                timeout=5,
            ) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (OSError, URLError, ValueError, json.JSONDecodeError):
            return None

        if str(data.get("status")) != "1":
            return None
        return data

    def _match_forecasts(self, casts: list[dict], start_date: str, end_date: str) -> list[dict]:
        dates = self._trip_dates(start_date, end_date)
        forecast_map: dict[str, dict] = {}
        for cast in casts:
            cast_date = cast.get("date", "")
            if cast_date:
                forecast_map[cast_date] = cast

        results: list[dict] = []
        last_cast: dict | None = None
        for trip_date in dates:
            cast = forecast_map.get(trip_date)
            if cast:
                last_cast = cast
                results.append(self._cast_to_weather(cast, trip_date))
            elif last_cast:
                results.append(self._cast_to_weather(last_cast, trip_date))
            else:
                results.append(self._generic_day(trip_date))

        return results

    def _build_from_live(self, live: dict, start_date: str, end_date: str) -> list[dict]:
        live_weather = live.get("weather", "多云")
        live_temp = live.get("temperature", "22")
        report_time = live.get("reporttime", "")

        dates = self._trip_dates(start_date, end_date)
        return [
            {
                "date": trip_date,
                "condition": live_weather,
                "temperature": f"{live_temp}°C",
                "suggestion": (
                    f"当前为实时天气参考（{report_time}），"
                    f"建议出发前再次确认天气。{self._suggestion_for(live_weather)}"
                ),
            }
            for trip_date in dates
        ]

    def _cast_to_weather(self, cast: dict, trip_date: str) -> dict:
        day_weather = cast.get("dayweather", "多云")
        night_weather = cast.get("nightweather", "多云")
        day_temp = cast.get("daytemp", "22")
        night_temp = cast.get("nighttemp", "15")

        condition = day_weather
        if day_weather != night_weather:
            condition = f"{day_weather}转{night_weather}"

        temperature = f"{night_temp}-{day_temp}°C"

        suggestion = self._suggestion_for(condition)
        report_date = cast.get("date", "")
        if report_date:
            suggestion = f"预报日期 {report_date}。{suggestion}"

        return {
            "date": trip_date,
            "condition": condition,
            "temperature": temperature,
            "suggestion": suggestion,
        }

    def _suggestion_for(self, condition: str) -> str:
        condition_lower = condition.lower() if condition else ""

        if any(kw in condition for kw in ("雷", "暴雨")):
            return "建议减少户外高处或江边活动，预留室内备选计划，注意出行安全。"
        if any(kw in condition for kw in ("雨",)):
            return "建议携带雨具，减少户外停留，预留室内备选活动。"
        if any(kw in condition for kw in ("雪",)):
            return "注意保暖防滑，减少户外陡峭路段，建议穿着防滑鞋具。"
        if any(kw in condition for kw in ("大风", "沙尘")):
            return "建议减少户外高处或江边活动，注意防风保暖。"
        if any(kw in condition for kw in ("晴")):
            return "日照较好，注意防晒并及时补水，避免正午长时间户外活动。"
        if any(kw in condition for kw in ("高温")):
            return "注意防暑降温，避免正午户外活动，建议多安排室内游览。"
        if any(kw in condition for kw in ("低温", "寒")):
            return "注意保暖，建议穿着厚外套，减少早晚户外停留时间。"
        if any(kw in condition for kw in ("阴", "多云")):
            return "适合城市步行游览，体感较舒适，仍建议随身携带轻便外套。"

        return "适合城市步行游览，建议出发前再次确认实时天气。"

    def _generic_day(self, trip_date: str) -> dict:
        return {
            "date": trip_date,
            "condition": "多云",
            "temperature": "18-26°C",
            "suggestion": f"预报日期 {trip_date} 暂无详细天气，建议出发前再次确认实时天气。",
        }

    def _mock_weather(self, destination: str, start_date: str, end_date: str) -> list[dict]:
        dates = self._trip_dates(start_date, end_date)
        conditions = ["多云", "晴", "小雨", "阴"]
        suggestions = [
            "适合步行游览，建议携带轻便外套。",
            "日照较好，注意防晒并及时补水。",
            "建议携带雨具，并预留室内备选点。",
            "适合安排文化街区和轻量户外活动。",
        ]

        return [
            {
                "date": trip_date,
                "condition": conditions[index % len(conditions)],
                "temperature": f"{18 + index}-{26 + index}°C",
                "suggestion": f"{destination}当日天气为模拟数据。{suggestions[index % len(suggestions)]}",
            }
            for index, trip_date in enumerate(dates)
        ]

    def _trip_dates(self, start_date: str, end_date: str) -> list[str]:
        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except ValueError:
            fallback_start = start_date or "Day 1"
            fallback_end = end_date if end_date and end_date != fallback_start else f"{fallback_start} Day 2"
            return [fallback_start, fallback_end]

        if end < start:
            end = start + timedelta(days=1)

        dates = [(start + timedelta(days=offset)).isoformat() for offset in range((end - start).days + 1)]
        if len(dates) < 2:
            dates.append((start + timedelta(days=1)).isoformat())

        return dates
