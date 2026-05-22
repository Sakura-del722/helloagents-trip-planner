<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import type { Hotel, ItineraryDay, ItineraryItem } from "../types/trip";
import { cloneItineraryDays } from "../utils/tripUtils";

type EditableItemForm = Pick<
  ItineraryItem,
  "time" | "type" | "name" | "description" | "address" | "duration" | "ticket_price"
>;

const props = withDefaults(
  defineProps<{
    days?: ItineraryDay[];
    hotel?: Hotel | null;
  }>(),
  {
    days: () => [],
    hotel: null,
  },
);

const emit = defineEmits<{
  "update:days": [days: ItineraryDay[]];
}>();

const typeLabels: Record<string, string> = {
  spot: "景点",
  restaurant: "餐饮",
  transport: "交通",
  free_time: "自由活动",
};

const typeOptions = [
  { value: "spot", label: "景点" },
  { value: "restaurant", label: "餐饮" },
  { value: "transport", label: "交通" },
  { value: "free_time", label: "自由活动" },
];

const editingKey = ref<string | null>(null);
const editDraft = ref<EditableItemForm>(createEmptyItemForm());
const addForms = reactive<Record<number, EditableItemForm>>({});

watch(
  () => props.days,
  (days) => {
    for (const day of days) {
      if (!addForms[day.day_index]) {
        addForms[day.day_index] = createEmptyItemForm();
      }
    }
  },
  { immediate: true, deep: true },
);

function getTypeLabel(type: string) {
  return typeLabels[type] ?? type;
}

function formatPrice(price: number | null | undefined) {
  return `¥${price ?? 0}`;
}

function mapLocation(item: ItineraryItem) {
  if (item.latitude == null || item.longitude == null) {
    return "暂无经纬度";
  }

  return `${item.latitude}, ${item.longitude}`;
}

function itemKey(day: ItineraryDay, item: ItineraryItem, itemIndex: number) {
  return `${day.day_index}-${itemIndex}-${item.time}-${item.name}`;
}

function editKey(dayArrayIndex: number, itemIndex: number) {
  return `${dayArrayIndex}-${itemIndex}`;
}

function isEditing(dayArrayIndex: number, itemIndex: number) {
  return editingKey.value === editKey(dayArrayIndex, itemIndex);
}

function startEdit(dayArrayIndex: number, itemIndex: number, item: ItineraryItem) {
  editingKey.value = editKey(dayArrayIndex, itemIndex);
  editDraft.value = createFormFromItem(item);
}

function cancelEdit() {
  editingKey.value = null;
  editDraft.value = createEmptyItemForm();
}

function saveEdit(dayArrayIndex: number, itemIndex: number) {
  updateDays((days) => {
    const item = days[dayArrayIndex]?.items[itemIndex];
    if (!item) {
      return;
    }

    days[dayArrayIndex].items[itemIndex] = {
      ...item,
      ...normalizeForm(editDraft.value),
      latitude: item.latitude,
      longitude: item.longitude,
    };
  });
  cancelEdit();
}

function deleteItem(dayArrayIndex: number, itemIndex: number) {
  updateDays((days) => {
    const day = days[dayArrayIndex];
    if (!day) {
      return;
    }

    day.items.splice(itemIndex, 1);
  });
  cancelEdit();
}

function moveItem(dayArrayIndex: number, itemIndex: number, direction: -1 | 1) {
  updateDays((days) => {
    const day = days[dayArrayIndex];
    if (!day) {
      return;
    }

    const targetIndex = itemIndex + direction;
    if (targetIndex < 0 || targetIndex >= day.items.length) {
      return;
    }

    const currentItem = day.items[itemIndex];
    day.items[itemIndex] = day.items[targetIndex];
    day.items[targetIndex] = currentItem;
  });
  cancelEdit();
}

function addItem(dayArrayIndex: number, dayIndex: number) {
  const form = getAddForm(dayIndex);
  const item = normalizeForm(form);

  updateDays((days) => {
    const day = days[dayArrayIndex];
    if (!day) {
      return;
    }

    day.items.push({
      ...item,
      latitude: null,
      longitude: null,
    });
  });

  addForms[dayIndex] = createEmptyItemForm();
}

function getAddForm(dayIndex: number) {
  if (!addForms[dayIndex]) {
    addForms[dayIndex] = createEmptyItemForm();
  }

  return addForms[dayIndex];
}

function updateDays(mutator: (days: ItineraryDay[]) => void) {
  const nextDays = cloneItineraryDays(props.days);
  mutator(nextDays);
  emit("update:days", nextDays);
}

function createFormFromItem(item: ItineraryItem): EditableItemForm {
  return {
    time: item.time,
    type: item.type,
    name: item.name,
    description: item.description,
    address: item.address,
    duration: item.duration,
    ticket_price: item.ticket_price,
  };
}

function createEmptyItemForm(): EditableItemForm {
  return {
    time: "10:00",
    type: "free_time",
    name: "",
    description: "",
    address: "",
    duration: "1 小时",
    ticket_price: 0,
  };
}

function normalizeForm(form: EditableItemForm): EditableItemForm {
  return {
    time: form.time.trim() || "时间待定",
    type: form.type.trim() || "free_time",
    name: form.name.trim() || "自定义行程项",
    description: form.description.trim() || "暂无描述",
    address: form.address.trim() || "地址待定",
    duration: form.duration.trim() || "待定",
    ticket_price: normalizePrice(form.ticket_price),
  };
}

function normalizePrice(price: number) {
  const value = Number(price);
  return Number.isFinite(value) && value >= 0 ? value : 0;
}
</script>

<template>
  <section class="panel itinerary-panel">
    <div class="panel-heading">
      <h2>行程安排</h2>
      <span>{{ days.length }} 天</span>
    </div>

    <article v-for="(day, dayArrayIndex) in days" :key="day.day_index" class="day-card">
      <div class="day-meta">
        <strong>Day {{ day.day_index }}</strong>
        <span>{{ day.date || "日期待定" }}</span>
      </div>
      <h3>{{ day.title || "未命名行程" }}</h3>

      <div class="weather-row">
        <strong>{{ day.weather?.condition || "天气待定" }}</strong>
        <span>{{ day.weather?.temperature || "温度待定" }}</span>
        <p>{{ day.weather?.suggestion || "暂无天气建议" }}</p>
      </div>

      <div class="item-list">
        <p v-if="(day.items || []).length === 0" class="empty-day">这一天暂无行程项，可以添加自定义安排。</p>

        <article
          v-for="(item, itemIndex) in day.items || []"
          :key="itemKey(day, item, itemIndex)"
          class="item-card editable-item-card"
          :data-testid="`trip-item-${day.day_index}-${itemIndex}`"
        >
          <div class="item-time">
            <span>{{ item.time || "时间待定" }}</span>
            <strong>{{ getTypeLabel(item.type) }}</strong>
          </div>

          <div class="item-content">
            <template v-if="isEditing(dayArrayIndex, itemIndex)">
              <div class="export-only export-item-summary">
                <h4>{{ item.name || "未命名地点" }}</h4>
                <p>{{ item.description || "暂无描述" }}</p>
                <dl>
                  <div>
                    <dt>地址</dt>
                    <dd>{{ item.address || "地址待定" }}</dd>
                  </div>
                  <div>
                    <dt>时长</dt>
                    <dd>{{ item.duration || "待定" }}</dd>
                  </div>
                  <div>
                    <dt>门票</dt>
                    <dd>{{ formatPrice(item.ticket_price) }}</dd>
                  </div>
                  <div>
                    <dt>坐标</dt>
                    <dd>{{ mapLocation(item) }}</dd>
                  </div>
                </dl>
              </div>

              <div class="inline-edit-form no-export">
                <div class="edit-grid">
                  <label>
                    时间
                    <input v-model="editDraft.time" :data-testid="`edit-time-${day.day_index}-${itemIndex}`" />
                  </label>
                  <label>
                    类型
                    <select v-model="editDraft.type" :data-testid="`edit-type-${day.day_index}-${itemIndex}`">
                      <option v-for="option in typeOptions" :key="option.value" :value="option.value">
                        {{ option.label }}
                      </option>
                    </select>
                  </label>
                  <label>
                    名称
                    <input v-model="editDraft.name" :data-testid="`edit-name-${day.day_index}-${itemIndex}`" />
                  </label>
                  <label>
                    门票
                    <input
                      v-model.number="editDraft.ticket_price"
                      type="number"
                      min="0"
                      step="1"
                      :data-testid="`edit-ticket-${day.day_index}-${itemIndex}`"
                    />
                  </label>
                  <label>
                    地址
                    <input v-model="editDraft.address" :data-testid="`edit-address-${day.day_index}-${itemIndex}`" />
                  </label>
                  <label>
                    时长
                    <input v-model="editDraft.duration" :data-testid="`edit-duration-${day.day_index}-${itemIndex}`" />
                  </label>
                </div>
                <label class="full-field">
                  描述
                  <textarea v-model="editDraft.description" rows="3" :data-testid="`edit-description-${day.day_index}-${itemIndex}`"></textarea>
                </label>
                <div class="item-actions no-export">
                  <button type="button" class="secondary-button" :data-testid="`save-item-${day.day_index}-${itemIndex}`" @click="saveEdit(dayArrayIndex, itemIndex)">
                    保存
                  </button>
                  <button type="button" class="ghost-button" @click="cancelEdit">取消</button>
                </div>
              </div>
            </template>

            <template v-else>
              <div class="item-title-row">
                <h4>{{ item.name || "未命名地点" }}</h4>
                <div class="item-actions no-export">
                  <button type="button" class="ghost-button" :disabled="itemIndex === 0" :data-testid="`move-up-${day.day_index}-${itemIndex}`" @click="moveItem(dayArrayIndex, itemIndex, -1)">
                    上移
                  </button>
                  <button
                    type="button"
                    class="ghost-button"
                    :disabled="itemIndex === day.items.length - 1"
                    :data-testid="`move-down-${day.day_index}-${itemIndex}`"
                    @click="moveItem(dayArrayIndex, itemIndex, 1)"
                  >
                    下移
                  </button>
                  <button type="button" class="secondary-button" :data-testid="`edit-item-${day.day_index}-${itemIndex}`" @click="startEdit(dayArrayIndex, itemIndex, item)">
                    编辑
                  </button>
                  <button type="button" class="danger-button" :data-testid="`delete-item-${day.day_index}-${itemIndex}`" @click="deleteItem(dayArrayIndex, itemIndex)">
                    删除
                  </button>
                </div>
              </div>
              <p>{{ item.description || "暂无描述" }}</p>
              <dl>
                <div>
                  <dt>地址</dt>
                  <dd>{{ item.address || "地址待定" }}</dd>
                </div>
                <div>
                  <dt>时长</dt>
                  <dd>{{ item.duration || "待定" }}</dd>
                </div>
                <div>
                  <dt>门票</dt>
                  <dd>{{ formatPrice(item.ticket_price) }}</dd>
                </div>
                <div>
                  <dt>坐标</dt>
                  <dd>{{ mapLocation(item) }}</dd>
                </div>
              </dl>
            </template>
          </div>
        </article>
      </div>

      <div class="add-item-card no-export">
        <h4>添加行程项</h4>
        <div class="edit-grid">
          <label>
            时间
            <input v-model="getAddForm(day.day_index).time" :data-testid="`add-time-${day.day_index}`" />
          </label>
          <label>
            类型
            <select v-model="getAddForm(day.day_index).type" :data-testid="`add-type-${day.day_index}`">
              <option v-for="option in typeOptions" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>
          <label>
            名称
            <input v-model="getAddForm(day.day_index).name" :data-testid="`add-name-${day.day_index}`" />
          </label>
          <label>
            门票
            <input v-model.number="getAddForm(day.day_index).ticket_price" type="number" min="0" step="1" :data-testid="`add-ticket-${day.day_index}`" />
          </label>
          <label>
            地址
            <input v-model="getAddForm(day.day_index).address" :data-testid="`add-address-${day.day_index}`" />
          </label>
          <label>
            时长
            <input v-model="getAddForm(day.day_index).duration" :data-testid="`add-duration-${day.day_index}`" />
          </label>
        </div>
        <label class="full-field">
          描述
          <textarea v-model="getAddForm(day.day_index).description" rows="2" :data-testid="`add-description-${day.day_index}`"></textarea>
        </label>
        <button type="button" class="secondary-button add-item-button" :data-testid="`add-item-${day.day_index}`" @click="addItem(dayArrayIndex, day.day_index)">
          添加行程项
        </button>
      </div>
    </article>

    <div v-if="hotel" class="hotel-row">
      <strong>{{ hotel.name || "酒店待定" }}</strong>
      <span>{{ hotel.address || "地址待定" }} · 每晚约 ¥{{ hotel.price_per_night ?? 0 }}</span>
    </div>
  </section>
</template>
