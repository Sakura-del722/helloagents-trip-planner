<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from "vue";
import { load as loadAMap } from "@amap/amap-jsapi-loader";
import type { MapPoint } from "../types/trip";

declare global {
  interface Window {
    _AMapSecurityConfig?: {
      securityJsCode: string;
    };
  }
}

type DayFilter = "all" | number;
type MapStatus = "idle" | "missing_key" | "loading" | "ready" | "error";

const props = withDefaults(
  defineProps<{
    points?: MapPoint[];
  }>(),
  {
    points: () => [],
  },
);

const amapJsKey = import.meta.env.VITE_AMAP_JS_KEY?.trim() ?? "";
const amapSecurityCode = import.meta.env.VITE_AMAP_SECURITY_CODE?.trim() ?? "";

const selectedDay = ref<DayFilter>("all");
const mapStatus = ref<MapStatus>("idle");
const mapErrorMessage = ref("");
const mapContainer = ref<HTMLElement | null>(null);
const AMapRef = shallowRef<any | null>(null);
const mapRef = shallowRef<any | null>(null);
const infoWindowRef = shallowRef<any | null>(null);

let markerInstances: any[] = [];
let polylineInstance: any | null = null;

const availableDays = computed(() =>
  Array.from(new Set(props.points.map((point) => point.day_index).filter((day) => Number.isFinite(day)))).sort(
    (left, right) => left - right,
  ),
);

const filteredPoints = computed(() => {
  if (selectedDay.value === "all") {
    return props.points;
  }

  return props.points.filter((point) => point.day_index === selectedDay.value);
});

const mappablePoints = computed(() => filteredPoints.value.filter(hasValidCoordinate));

const mapNotice = computed(() => {
  if (filteredPoints.value.length === 0) {
    return "暂无可展示点位";
  }

  if (mapStatus.value === "missing_key") {
    return "未配置前端高德地图 Key，当前展示点位列表";
  }

  if (mapStatus.value === "error") {
    return mapErrorMessage.value || "地图加载失败，当前展示点位列表";
  }

  if (mappablePoints.value.length === 0) {
    return "暂无可在地图上展示的经纬度点位";
  }

  return "";
});

onMounted(() => {
  void initMap();
});

onBeforeUnmount(() => {
  destroyMap();
});

watch(
  () => props.points,
  () => {
    if (
      selectedDay.value !== "all" &&
      !availableDays.value.includes(selectedDay.value)
    ) {
      selectedDay.value = "all";
    }

    renderMapPoints();
  },
  { deep: true },
);

watch(selectedDay, () => {
  renderMapPoints();
});

async function initMap() {
  if (!amapJsKey) {
    mapStatus.value = "missing_key";
    return;
  }

  if (!mapContainer.value) {
    return;
  }

  mapStatus.value = "loading";
  mapErrorMessage.value = "";

  if (amapSecurityCode) {
    window._AMapSecurityConfig = {
      securityJsCode: amapSecurityCode,
    };
  }

  try {
    const AMap = await loadAMap({
      key: amapJsKey,
      version: "2.0",
      plugins: ["AMap.Scale", "AMap.ToolBar"],
    });
    AMapRef.value = AMap;

    const initialCenter = getInitialCenter();
    mapRef.value = new AMap.Map(mapContainer.value, {
      center: initialCenter,
      zoom: 12,
      viewMode: "2D",
    });

    try {
      mapRef.value.addControl(new AMap.Scale());
      mapRef.value.addControl(new AMap.ToolBar());
    } catch {
      // Optional controls should not block the map itself.
    }

    infoWindowRef.value = new AMap.InfoWindow({
      offset: new AMap.Pixel(0, -30),
    });

    mapStatus.value = "ready";
    renderMapPoints();
  } catch {
    mapStatus.value = "error";
    mapErrorMessage.value = "地图加载失败，当前展示点位列表";
  }
}

function renderMapPoints() {
  if (mapStatus.value !== "ready" || !AMapRef.value || !mapRef.value) {
    return;
  }

  clearMapOverlays();

  const AMap = AMapRef.value;
  const map = mapRef.value;
  const points = mappablePoints.value;

  if (points.length === 0) {
    return;
  }

  markerInstances = points.map((point) => {
    const marker = new AMap.Marker({
      map,
      position: [point.longitude, point.latitude],
      title: point.name,
    });

    marker.on("click", () => {
      infoWindowRef.value?.setContent(buildInfoWindowContent(point));
      infoWindowRef.value?.open(map, [point.longitude, point.latitude]);
    });

    return marker;
  });

  if (points.length >= 2) {
    polylineInstance = new AMap.Polyline({
      path: points.map((point) => [point.longitude, point.latitude]),
      strokeColor: "#12796f",
      strokeOpacity: 0.85,
      strokeWeight: 4,
      lineJoin: "round",
    });
    map.add(polylineInstance);
  }

  fitMapView();
}

function clearMapOverlays() {
  const map = mapRef.value;
  if (!map) {
    return;
  }

  infoWindowRef.value?.close();

  if (markerInstances.length > 0) {
    map.remove(markerInstances);
    markerInstances = [];
  }

  if (polylineInstance) {
    map.remove(polylineInstance);
    polylineInstance = null;
  }
}

function fitMapView() {
  const map = mapRef.value;
  const points = mappablePoints.value;

  if (!map || points.length === 0) {
    return;
  }

  if (points.length === 1) {
    map.setZoomAndCenter(14, [points[0].longitude, points[0].latitude]);
    return;
  }

  try {
    map.setFitView(markerInstances, false, [40, 40, 40, 40], 16);
  } catch {
    map.setCenter([points[0].longitude, points[0].latitude]);
  }
}

function destroyMap() {
  clearMapOverlays();
  mapRef.value?.destroy();
  mapRef.value = null;
  AMapRef.value = null;
  infoWindowRef.value = null;
}

function getInitialCenter(): [number, number] {
  const firstPoint = mappablePoints.value[0];
  if (!firstPoint) {
    return [106.57568, 29.56301];
  }

  return [firstPoint.longitude, firstPoint.latitude];
}

function hasValidCoordinate(point: MapPoint) {
  return (
    Number.isFinite(point.latitude) &&
    Number.isFinite(point.longitude)
  );
}

function selectDay(day: DayFilter) {
  selectedDay.value = day;
}

function buildInfoWindowContent(point: MapPoint) {
  return `
    <div class="amap-info-window">
      <strong>${escapeHtml(point.name || "未命名点位")}</strong>
      <span>${escapeHtml(point.type || "类型待定")} · Day ${point.day_index}</span>
      <p>${escapeHtml(point.address || "地址待定")}</p>
    </div>
  `;
}

function escapeHtml(value: string) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
</script>

<template>
  <section class="panel map-panel">
    <div class="panel-heading">
      <h2>地图点位</h2>
      <span>{{ mapStatus === "ready" ? "高德地图" : "地图增强功能" }}</span>
    </div>

    <div v-if="availableDays.length > 0" class="day-filter no-export" aria-label="按天筛选地图点位">
      <button type="button" :class="{ active: selectedDay === 'all' }" @click="selectDay('all')">
        全部
      </button>
      <button
        v-for="day in availableDays"
        :key="day"
        type="button"
        :class="{ active: selectedDay === day }"
        @click="selectDay(day)"
      >
        第 {{ day }} 天
      </button>
    </div>

    <div v-if="amapJsKey" class="map-canvas-wrap no-export">
      <div ref="mapContainer" class="amap-container" />
      <div v-if="mapStatus === 'loading'" class="map-overlay">地图加载中...</div>
    </div>

    <p v-if="mapNotice" class="map-notice">{{ mapNotice }}</p>

    <p v-if="props.points.length > 0" class="map-export-note export-only">地图导出以点位列表为准。</p>

    <ul v-if="filteredPoints.length > 0" class="map-list no-export">
      <li v-for="point in filteredPoints" :key="`${point.day_index}-${point.type}-${point.name}-${point.address}`">
        <div>
          <strong>{{ point.name || "未命名点位" }}</strong>
          <span>{{ point.type || "类型待定" }} · Day {{ point.day_index }}</span>
        </div>
        <small>
          {{ point.address || "地址待定" }} · {{ point.latitude }}, {{ point.longitude }}
        </small>
      </li>
    </ul>

    <ul v-if="props.points.length > 0" class="map-list export-only">
      <li v-for="point in props.points" :key="`export-${point.day_index}-${point.type}-${point.name}-${point.address}`">
        <div>
          <strong>{{ point.name || "未命名点位" }}</strong>
          <span>{{ point.type || "类型待定" }} · Day {{ point.day_index }}</span>
        </div>
        <small>
          {{ point.address || "地址待定" }} · {{ point.latitude }}, {{ point.longitude }}
        </small>
      </li>
    </ul>
  </section>
</template>
