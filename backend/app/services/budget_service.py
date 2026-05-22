from app.models.trip import BudgetSummary, Hotel, ItineraryDay


def _money(value: float) -> float:
    return round(value, 2)


class BudgetService:
    """Calculates a mock travel budget summary from itinerary, hotel, and user budget."""

    def calculate(
        self,
        days: list[ItineraryDay],
        people_count: int,
        hotel: Hotel,
        budget_limit: float,
    ) -> BudgetSummary:
        day_count = max(len(days), 1)
        hotel_nights = max(day_count - 1, 1)
        people = max(people_count, 1)

        ticket_cost = _money(sum(item.ticket_price for day in days for item in day.items) * people)
        hotel_cost = _money(hotel.price_per_night * hotel_nights)
        food_cost = _money(people * day_count * 150.0)
        transport_cost = _money(people * day_count * 60.0)
        other_cost = _money(max(100.0, budget_limit * 0.05))
        total_cost = _money(ticket_cost + hotel_cost + food_cost + transport_cost + other_cost)

        return BudgetSummary(
            ticket_cost=ticket_cost,
            hotel_cost=hotel_cost,
            food_cost=food_cost,
            transport_cost=transport_cost,
            other_cost=other_cost,
            total_cost=total_cost,
            budget_limit=_money(budget_limit),
            is_over_budget=total_cost > budget_limit,
        )
