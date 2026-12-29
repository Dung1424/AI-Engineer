<script setup lang="ts">
import { computed } from "vue";
import {
  Brain,
  CheckCircle2,
  Clock,
  Compass,
  GitBranch,
  Loader2,
  Minimize2,
  PauseCircle,
  Radar,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Wrench,
  Zap,
} from "lucide-vue-next";
import type { AgentEvent, RunRecord, SubagentBrief, TaskCard } from "../types";

const props = defineProps<{
  record: RunRecord;
  elapsedSeconds: number;
  selectedAgentId: string | null;
}>();

const emit = defineEmits<{
  (e: "select-agent", agentId: string): void;
}>();

const taskMap = computed(() => {
  const map: Record<string, TaskCard> = {};
  for (const t of props.record.tasks) {
    map[t.task_id] = t;
  }
  return map;
});

const briefMap = computed(() => {
  const map: Record<string, SubagentBrief> = {};
  for (const b of props.record.subagent_briefs) {
    map[b.subagent_id] = b;
  }
  return map;
});

const subagentTasks = computed(() =>
  props.record.tasks.filter(
    (t) => t.stage === "subagent" || t.stage === "followup",
  ),
);

const planTask = computed(() => taskMap.value["PLAN"] ?? null);
const synthTask = computed(() => taskMap.value["SYNTH"] ?? null);
const citeTask = computed(() => taskMap.value["CITE"] ?? null);
const fixTask = computed(() => taskMap.value["T-FIX"] ?? null);

const isRunning = computed(
  () =>
    props.record.status === "running" ||
    props.record.status === "planning" ||
    props.record.status === "queued",
);

const isAwaitingApproval = computed(
  () => props.record.status === "awaiting_approval",
);

const latestEvent = computed<AgentEvent | null>(() => {
  const evs = props.record.events;
  return evs.length ? evs[evs.length - 1] : null;
});

function nodeState(task: TaskCard | null): "idle" | "running" | "revision" | "done" | "error" {
  if (!task) return "idle";
  if (task.status === "in_progress") return "running";
  if (task.status === "revision") return "revision";
  if (task.status === "failed") return "error";
  if (task.status === "done") return "done";
  return "idle";
}

function fmtMs(ms: number): string {
  if (!ms) return "";
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${ms}ms`;
}
</script>

<template>
  <section class="mission-stage" aria-label="Sân khấu mô phỏng Anthropic Orchestrator–Worker">
    <!-- HUD trên cùng -->
    <div class="hud-top">
      <div class="hud-left">
        <span
          class="live-indicator"
          :class="{
            running: isRunning,
            paused: isAwaitingApproval,
            done: record.status === 'completed',
          }"
        >
          <span class="pulse-dot"></span>
          {{
            isAwaitingApproval
              ? "CHỜ BẠN DUYỆT KẾ HOẠCH (HITL)"
              : isRunning
                ? "ORCHESTRATOR ĐANG ĐIỀU PHỐI"
                : record.status === "completed"
                  ? "HOÀN TẤT DEEP RESEARCH"
                  : record.status === "cancelled"
                    ? "ĐÃ DỪNG"
                    : "SẴN SÀNG"
          }}
        </span>
        <span class="hud-chip route">
          <Sparkles :size="12" />
          Lead 70B · Worker 8B
        </span>
        <span v-if="record.plan" class="hud-chip effort">
          <GitBranch :size="12" />
          Effort: {{ record.plan.complexity.toUpperCase() }} ({{ subagentTasks.length }} SA)
        </span>
      </div>

      <div class="hud-right">
        <span v-if="record.metrics.raw_chars_total > 0" class="hud-chip compress">
          <Minimize2 :size="12" />
          Nén {{ record.metrics.compression_ratio_pct.toFixed(0) }}% ngữ cảnh
        </span>
        <span v-if="record.metrics.parallel_saved_ms > 0" class="hud-chip saved">
          <Zap :size="12" />
          Tiết kiệm // {{ (record.metrics.parallel_saved_ms / 1000).toFixed(1) }}s
        </span>
        <span class="hud-chip clock">
          <Clock :size="12" />
          {{
            isRunning
              ? elapsedSeconds.toFixed(1) + "s"
              : (record.metrics.total_duration_ms / 1000).toFixed(1) + "s"
          }}
        </span>
      </div>
    </div>

    <!-- Sơ đồ 3 tầng động kiểu Anthropic -->
    <div class="arch-grid">
      <!-- CỘT 1: LEAD ORCHESTRATOR -->
      <div class="arch-col lead-col">
        <div class="col-kicker">1 · LEAD ORCHESTRATOR (70B)</div>
        <button
          type="button"
          class="agent-node lead-node"
          :class="[
            nodeState(planTask),
            { selected: selectedAgentId === 'lead_orchestrator', waiting: isAwaitingApproval },
          ]"
          @click="emit('select-agent', 'lead_orchestrator')"
        >
          <div class="node-head">
            <span class="node-icon cyan"><Brain :size="15" /></span>
            <div class="node-titles">
              <strong>Lead Orchestrator</strong>
              <small>Effort Scaling · Phân rã nhánh</small>
            </div>
            <PauseCircle v-if="isAwaitingApproval" :size="16" class="st-amber" />
            <Loader2 v-else-if="nodeState(planTask) === 'running'" :size="15" class="spin st-cyan" />
            <CheckCircle2 v-else-if="nodeState(planTask) === 'done'" :size="15" class="st-green" />
          </div>
          <p class="node-action">
            {{
              isAwaitingApproval
                ? "Đang tạm dừng chờ bạn duyệt / chỉnh sửa danh sách Subagent bên dưới…"
                : planTask?.active_action || "Phân tích độ phức tạp câu hỏi…"
            }}
          </p>
          <div class="node-foot">
            <span class="mini-tag">Model: Lead 70B</span>
            <span v-if="planTask?.duration_ms" class="mini-tag">{{ fmtMs(planTask.duration_ms) }}</span>
          </div>
        </button>
      </div>

      <!-- CỘT 2: FAN-OUT SONG SONG ĐỘNG (2–5 SUBAGENT + FOLLOW-UP) -->
      <div class="arch-col workers-col">
        <div class="col-kicker">
          2 · FAN-OUT SONG SONG CÔ LẬP (WORKER 8B · {{ subagentTasks.length }} SUBAGENT)
        </div>
        <div class="workers-stack">
          <button
            v-for="task in subagentTasks"
            :key="task.task_id"
            type="button"
            class="agent-node worker-node"
            :class="[
              nodeState(task),
              {
                selected: selectedAgentId === task.owner_agent,
                followup: task.stage === 'followup',
              },
            ]"
            @click="emit('select-agent', task.owner_agent)"
          >
            <div class="node-head">
              <span class="node-icon" :class="task.stage === 'followup' ? 'amber' : 'indigo'">
                <Radar :size="14" />
              </span>
              <div class="node-titles">
                <strong>{{ task.task_id }} · {{ task.title }}</strong>
                <small>
                  {{ task.stage === "followup" ? "Nhánh đẻ động lấp lỗ hổng" : "Cửa sổ ngữ cảnh cô lập · Search → Read → Compress" }}
                </small>
              </div>
              <Loader2 v-if="nodeState(task) === 'running'" :size="14" class="spin st-indigo" />
              <CheckCircle2 v-else-if="nodeState(task) === 'done'" :size="14" class="st-green" />
            </div>
            <p class="node-action">{{ task.active_action || task.description }}</p>
            <div class="node-foot">
              <span class="mini-tag"><Wrench :size="10" /> {{ task.tool_calls }} tool</span>
              <span v-if="briefMap[task.task_id]" class="mini-tag compress-tag">
                Nén {{ briefMap[task.task_id].compression_ratio_pct.toFixed(0) }}%
              </span>
              <span v-if="briefMap[task.task_id]" class="mini-tag">
                {{ briefMap[task.task_id].source_ids.length }} nguồn
              </span>
              <span v-if="task.duration_ms" class="mini-tag">{{ fmtMs(task.duration_ms) }}</span>
            </div>
          </button>

          <div v-if="!subagentTasks.length" class="empty-workers">
            Lead Orchestrator đang đánh giá độ khó để quyết định số lượng Subagent (2–5)…
          </div>
        </div>
      </div>

      <!-- CỘT 3: FAN-IN SYNTHESIZER -> CITATION VERIFIER -->
      <div class="arch-col fanin-col">
        <div class="col-kicker">3 · HỘI TỤ &amp; KIỂM ĐỊNH TRÍCH DẪN</div>

        <button
          type="button"
          class="agent-node synth-node"
          :class="[nodeState(synthTask), { selected: selectedAgentId === 'lead_synthesizer' }]"
          @click="emit('select-agent', 'lead_synthesizer')"
        >
          <div class="node-head">
            <span class="node-icon emerald"><Compass :size="15" /></span>
            <div class="node-titles">
              <strong>Lead Synthesizer</strong>
              <small>Chỉ đọc bản nén sạch · 70B</small>
            </div>
            <Loader2 v-if="nodeState(synthTask) === 'running'" :size="15" class="spin st-green" />
            <RotateCcw v-else-if="nodeState(synthTask) === 'revision'" :size="15" class="st-amber" />
            <CheckCircle2 v-else-if="nodeState(synthTask) === 'done'" :size="15" class="st-green" />
          </div>
          <p class="node-action">{{ synthTask?.active_action || "Chờ các bản nén Subagent hội tụ…" }}</p>
          <div class="node-foot">
            <span class="mini-tag">Model: Lead 70B</span>
            <span v-if="fixTask" class="mini-tag amber-tag">Đã sửa V2 (T-FIX)</span>
            <span v-if="synthTask?.duration_ms" class="mini-tag">{{ fmtMs(synthTask.duration_ms) }}</span>
          </div>
        </button>

        <button
          type="button"
          class="agent-node cite-node"
          :class="[nodeState(citeTask), { selected: selectedAgentId === 'citation_verifier' }]"
          @click="emit('select-agent', 'citation_verifier')"
        >
          <div class="node-head">
            <span class="node-icon amber"><ShieldCheck :size="15" /></span>
            <div class="node-titles">
              <strong>Citation Verifier</strong>
              <small>Đối chiếu [S#] độc lập · 0 AI</small>
            </div>
            <Loader2 v-if="nodeState(citeTask) === 'running'" :size="15" class="spin st-amber" />
            <CheckCircle2 v-else-if="nodeState(citeTask) === 'done'" :size="15" class="st-green" />
          </div>
          <p class="node-action">{{ citeTask?.active_action || "Chờ bản nháp V1 để kiểm chứng trích dẫn…" }}</p>
          <div class="node-foot">
            <span class="mini-tag">Deterministic (0 AI)</span>
            <span v-if="record.citation_final" class="mini-tag green-tag">
              {{ record.citation_final.grounding_score }}/100
            </span>
          </div>
        </button>
      </div>
    </div>

    <!-- Thanh ticker sự kiện thời gian thực -->
    <div v-if="latestEvent" class="live-ticker">
      <span class="ticker-seq">#{{ latestEvent.seq }}</span>
      <strong>{{ latestEvent.title }}</strong>
      <span v-if="latestEvent.detail" class="ticker-detail">— {{ latestEvent.detail }}</span>
    </div>
  </section>
</template>

<style scoped>
.mission-stage {
  background: radial-gradient(circle at 12% 10%, rgba(56, 189, 248, 0.14), transparent 36%),
    radial-gradient(circle at 88% 85%, rgba(129, 140, 248, 0.16), transparent 40%),
    #0b1120;
  border: 1px solid #1e293b;
  border-radius: 16px;
  padding: 16px;
  color: #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.hud-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.hud-left,
.hud-right {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}
.live-indicator {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(148, 163, 184, 0.15);
  border: 1px solid rgba(148, 163, 184, 0.25);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.04em;
  color: #cbd5e1;
}
.live-indicator.running {
  background: rgba(56, 189, 248, 0.16);
  border-color: rgba(56, 189, 248, 0.45);
  color: #7dd3fc;
}
.live-indicator.paused {
  background: rgba(251, 191, 36, 0.16);
  border-color: rgba(251, 191, 36, 0.45);
  color: #fde68a;
}
.live-indicator.done {
  background: rgba(52, 211, 153, 0.16);
  border-color: rgba(52, 211, 153, 0.42);
  color: #6ee7b7;
}
.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: currentColor;
}
.live-indicator.running .pulse-dot {
  animation: pulse 1.2s ease-in-out infinite;
}
.hud-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  background: rgba(30, 41, 59, 0.85);
  border: 1px solid rgba(71, 85, 105, 0.6);
  color: #cbd5e1;
}
.hud-chip.route {
  color: #93c5fd;
  border-color: rgba(96, 165, 250, 0.35);
}
.hud-chip.effort {
  color: #c4b5fd;
  border-color: rgba(167, 139, 250, 0.35);
}
.hud-chip.compress {
  color: #6ee7b7;
  border-color: rgba(52, 211, 153, 0.4);
}
.hud-chip.saved {
  color: #fde68a;
  border-color: rgba(251, 191, 36, 0.35);
}
.arch-grid {
  display: grid;
  grid-template-columns: 235px minmax(0, 1fr) 250px;
  gap: 12px;
  align-items: stretch;
}
@media (max-width: 960px) {
  .arch-grid {
    grid-template-columns: 1fr;
  }
}
.arch-col {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.col-kicker {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: #94a3b8;
  padding-left: 2px;
}
.workers-stack {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 8px;
}
.agent-node {
  text-align: left;
  background: rgba(15, 23, 42, 0.86);
  border: 1px solid #263449;
  border-radius: 12px;
  padding: 11px 12px;
  color: #e2e8f0;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 7px;
  transition: border-color 0.16s ease, box-shadow 0.16s ease, transform 0.15s ease;
}
.agent-node:hover {
  border-color: #60a5fa;
  transform: translateY(-1px);
}
.agent-node.selected {
  border-color: #38bdf8;
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.28);
}
.agent-node.running {
  border-color: #38bdf8;
  box-shadow: 0 0 18px rgba(56, 189, 248, 0.22);
}
.agent-node.waiting {
  border-color: #fbbf24;
  box-shadow: 0 0 16px rgba(251, 191, 36, 0.2);
}
.agent-node.done {
  border-color: rgba(52, 211, 153, 0.48);
}
.agent-node.followup {
  border-style: dashed;
  border-color: rgba(251, 191, 36, 0.65);
}
.node-head {
  display: flex;
  align-items: center;
  gap: 8px;
}
.node-icon {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.node-icon.cyan {
  background: rgba(56, 189, 248, 0.16);
  color: #38bdf8;
}
.node-icon.indigo {
  background: rgba(129, 140, 248, 0.18);
  color: #a5b4fc;
}
.node-icon.emerald {
  background: rgba(52, 211, 153, 0.16);
  color: #34d399;
}
.node-icon.amber {
  background: rgba(251, 191, 36, 0.18);
  color: #fbbf24;
}
.node-titles {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.node-titles strong {
  font-size: 12.5px;
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.node-titles small {
  font-size: 10.5px;
  color: #94a3b8;
}
.node-action {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.45;
  color: #cbd5e1;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.node-foot {
  margin-top: auto;
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}
.mini-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 6px;
  background: rgba(30, 41, 59, 0.9);
  color: #94a3b8;
}
.mini-tag.compress-tag {
  background: rgba(16, 185, 129, 0.16);
  color: #6ee7b7;
}
.mini-tag.amber-tag {
  background: rgba(245, 158, 11, 0.18);
  color: #fde68a;
}
.mini-tag.green-tag {
  background: rgba(16, 185, 129, 0.22);
  color: #6ee7b7;
}
.empty-workers {
  padding: 18px;
  border-radius: 12px;
  border: 1px dashed #334155;
  color: #94a3b8;
  font-size: 12px;
  text-align: center;
}
.live-ticker {
  display: flex;
  align-items: baseline;
  gap: 7px;
  flex-wrap: wrap;
  padding: 8px 12px;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.9);
  border: 1px solid #1e293b;
  font-size: 12px;
  color: #cbd5e1;
}
.ticker-seq {
  font-size: 11px;
  font-weight: 800;
  color: #38bdf8;
}
.ticker-detail {
  color: #94a3b8;
}
.st-cyan {
  color: #38bdf8;
}
.st-indigo {
  color: #a5b4fc;
}
.st-green {
  color: #34d399;
}
.st-amber {
  color: #fbbf24;
}
.spin {
  animation: spin 1s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.35;
    transform: scale(1.25);
  }
}
</style>
