<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { generateStaticMapPreview, type StaticMapPreviewResponse } from "../services/mapApi";
import type { MapPoint } from "../types/trip";

const props = withDefaults(
  defineProps<{
    points?: MapPoint[];
  }>(),
  {
    points: () => [],
  },
);

const preview = ref<StaticMapPreviewResponse | null>(null);
const isLoading = ref(false);
const errorMessage = ref("");
let requestId = 0;

const validPoints = computed(() =>
  props.points.filter((point) => Number.isFinite(point.latitude) && Number.isFinite(point.longitude)),
);

const sourceLabel = computed(() => {
  if (!preview.value) {
    return "";
  }

  if (preview.value.source === "amap_static") {
    return "高德静态地图";
  }

  if (preview.value.source === "fallback_svg") {
    return "简化路线图";
  }

  return preview.value.source;
});

watch(
  () => props.points.map((point) => `${point.day_index}:${point.type}:${point.name}:${point.latitude}:${point.longitude}`).join("|"),
  () => {
    void loadPreview();
  },
  { immediate: true },
);

async function loadPreview() {
  const currentRequestId = ++requestId;
  preview.value = null;
  errorMessage.value = "";

  if (validPoints.value.length === 0) {
    isLoading.value = false;
    return;
  }

  isLoading.value = true;

  try {
    const response = await generateStaticMapPreview(validPoints.value);
    if (currentRequestId === requestId) {
      preview.value = response;
    }
  } catch {
    if (currentRequestId === requestId) {
      errorMessage.value = "可视化地图暂时不可用，当前展示点位列表";
    }
  } finally {
    if (currentRequestId === requestId) {
      isLoading.value = false;
    }
  }
}
</script>

<template>
  <section class="panel export-map-panel" :data-export-map-loading="isLoading ? 'true' : 'false'">
    <div class="panel-heading">
      <h2>导出地图预览</h2>
      <span>{{ sourceLabel || "可视化路线地图" }}</span>
    </div>

    <p v-if="validPoints.length === 0" class="map-notice">暂无可视化地图点位</p>
    <p v-else-if="isLoading" class="map-notice">正在生成导出地图...</p>

    <figure v-if="preview?.image_data_url" class="export-map-figure">
      <img :src="preview.image_data_url" alt="行程路线地图预览" data-export-map-image />
      <figcaption>{{ sourceLabel }} · {{ preview.message || "ok" }}</figcaption>
    </figure>

    <p v-if="errorMessage" class="map-notice">{{ errorMessage }}</p>

    <ul v-if="!preview?.image_data_url && validPoints.length > 0 && !isLoading" class="map-list export-map-fallback-list">
      <li v-for="point in validPoints" :key="`${point.day_index}-${point.type}-${point.name}-${point.address}`">
        <div>
          <strong>{{ point.name || "未命名点位" }}</strong>
          <span>{{ point.type || "类型待定" }} · Day {{ point.day_index }}</span>
        </div>
        <small>{{ point.address || "地址待定" }} · {{ point.latitude }}, {{ point.longitude }}</small>
      </li>
    </ul>
  </section>
</template>
