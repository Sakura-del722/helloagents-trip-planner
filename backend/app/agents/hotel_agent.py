from app.models.trip import Hotel
from app.tools.amap_tool import AmapTool


class HotelRecommendAgent:
    """Recommends hotels — tries real Amap POI first, falls back to tier-based mock."""

    def __init__(self, amap_tool: AmapTool | None = None) -> None:
        self.amap_tool = amap_tool or AmapTool()

    def recommend(self, destination: str, budget: float, people_count: int) -> Hotel:
        cleaned_destination = destination.strip() or "目的地"
        per_person_budget = budget / max(people_count, 1)

        tier, price_per_night, tier_label = self._budget_tier(per_person_budget)

        real_hotel = self._search_real_hotel(cleaned_destination, tier_label)
        if real_hotel:
            real_hotel.price_per_night = price_per_night
            return real_hotel

        return self._mock_hotel(cleaned_destination, tier_label, tier, price_per_night)

    def _budget_tier(self, per_person_budget: float) -> tuple[str, float, str]:
        if per_person_budget < 1500:
            return "经济型", 260.0, "经济型酒店"
        if per_person_budget < 4000:
            return "舒适型", 520.0, "舒适型酒店"
        return "高档", 980.0, "高档酒店"

    def _search_real_hotel(self, destination: str, tier_label: str) -> Hotel | None:
        try:
            poi_items = self.amap_tool.search_pois(destination, ["酒店", "住宿"])
        except Exception:
            return None

        if not poi_items:
            return None

        for poi in poi_items:
            try:
                name = str(poi.get("name") or "")
                if not name:
                    continue
                address = str(poi.get("address") or f"{destination}住宿区域")
                return Hotel(
                    name=name,
                    address=address,
                    price_per_night=0.0,  # set by caller
                    latitude=float(poi.get("latitude")) if poi.get("latitude") is not None else None,
                    longitude=float(poi.get("longitude")) if poi.get("longitude") is not None else None,
                )
            except (KeyError, TypeError, ValueError):
                continue

        return None

    def _mock_hotel(self, destination: str, tier_label: str, tier: str, price_per_night: float) -> Hotel:
        if tier == "经济型":
            area = "交通便利区域"
        elif tier == "舒适型":
            area = "市中心精选区域"
        else:
            area = "核心商圈高品质区域"

        address = f"{destination}{area}"
        location = self.amap_tool.geocode(address) or {}

        return Hotel(
            name=f"{destination}{tier}{tier_label}",
            address=address,
            price_per_night=price_per_night,
            latitude=location.get("latitude"),
            longitude=location.get("longitude"),
        )
