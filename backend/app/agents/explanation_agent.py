import json
from collections import defaultdict
from typing import Any

from pydantic import ValidationError

from app.config import settings
from app.models.explanation import DayExplanation, ItineraryExplanationResponse
from app.models.trip import ItineraryDay, ItineraryItem, TripPlanResponse
from app.tools.llm_tool import LLMTool


class ItineraryExplanationAgent:
    """Generates natural-language itinerary explanations with LLM-first and rule fallback behavior."""

    food_keywords = ("美食", "餐饮", "火锅", "餐厅", "小吃", "早餐", "午餐", "晚餐")
    night_keywords = ("夜景", "夜游", "灯光", "观景")
    culture_keywords = ("文化", "历史", "博物馆", "古镇", "人文")
    outdoor_weather_keywords = ("雨", "雷", "暴雨", "大风", "雪", "高温", "低温", "寒", "沙尘")

    def __init__(self, llm_tool: LLMTool | None = None) -> None:
        self.llm_tool = llm_tool or LLMTool()

    def explain(self, trip_plan: TripPlanResponse) -> ItineraryExplanationResponse:
        llm_response = self._try_llm_explanation(trip_plan)
        if llm_response:
            return llm_response
        return self._rule_fallback(trip_plan)

    def _try_llm_explanation(self, trip_plan: TripPlanResponse) -> ItineraryExplanationResponse | None:
        if settings.use_mock_tools or not settings.llm_api_key:
            return None

        try:
            raw_text = self.llm_tool.generate_text(self._build_prompt(trip_plan))
            data = self._parse_json(raw_text)
            data["source"] = "llm"
            return ItineraryExplanationResponse.model_validate(data)
        except (OSError, ValueError, TypeError, json.JSONDecodeError, ValidationError, KeyError):
            return None

    def _build_prompt(self, trip_plan: TripPlanResponse) -> str:
        trip_summary = {
            "destination": trip_plan.destination,
            "start_date": trip_plan.start_date,
            "end_date": trip_plan.end_date,
            "people_count": trip_plan.people_count,
            "preferences": trip_plan.preferences,
            "hotel": {
                "name": trip_plan.hotel.name,
                "address": trip_plan.hotel.address,
                "price_per_night": trip_plan.hotel.price_per_night,
            },
            "budget_summary": trip_plan.budget_summary.model_dump(),
            "map_points_count": len(trip_plan.map_points),
            "days": [
                {
                    "day_index": day.day_index,
                    "date": day.date,
                    "title": day.title,
                    "weather": day.weather.model_dump(),
                    "items": [
                        {
                            "time": item.time,
                            "type": item.type,
                            "name": item.name,
                            "description": item.description,
                            "address": item.address,
                            "duration": item.duration,
                            "ticket_price": item.ticket_price,
                        }
                        for item in day.items
                    ],
                }
                for day in trip_plan.days
            ],
        }

        return (
            "你是智能旅行助手，请只基于给定 TripPlanResponse 生成中文行程解释，不要编造不存在的景点，"
            "不要新增过多额外地点。请返回严格 JSON，不要包含 Markdown 或额外说明。"
            "JSON 字段必须完全匹配：overview, travel_style, suitable_for, day_explanations, "
            "budget_advice, route_advice, weather_advice, packing_tips, final_tips, source。"
            "day_explanations 的每一项字段必须包含：day_index, title, route_logic, highlights, "
            "food_suggestion, time_advice, optimization_tip。source 固定返回 llm。"
            f"\nTripPlanResponse 摘要：{json.dumps(trip_summary, ensure_ascii=False)}"
        )

    def _parse_json(self, raw_text: str) -> dict[str, Any]:
        text = raw_text.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:].strip()

        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("LLM response does not contain a JSON object")

        parsed = json.loads(text[start : end + 1])
        if not isinstance(parsed, dict):
            raise ValueError("LLM response JSON is not an object")
        return parsed

    def _rule_fallback(self, trip_plan: TripPlanResponse) -> ItineraryExplanationResponse:
        day_count = len(trip_plan.days)
        travel_style = self._travel_style(trip_plan.preferences)
        suitable_for = self._suitable_for(trip_plan, travel_style)
        day_explanations = [self._day_explanation(day, trip_plan) for day in trip_plan.days]

        return ItineraryExplanationResponse(
            overview=self._overview(trip_plan, day_count, travel_style),
            travel_style=travel_style,
            suitable_for=suitable_for,
            day_explanations=day_explanations,
            budget_advice=self._budget_advice(trip_plan),
            route_advice=self._route_advice(trip_plan),
            weather_advice=self._weather_advice(trip_plan.days),
            packing_tips=self._packing_tips(trip_plan.days),
            final_tips=self._final_tips(trip_plan, travel_style),
            source="rule_fallback",
        )

    def _overview(self, trip_plan: TripPlanResponse, day_count: int, travel_style: str) -> str:
        preference_text = "、".join(trip_plan.preferences) if trip_plan.preferences else "城市体验"
        return (
            f"本次{trip_plan.destination}行程共 {day_count} 天，围绕{preference_text}展开，"
            f"整体风格偏{travel_style}。行程覆盖每日核心游览、餐饮安排、住宿与预算估算，"
            "适合在出发前进一步按体力、天气和交通情况微调。"
        )

    def _travel_style(self, preferences: list[str]) -> str:
        text = " ".join(preferences)
        styles: list[str] = []
        if any(keyword in text for keyword in self.food_keywords):
            styles.append("美食")
        if any(keyword in text for keyword in self.night_keywords):
            styles.append("夜景")
        if any(keyword in text for keyword in self.culture_keywords):
            styles.append("文化")
        if any(keyword in text for keyword in ("轻松", "休闲", "慢游")):
            styles.append("轻松游")
        if any(keyword in text for keyword in ("打卡", "热门", "网红")):
            styles.append("打卡游")

        if not styles:
            return "综合型"
        if len(styles) == 1:
            return styles[0]
        return " + ".join(styles)

    def _suitable_for(self, trip_plan: TripPlanResponse, travel_style: str) -> list[str]:
        result = ["首次到访游客", "朋友结伴"]
        if trip_plan.people_count == 2:
            result.append("情侣出行")
        if trip_plan.budget_summary.budget_limit <= 2500:
            result.append("学生党")
        if len(trip_plan.days) <= 3:
            result.append("城市周末游")
        if "美食" in travel_style:
            result.append("美食探索")
        return self._unique(result)[:5]

    def _day_explanation(self, day: ItineraryDay, trip_plan: TripPlanResponse) -> DayExplanation:
        highlights = self._day_highlights(day)
        route_logic = self._day_route_logic(day)
        return DayExplanation(
            day_index=day.day_index,
            title=day.title or f"Day {day.day_index}",
            route_logic=route_logic,
            highlights=highlights,
            food_suggestion=self._food_suggestion(day, trip_plan.destination),
            time_advice=self._time_advice(day),
            optimization_tip=self._optimization_tip(day),
        )

    def _day_highlights(self, day: ItineraryDay) -> list[str]:
        spot_names = [item.name for item in day.items if item.type == "spot" and item.name]
        restaurant_names = [item.name for item in day.items if self._is_food_item(item) and item.name]
        highlights = spot_names[:3]
        if restaurant_names:
            highlights.append(f"餐饮体验：{restaurant_names[0]}")
        if not highlights:
            highlights = [item.name for item in day.items[:3] if item.name]
        return highlights or ["保持轻松节奏，自由探索当地街区"]

    def _day_route_logic(self, day: ItineraryDay) -> str:
        point_count = sum(1 for item in day.items if item.latitude is not None and item.longitude is not None)
        if point_count >= 3:
            return f"Day {day.day_index} 按当前点位顺序串联 {point_count} 个可定位地点，适合结合地图路线逐段游览。"
        if point_count >= 1:
            return f"Day {day.day_index} 有部分地点可定位，建议围绕核心点位安排周边步行或短途交通。"
        return f"Day {day.day_index} 当前缺少可定位点位，建议出行前补充地址或经纬度以便导航。"

    def _food_suggestion(self, day: ItineraryDay, destination: str) -> str:
        food_items = [item.name for item in day.items if self._is_food_item(item)]
        if food_items:
            return f"当天已有餐饮安排，建议优先体验 {food_items[0]}，并根据排队情况预留用餐时间。"
        return f"当天未识别到明确餐饮点，建议补充一个{destination}本地特色餐厅或小吃街。"

    def _time_advice(self, day: ItineraryDay) -> str:
        item_count = len(day.items)
        if item_count > 6:
            return "当天安排较满，建议每个点之间至少预留 30 分钟机动时间。"
        if item_count <= 2:
            return "当天节奏较轻松，可以加入临近备选点，或保留更多休息时间。"
        return "当天节奏适中，建议上午安排核心景点，下午和晚上根据体力灵活调整。"

    def _optimization_tip(self, day: ItineraryDay) -> str:
        missing_coordinates = [item for item in day.items if item.type == "spot" and (item.latitude is None or item.longitude is None)]
        if missing_coordinates:
            return "建议为缺少坐标的景点补充地址或定位信息，方便地图展示和路线估算。"
        if self._has_bad_weather(day):
            return "天气可能影响户外体验，建议准备室内备选点或调整游览顺序。"
        if len(day.items) > 6:
            return "建议删减低优先级项目，避免交通和排队压缩游玩时间。"
        return "当前安排整体可行，出发前可根据营业时间和交通情况微调顺序。"

    def _budget_advice(self, trip_plan: TripPlanResponse) -> str:
        summary = trip_plan.budget_summary
        if summary.is_over_budget:
            over_amount = summary.total_cost - summary.budget_limit
            return (
                f"当前预计总费用约 {summary.total_cost:.0f} 元，超过预算约 {over_amount:.0f} 元。"
                "建议优先检查酒店、门票和交通费用，适当减少高票价项目。"
            )

        remaining = summary.budget_limit - summary.total_cost
        if summary.budget_limit > 0 and summary.total_cost > summary.budget_limit * 0.85:
            return (
                f"当前预计总费用约 {summary.total_cost:.0f} 元，预算余量约 {remaining:.0f} 元，整体略紧。"
                "建议保留一定现金流用于临时交通和排队替代方案。"
            )
        return f"当前预计总费用约 {summary.total_cost:.0f} 元，仍有约 {remaining:.0f} 元预算余量，费用压力较低。"

    def _route_advice(self, trip_plan: TripPlanResponse) -> str:
        points_by_day: dict[int, int] = defaultdict(int)
        for point in trip_plan.map_points:
            points_by_day[point.day_index] += 1

        if not trip_plan.map_points:
            return "当前没有可用于地图和路线估算的点位，建议补充重点景点坐标。"

        busiest_day, busiest_count = max(points_by_day.items(), key=lambda item: item[1])
        if busiest_count >= 5:
            return f"Day {busiest_day} 可定位点位较多，建议按区域聚合游览，减少跨区往返。"
        return "当前地图点位数量适中，建议以每日点位顺序作为基础路线，并结合实时交通微调。"

    def _weather_advice(self, days: list[ItineraryDay]) -> str:
        risky_days = [day for day in days if self._has_bad_weather(day)]
        if not risky_days:
            return "当前天气建议整体适合城市游览，仍建议出发前一天再次确认实时天气。"

        day_text = "、".join(f"Day {day.day_index}" for day in risky_days)
        weather_conditions = set()
        for day in risky_days:
            weather_conditions.add(day.weather.condition)

        if any(kw in str(weather_conditions) for kw in ("雷", "暴雨")):
            return (
                f"{day_text} 预报有强对流天气，户外活动存在安全风险。"
                "建议将户外景点替换为博物馆、商场或展览馆等室内活动，减少不必要的户外出行。"
            )
        if any(kw in str(weather_conditions) for kw in ("雨",)):
            return (
                f"{day_text} 预报有降雨，建议准备雨具，优先安排室内活动，"
                "户外景点尽量安排在雨停间隙或改为备选室内方案。"
            )
        if any(kw in str(weather_conditions) for kw in ("雪", "低温", "寒")):
            return (
                f"{day_text} 气温较低，建议减少户外停留时间，多安排室内场馆，注意保暖防滑。"
            )
        if any(kw in str(weather_conditions) for kw in ("高温",)):
            return (
                f"{day_text} 气温较高，建议避免正午户外活动，多安排室内游览，注意防暑补水。"
            )
        if any(kw in str(weather_conditions) for kw in ("大风", "沙尘")):
            return (
                f"{day_text} 预报有大风或沙尘，建议减少高处和江边等开阔地带活动，"
                "调整为室内或避风区域游览。"
            )
        return f"{day_text} 天气可能影响户外体验，建议准备室内备选方案。"

    def _packing_tips(self, days: list[ItineraryDay]) -> list[str]:
        tips = ["舒适的步行鞋", "充电宝", "身份证件", "常用药品"]
        weather_text = " ".join(f"{day.weather.condition} {day.weather.suggestion}" for day in days)

        if any(keyword in weather_text for keyword in ("雨", "雷", "暴雨")):
            tips.append("雨具（雨伞或雨衣）")

        if any(keyword in weather_text for keyword in ("晴", "晒", "高温")):
            tips.append("防晒用品（防晒霜、遮阳帽、墨镜）")

        if any(keyword in weather_text for keyword in ("低温", "寒", "雪", "冬")):
            tips.append("保暖衣物（厚外套、手套、围巾）")

        if any(keyword in weather_text for keyword in ("风",)):
            tips.append("防风外套")

        tips.append("舒适步行鞋")
        # Deduplicate by first appearance
        return self._unique(tips)

    def _final_tips(self, trip_plan: TripPlanResponse, travel_style: str) -> list[str]:
        tips = [
            "出发前确认景点开放时间、预约要求和门票价格。",
            "每日保留机动时间，避免交通或排队影响后续安排。",
            "优先把必去地点放在上午或体力较好的时段。",
        ]
        if "美食" in travel_style:
            tips.append("热门餐厅建议错峰用餐，必要时准备备选餐厅。")
        if trip_plan.budget_summary.is_over_budget:
            tips.append("当前预算存在压力，建议先调整酒店、门票或交通方案。")
        return tips[:5]

    def _is_food_item(self, item: ItineraryItem) -> bool:
        if item.type == "transport":
            return False
        text = f"{item.type} {item.name} {item.description}"
        return item.type == "restaurant" or any(keyword in text for keyword in self.food_keywords)

    def _has_bad_weather(self, day: ItineraryDay) -> bool:
        text = f"{day.weather.condition} {day.weather.suggestion}"
        return any(keyword in text for keyword in self.outdoor_weather_keywords)

    def _unique(self, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value for value in values if value))


itinerary_explanation_agent = ItineraryExplanationAgent()
