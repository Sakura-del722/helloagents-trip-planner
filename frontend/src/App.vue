<script setup lang="ts">
import { ref } from "vue";
import BudgetPanel from "./components/BudgetPanel.vue";
import ExportButton from "./components/ExportButton.vue";
import ExportMapPreview from "./components/ExportMapPreview.vue";
import ItineraryCard from "./components/ItineraryCard.vue";
import ItineraryExplanationPanel from "./components/ItineraryExplanationPanel.vue";
import ItineraryReviewPanel from "./components/ItineraryReviewPanel.vue";
import MapPanel from "./components/MapPanel.vue";
import RouteSummaryPanel from "./components/RouteSummaryPanel.vue";
import SavedTripsPanel from "./components/SavedTripsPanel.vue";
import TripChatEditPanel from "./components/TripChatEditPanel.vue";
import TripForm from "./components/TripForm.vue";
import { generateTripPlan } from "./services/tripApi";
import type { ItineraryDay, SavedTripPlan, TripGenerateRequest, TripPlanResponse } from "./types/trip";
import { recalculateBudget } from "./utils/budgetUtils";
import { clearSavedTripPlans, deleteSavedTripPlan, getSavedTripPlans, loadSavedTripPlan, saveTripPlan } from "./utils/storageUtils";
import { cloneItineraryDays, cloneTripPlan, rebuildMapPoints } from "./utils/tripUtils";

const plan = ref<TripPlanResponse | null>(null);
const originalTripPlan = ref<TripPlanResponse | null>(null);
const savedTrips = ref<SavedTripPlan[]>(getSavedTripPlans());
const isLoading = ref(false);
const errorMessage = ref("");
const saveMessage = ref("");
let saveMessageTimer: number | undefined;

async function handleGenerate(payload: TripGenerateRequest) {
  isLoading.value = true;
  errorMessage.value = "";

  try {
    const generatedPlan = await generateTripPlan(payload);
    plan.value = cloneTripPlan(generatedPlan);
    originalTripPlan.value = cloneTripPlan(generatedPlan);
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : "生成失败，请确认后端服务已启动";
  } finally {
    isLoading.value = false;
  }
}

function handleDaysUpdate(days: ItineraryDay[]) {
  if (!plan.value) {
    return;
  }

  const nextDays = cloneItineraryDays(days);
  const nextPlan: TripPlanResponse = {
    ...plan.value,
    days: nextDays,
    map_points: rebuildMapPoints(nextDays),
  };
  nextPlan.budget_summary = recalculateBudget(nextPlan, nextDays);
  plan.value = nextPlan;
}

function restoreOriginalTripPlan() {
  if (!originalTripPlan.value) {
    return;
  }

  plan.value = cloneTripPlan(originalTripPlan.value);
}

function handleChatEditedTrip(nextPlan: TripPlanResponse) {
  plan.value = cloneTripPlan(nextPlan);
}

function handleSaveCurrentTrip() {
  if (!plan.value) {
    return;
  }

  try {
    const savedTrip = saveTripPlan(plan.value);
    refreshSavedTrips();
    showSaveMessage(`保存成功：${savedTrip.title}`);
  } catch (error) {
    showSaveMessage(error instanceof Error ? error.message : "保存失败，请稍后重试");
  }
}

function handleLoadSavedTrip(id: string) {
  const savedTrip = loadSavedTripPlan(id);
  if (!savedTrip) {
    showSaveMessage("未找到该历史行程");
    refreshSavedTrips();
    return;
  }

  const loadedPlan = cloneTripPlan(savedTrip.trip_plan);
  plan.value = loadedPlan;
  originalTripPlan.value = cloneTripPlan(loadedPlan);
  showSaveMessage(`已加载：${savedTrip.title}`);
}

function handleDeleteSavedTrip(id: string) {
  deleteSavedTripPlan(id);
  refreshSavedTrips();
  showSaveMessage("历史行程已删除");
}

function handleClearSavedTrips() {
  clearSavedTripPlans();
  refreshSavedTrips();
  showSaveMessage("历史行程已清空");
}

function refreshSavedTrips() {
  savedTrips.value = getSavedTripPlans();
}

function showSaveMessage(message: string) {
  saveMessage.value = message;
  if (saveMessageTimer) {
    window.clearTimeout(saveMessageTimer);
  }
  saveMessageTimer = window.setTimeout(() => {
    saveMessage.value = "";
  }, 3200);
}

function formatPreferences(preferences: string[]) {
  return preferences.length > 0 ? preferences.join("、") : "未填写";
}

function formatExportTime() {
  return new Intl.DateTimeFormat("zh-CN", {
    dateStyle: "medium",
    timeStyle: "short",
    hour12: false,
  }).format(new Date());
}
</script>

<template>
  <main class="app-shell">
    <section class="planner-input">
      <p class="eyebrow">helloagents-trip-planner</p>
      <h1>智能旅行助手</h1>
      <TripForm @submit="handleGenerate" />
      <p v-if="isLoading" class="state-text">正在生成模拟旅行计划...</p>
      <p v-if="errorMessage" class="error-text">{{ errorMessage }}</p>
    </section>

    <section v-if="plan" class="planner-output">
      <div class="export-toolbar no-export">
        <div class="save-actions">
          <button type="button" class="secondary-button" data-testid="save-current-trip" @click="handleSaveCurrentTrip">
            保存当前行程
          </button>
          <span v-if="saveMessage" class="save-message" data-testid="save-message">{{ saveMessage }}</span>
        </div>
        <ExportButton target-id="trip-export-area" :destination="plan.destination" :start-date="plan.start_date" />
      </div>

      <TripChatEditPanel :trip-plan="plan" @update:trip-plan="handleChatEditedTrip" />

      <div id="trip-export-area" class="trip-export-area">
        <div class="export-cover export-only">
          <p class="eyebrow">helloagents-trip-planner</p>
          <h2>智能旅行助手 - 旅行计划</h2>
          <div class="export-meta-grid">
            <div>
              <span>目的地</span>
              <strong>{{ plan.destination || "目的地待定" }}</strong>
            </div>
            <div>
              <span>出行日期</span>
              <strong>{{ plan.start_date || "开始日期待定" }} 至 {{ plan.end_date || "结束日期待定" }}</strong>
            </div>
            <div>
              <span>出行人数</span>
              <strong>{{ plan.people_count || 0 }} 人</strong>
            </div>
            <div>
              <span>兴趣偏好</span>
              <strong>{{ formatPreferences(plan.preferences ?? []) }}</strong>
            </div>
          </div>
          <p class="export-generated-time">导出时间：<span data-export-time>{{ formatExportTime() }}</span></p>
        </div>

        <div class="result-header">
          <div>
            <p class="eyebrow">模拟行程</p>
            <h2>{{ plan.destination }}</h2>
          </div>
          <div class="result-actions">
            <span>{{ plan.start_date }} 至 {{ plan.end_date }} · {{ plan.people_count }} 人</span>
            <button type="button" class="secondary-button no-export" data-testid="restore-trip" @click="restoreOriginalTripPlan">
              恢复 AI 原始行程
            </button>
          </div>
        </div>

        <ItineraryCard :days="plan.days ?? []" :hotel="plan.hotel" @update:days="handleDaysUpdate" />
        <div class="side-panels">
          <BudgetPanel :summary="plan.budget_summary" />
          <MapPanel :points="plan.map_points ?? []" />
        </div>
        <RouteSummaryPanel :points="plan.map_points ?? []" />
        <ItineraryReviewPanel :trip-plan="plan" />
        <ItineraryExplanationPanel :trip-plan="plan" />
        <ExportMapPreview :points="plan.map_points ?? []" />
      </div>
    </section>

    <section v-else class="empty-state">
      <h2>等待生成行程</h2>
      <p>填写左侧表单后，这里会展示后端返回的模拟计划。</p>
    </section>

    <SavedTripsPanel
      :saved-trips="savedTrips"
      @load="handleLoadSavedTrip"
      @delete="handleDeleteSavedTrip"
      @clear="handleClearSavedTrips"
    />
  </main>
</template>
