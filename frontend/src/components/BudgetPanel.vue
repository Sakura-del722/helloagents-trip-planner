<script setup lang="ts">
import type { BudgetSummary } from "../types/trip";

defineProps<{
  summary?: BudgetSummary | null;
}>();

function formatCurrency(value: number | null | undefined) {
  return `¥${value ?? 0}`;
}
</script>

<template>
  <section class="panel">
    <div class="panel-heading">
      <h2>预算概览</h2>
      <span :class="summary?.is_over_budget ? 'status-warn' : 'status-ok'">
        {{ summary?.is_over_budget ? "超预算" : "预算内" }}
      </span>
    </div>

    <dl class="budget-list">
      <div>
        <dt>门票费用</dt>
        <dd>{{ formatCurrency(summary?.ticket_cost) }}</dd>
      </div>
      <div>
        <dt>酒店费用</dt>
        <dd>{{ formatCurrency(summary?.hotel_cost) }}</dd>
      </div>
      <div>
        <dt>餐饮费用</dt>
        <dd>{{ formatCurrency(summary?.food_cost) }}</dd>
      </div>
      <div>
        <dt>交通费用</dt>
        <dd>{{ formatCurrency(summary?.transport_cost) }}</dd>
      </div>
      <div>
        <dt>其他费用</dt>
        <dd>{{ formatCurrency(summary?.other_cost) }}</dd>
      </div>
      <div class="budget-total">
        <dt>总费用</dt>
        <dd>{{ formatCurrency(summary?.total_cost) }}</dd>
      </div>
      <div>
        <dt>用户预算</dt>
        <dd>{{ formatCurrency(summary?.budget_limit) }}</dd>
      </div>
    </dl>
  </section>
</template>
