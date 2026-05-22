from uuid import NAMESPACE_URL, uuid5

from app.agents.food_agent import FoodSearchAgent, FoodSpot
from app.agents.hotel_agent import HotelRecommendAgent
from app.agents.scenic_agent import ScenicSearchAgent, ScenicSpot
from app.agents.weather_agent import DailyWeather, WeatherQueryAgent
from app.models.trip import ItineraryDay, ItineraryItem, MapPoint, TripGenerateRequest, TripPlanResponse
from app.services.budget_service import BudgetService


class PlannerCoordinatorAgent:
    """Coordinates scenic, food, hotel, and weather agents to assemble a complete TripPlanResponse."""

    food_pref_keywords = ("美食", "火锅", "小吃", "夜市", "餐厅", "特色餐厅", "本地菜")
    night_pref_keywords = ("夜景", "夜游", "灯光", "观景")

    def __init__(
        self,
        scenic_agent: ScenicSearchAgent | None = None,
        food_agent: FoodSearchAgent | None = None,
        weather_agent: WeatherQueryAgent | None = None,
        hotel_agent: HotelRecommendAgent | None = None,
        budget_service: BudgetService | None = None,
    ) -> None:
        self.scenic_agent = scenic_agent or ScenicSearchAgent()
        self.food_agent = food_agent or FoodSearchAgent()
        self.weather_agent = weather_agent or WeatherQueryAgent()
        self.hotel_agent = hotel_agent or HotelRecommendAgent()
        self.budget_service = budget_service or BudgetService()

    def generate(self, payload: TripGenerateRequest) -> TripPlanResponse:
        scenic_spots = self.scenic_agent.search(payload.destination, payload.preferences)
        food_spots = self.food_agent.search(payload.destination, payload.preferences)
        daily_weather = self.weather_agent.query(payload.destination, payload.start_date, payload.end_date)
        hotel = self.hotel_agent.recommend(payload.destination, payload.budget, payload.people_count)

        days = self._build_days(
            destination=payload.destination,
            scenic_spots=scenic_spots,
            food_spots=food_spots,
            daily_weather=daily_weather,
            preferences=payload.preferences,
        )
        map_points = self._build_map_points(days)
        budget_summary = self.budget_service.calculate(
            days=days,
            people_count=payload.people_count,
            hotel=hotel,
            budget_limit=payload.budget,
        )

        return TripPlanResponse(
            trip_id=self._build_trip_id(payload),
            destination=payload.destination,
            start_date=payload.start_date,
            end_date=payload.end_date,
            people_count=payload.people_count,
            preferences=payload.preferences,
            days=days,
            hotel=hotel,
            budget_summary=budget_summary,
            map_points=map_points,
        )

    def _build_days(
        self,
        destination: str,
        scenic_spots: list[ScenicSpot],
        food_spots: list[FoodSpot],
        daily_weather: list[DailyWeather],
        preferences: list[str],
    ) -> list[ItineraryDay]:
        days: list[ItineraryDay] = []
        has_night_pref = any(kw in " ".join(preferences) for kw in self.night_pref_keywords)

        for index, weather_day in enumerate(daily_weather):
            items: list[ItineraryItem] = []

            # 上午：景点
            morning_spot = scenic_spots[(index * 2) % len(scenic_spots)]
            items.append(self._scenic_to_item(morning_spot))

            # 中午：餐饮
            lunch_food = food_spots[index % len(food_spots)]
            items.append(self._food_to_item(lunch_food, time="12:00"))

            # 下午：景点
            afternoon_spot = scenic_spots[(index * 2 + 1) % len(scenic_spots)]
            items.append(
                ItineraryItem(
                    time="13:30",
                    type="transport",
                    name="景点间交通",
                    description=f"从{morning_spot.name}前往{afternoon_spot.name}。",
                    address="路线待地图 API 接入后生成",
                    duration="40 分钟",
                    ticket_price=0.0,
                    latitude=None,
                    longitude=None,
                )
            )
            items.append(self._scenic_to_item(afternoon_spot))

            # 晚上：夜景 / 晚餐 / 自由活动
            has_evening_food = len(food_spots) > 1 and index % 2 == 0
            if has_evening_food:
                evening_food = food_spots[(index + 1) % len(food_spots)]
                items.append(self._food_to_item(evening_food, time="18:30"))
            elif has_night_pref:
                items.append(
                    ItineraryItem(
                        time="19:00",
                        type="free_time",
                        name=f"{destination}夜景游览",
                        description="根据当天实际位置选择附近夜景点或江边步道，避免额外跨区奔波。",
                        address=f"{destination}夜景区域",
                        duration="1.5 小时",
                        ticket_price=0.0,
                        latitude=round(afternoon_spot.latitude + 0.004, 6),
                        longitude=round(afternoon_spot.longitude + 0.004, 6),
                    )
                )
            else:
                items.append(
                    ItineraryItem(
                        time="18:00",
                        type="free_time",
                        name=f"{destination}自由活动",
                        description="预留弹性时间，可按天气、体力和兴趣调整。",
                        address=f"{destination}核心商圈",
                        duration="1.5 小时",
                        ticket_price=0.0,
                        latitude=round(afternoon_spot.latitude + 0.004, 6),
                        longitude=round(afternoon_spot.longitude + 0.004, 6),
                    )
                )

            days.append(
                ItineraryDay(
                    day_index=index + 1,
                    date=weather_day.date,
                    title=f"{destination}第 {index + 1} 天行程",
                    items=items,
                    weather=weather_day.weather,
                )
            )

        return days

    def _scenic_to_item(self, spot: ScenicSpot) -> ItineraryItem:
        return ItineraryItem(
            time=spot.recommended_time,
            type="spot",
            name=spot.name,
            description=spot.description,
            address=spot.address,
            duration=spot.duration,
            ticket_price=spot.ticket_price,
            latitude=spot.latitude,
            longitude=spot.longitude,
        )

    def _food_to_item(self, food: FoodSpot, time: str) -> ItineraryItem:
        return ItineraryItem(
            time=time,
            type="restaurant",
            name=food.name,
            description=food.description,
            address=food.address,
            duration=food.duration,
            ticket_price=food.ticket_price,
            latitude=food.latitude,
            longitude=food.longitude,
        )

    def _build_map_points(self, days: list[ItineraryDay]) -> list[MapPoint]:
        points: list[MapPoint] = []

        for day in days:
            for item in day.items:
                if item.latitude is None or item.longitude is None:
                    continue

                points.append(
                    MapPoint(
                        name=item.name,
                        type=item.type,
                        day_index=day.day_index,
                        latitude=item.latitude,
                        longitude=item.longitude,
                        address=item.address,
                    )
                )

        return points

    def _build_trip_id(self, payload: TripGenerateRequest) -> str:
        preference_text = "、".join(payload.preferences) if payload.preferences else "城市漫游"
        return str(
            uuid5(
                NAMESPACE_URL,
                f"{payload.destination}:{payload.start_date}:{payload.end_date}:{payload.people_count}:{preference_text}",
            )
        )
