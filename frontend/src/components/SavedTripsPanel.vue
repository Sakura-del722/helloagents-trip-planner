<script setup lang="ts">
import type { SavedTripPlan } from "../types/trip";

const props = withDefaults(
  defineProps<{
    savedTrips?: SavedTripPlan[];
  }>(),
  {
    savedTrips: () => [],
  },
);

const emit = defineEmits<{
  load: [id: string];
  delete: [id: string];
  clear: [];
}>();

function formatDateTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "保存时间未知";
  }

  return new Intl.DateTimeFormat("zh-CN", {
    dateStyle: "medium",
    timeStyle: "short",
    hour12: false,
  }).format(date);
}

function formatCurrency(value: number | null | undefined) {
  return `¥${value ?? 0}`;
}

function loadTrip(id: string) {
  emit("load", id);
}

function deleteTrip(id: string, title: string) {
  if (window.confirm(`确认删除“${title}”？`)) {
    emit("delete", id);
  }
}

function clearTrips() {
  if (props.savedTrips.length === 0) {
    return;
  }

  if (window.confirm("确认清空全部历史行程？")) {
    emit("clear");
  }
}
</script>

<template>
  <section class="saved-trips-panel no-export">
    <div class="saved-trips-header">
      <div>
        <p class="eyebrow">历史行程</p>
        <h2>已保存行程</h2>
      </div>
      <button type="button" class="danger-button" :disabled="savedTrips.length === 0" data-testid="clear-saved-trips" @click="clearTrips">
        清空历史记录
      </button>
    </div>

    <p v-if="savedTrips.length === 0" class="saved-empty">暂无已保存行程。生成或编辑行程后，可以点击“保存当前行程”。</p>

    <ul v-else class="saved-trip-list">
      <li v-for="trip in savedTrips" :key="trip.id" class="saved-trip-card" :data-testid="`saved-trip-${trip.id}`">
        <div class="saved-trip-main">
          <strong>{{ trip.title || "未命名行程" }}</strong>
          <span>{{ trip.trip_plan.destination || "目的地待定" }}</span>
        </div>
        <dl class="saved-trip-meta">
          <div>
            <dt>日期</dt>
            <dd>{{ trip.trip_plan.start_date || "待定" }} 至 {{ trip.trip_plan.end_date || "待定" }}</dd>
          </div>
          <div>
            <dt>人数</dt>
            <dd>{{ trip.trip_plan.people_count || 0 }} 人</dd>
          </div>
          <div>
            <dt>预算</dt>
            <dd>{{ formatCurrency(trip.trip_plan.budget_summary?.budget_limit) }}</dd>
          </div>
          <div>
            <dt>保存时间</dt>
            <dd>{{ formatDateTime(trip.saved_at) }}</dd>
          </div>
        </dl>
        <div class="saved-trip-actions">
          <button type="button" class="secondary-button" :data-testid="`load-saved-trip-${trip.id}`" @click="loadTrip(trip.id)">
            加载
          </button>
          <button type="button" class="danger-button" :data-testid="`delete-saved-trip-${trip.id}`" @click="deleteTrip(trip.id, trip.title)">
            删除
          </button>
        </div>
      </li>
    </ul>
  </section>
</template>
