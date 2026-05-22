from dataclasses import dataclass

from app.tools.amap_tool import AmapTool


@dataclass(frozen=True)
class FoodSpot:
    name: str
    description: str
    address: str
    duration: str
    ticket_price: float
    latitude: float
    longitude: float
    recommended_time: str


class FoodSearchAgent:
    """Searches restaurant/food POIs through AmapTool and converts them into planner-ready food spots."""

    food_keywords = ("美食", "火锅", "小吃", "夜市", "餐厅", "特色餐厅", "本地菜")

    def __init__(self, amap_tool: AmapTool | None = None) -> None:
        self.amap_tool = amap_tool or AmapTool()

    def search(self, destination: str, preferences: list[str]) -> list[FoodSpot]:
        cleaned_destination = destination.strip() or "目的地"

        keywords = self._food_keywords_from_preferences(preferences)
        poi_items = self.amap_tool.search_pois(cleaned_destination, keywords)
        spots = [spot for poi in poi_items if (spot := self._to_food_spot(poi))]

        if len(spots) < 2:
            fallback_tool = AmapTool(use_mock=True)
            fallback_items = fallback_tool.search_pois(cleaned_destination, keywords)
            existing_names = {spot.name for spot in spots}
            spots.extend(
                spot
                for poi in fallback_items
                if (spot := self._to_food_spot(poi)) and spot.name not in existing_names
            )

        if not spots:
            spots = self._mock_food_spots(cleaned_destination)

        return spots

    def _food_keywords_from_preferences(self, preferences: list[str]) -> list[str]:
        pref_text = " ".join(preferences)
        keywords: list[str] = []

        if any(kw in pref_text for kw in ("火锅",)):
            keywords.append("火锅")
        if any(kw in pref_text for kw in ("小面", "面")):
            keywords.append("面馆")
        if any(kw in pref_text for kw in ("小吃", "夜市")):
            keywords.append("小吃")
        if any(kw in pref_text for kw in ("美食", "餐饮", "特色餐厅")):
            keywords.append("特色餐厅")

        if not keywords:
            keywords = ["美食", "餐厅"]

        return keywords

    _non_food_types = (
        "酒店", "宾馆", "民宿", "客栈", "住宿",
        "银行", "医院", "药店", "超市", "公厕", "加油站",
        "公司企业", "政府机构",
    )

    def _to_food_spot(self, item: dict) -> FoodSpot | None:
        try:
            name = str(item.get("name") or "")
            description = str(item.get("description") or "")

            check_text = f"{name} {description}"
            if any(kw in check_text for kw in self._non_food_types):
                return None

            return FoodSpot(
                name=name or "未命名餐饮",
                description=description or "本地推荐餐饮。",
                address=str(item.get("address") or "地址待定"),
                duration=str(item.get("duration") or "1 小时"),
                ticket_price=float(item.get("ticket_price") or 0.0),
                latitude=float(item["latitude"]),
                longitude=float(item["longitude"]),
                recommended_time=str(item.get("recommended_time") or "12:00"),
            )
        except (KeyError, TypeError, ValueError):
            return None

    def _mock_food_spots(self, destination: str) -> list[FoodSpot]:
        cleaned = destination.strip() or "目的地"

        if cleaned == "重庆":
            return [
                FoodSpot(
                    name="重庆火锅",
                    description="重庆代表性美食，麻辣鲜香，适合晚餐体验。偏好参考：美食。",
                    address="重庆市渝中区解放碑商圈",
                    duration="1.5 小时",
                    ticket_price=80.0,
                    latitude=29.5605,
                    longitude=106.5769,
                    recommended_time="18:30",
                ),
                FoodSpot(
                    name="重庆小面",
                    description="本地经典早餐或午餐，麻辣风味十足。",
                    address="重庆市渝中区较场口",
                    duration="40 分钟",
                    ticket_price=15.0,
                    latitude=29.5572,
                    longitude=106.5781,
                    recommended_time="12:00",
                ),
                FoodSpot(
                    name="八一好吃街",
                    description="解放碑核心美食街，集中重庆各类小吃和特色餐饮。",
                    address="重庆市渝中区八一路",
                    duration="1 小时",
                    ticket_price=40.0,
                    latitude=29.5622,
                    longitude=106.5775,
                    recommended_time="12:30",
                ),
                FoodSpot(
                    name="较场口夜市",
                    description="重庆知名夜间美食街区，适合晚餐和夜宵。",
                    address="重庆市渝中区较场口",
                    duration="1.5 小时",
                    ticket_price=60.0,
                    latitude=29.5578,
                    longitude=106.5803,
                    recommended_time="19:00",
                ),
            ]

        return [
            FoodSpot(
                name=f"{cleaned}本地风味餐厅",
                description=f"{cleaned}特色美食推荐，体验本地饮食文化。",
                address=f"{cleaned}核心美食街区",
                duration="1 小时",
                ticket_price=50.0,
                latitude=31.2204,
                longitude=121.4707,
                recommended_time="12:00",
            ),
            FoodSpot(
                name=f"{cleaned}夜市小吃街",
                description=f"{cleaned}夜间美食集中区，适合散步品尝。",
                address=f"{cleaned}夜市街区",
                duration="1 小时",
                ticket_price=30.0,
                latitude=31.2220,
                longitude=121.4730,
                recommended_time="19:00",
            ),
        ]
