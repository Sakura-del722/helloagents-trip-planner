import json
import math
from typing import Any

from pydantic import ValidationError

from app.config import settings
from app.models.chat_edit import TripChatEditResponse
from app.models.trip import ItineraryItem, MapPoint, TripPlanResponse
from app.services.budget_service import BudgetService
from app.tools.llm_tool import LLMTool


class TripChatEditAgent:
    """Applies natural-language itinerary edits with an LLM-first path and deterministic fallback rules."""

    relax_keywords = ("轻松", "太累", "减少景点", "少一点", "别太满", "放松")
    budget_keywords = ("预算低", "预算控制", "控制预算", "控制低", "便宜", "省钱", "降低预算", "少花")
    food_keywords = ("美食", "多安排美食", "加美食", "加餐饮", "加小吃", "多一点美食", "吃", "餐厅")
    night_keywords = ("多安排夜景", "夜景", "夜游", "晚上")
    duplicate_keywords = ("删除重复", "去重", "重复景点")
    indoor_keywords = ("雨天", "下雨", "室内", "避雨")
    delete_keywords = ("删除", "去掉", "移除", "不要")

    def __init__(
        self,
        llm_tool: LLMTool | None = None,
        budget_service: BudgetService | None = None,
    ) -> None:
        self.llm_tool = llm_tool or LLMTool()
        self.budget_service = budget_service or BudgetService()

    def edit(self, trip_plan: TripPlanResponse, instruction: str) -> TripChatEditResponse:
        clean_instruction = instruction.strip()
        llm_response = self._try_llm_edit(trip_plan, clean_instruction)
        if llm_response:
            return llm_response
        return self._rule_fallback(trip_plan, clean_instruction)

    def _try_llm_edit(self, trip_plan: TripPlanResponse, instruction: str) -> TripChatEditResponse | None:
        if settings.use_mock_tools or not settings.llm_api_key:
            return None

        try:
            raw_text = self.llm_tool.generate_text(self._build_prompt(trip_plan, instruction))
            data = self._parse_json(raw_text)
            data["source"] = "llm"
            response = TripChatEditResponse.model_validate(data)
            response.trip_plan = self._normalize_plan(response.trip_plan)
            return response
        except (OSError, ValueError, TypeError, json.JSONDecodeError, ValidationError, KeyError):
            return None

    def _build_prompt(self, trip_plan: TripPlanResponse, instruction: str) -> str:
        return (
            "你是旅行计划编辑助手。请根据用户自然语言指令修改给定 TripPlanResponse，并返回严格 JSON，"
            "不要输出 Markdown 或额外说明。你只能修改已有 tripPlan 的行程项、酒店价格、预算摘要和地图点位，"
            "不要随意编造不存在城市，不要删除 TripPlanResponse 的任何字段。"
            "输出 JSON 必须包含：trip_plan, change_summary, applied_actions, warnings, source。"
            "trip_plan 必须完整符合 TripPlanResponse 字段结构。source 固定为 llm。"
            "修改后必须重建 map_points，并重新计算 budget_summary。"
            f"\n用户指令：{instruction}"
            f"\n当前 TripPlanResponse：{trip_plan.model_dump_json()}"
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
            raise ValueError("LLM response does not contain JSON object")

        parsed = json.loads(text[start : end + 1])
        if not isinstance(parsed, dict):
            raise ValueError("LLM response JSON is not an object")
        return parsed

    def _rule_fallback(self, trip_plan: TripPlanResponse, instruction: str) -> TripChatEditResponse:
        next_plan = trip_plan.model_copy(deep=True)
        actions: list[str] = []
        warnings: list[str] = []
        instruction_text = instruction.strip()

        if not instruction_text:
            warnings.append("请输入具体的修改需求。")
            return self._response(next_plan, actions, warnings)

        if self._contains_any(instruction_text, self.delete_keywords):
            actions.extend(self._delete_named_items(next_plan, instruction_text))

        if self._contains_any(instruction_text, self.duplicate_keywords):
            actions.extend(self._remove_duplicates(next_plan))

        if self._contains_any(instruction_text, self.relax_keywords):
            actions.extend(self._make_relaxed(next_plan))

        if self._contains_any(instruction_text, self.budget_keywords):
            actions.extend(self._lower_budget(next_plan))

        if self._contains_any(instruction_text, self.food_keywords):
            actions.extend(self._add_food(next_plan))

        if self._contains_any(instruction_text, self.night_keywords):
            actions.extend(self._add_night_view(next_plan))

        if self._contains_any(instruction_text, self.indoor_keywords):
            actions.extend(self._add_indoor_options(next_plan))

        if not actions:
            warnings.append("暂未理解该修改需求，请尝试更具体的表达，例如“第二天减少一个景点”。")

        normalized_plan = self._normalize_plan(next_plan)
        return self._response(normalized_plan, actions, warnings)

    def _delete_named_items(self, trip_plan: TripPlanResponse, instruction: str) -> list[str]:
        actions: list[str] = []
        for day in trip_plan.days:
            removed_names: list[str] = []
            next_items: list[ItineraryItem] = []
            for item in day.items:
                if item.name and item.name in instruction:
                    removed_names.append(item.name)
                    continue
                next_items.append(item)

            if removed_names:
                day.items = next_items
                for name in removed_names:
                    actions.append(f"已删除行程项：{name}")
        return actions

    def _remove_duplicates(self, trip_plan: TripPlanResponse) -> list[str]:
        seen_names: set[str] = set()
        removed_names: list[str] = []
        for day in trip_plan.days:
            next_items: list[ItineraryItem] = []
            for item in day.items:
                normalized_name = item.name.strip()
                if normalized_name and normalized_name in seen_names:
                    removed_names.append(normalized_name)
                    continue
                if normalized_name:
                    seen_names.add(normalized_name)
                next_items.append(item)
            day.items = next_items

        if not removed_names:
            return ["未发现需要删除的重复景点"]
        return [f"已删除重复景点：{name}" for name in sorted(set(removed_names))]

    def _make_relaxed(self, trip_plan: TripPlanResponse) -> list[str]:
        removed_count = 0
        for day in trip_plan.days:
            if len(day.items) <= 3:
                continue

            for index in range(len(day.items) - 1, -1, -1):
                if day.items[index].type != "restaurant":
                    day.items.pop(index)
                    removed_count += 1
                    break

        if removed_count == 0:
            return ["当前行程已经较轻松，未继续删减行程项"]
        return [f"已减少部分行程项，共删减 {removed_count} 项"]

    def _lower_budget(self, trip_plan: TripPlanResponse) -> list[str]:
        changed_ticket_count = 0
        for day in trip_plan.days:
            for item in day.items:
                if item.ticket_price > 0:
                    item.ticket_price = 0.0 if item.ticket_price >= 80 else round(item.ticket_price * 0.5, 2)
                    changed_ticket_count += 1

        original_hotel_price = trip_plan.hotel.price_per_night
        trip_plan.hotel.price_per_night = round(max(original_hotel_price * 0.8, 0), 2)

        actions = ["已降低部分门票和住宿预算"]
        if changed_ticket_count > 0:
            actions.append(f"已调整 {changed_ticket_count} 个门票价格")
        actions.append(f"酒店每晚价格由 {original_hotel_price:.0f} 调整为 {trip_plan.hotel.price_per_night:.0f}")
        return actions

    def _add_food(self, trip_plan: TripPlanResponse) -> list[str]:
        actions: list[str] = []
        for day in trip_plan.days:
            if any(item.type == "restaurant" for item in day.items):
                continue
            day.items.append(
                self._custom_item(
                    time="12:30",
                    item_type="restaurant",
                    name="当地特色美食体验",
                    description="根据当前位置选择本地特色小吃或餐厅，控制行程节奏。",
                    address=f"{trip_plan.destination}当地美食街区",
                    duration="1 小时",
                )
            )
            actions.append(f"Day {day.day_index} 已添加餐饮安排")
        if actions:
            return actions

        if not trip_plan.days:
            return []

        last_day = trip_plan.days[-1]
        last_day.items.append(
            self._custom_item(
                time="19:00",
                item_type="restaurant",
                name="当地特色美食加餐",
                description="在原有餐饮之外增加一段弹性美食体验，可选择小吃、甜品或夜宵。",
                address=f"{trip_plan.destination}本地美食街区",
                duration="1 小时",
            )
        )
        return [f"Day {last_day.day_index} 已追加一项美食体验"]

    def _add_night_view(self, trip_plan: TripPlanResponse) -> list[str]:
        if not trip_plan.days:
            return []

        last_day = trip_plan.days[-1]
        last_day.items.append(
            self._custom_item(
                time="20:00",
                item_type="free_time",
                name="夜景观赏时间",
                description="根据当天实际位置选择附近夜景点或江边步道，避免额外跨区奔波。",
                address=f"{trip_plan.destination}夜景区域",
                duration="1 小时",
            )
        )
        return [f"Day {last_day.day_index} 已添加夜景观赏时间"]

    def _add_indoor_options(self, trip_plan: TripPlanResponse) -> list[str]:
        actions: list[str] = []
        for day in trip_plan.days:
            has_indoor = any(self._is_indoor_item(item) for item in day.items)
            if has_indoor:
                continue
            day.items.append(
                self._custom_item(
                    time="15:30",
                    item_type="free_time",
                    name="室内博物馆 / 商场 / 展览馆备选",
                    description="雨天或高温时可改为室内活动，减少户外暴露和交通压力。",
                    address=f"{trip_plan.destination}核心城区室内场馆",
                    duration="1.5 小时",
                )
            )
            actions.append(f"Day {day.day_index} 已添加室内备选活动")
        return actions or ["当前行程已包含室内或可避雨活动，未重复添加"]

    def _custom_item(
        self,
        time: str,
        item_type: str,
        name: str,
        description: str,
        address: str,
        duration: str,
    ) -> ItineraryItem:
        return ItineraryItem(
            time=time,
            type=item_type,
            name=name,
            description=description,
            address=address,
            duration=duration,
            ticket_price=0.0,
            latitude=None,
            longitude=None,
        )

    def _is_indoor_item(self, item: ItineraryItem) -> bool:
        text = f"{item.name} {item.description} {item.address}"
        return any(keyword in text for keyword in ("室内", "博物馆", "商场", "展览", "美术馆"))

    def _normalize_plan(self, trip_plan: TripPlanResponse) -> TripPlanResponse:
        normalized_plan = trip_plan.model_copy(deep=True)
        normalized_plan.map_points = self._build_map_points(normalized_plan)
        normalized_plan.budget_summary = self.budget_service.calculate(
            days=normalized_plan.days,
            people_count=normalized_plan.people_count,
            hotel=normalized_plan.hotel,
            budget_limit=normalized_plan.budget_summary.budget_limit,
        )
        return normalized_plan

    def _build_map_points(self, trip_plan: TripPlanResponse) -> list[MapPoint]:
        points: list[MapPoint] = []
        for day in trip_plan.days:
            for item in day.items:
                if item.latitude is None or item.longitude is None:
                    continue
                if not (math.isfinite(item.latitude) and math.isfinite(item.longitude)):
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

    def _response(
        self,
        trip_plan: TripPlanResponse,
        actions: list[str],
        warnings: list[str],
    ) -> TripChatEditResponse:
        unique_actions = self._unique(actions)
        unique_warnings = self._unique(warnings)
        if unique_actions:
            change_summary = "；".join(unique_actions[:3])
        else:
            change_summary = "未对行程做出修改。"

        return TripChatEditResponse(
            trip_plan=trip_plan,
            change_summary=change_summary,
            applied_actions=unique_actions,
            warnings=unique_warnings,
            source="rule_fallback",
        )

    def _contains_any(self, text: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword in text for keyword in keywords)

    def _unique(self, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value for value in values if value))


trip_chat_edit_agent = TripChatEditAgent()
