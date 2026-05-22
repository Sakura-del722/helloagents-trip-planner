import type { BudgetSummary, ItineraryDay, TripPlanResponse } from "../types/trip";

export function recalculateBudget(plan: TripPlanResponse, days: ItineraryDay[] = plan.days): BudgetSummary {
  const peopleCount = Math.max(plan.people_count, 1);
  const dayCount = Math.max(days.length, 1);
  const hotelNights = Math.max(dayCount - 1, 1);
  const budgetLimit = plan.budget_summary.budget_limit;
  const otherCost = plan.budget_summary.other_cost;

  const ticketCost = roundMoney(
    days.reduce(
      (total, day) => total + day.items.reduce((dayTotal, item) => dayTotal + safeMoney(item.ticket_price), 0),
      0,
    ) * peopleCount,
  );
  const hotelCost = roundMoney(safeMoney(plan.hotel.price_per_night) * hotelNights);
  const foodCost = roundMoney(peopleCount * dayCount * 150);
  const transportCost = roundMoney(peopleCount * dayCount * 60);
  const totalCost = roundMoney(ticketCost + hotelCost + foodCost + transportCost + otherCost);

  return {
    ticket_cost: ticketCost,
    hotel_cost: hotelCost,
    food_cost: foodCost,
    transport_cost: transportCost,
    other_cost: otherCost,
    total_cost: totalCost,
    budget_limit: budgetLimit,
    is_over_budget: totalCost > budgetLimit,
  };
}

function safeMoney(value: number | null | undefined) {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function roundMoney(value: number) {
  return Math.round(value * 100) / 100;
}
