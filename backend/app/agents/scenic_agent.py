from dataclasses import dataclass

from app.tools.amap_tool import AmapTool


@dataclass(frozen=True)
class ScenicSpot:
    name: str
    description: str
    address: str
    duration: str
    ticket_price: float
    latitude: float
    longitude: float
    recommended_time: str


class ScenicSearchAgent:
    """Searches scenic POIs (spots/landmarks only, no restaurants) through AmapTool."""

    food_pref_keywords = ("美食", "火锅", "小吃", "夜市", "餐厅", "特色餐厅", "本地菜")
    night_pref_keywords = ("夜景", "夜游", "灯光", "观景")
    culture_pref_keywords = ("文化", "历史", "博物馆", "古镇", "人文")

    def __init__(self, amap_tool: AmapTool | None = None) -> None:
        self.amap_tool = amap_tool or AmapTool()

    def search(self, destination: str, preferences: list[str]) -> list[ScenicSpot]:
        cleaned_destination = destination.strip() or "目的地"
        keywords = self._scenic_keywords(preferences)
        poi_items = self.amap_tool.search_pois(cleaned_destination, keywords)
        spots = [spot for poi in poi_items if (spot := self._to_spot(poi))]

        if len(spots) < 6:
            fallback_tool = AmapTool(use_mock=True)
            fallback_items = fallback_tool.search_pois(cleaned_destination, keywords)
            existing_names = {spot.name for spot in spots}
            spots.extend(
                spot
                for poi in fallback_items
                if (spot := self._to_spot(poi)) and spot.name not in existing_names
            )

        return spots

    def _scenic_keywords(self, preferences: list[str]) -> list[str]:
        pref_text = " ".join(preferences)
        keywords: list[str] = []

        if any(kw in pref_text for kw in self.night_pref_keywords):
            keywords.extend(["夜景", "观景台", "江景", "地标"])
        if any(kw in pref_text for kw in self.culture_pref_keywords):
            keywords.extend(["博物馆", "历史建筑", "古镇", "寺庙", "园林", "古迹", "名人故居"])

        if not keywords:
            keywords = ["景点", "风景名胜", "公园", "地标"]
        elif len(keywords) < 4:
            keywords.extend(["景点", "公园"])

        return keywords

    _non_scenic_types = (
        "餐饮", "餐厅", "火锅", "小吃", "烧烤", "串串", "面馆", "咖啡", "茶饮",
        "奶茶", "汉堡", "快餐", "酒店", "宾馆", "民宿", "客栈", "住宿",
        "银行", "医院", "药店", "超市", "便利店", "公厕", "加油站",
        "公司企业", "政府机构", "生活服务", "汽车", "4S店", "美发",
        "行政区划", "地名地址", "门牌号",
    )

    def _to_spot(self, item: dict) -> ScenicSpot | None:
        try:
            name = str(item.get("name") or "")
            description = str(item.get("description") or "")

            if self._is_non_scenic(name, description):
                return None

            return ScenicSpot(
                name=name or "未命名景点",
                description=description or "模拟景点数据。",
                address=str(item.get("address") or "地址待定"),
                duration=str(item.get("duration") or "1.5 小时"),
                ticket_price=float(item.get("ticket_price") or 0.0),
                latitude=float(item["latitude"]),
                longitude=float(item["longitude"]),
                recommended_time=str(item.get("recommended_time") or "09:30"),
            )
        except (KeyError, TypeError, ValueError):
            return None

    def _is_non_scenic(self, name: str, description: str) -> bool:
        check_text = f"{name} {description}"
        if any(kw in check_text for kw in self._non_scenic_types):
            return True
        if len(name.strip()) <= 3 and any(name.strip().endswith(suffix) for suffix in ("区", "县", "市")):
            return True
        return False
