<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { explainTripPlan } from "../services/explanationApi";
import type { ItineraryExplanationResponse } from "../types/explanation";
import type { TripPlanResponse } from "../types/trip";

const props = defineProps<{
  tripPlan?: TripPlanResponse | null;
}>();

const explanation = ref<ItineraryExplanationResponse | null>(null);
const isLoading = ref(false);
const errorMessage = ref("");
let debounceTimer: number | undefined;
let requestId = 0;

const sourceLabel = computed(() => {
  if (!explanation.value) {
    return "等待解释";
  }

  if (explanation.value.source === "llm") {
    return "LLM 生成";
  }

  if (explanation.value.source === "rule_fallback") {
    return "规则生成";
  }

  return explanation.value.source;
});

watch(
  () => props.tripPlan,
  () => {
    scheduleExplanation();
  },
  { immediate: true, deep: true },
);

onBeforeUnmount(() => {
  if (debounceTimer) {
    window.clearTimeout(debounceTimer);
  }
  requestId += 1;
});

function scheduleExplanation() {
  if (debounceTimer) {
    window.clearTimeout(debounceTimer);
  }

  debounceTimer = window.setTimeout(() => {
    void loadExplanation();
  }, 800);
}

async function loadExplanation() {
  const currentRequestId = ++requestId;
  errorMessage.value = "";

  if (!props.tripPlan) {
    explanation.value = null;
    isLoading.value = false;
    return;
  }

  isLoading.value = true;

  try {
    const response = await explainTripPlan(props.tripPlan);
    if (currentRequestId === requestId) {
      explanation.value = response;
    }
  } catch {
    if (currentRequestId === requestId) {
      explanation.value = null;
      errorMessage.value = "行程解释暂时不可用，不影响行程查看和导出。";
    }
  } finally {
    if (currentRequestId === requestId) {
      isLoading.value = false;
    }
  }
}
</script>

<template>
  <section class="panel explanation-panel" :data-export-explanation-loading="isLoading ? 'true' : 'false'">
    <div class="panel-heading">
      <h2>AI 行程解释 / 个性化建议</h2>
      <span>{{ sourceLabel }}</span>
    </div>

    <p v-if="!tripPlan" class="explanation-state">暂无行程可解释。</p>
    <p v-else-if="isLoading" class="explanation-state">正在生成行程解释和个性化建议...</p>
    <p v-else-if="errorMessage" class="explanation-warning">{{ errorMessage }}</p>

    <template v-if="explanation && !isLoading">
      <div class="explanation-overview">
        <span>行程总览</span>
        <p>{{ explanation.overview }}</p>
      </div>

      <div class="explanation-tags">
        <div>
          <span>旅行风格</span>
          <strong>{{ explanation.travel_style || "综合型" }}</strong>
        </div>
        <div>
          <span>适合人群</span>
          <strong>{{ explanation.suitable_for.length > 0 ? explanation.suitable_for.join("、") : "通用出行" }}</strong>
        </div>
      </div>

      <div class="explanation-section">
        <h3>每日解释</h3>
        <div class="explanation-day-list">
          <article v-for="day in explanation.day_explanations" :key="day.day_index" class="explanation-day-card">
            <div class="explanation-day-heading">
              <strong>Day {{ day.day_index }}</strong>
              <span>{{ day.title || "未命名行程" }}</span>
            </div>

            <dl>
              <div>
                <dt>路线逻辑</dt>
                <dd>{{ day.route_logic || "暂无路线说明" }}</dd>
              </div>
              <div>
                <dt>餐饮建议</dt>
                <dd>{{ day.food_suggestion || "暂无餐饮建议" }}</dd>
              </div>
              <div>
                <dt>时间建议</dt>
                <dd>{{ day.time_advice || "暂无时间建议" }}</dd>
              </div>
              <div>
                <dt>优化提示</dt>
                <dd>{{ day.optimization_tip || "暂无优化提示" }}</dd>
              </div>
            </dl>

            <div class="explanation-highlight-block">
              <span>当天亮点</span>
              <ul>
                <li v-for="highlight in day.highlights" :key="`${day.day_index}-${highlight}`">{{ highlight }}</li>
              </ul>
            </div>
          </article>
        </div>
      </div>

      <div class="explanation-advice-grid">
        <article>
          <h3>预算建议</h3>
          <p>{{ explanation.budget_advice }}</p>
        </article>
        <article>
          <h3>路线建议</h3>
          <p>{{ explanation.route_advice }}</p>
        </article>
        <article>
          <h3>天气建议</h3>
          <p>{{ explanation.weather_advice }}</p>
        </article>
      </div>

      <div class="explanation-list-grid">
        <div>
          <h3>携带物品建议</h3>
          <ul>
            <li v-for="tip in explanation.packing_tips" :key="tip">{{ tip }}</li>
          </ul>
        </div>
        <div>
          <h3>最终提醒</h3>
          <ul>
            <li v-for="tip in explanation.final_tips" :key="tip">{{ tip }}</li>
          </ul>
        </div>
      </div>

      <p class="explanation-source">解释来源：{{ sourceLabel }}</p>
    </template>
  </section>
</template>
