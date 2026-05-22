<script setup lang="ts">
import { computed, ref } from "vue";
import { chatEditTripPlan } from "../services/chatEditApi";
import type { TripChatEditResponse } from "../types/chatEdit";
import type { TripPlanResponse } from "../types/trip";

const props = defineProps<{
  tripPlan: TripPlanResponse;
}>();

const emit = defineEmits<{
  "update:tripPlan": [tripPlan: TripPlanResponse];
}>();

const quickInstructions = [
  "第二天太累了，帮我轻松一点",
  "把预算控制低一点",
  "多安排一点美食",
  "多安排一点夜景",
  "删除重复景点",
  "改成更适合雨天的路线",
];

const instruction = ref("");
const isLoading = ref(false);
const errorMessage = ref("");
const result = ref<TripChatEditResponse | null>(null);

const sourceLabel = computed(() => {
  if (!result.value) {
    return "";
  }
  if (result.value.source === "llm") {
    return "LLM 修改";
  }
  if (result.value.source === "rule_fallback") {
    return "规则修改";
  }
  return result.value.source;
});

function useQuickInstruction(value: string) {
  instruction.value = value;
}

async function submitEdit() {
  const cleanInstruction = instruction.value.trim();
  errorMessage.value = "";

  if (!cleanInstruction) {
    errorMessage.value = "请输入修改需求，或选择一个快捷指令。";
    return;
  }

  isLoading.value = true;
  try {
    const response = await chatEditTripPlan(props.tripPlan, cleanInstruction);
    result.value = response;
    emit("update:tripPlan", response.trip_plan);
  } catch {
    errorMessage.value = "对话修改暂时不可用，请稍后重试或使用手动编辑。";
  } finally {
    isLoading.value = false;
  }
}
</script>

<template>
  <section class="trip-chat-edit-panel no-export">
    <div class="panel-heading">
      <h2>对话式修改行程</h2>
      <span>不会进入导出内容</span>
    </div>

    <div class="chat-edit-quick-actions">
      <button
        v-for="quickInstruction in quickInstructions"
        :key="quickInstruction"
        type="button"
        class="ghost-button"
        :disabled="isLoading"
        @click="useQuickInstruction(quickInstruction)"
      >
        {{ quickInstruction }}
      </button>
    </div>

    <label class="chat-edit-input">
      修改需求
      <textarea
        v-model="instruction"
        rows="3"
        data-testid="chat-edit-instruction"
        placeholder="例如：第二天太累了，帮我轻松一点"
      ></textarea>
    </label>

    <div class="chat-edit-actions">
      <button type="button" class="secondary-button" :disabled="isLoading" data-testid="chat-edit-submit" @click="submitEdit">
        {{ isLoading ? "正在修改..." : "让 AI 修改行程" }}
      </button>
      <span v-if="result" class="chat-edit-source">{{ sourceLabel }}</span>
    </div>

    <p v-if="errorMessage" class="chat-edit-error">{{ errorMessage }}</p>

    <div v-if="result" class="chat-edit-result">
      <div>
        <span>修改摘要</span>
        <p>{{ result.change_summary }}</p>
      </div>

      <div v-if="result.applied_actions.length > 0">
        <span>已执行操作</span>
        <ul>
          <li v-for="action in result.applied_actions" :key="action">{{ action }}</li>
        </ul>
      </div>

      <div v-if="result.warnings.length > 0" class="chat-edit-warning">
        <span>提示</span>
        <ul>
          <li v-for="warning in result.warnings" :key="warning">{{ warning }}</li>
        </ul>
      </div>
    </div>
  </section>
</template>
