<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { getRouteSummary } from "../services/routeApi";
import type { RouteSummaryResponse } from "../types/route";
import type { MapPoint } from "../types/trip";

const props = withDefaults(
  defineProps<{
    points?: MapPoint[];
  }>(),
  {
    points: () => [],
  },
);

const routeSummary = ref<RouteSummaryResponse | null>(null);
const isLoading = ref(false);
const errorMessage = ref("");
let requestId = 0;

const validPoints = computed(() =>
  props.points.filter((point) => Number.isFinite(point.latitude) && Number.isFinite(point.longitude)),
);

const sourceLabel = computed(() => {
  if (!routeSummary.value) {
    return "路线估算";
  }

  if (routeSummary.value.source === "amap_route") {
    return "高德路线估算";
  }

  if (routeSummary.value.source === "fallback_distance") {
    return "本地距离估算";
  }

  return routeSummary.value.source;
});

watch(
  () => props.points.map((point) => `${point.day_index}:${point.name}:${point.latitude}:${point.longitude}`).join("|"),
  () => {
    void loadRouteSummary();
  },
  { immediate: true },
);

async function loadRouteSummary() {
  const currentRequestId = ++requestId;
  errorMessage.value = "";

  if (validPoints.value.length < 2) {
    routeSummary.value = null;
    isLoading.value = false;
    return;
  }

  isLoading.value = true;

  try {
    const response = await getRouteSummary(validPoints.value);
    if (currentRequestId === requestId) {
      routeSummary.value = response;
    }
  } catch {
    if (currentRequestId === requestId) {
      routeSummary.value = null;
      errorMessage.value = "路线估算暂时不可用，当前仅展示点位顺序。";
    }
  } finally {
    if (currentRequestId === requestId) {
      isLoading.value = false;
    }
  }
}

function formatDistance(value: number | null | undefined) {
  const distance = value ?? 0;
  if (distance >= 1000) {
    return `${(distance / 1000).toFixed(1)} km`;
  }

  return `${Math.round(distance)} m`;
}

function formatDuration(value: number | null | undefined) {
  const minutes = value ?? 0;
  if (minutes >= 60) {
    const hours = Math.floor(minutes / 60);
    const restMinutes = Math.round(minutes % 60);
    return `${hours} 小时 ${restMinutes} 分钟`;
  }

  return `${Math.round(minutes)} 分钟`;
}

function formatTransportMode(mode: string) {
  const labels: Record<string, string> = {
    walking: "步行",
    driving: "驾车/打车",
    estimated: "估算",
  };
  return labels[mode] ?? mode;
}
</script>

<template>
  <section class="panel route-summary-panel" :data-export-route-loading="isLoading ? 'true' : 'false'">
    <div class="panel-heading">
      <h2>交通摘要</h2>
      <span>{{ sourceLabel }}</span>
    </div>

    <p v-if="validPoints.length < 2" class="route-state">点位不足，暂无路线估算。</p>
    <p v-else-if="isLoading" class="route-state">正在估算路线距离和交通时间...</p>
    <p v-else-if="errorMessage" class="route-warning">{{ errorMessage }}</p>

    <template v-if="routeSummary && !isLoading">
      <div class="route-total">
        <div>
          <span>总距离</span>
          <strong>{{ formatDistance(routeSummary.total_distance_meters) }}</strong>
        </div>
        <div>
          <span>预计交通时间</span>
          <strong>{{ formatDuration(routeSummary.total_duration_minutes) }}</strong>
        </div>
      </div>

      <div class="route-day-list">
        <article v-for="day in routeSummary.days" :key="day.day_index" class="route-day-card">
          <div class="route-day-heading">
            <strong>Day {{ day.day_index }}</strong>
            <span>{{ formatDistance(day.total_distance_meters) }} · {{ formatDuration(day.total_duration_minutes) }}</span>
          </div>

          <p v-if="day.warning" class="route-warning">{{ day.warning }}</p>
          <p v-if="day.segments.length === 0" class="route-state">这一天有效点位少于 2 个，暂无分段路线。</p>

          <ol v-else class="route-segment-list">
            <li v-for="segment in day.segments" :key="`${segment.day_index}-${segment.from_name}-${segment.to_name}`">
              <div class="route-segment-title">
                <strong>{{ segment.from_name || "起点" }} → {{ segment.to_name || "终点" }}</strong>
                <span>{{ formatTransportMode(segment.transport_mode) }}</span>
              </div>
              <div class="route-segment-meta">
                <span>{{ formatDistance(segment.distance_meters) }}</span>
                <span>{{ formatDuration(segment.duration_minutes) }}</span>
                <span>{{ segment.source === "amap_route" ? "高德路线" : "本地估算" }}</span>
              </div>
              <p>{{ segment.suggestion }}</p>
            </li>
          </ol>
        </article>
      </div>
    </template>
  </section>
</template>
