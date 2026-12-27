<script setup lang="ts">
import { computed, ref } from "vue";
import type { ProjectFlow, ProjectStep } from "../types/project-guide";
import { readerPath } from "../services/content";
import {
  PROJECT_RUNTIME_SPECS,
  inferStepCallTrace,
} from "../data/project-runtime-specs";
import AppIcon from "./AppIcon.vue";
import LiveFlowScene from "./LiveFlowScene.vue";

export interface LiveFlowItem {
  flowIndex: number;
  title: string;
  subtitle?: string;
  flow: ProjectFlow;
}

const props = defineProps<{
  projectId: string;
  items: LiveFlowItem[];
  activeFlowIndex: number;
  activeStepIndex: number;
}>();

const emit = defineEmits<{
  (e: "select-flow", flowIndex: number): void;
  (e: "select-step", payload: { flowIndex: number; stepIndex: number }): void;
  (e: "jump-to-flow", flowIndex: number): void;
  (e: "jump-to-step", payload: { flowIndex: number; stepIndex: number }): void;
}>();

const playing = ref(true);
const PILL_TONES = ["cyan", "violet", "emerald", "amber"] as const;

const activeItem = computed(
  () =>
    props.items.find((it) => it.flowIndex === props.activeFlowIndex) ??
    props.items[0],
);

const activeSteps = computed(() => activeItem.value?.flow.steps ?? []);

const safeStepIdx = computed(() => {
  const len = activeSteps.value.length;
  if (!len) return 0;
  return Math.max(0, Math.min(len - 1, props.activeStepIndex));
});

const selectedStep = computed<ProjectStep | undefined>(
  () => activeSteps.value[safeStepIdx.value],
);

const runtimeSpec = computed(() => PROJECT_RUNTIME_SPECS[props.projectId]);

const enrichedSteps = computed(() =>
  activeSteps.value.map((st, idx) => {
    const trace = inferStepCallTrace(
      props.projectId,
      st.technicalActor || st.actor,
      st.title,
      st.input,
      st.output,
      st.action,
    );
    const shortTag =
      trace.mode === "ai"
        ? "AI"
        : trace.mode === "deterministic"
          ? "0 AI"
          : "ORCH";
    return { step: st, index: idx, trace, shortTag };
  }),
);

function relativeFile(path: string): string {
  return path.replace(`projects/${props.projectId}/`, "");
}

function shortText(text: string, maxLen = 46): string {
  return text.length > maxLen ? text.slice(0, maxLen - 2).trimEnd() + "…" : text;
}

function pickFlowAndJump(flowIndex: number) {
  emit("jump-to-flow", flowIndex);
}

function pickStepAndJump(stepIndex: number) {
  if (!activeItem.value) return;
  emit("jump-to-step", {
    flowIndex: activeItem.value.flowIndex,
    stepIndex,
  });
}
</script>

<template>
  <aside
    v-if="activeItem"
    class="live-flow-stage lf-split"
    aria-label="Sơ đồ mô phỏng luồng hoạt động tương tác"
  >
    <div class="lf-top-accent" aria-hidden="true"></div>

    <!-- Header gọn gàng -->
    <header class="lf-head">
      <div class="lf-title-row">
        <span class="lf-live-dot" :class="{ paused: !playing }"></span>
        <span class="lf-engine-label">
          AI KINETIC FLOW · REPO {{ projectId.slice(0, 2) }}
        </span>
      </div>
      <div class="lf-head-ctrls">
        <button
          type="button"
          class="lf-play-btn"
          @click="playing = !playing"
        >
          <AppIcon :name="playing ? 'Pause' : 'Play'" :size="12" />
          {{ playing ? "Dừng" : "Chạy" }}
        </button>
        <span class="lf-live-badge">{{ playing ? "LIVE" : "PAUSED" }}</span>
      </div>
    </header>

    <!-- Sân khấu Canvas 60fps -->
    <LiveFlowScene
      :project-id="projectId"
      :items="items"
      :active-flow-index="activeItem.flowIndex"
      :active-step-index="safeStepIdx"
      :playing="playing"
      @select-flow="pickFlowAndJump($event)"
      @select-step="emit('jump-to-step', $event)"
      @jump-to-flow="pickFlowAndJump($event)"
    />

    <!-- Bảng tóm tắt 3 dòng thẳng hàng, gọn gàng, tương phản rõ -->
    <dl v-if="runtimeSpec" class="lf-stack-grid" aria-label="Kiến trúc Model và điều phối">
      <div class="lf-spec-row">
        <dt class="model">Model</dt>
        <dd>{{ runtimeSpec.models }}</dd>
      </div>
      <div class="lf-spec-row">
        <dt class="orch">Điều phối</dt>
        <dd>{{ runtimeSpec.orchestrator }}</dd>
      </div>
      <div class="lf-spec-row">
        <dt class="call">Cách gọi</dt>
        <dd>{{ runtimeSpec.callPattern }}</dd>
      </div>
    </dl>

    <!-- Thanh chọn nhánh Luồng duy nhất (không lặp chip) -->
    <div class="lf-block">
      <div class="lf-block-label">CHỌN LUỒNG HOẠT ĐỘNG</div>
      <div class="lf-pills" role="tablist" aria-label="Chọn nhánh luồng mô phỏng">
        <button
          v-for="(item, idx) in items"
          :key="item.flowIndex"
          type="button"
          role="tab"
          class="lf-pill"
          :class="[
            PILL_TONES[idx % PILL_TONES.length],
            { active: item.flowIndex === activeItem.flowIndex },
          ]"
          :aria-selected="item.flowIndex === activeItem.flowIndex"
          @click="pickFlowAndJump(item.flowIndex)"
        >
          <span class="lf-pill-num">{{ String(idx + 1).padStart(2, "0") }}</span>
          <span>{{ shortText(item.title, 34) }}</span>
        </button>
      </div>
    </div>

    <!-- Danh sách bước gọn có gắn nhãn AI / ORCH / 0 AI ngay trên từng dòng -->
    <div class="lf-block">
      <div class="lf-block-label">
        CÁC BƯỚC XỬ LÝ ({{ activeSteps.length }}) — BẤM ĐỂ MỞ BÊN PHẢI
      </div>
      <ol class="lf-step-rail" aria-label="Danh sách bước trong luồng">
        <li v-for="entry in enrichedSteps" :key="entry.step.title">
          <button
            type="button"
            class="lf-node"
            :class="{ active: entry.index === safeStepIdx }"
            @click="pickStepAndJump(entry.index)"
          >
            <span class="lf-node-num">{{ String(entry.index + 1).padStart(2, "0") }}</span>
            <span class="lf-node-copy">
              <strong>{{ shortText(entry.step.title, 50) }}</strong>
              <small>{{ shortText(entry.trace.caller, 46) }}</small>
            </span>
            <span class="lf-mode-tag" :class="entry.trace.mode">
              {{ entry.shortTag }}
            </span>
          </button>
        </li>
      </ol>
    </div>

    <!-- Thanh mở nhanh code bước đang chọn -->
    <div v-if="selectedStep" class="lf-footer">
      <button
        type="button"
        class="lf-action-primary"
        @click="pickStepAndJump(safeStepIdx)"
      >
        <AppIcon name="ArrowRight" :size="14" />
        Xem bước {{ safeStepIdx + 1 }} bên phải
      </button>
      <RouterLink
        class="lf-action-code"
        :to="readerPath(selectedStep.file)"
        :title="relativeFile(selectedStep.file)"
      >
        <AppIcon name="FileCode2" :size="13" />
        <code>{{ relativeFile(selectedStep.file).split("/").pop() }}</code>
      </RouterLink>
    </div>
  </aside>
</template>

<style scoped>
.live-flow-stage {
  position: relative;
  border-radius: 18px;
  background: #0b1120;
  border: 1px solid #1e2a45;
  box-shadow: 0 16px 36px rgba(7, 11, 24, 0.28);
  color: #e2e8f0;
  padding: 14px 15px 15px;
  display: grid;
  gap: 12px;
}

.lf-top-accent {
  position: absolute;
  top: 0;
  left: 14px;
  right: 14px;
  height: 2px;
  border-radius: 999px;
  background: linear-gradient(90deg, #38bdf8, #818cf8, #34d399);
}

.lf-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.lf-title-row {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.lf-live-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: #34d399;
  box-shadow: 0 0 8px #34d399;
  animation: lf-blink 1.8s ease-in-out infinite;
}

.lf-live-dot.paused {
  background: #94a3b8;
  box-shadow: none;
  animation: none;
}

@keyframes lf-blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.lf-engine-label {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #cbd5e1;
}

.lf-head-ctrls {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.lf-play-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 7px;
  border: 1px solid #29395b;
  background: #111b31;
  color: #e2e8f0;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}

.lf-play-btn:hover {
  border-color: #38bdf8;
}

.lf-live-badge {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.1em;
  color: #7dd3fc;
}

/* Bảng 3 dòng thẳng hàng, sạch mắt và dễ đọc */
.lf-stack-grid {
  margin: 0;
  padding: 10px 12px;
  border-radius: 12px;
  background: #10192d;
  border: 1px solid #1f2e4e;
  display: grid;
  gap: 7px;
}

.lf-spec-row {
  display: grid;
  grid-template-columns: 74px minmax(0, 1fr);
  gap: 10px;
  align-items: baseline;
  font-size: 12.2px;
  line-height: 1.45;
}

.lf-spec-row dt {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.lf-spec-row dt.model { color: #c4b5fd; }
.lf-spec-row dt.orch { color: #7dd3fc; }
.lf-spec-row dt.call { color: #6ee7b7; }

.lf-spec-row dd {
  margin: 0;
  color: #f1f5f9;
  font-weight: 500;
}

.lf-block {
  display: grid;
  gap: 7px;
}

.lf-block-label {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #94a3b8;
}

.lf-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.lf-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border-radius: 9px;
  border: 1px solid #243352;
  background: #10192d;
  color: #cbd5e1;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: border-color 0.16s, background 0.16s, color 0.16s;
  text-align: left;
}

.lf-pill-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 10.5px;
  opacity: 0.72;
}

.lf-pill.cyan.active, .lf-pill.cyan:hover {
  background: rgba(56, 189, 248, 0.16);
  border-color: #38bdf8;
  color: #f0f9ff;
}

.lf-pill.violet.active, .lf-pill.violet:hover {
  background: rgba(167, 139, 250, 0.18);
  border-color: #a78bfa;
  color: #f5f3ff;
}

.lf-pill.emerald.active, .lf-pill.emerald:hover {
  background: rgba(52, 211, 153, 0.16);
  border-color: #34d399;
  color: #ecfdf5;
}

.lf-pill.amber.active, .lf-pill.amber:hover {
  background: rgba(251, 191, 36, 0.16);
  border-color: #fbbf24;
  color: #fffbeb;
}

.lf-step-rail {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 6px;
}

.lf-node {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 10px;
  border-radius: 10px;
  border: 1px solid #1e2d4b;
  background: #10192d;
  color: #e2e8f0;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}

.lf-node:hover {
  border-color: #38bdf8;
  background: #15223d;
}

.lf-node.active {
  border-color: #38bdf8;
  background: rgba(56, 189, 248, 0.14);
}

.lf-node-num {
  flex: none;
  width: 24px;
  height: 24px;
  border-radius: 999px;
  display: grid;
  place-items: center;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 10.5px;
  font-weight: 800;
  background: #182747;
  color: #93c5fd;
}

.lf-node.active .lf-node-num {
  background: #38bdf8;
  color: #081020;
}

.lf-node-copy {
  flex: 1 1 auto;
  min-width: 0;
  display: grid;
  gap: 2px;
}

.lf-node-copy strong {
  font-size: 12.5px;
  line-height: 1.35;
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.lf-node-copy small {
  font-size: 11px;
  color: #94a3b8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.lf-mode-tag {
  flex: none;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 10px;
  font-weight: 800;
  padding: 2px 7px;
  border-radius: 6px;
}

.lf-mode-tag.ai {
  background: rgba(167, 139, 250, 0.22);
  color: #ddd6fe;
}

.lf-mode-tag.deterministic {
  background: rgba(52, 211, 153, 0.18);
  color: #6ee7b7;
}

.lf-mode-tag.orchestrator {
  background: rgba(56, 189, 248, 0.18);
  color: #7dd3fc;
}

.lf-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid #1e2a45;
}

.lf-action-primary {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 12px;
  border-radius: 9px;
  border: none;
  background: #2563eb;
  color: #ffffff;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.lf-action-primary:hover {
  background: #1d4ed8;
}

.lf-action-code {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 10px;
  border-radius: 9px;
  border: 1px solid #293a5e;
  background: #10192d;
  color: #cbd5e1;
  font-size: 11.5px;
  text-decoration: none;
}

.lf-action-code:hover {
  border-color: #38bdf8;
  color: #ffffff;
}

.lf-action-code code {
  font-size: 11px;
  color: #7dd3fc;
  background: transparent;
  padding: 0;
}
</style>
