<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import {
  CheckCircle2,
  Clock,
  Eye,
  Layers,
  Loader2,
  RotateCcw,
  Wrench,
  X,
} from "lucide-vue-next";
import type { TaskCard } from "../types";

const props = defineProps<{
  tasks: TaskCard[];
  selectedAgentId: string | null;
}>();

const emit = defineEmits<{
  (e: "clear-filter"): void;
}>();

const inspectedTask = ref<TaskCard | null>(null);
const dialogRef = ref<HTMLDialogElement | null>(null);

const visibleTasks = computed(() =>
  props.selectedAgentId
    ? props.tasks.filter((t) => t.owner_agent === props.selectedAgentId)
    : props.tasks,
);

const columns = computed(() => [
  {
    key: "todo",
    title: "Cần làm",
    tone: "slate",
    items: visibleTasks.value.filter((t) => t.status === "todo"),
  },
  {
    key: "in_progress",
    title: "Đang xử lý",
    tone: "blue",
    items: visibleTasks.value.filter((t) => t.status === "in_progress"),
  },
  {
    key: "review",
    title: "Kiểm định / Sửa",
    tone: "amber",
    items: visibleTasks.value.filter(
      (t) => t.status === "review" || t.status === "revision",
    ),
  },
  {
    key: "done",
    title: "Hoàn thành",
    tone: "green",
    items: visibleTasks.value.filter(
      (t) =>
        t.status === "done" ||
        t.status === "cancelled" ||
        t.status === "failed",
    ),
  },
]);

function formatMs(ms: number) {
  if (!ms) return "—";
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${ms}ms`;
}

async function openTask(card: TaskCard) {
  inspectedTask.value = card;
  await nextTick();
  const el = dialogRef.value;
  if (el && typeof el.showModal === "function" && !el.open) {
    el.showModal();
  }
}

function closeTask() {
  const el = dialogRef.value;
  if (el && el.open) el.close();
  inspectedTask.value = null;
}

function onBackdropClick(ev: MouseEvent) {
  const el = dialogRef.value;
  if (!el) return;
  const r = el.getBoundingClientRect();
  const outside =
    ev.clientX < r.left ||
    ev.clientX > r.right ||
    ev.clientY < r.top ||
    ev.clientY > r.bottom;
  if (outside) closeTask();
}
</script>

<template>
  <section class="kanban-card">
    <div class="kanban-head">
      <div class="kanban-title-row">
        <h3><Layers :size="15" /> Bảng Task Tự Động (Auto Kanban)</h3>
        <span class="hint">Bấm bất kỳ thẻ nào để xem dữ liệu bàn giao</span>
      </div>
      <button
        v-if="selectedAgentId"
        type="button"
        class="filter-clear"
        @click="emit('clear-filter')"
      >
        <X :size="12" /> Đang lọc 1 Agent · Hiện tất cả
      </button>
    </div>

    <div class="kanban-grid">
      <div
        v-for="col in columns"
        :key="col.key"
        class="kanban-col"
        :class="'tone-' + col.tone"
      >
        <div class="col-head">
          <span>{{ col.title }}</span>
          <span class="col-badge">{{ col.items.length }}</span>
        </div>

        <div class="col-list">
          <button
            v-for="card in col.items"
            :key="card.task_id"
            type="button"
            class="task-card"
            :class="card.status"
            @click="openTask(card)"
          >
            <div class="card-top">
              <span class="task-id">{{ card.task_id }}</span>
              <span class="tier-pill" :class="'tier-' + card.model_tier">
                {{ card.model_tier === "lead" ? "Lead 70B" : card.model_tier === "worker" ? "Worker 8B" : "0 AI" }}
              </span>
            </div>
            <strong class="card-title">{{ card.title }}</strong>
            <p class="card-action">
              <Loader2 v-if="card.status === 'in_progress'" :size="12" class="spin" />
              <RotateCcw v-else-if="card.status === 'revision'" :size="12" />
              <CheckCircle2 v-else-if="card.status === 'done'" :size="12" />
              <span>{{ card.active_action || card.description }}</span>
            </p>
            <div class="card-foot">
              <span><Clock :size="11" /> {{ formatMs(card.duration_ms) }}</span>
              <span><Wrench :size="11" /> {{ card.tool_calls }}</span>
              <span class="peek"><Eye :size="11" /> Chi tiết</span>
            </div>
          </button>

          <p v-if="!col.items.length" class="empty-col">Trống</p>
        </div>
      </div>
    </div>

    <!-- Hộp thoại native <dialog> soi sản phẩm trung gian (không đẩy bố cục trang) -->
    <dialog
      ref="dialogRef"
      class="artifact-dialog"
      closedby="any"
      aria-labelledby="task-dialog-title"
      @close="inspectedTask = null"
      @click="onBackdropClick"
    >
      <div v-if="inspectedTask" class="dialog-inner">
        <div class="dialog-head">
          <div class="dialog-title-wrap">
            <span class="task-id">{{ inspectedTask.task_id }}</span>
            <h1 id="task-dialog-title">{{ inspectedTask.title }}</h1>
          </div>
          <button
            type="button"
            class="icon-close"
            aria-label="Đóng hộp chi tiết"
            autofocus
            @click="closeTask"
          >
            <X :size="16" />
          </button>
        </div>

        <div class="dialog-meta">
          <span class="owner-pill">{{ inspectedTask.agent_label }}</span>
          <span>Thời gian: <strong>{{ formatMs(inspectedTask.duration_ms) }}</strong></span>
          <span>Tool calls: <strong>{{ inspectedTask.tool_calls }}</strong></span>
          <span v-if="inspectedTask.depends_on.length">
            Phụ thuộc: <code>{{ inspectedTask.depends_on.join(", ") }}</code>
          </span>
        </div>

        <p class="dialog-summary">
          {{ inspectedTask.artifact_summary || inspectedTask.active_action || inspectedTask.description }}
        </p>

        <pre
          v-if="Object.keys(inspectedTask.artifact_data || {}).length"
          class="dialog-json"
        >{{ JSON.stringify(inspectedTask.artifact_data, null, 2) }}</pre>
      </div>
    </dialog>
  </section>
</template>

<style scoped>
.kanban-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px;
}
.kanban-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
.kanban-title-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}
.kanban-title-row h3 {
  margin: 0;
  font-size: 14.5px;
  color: #0f172a;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.hint {
  font-size: 12px;
  color: #64748b;
}
.filter-clear {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid #bfdbfe;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.kanban-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}
@media (max-width: 1040px) {
  .kanban-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 600px) {
  .kanban-grid {
    grid-template-columns: 1fr;
  }
}
.kanban-col {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 11px;
  padding: 9px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.kanban-col.tone-blue {
  background: #f5f9ff;
  border-color: #dbeafe;
}
.kanban-col.tone-amber {
  background: #fffdf5;
  border-color: #fef3c7;
}
.kanban-col.tone-green {
  background: #f5fdf9;
  border-color: #d1fae5;
}
.col-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 700;
  color: #334155;
  padding: 0 2px 6px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.2);
}
.col-badge {
  padding: 1px 7px;
  border-radius: 999px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  font-size: 11px;
  color: #475569;
}
.col-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-height: 76px;
}
.task-card {
  width: 100%;
  text-align: left;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  padding: 9px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 5px;
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.task-card:hover {
  border-color: #93c5fd;
  transform: translateY(-1px);
}
.task-card.in_progress {
  border-color: #60a5fa;
  background: #eff6ff;
}
.task-card.revision {
  border-color: #f59e0b;
  background: #fffbeb;
}
.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}
.task-id {
  font-size: 10.5px;
  font-weight: 800;
  padding: 2px 6px;
  border-radius: 5px;
  background: #0f172a;
  color: #ffffff;
  flex-shrink: 0;
}
.owner-pill,
.tier-pill {
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 999px;
  background: #f1f5f9;
  color: #334155;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tier-pill.tier-lead {
  background: #eff6ff;
  color: #1d4ed8;
}
.tier-pill.tier-worker {
  background: #eef2ff;
  color: #4338ca;
}
.tier-pill.tier-code {
  background: #fef3c7;
  color: #92400e;
}
.card-title {
  font-size: 12.5px;
  line-height: 1.35;
  color: #0f172a;
}
.card-action {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.4;
  color: #475569;
  display: flex;
  align-items: flex-start;
  gap: 5px;
}
.card-action span {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.card-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: #64748b;
  padding-top: 5px;
  border-top: 1px dashed #e2e8f0;
}
.card-foot span {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}
.peek {
  color: #2563eb;
  font-weight: 600;
}
.empty-col {
  margin: auto;
  font-size: 12px;
  color: #94a3b8;
  padding: 14px 0;
}
.artifact-dialog {
  width: min(720px, calc(100vw - 32px));
  max-height: 82vh;
  padding: 0;
  border: 1px solid #cbd5e1;
  border-radius: 16px;
  background: #ffffff;
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22);
}
.artifact-dialog:modal {
  overscroll-behavior: contain;
}
.artifact-dialog::backdrop {
  background: rgba(15, 23, 42, 0.42);
  overflow: hidden;
  overscroll-behavior: contain;
}
.dialog-inner {
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.dialog-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.dialog-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.dialog-title-wrap h1 {
  margin: 0;
  font-size: 16px;
  color: #0f172a;
}
.icon-close {
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #475569;
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  cursor: pointer;
  flex-shrink: 0;
}
.dialog-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 12.5px;
  color: #475569;
}
.dialog-summary {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.55;
  color: #1e293b;
}
.dialog-json {
  margin: 0;
  max-height: 46vh;
  overflow: auto;
  padding: 12px;
  border-radius: 10px;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 12px;
  line-height: 1.5;
}
.spin {
  animation: spin 1s linear infinite;
  flex-shrink: 0;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
