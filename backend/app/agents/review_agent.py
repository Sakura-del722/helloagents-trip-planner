from collections import Counter, defaultdict

from app.models.map import RoutePoint
from app.models.review import DayReviewSummary, ItineraryReviewResponse, ReviewIssue
from app.models.trip import ItineraryDay, ItineraryItem, TripPlanResponse
from app.services.route_service import route_service


class ItineraryReviewAgent:
    """Rule-based agent for reviewing itinerary feasibility before export or travel."""

    meal_keywords = ("餐饮", "美食", "火锅", "餐厅", "小吃", "午餐", "晚餐", "早餐")
    bad_weather_keywords = ("雨", "雷", "暴雨", "大风", "雪", "高温", "低温", "寒", "沙尘")

    def review(self, trip_plan: TripPlanResponse) -> ItineraryReviewResponse:
        issues: list[ReviewIssue] = []
        issues.extend(self._review_budget(trip_plan))

        for day in trip_plan.days:
            issues.extend(self._review_day_density(day))
            issues.extend(self._review_meals(day))
            issues.extend(self._review_weather(day))
            issues.extend(self._review_ticket_cost(day, trip_plan.people_count))
            issues.extend(self._review_coordinates(day))

        issues.extend(self._review_duplicates(trip_plan.days))
        issues.extend(self._review_routes(trip_plan))

        overall_score = self._score(issues)
        day_summaries = self._build_day_summaries(trip_plan.days, issues)
        return ItineraryReviewResponse(
            overall_score=overall_score,
            level=self._level(overall_score),
            summary=self._summary(overall_score, issues),
            issues=issues,
            day_summaries=day_summaries,
            suggestions=self._suggestions(issues),
        )

    def _review_budget(self, trip_plan: TripPlanResponse) -> list[ReviewIssue]:
        summary = trip_plan.budget_summary
        if not summary.is_over_budget:
            return []

        over_ratio = summary.total_cost / summary.budget_limit if summary.budget_limit > 0 else 999
        level = "danger" if over_ratio > 1.2 else "warning"
        return [
            ReviewIssue(
                level=level,
                category="budget",
                day_index=None,
                title="预算存在压力",
                description=f"预计总费用为 {summary.total_cost:.0f}，预算为 {summary.budget_limit:.0f}。",
                suggestion="建议减少高票价景点、优化酒店费用，或适当提高预算。",
            )
        ]

    def _review_day_density(self, day: ItineraryDay) -> list[ReviewIssue]:
        item_count = len(day.items)
        if item_count > 8:
            return [
                ReviewIssue(
                    level="danger",
                    category="schedule",
                    day_index=day.day_index,
                    title="当天行程过密",
                    description=f"Day {day.day_index} 安排了 {item_count} 个行程项。",
                    suggestion="建议删除低优先级景点，保留 4-6 个核心安排。",
                )
            ]
        if item_count > 6:
            return [
                ReviewIssue(
                    level="warning",
                    category="schedule",
                    day_index=day.day_index,
                    title="当天行程较满",
                    description=f"Day {day.day_index} 安排了 {item_count} 个行程项。",
                    suggestion="建议预留交通、排队和休息时间。",
                )
            ]
        if item_count <= 2:
            return [
                ReviewIssue(
                    level="info",
                    category="schedule",
                    day_index=day.day_index,
                    title="当天行程较轻松",
                    description=f"Day {day.day_index} 只有 {item_count} 个行程项。",
                    suggestion="可以保留轻松节奏，或补充一个临近备选点。",
                )
            ]
        return []

    def _review_duplicates(self, days: list[ItineraryDay]) -> list[ReviewIssue]:
        names = [item.name.strip() for day in days for item in day.items if item.name.strip()]
        duplicated_names = [name for name, count in Counter(names).items() if count > 1]
        return [
            ReviewIssue(
                level="warning",
                category="duplicate",
                day_index=None,
                title=f"存在重复地点：{name}",
                description=f"{name} 在行程中出现了多次。",
                suggestion="建议删除重复地点，或替换为周边不同体验。",
            )
            for name in duplicated_names
        ]

    def _review_meals(self, day: ItineraryDay) -> list[ReviewIssue]:
        has_meal = any(self._is_meal_item(item) for item in day.items)
        if has_meal:
            return []

        return [
            ReviewIssue(
                level="warning",
                category="meal",
                day_index=day.day_index,
                title="缺少餐饮安排",
                description=f"Day {day.day_index} 未识别到明确餐饮或美食安排。",
                suggestion="建议补充午餐或晚餐点，避免实际出行时临时查找耗时。",
            )
        ]

    def _review_weather(self, day: ItineraryDay) -> list[ReviewIssue]:
        weather_text = f"{day.weather.condition} {day.weather.suggestion}"
        has_bad_weather = any(keyword in weather_text for keyword in self.bad_weather_keywords)
        outdoor_count = sum(1 for item in day.items if self._is_outdoor_item(item))
        if not has_bad_weather or outdoor_count < 2:
            return []

        specific_suggestion = self._weather_suggestion(weather_text)
        return [
            ReviewIssue(
                level="warning",
                category="weather",
                day_index=day.day_index,
                title="天气与户外行程匹配度偏低",
                description=f"Day {day.day_index} 天气提示可能不利于户外活动，且当天有 {outdoor_count} 个户外点位。",
                suggestion=specific_suggestion,
            )
        ]

    def _weather_suggestion(self, weather_text: str) -> str:
        if any(kw in weather_text for kw in ("雷", "暴雨")):
            return "建议将部分户外景点替换为博物馆、商场、展览馆等室内活动，极端天气下减少出行。"
        if any(kw in weather_text for kw in ("雨",)):
            return "建议将部分户外景点替换为博物馆、商场、展览馆等室内活动，并携带雨具。"
        if any(kw in weather_text for kw in ("雪", "低温", "寒")):
            return "建议减少户外停留时间，增加室内场馆，注意保暖防滑。"
        if any(kw in weather_text for kw in ("高温",)):
            return "建议避免正午户外活动，多安排室内游览，注意防暑补水。"
        if any(kw in weather_text for kw in ("大风", "沙尘")):
            return "建议减少高处和江边等开阔地带活动，调整为室内或避风区域游览。"
        return "建议增加室内景点、商圈或博物馆作为备选，或调整户外行程顺序。"

    def _review_ticket_cost(self, day: ItineraryDay, people_count: int) -> list[ReviewIssue]:
        ticket_cost = sum(max(item.ticket_price, 0) for item in day.items) * people_count
        if ticket_cost <= 300:
            return []

        level = "warning" if ticket_cost <= 600 else "danger"
        return [
            ReviewIssue(
                level=level,
                category="budget",
                day_index=day.day_index,
                title="当天门票费用偏高",
                description=f"Day {day.day_index} 门票预计约 {ticket_cost:.0f} 元。",
                suggestion="建议提前核对门票价格，并考虑免费景点或城市漫游替代。",
            )
        ]

    def _review_coordinates(self, day: ItineraryDay) -> list[ReviewIssue]:
        missing_items = [
            item.name
            for item in day.items
            if item.type == "spot" and (item.latitude is None or item.longitude is None)
        ]
        if not missing_items:
            return []

        return [
            ReviewIssue(
                level="info",
                category="data",
                day_index=day.day_index,
                title="部分景点缺少坐标",
                description=f"Day {day.day_index} 有 {len(missing_items)} 个景点缺少经纬度。",
                suggestion="这些点无法进入地图和路线估算，建议补充坐标或地址。",
            )
        ]

    def _review_routes(self, trip_plan: TripPlanResponse) -> list[ReviewIssue]:
        try:
            route_points = [
                RoutePoint(
                    name=point.name,
                    type=point.type,
                    day_index=point.day_index,
                    latitude=point.latitude,
                    longitude=point.longitude,
                    address=point.address,
                )
                for point in trip_plan.map_points
            ]
            route_summary = route_service.build_route_summary(route_points)
        except Exception:
            return [
                ReviewIssue(
                    level="info",
                    category="route",
                    day_index=None,
                    title="路线审查暂不可用",
                    description="当前未能完成路线距离与交通时间审查。",
                    suggestion="可以继续查看行程安排，稍后再尝试路线估算。",
                )
            ]

        issues: list[ReviewIssue] = []
        for day in route_summary.days:
            if day.total_duration_minutes > 180:
                issues.append(
                    ReviewIssue(
                        level="danger",
                        category="route",
                        day_index=day.day_index,
                        title="当天交通时间过长",
                        description=f"Day {day.day_index} 预计交通时间约 {day.total_duration_minutes:.0f} 分钟。",
                        suggestion="建议减少跨区景点，或调整住宿位置靠近主要游览区域。",
                    )
                )
            elif day.total_distance_meters > 30000:
                issues.append(
                    ReviewIssue(
                        level="warning",
                        category="route",
                        day_index=day.day_index,
                        title="当天路线跨度较大",
                        description=f"Day {day.day_index} 预计交通距离约 {day.total_distance_meters / 1000:.1f} 公里。",
                        suggestion="建议按区域重排景点，减少往返移动。",
                    )
                )
        return issues

    def _build_day_summaries(self, days: list[ItineraryDay], issues: list[ReviewIssue]) -> list[DayReviewSummary]:
        issues_by_day: dict[int, list[ReviewIssue]] = defaultdict(list)
        for issue in issues:
            if issue.day_index is not None:
                issues_by_day[issue.day_index].append(issue)

        summaries: list[DayReviewSummary] = []
        for day in days:
            day_issues = issues_by_day[day.day_index]
            score = self._score(day_issues)
            summaries.append(
                DayReviewSummary(
                    day_index=day.day_index,
                    score=score,
                    issue_count=len(day_issues),
                    warning_count=sum(1 for issue in day_issues if issue.level == "warning"),
                    danger_count=sum(1 for issue in day_issues if issue.level == "danger"),
                    summary=self._day_summary(score, len(day_issues)),
                )
            )
        return summaries

    def _score(self, issues: list[ReviewIssue]) -> int:
        penalty = 0
        for issue in issues:
            if issue.level == "info":
                penalty += 2
            elif issue.level == "warning":
                penalty += 8
            elif issue.level == "danger":
                penalty += 18
        return max(100 - penalty, 0)

    def _level(self, score: int) -> str:
        if score >= 90:
            return "excellent"
        if score >= 75:
            return "good"
        if score >= 60:
            return "needs_attention"
        return "risky"

    def _summary(self, score: int, issues: list[ReviewIssue]) -> str:
        if not issues or score >= 90:
            return "整体行程较合理，仅有少量可优化项。"
        if score >= 75:
            return "行程整体可行，但部分日期安排较紧，建议适当减少景点。"
        return "行程存在预算、交通或安排压力，建议调整后再出行。"

    def _day_summary(self, score: int, issue_count: int) -> str:
        if issue_count == 0:
            return "当天安排整体合理。"
        if score >= 75:
            return "当天基本可行，有少量优化空间。"
        return "当天存在明显压力，建议调整。"

    def _suggestions(self, issues: list[ReviewIssue]) -> list[str]:
        suggestions: list[str] = []
        for issue in issues:
            if issue.suggestion not in suggestions:
                suggestions.append(issue.suggestion)
        if not suggestions:
            return ["当前行程整体合理，可以保留现有节奏。"]
        return suggestions[:6]

    def _is_meal_item(self, item: ItineraryItem) -> bool:
        text = f"{item.type} {item.name} {item.description}"
        return item.type == "restaurant" or any(keyword in text for keyword in self.meal_keywords)

    def _is_outdoor_item(self, item: ItineraryItem) -> bool:
        text = f"{item.type} {item.name} {item.description}"
        indoor_keywords = ("博物馆", "商场", "餐厅", "咖啡", "室内", "展览")
        return item.type == "spot" and not any(keyword in text for keyword in indoor_keywords)


itinerary_review_agent = ItineraryReviewAgent()
