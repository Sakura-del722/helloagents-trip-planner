<script setup lang="ts">
import { reactive } from "vue";
import type { TripGenerateRequest } from "../types/trip";

const emit = defineEmits<{
  submit: [payload: TripGenerateRequest];
}>();

const form = reactive({
  destination: "上海",
  startDate: "2026-06-01",
  endDate: "2026-06-03",
  budget: 5000,
  peopleCount: 2,
  preferences: "美食,文化,城市漫游",
});

function handleSubmit() {
  emit("submit", {
    destination: form.destination.trim(),
    start_date: form.startDate,
    end_date: form.endDate,
    budget: Number(form.budget),
    people_count: Number(form.peopleCount),
    preferences: form.preferences
      .split(/[,，]/)
      .map((item) => item.trim())
      .filter(Boolean),
  });
}
</script>

<template>
  <form class="trip-form" @submit.prevent="handleSubmit">
    <div class="form-row">
      <label for="destination">目的地</label>
      <input id="destination" v-model="form.destination" type="text" required />
    </div>

    <div class="form-grid">
      <div class="form-row">
        <label for="start-date">开始日期</label>
        <input id="start-date" v-model="form.startDate" type="date" required />
      </div>

      <div class="form-row">
        <label for="end-date">结束日期</label>
        <input id="end-date" v-model="form.endDate" type="date" required />
      </div>
    </div>

    <div class="form-grid">
      <div class="form-row">
        <label for="budget">预算</label>
        <input id="budget" v-model.number="form.budget" type="number" min="0" step="100" required />
      </div>

      <div class="form-row">
        <label for="people-count">出行人数</label>
        <input id="people-count" v-model.number="form.peopleCount" type="number" min="1" step="1" required />
      </div>
    </div>

    <div class="form-row">
      <label for="preferences">兴趣偏好</label>
      <input id="preferences" v-model="form.preferences" type="text" placeholder="美食,文化,自然" />
    </div>

    <button type="submit">生成模拟行程</button>
  </form>
</template>
