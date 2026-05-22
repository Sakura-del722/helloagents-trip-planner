import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from app.config import settings


class AmapTool:
    """Map-related tool wrapper with real Amap Web API calls and mock fallback."""

    def __init__(self, api_key: str | None = None, use_mock: bool | None = None) -> None:
        self.api_key = api_key or settings.amap_api_key
        self.use_mock = settings.use_mock_tools if use_mock is None else use_mock
        self.last_search_mode = "not_started"
        self.last_search_error: str | None = None
        self.last_geocode_mode = "not_started"
        self.last_geocode_error: str | None = None

    def search_pois(self, destination: str, keywords: list[str]) -> list[dict]:
        if self.use_mock or not self.api_key:
            self.last_search_mode = "mock"
            self.last_search_error = "USE_MOCK_TOOLS=true or AMAP_API_KEY missing"
            return self._mock_pois(destination, keywords)

        real_results: list[dict] = []
        search_keywords = keywords or ["景点"]

        for keyword in search_keywords:
            try:
                keyword_results = self._search_real_pois(destination, keyword)
                real_results.extend(keyword_results)
            except (OSError, URLError, ValueError, KeyError, TimeoutError):
                self.last_search_error = f"POI search failed for keyword: {keyword}"

        deduped_results = self._dedupe_pois(real_results)
        if len(deduped_results) >= 6:
            self.last_search_mode = "real"
            return deduped_results

        mock_results = self._mock_pois(destination, keywords)
        merged_results = self._merge_with_mock(deduped_results, mock_results)

        self.last_search_mode = "real_with_mock_fallback" if deduped_results else "mock_fallback"
        if not self.last_search_error and len(deduped_results) < 6:
            self.last_search_error = f"Real POI result count below minimum: {len(deduped_results)}"

        return merged_results

    def geocode(self, address: str) -> dict | None:
        if self.use_mock or not self.api_key:
            self.last_geocode_mode = "mock"
            self.last_geocode_error = "USE_MOCK_TOOLS=true or AMAP_API_KEY missing"
            return self._mock_geocode(address)

        try:
            params = urlencode({"key": self.api_key, "address": address})
            data = self._get_json(f"https://restapi.amap.com/v3/geocode/geo?{params}")
            if data.get("status") != "1":
                self.last_geocode_mode = "failed"
                self.last_geocode_error = self._safe_amap_error(data)
                return None

            geocodes = data.get("geocodes", [])
            if not geocodes:
                self.last_geocode_mode = "failed"
                self.last_geocode_error = "No geocode result"
                return None

            location = geocodes[0].get("location", "")
            longitude_text, latitude_text = location.split(",", 1)
            adcode = geocodes[0].get("adcode") or ""
            self.last_geocode_mode = "real"
            self.last_geocode_error = None
            return {
                "latitude": round(float(latitude_text), 6),
                "longitude": round(float(longitude_text), 6),
                "formatted_address": geocodes[0].get("formatted_address") or address,
                "adcode": adcode,
            }
        except (OSError, URLError, ValueError, KeyError, TimeoutError):
            self.last_geocode_mode = "failed"
            self.last_geocode_error = "Geocode request or parsing failed"
            return None

    def plan_route(self, points: list[dict]) -> dict:
        valid_points = [
            point for point in points if point.get("latitude") is not None and point.get("longitude") is not None
        ]
        return {
            "source": "mock",
            "point_count": len(valid_points),
            "estimated_duration": f"{max(len(valid_points) - 1, 0) * 35} 分钟",
            "segments": [
                {
                    "from": valid_points[index].get("name", f"点位 {index + 1}"),
                    "to": valid_points[index + 1].get("name", f"点位 {index + 2}"),
                    "transport": "公共交通/步行组合",
                }
                for index in range(max(len(valid_points) - 1, 0))
            ],
        }

    def _search_real_pois(self, destination: str, keyword: str) -> list[dict]:
        params = urlencode(
            {
                "key": self.api_key,
                "city": destination,
                "keywords": keyword or "景点",
                "offset": 6,
                "page": 1,
                "extensions": "base",
                "citylimit": "false",
            }
        )
        data = self._get_json(f"https://restapi.amap.com/v3/place/text?{params}")

        if data.get("status") != "1":
            self.last_search_error = self._safe_amap_error(data)
            return []

        parsed = [self._parse_amap_poi(poi, index) for index, poi in enumerate(data.get("pois", []))]
        return [poi for poi in parsed if poi]

    def _get_json(self, url: str) -> dict:
        with urlopen(url, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))

    def _parse_amap_poi(self, poi: dict, index: int) -> dict | None:
        try:
            location = poi.get("location")
            if not location:
                return None

            longitude_text, latitude_text = location.split(",", 1)
            return {
                "name": poi.get("name") or "未命名 POI",
                "description": poi.get("type") or "高德地图 POI 搜索结果。",
                "address": poi.get("address") or poi.get("adname") or "地址待定",
                "duration": "1.5 小时",
                "ticket_price": 0.0,
                "latitude": round(float(latitude_text), 6),
                "longitude": round(float(longitude_text), 6),
                "recommended_time": self._recommended_time(index),
            }
        except (TypeError, ValueError):
            return None

    def _dedupe_pois(self, pois: list[dict]) -> list[dict]:
        deduped: list[dict] = []
        seen: set[tuple[str, str]] = set()

        for poi in pois:
            key = (str(poi.get("name") or ""), str(poi.get("address") or ""))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(poi)

        return deduped

    def _merge_with_mock(self, real_results: list[dict], mock_results: list[dict]) -> list[dict]:
        merged = list(real_results)
        seen_names = {str(item.get("name") or "") for item in merged}

        for item in mock_results:
            name = str(item.get("name") or "")
            if name in seen_names:
                continue
            merged.append(item)
            seen_names.add(name)
            if len(merged) >= 6:
                break

        return merged

    def _safe_amap_error(self, data: dict) -> str:
        status = data.get("status", "unknown")
        info = data.get("info", "unknown")
        infocode = data.get("infocode", "unknown")
        return f"Amap API status={status}, info={info}, infocode={infocode}"

    def _mock_pois(self, destination: str, keywords: list[str]) -> list[dict]:
        cleaned_destination = destination.strip() or "目的地"
        preference_text = "、".join(keywords) if keywords else "城市漫游"

        if cleaned_destination == "重庆":
            return [
                self._poi("解放碑", f"重庆核心商圈地标，适合结合{preference_text}安排城市步行。", "重庆市渝中区解放碑商圈", "1.5 小时", 0.0, 29.56301, 106.57568, "09:30"),
                self._poi("洪崖洞", "山城夜景代表点，适合傍晚后观景和拍照。", "重庆市渝中区嘉陵江滨江路 88 号", "2 小时", 0.0, 29.56211, 106.58355, "19:00"),
                self._poi("磁器口", "老街氛围浓厚，适合体验小吃、茶馆和传统街巷。", "重庆市沙坪坝区磁南街 1 号", "2.5 小时", 0.0, 29.58108, 106.45052, "10:00"),
                self._poi("李子坝", "轻轨穿楼观景点，适合作为短暂停留的城市交通体验。", "重庆市渝中区李子坝正街", "40 分钟", 0.0, 29.55284, 106.5387, "14:00"),
                self._poi("鹅岭二厂", "文创园区和山城观景结合，适合拍照、咖啡和轻量休息。", "重庆市渝中区鹅岭正街 1 号", "2 小时", 0.0, 29.5525, 106.5316, "15:30"),
                self._poi("长江索道", "横跨长江的经典体验，适合串联南岸和渝中行程。", "重庆市渝中区新华路 151 号", "1 小时", 30.0, 29.55717, 106.58062, "16:30"),
                self._poi("南山一棵树", "俯瞰重庆城市夜景的经典观景台。", "重庆市南岸区南山植物园路", "1.5 小时", 30.0, 29.55563, 106.60981, "20:00"),
                self._poi("人民大礼堂", "重庆代表性建筑，适合了解城市历史与建筑风貌。", "重庆市渝中区人民路 173 号", "1 小时", 10.0, 29.56359, 106.55274, "11:00"),
            ]

        templates = [
            ("城市地标", "适合快速了解城市核心区域。", "市中心地标区域", "2 小时", 80.0, "09:30"),
            ("历史文化街区", "适合步行探索和体验本地生活气息。", "历史文化街区", "2.5 小时", 60.0, "10:30"),
            ("观景公园", "节奏轻松，适合作为下午休整点。", "城市观景公园", "1.5 小时", 30.0, "15:00"),
            ("本地市集", "适合结合餐饮和购物体验本地烟火气。", "本地市集街区", "1.5 小时", 0.0, "12:00"),
            ("艺术文创区", "适合拍照、咖啡和轻量文化体验。", "艺术文创园", "2 小时", 40.0, "16:00"),
            ("夜景步道", "适合晚间散步和城市夜景观赏。", "城市夜景步道", "1.5 小时", 0.0, "19:30"),
        ]

        return [
            self._poi(
                name=f"{cleaned_destination}{name}",
                description=f"{description}偏好参考：{preference_text}。",
                address=f"{cleaned_destination}{address}",
                duration=duration,
                ticket_price=ticket_price,
                latitude=round(31.2204 + index * 0.012, 6),
                longitude=round(121.4707 + index * 0.01, 6),
                recommended_time=recommended_time,
            )
            for index, (name, description, address, duration, ticket_price, recommended_time) in enumerate(templates)
        ]

    def _mock_geocode(self, address: str) -> dict | None:
        known_points = {
            "重庆": (29.5618, 106.5743, "500000"),
            "解放碑": (29.56301, 106.57568, "500000"),
            "洪崖洞": (29.56211, 106.58355, "500000"),
            "磁器口": (29.58108, 106.45052, "500000"),
        }
        for keyword, (latitude, longitude, adcode) in known_points.items():
            if keyword in address:
                return {
                    "latitude": latitude,
                    "longitude": longitude,
                    "formatted_address": address,
                    "adcode": adcode,
                }

        seed = sum(ord(char) for char in address) % 1000
        return {
            "latitude": round(31.2 + seed / 100000, 6),
            "longitude": round(121.4 + seed / 100000, 6),
            "formatted_address": address,
            "adcode": "",
        }

    def _poi(
        self,
        name: str,
        description: str,
        address: str,
        duration: str,
        ticket_price: float,
        latitude: float,
        longitude: float,
        recommended_time: str,
    ) -> dict:
        return {
            "name": name,
            "description": description,
            "address": address,
            "duration": duration,
            "ticket_price": ticket_price,
            "latitude": latitude,
            "longitude": longitude,
            "recommended_time": recommended_time,
        }

    def _recommended_time(self, index: int) -> str:
        times = ["09:30", "10:30", "14:00", "15:30", "16:30", "19:30"]
        return times[index % len(times)]
