from dataclasses import dataclass

from app.models.trip import WeatherInfo
from app.tools.weather_tool import WeatherTool


@dataclass(frozen=True)
class DailyWeather:
    date: str
    weather: WeatherInfo


class WeatherQueryAgent:
    """Queries weather through WeatherTool and converts it into itinerary weather models."""

    def __init__(self, weather_tool: WeatherTool | None = None) -> None:
        self.weather_tool = weather_tool or WeatherTool()

    def query(self, destination: str, start_date: str, end_date: str) -> list[DailyWeather]:
        weather_items = self.weather_tool.get_weather(destination, start_date, end_date)
        return [
            DailyWeather(
                date=str(item.get("date") or f"Day {index + 1}"),
                weather=WeatherInfo(
                    condition=str(item.get("condition") or "多云"),
                    temperature=str(item.get("temperature") or "18-26°C"),
                    suggestion=str(item.get("suggestion") or "天气为模拟数据，请按实际情况调整。"),
                ),
            )
            for index, item in enumerate(weather_items)
        ]
