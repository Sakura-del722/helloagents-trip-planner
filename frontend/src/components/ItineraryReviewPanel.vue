<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { reviewTripPlan } from "../services/reviewApi";
import type { ItineraryReviewResponse, ReviewIssue } from "../types/review";
import type { TripPlanResponse } from "../types/trip";

const props = defineProps<{
  tripPlan?: TripPlanResponse | null;
}>();

const review = ref<ItineraryReviewResponse | null>(null);
const isLoading = ref(false);
const errorMessage = ref("");
let debounceTimer: number | undefined;
let requestId = 0;

const levelLabel = computed(() => {
  const labels: Record<string, string> = {
    excellent: "优秀",
    good: "良好",
    needs_attention: "需要关注",
    risky: "风险较高",
  };
  return review.value ? (labels[review.value.level] ?? review.value.level) : "等待审查";
});

watch(
  () => props.tripPlan,
  () => {
    scheduleReview();
  },
  { immediate: true, deep: true },
);

onBeforeUnmount(() => {
  if (debounceTimer) {
    window.clearTimeout(debounceTimer);
  }
  requestId += 1;
});

function scheduleReview() {
  if (debounceTimer) {
    window.clearTimeout(debounceTimer);
  }

  debounceTimer = window.setTimeout(() => {
    void loadReview();
  }, 500);
}

async function loadReview() {
  const currentRequestId = ++requestId;
  errorMessage.value = "";

  if (!props.tripPlan) {
    review.value = null;
    isLoading.value = false;
    return;
  }

  isLoading.value = true;

  try {
    const response = await reviewTripPlan(props.tripPlan);
    if (currentRequestId === requestId) {
      review.value = response;
    }
  } catch {
    if (currentRequestId === requestId) {
      review.value = null;
      errorMessage.value = "行程审查暂时不可用，不影响行程查看和导出。";
    }
  } finally {
    if (currentRequestId === requestId) {
      isLoading.value = false;
    }
  }
}

function issueLevelLabel(level: string) {
  const labels: Record<string, string> = {
    info: "提示",
    warning: "注意",
    danger: "风险",
  };
  return labels[level] ?? level;
}

function issueDayLabel(issue: ReviewIssue) {
  return issue.day_index ? `Day ${issue.day_index}` : "整体";
}
</script>

<template>
  <section class="panel review-panel" :data-export-review-loading="isLoading ? 'true' : 'false'">
    <div class="panel-heading">
      <h2>行程合理性审查</h2>
      <span>{{ levelLabel }}</span>
    </div>

    <p v-if="!tripPlan" class="review-state">暂无行程可审查。</p>
    <p v-else-if="isLoading" class="review-state">正在审查行程合理性...</p>
    <p v-else-if="errorMessage" class="review-warning">{{ errorMessage }}</p>

    <template v-if="review && !isLoading">
      <div class="review-score-card" :class="`level-${review.level}`">
        <div>
          <span>综合评分</span>
          <strong>{{ review.overall_score }}</strong>
        </div>
        <div>
          <span>风险等级</span>
          <strong>{{ levelLabel }}</strong>
        </div>
      </div>

      <p class="review-summary">{{ review.summary }}</p>

      <div v-if="review.suggestions.length > 0" class="review-section">
        <h3>优化建议</h3>
        <ul class="review-suggestion-list">
          <li v-for="suggestion in review.suggestions" :key="suggestion">{{ suggestion }}</li>
        </ul>
      </div>

      <div v-if="review.day_summaries.length > 0" class="review-section">
        <h3>每日评分</h3>
        <div class="review-day-list">
          <article v-for="day in review.day_summaries" :key="day.day_index" class="review-day-card">
            <div class="review-day-heading">
              <strong>Day {{ day.day_index }}</strong>
              <span>{{ day.score }} 分 · {{ day.issue_count }} 个问题</span>
            </div>
            <p>{{ day.summary }}</p>
            <small>注意 {{ day.warning_count }} 项 · 风险 {{ day.danger_count }} 项</small>
          </article>
        </div>
      </div>

      <div class="review-section">
        <h3>问题列表</h3>
        <p v-if="review.issues.length === 0" class="review-state">未发现明显问题。</p>
        <ul v-else class="review-issue-list">
          <li v-for="issue in review.issues" :key="`${issue.level}-${issue.category}-${issue.day_index}-${issue.title}`" :class="`review-issue ${issue.level}`">
            <div class="review-issue-heading">
              <span>{{ issueLevelLabel(issue.level) }}</span>
              <small>{{ issueDayLabel(issue) }} · {{ issue.category }}</small>
            </div>
            <strong>{{ issue.title }}</strong>
            <p>{{ issue.description }}</p>
            <em>{{ issue.suggestion }}</em>
          </li>
        </ul>
      </div>
    </template>
  </section>
</template>
