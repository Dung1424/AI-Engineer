<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Copy,
  Download,
  ExternalLink,
  FileText,
  FlaskConical,
  Layers,
  Minimize2,
  PanelLeftClose,
  PanelLeftOpen,
  Paperclip,
  Play,
  Plus,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Square,
  Trash2,
  X,
} from "lucide-vue-next";
import {
  approvePlan,
  cancelRun,
  deleteRun,
  fetchHealth,
  fetchRun,
  fetchRuns,
  fetchStarterPrompts,
  runGoldenEval,
  startRun,
  streamRunUrl,
} from "./api";
import AgentSimulationStage from "./components/AgentSimulationStage.vue";
import AutoKanbanBoard from "./components/AutoKanbanBoard.vue";
import type {
  GoldenEvalResult,
  HealthInfo,
  RunRecord,
  RunSummary,
  SourceItem,
  StarterPrompt,
  SubagentSpec,
} from "./types";

type ScreenMode = "new" | "workspace";
type WorkspaceView = "live" | "report" | "critic";

const health = ref<HealthInfo | null>(null);
const starterPrompts = ref<StarterPrompt[]>([]);
const runs = ref<RunSummary[]>([]);
const activeRecord = ref<RunRecord | null>(null);
const evalResult = ref<GoldenEvalResult | null>(null);

const screen = ref<ScreenMode>("new");
const workspaceView = ref<WorkspaceView>("live");
const sidebarCollapsed = ref(false);

const queryInput = ref(
  "So sánh kiến trúc, ưu nhược điểm và chi phí vận hành giữa LangGraph, CrewAI và mô hình Orchestrator–Worker của Anthropic khi xây hệ thống Multi-Agent production năm 2026",
);
const requirePlanApproval = ref(true);
const maxSubagents = ref(4);
const useAi = ref(true);
const useWebSearch = ref(true);
const simulateCitationDemo = ref(false);
const internalDocs = ref<Array<{ name: string; content: string }>>([]);

// Bộ soạn thảo Duyệt Kế hoạch Subagent (HITL)
const editableGoal = ref("");
const editableSubagents = ref<Array<{ id: string; name: string; focus: string; queriesText: string; expected_output: string }>>([]);
const approvingPlan = ref(false);

const selectedAgentId = ref<string | null>(null);
const highlightedSource = ref<SourceItem | null>(null);
const sourceDialogRef = ref<HTMLDialogElement | null>(null);
const evalDialogRef = ref<HTMLDialogElement | null>(null);

const launching = ref(false);
const runningEval = ref(false);
const copiedMd = ref(false);
const errorBanner = ref("");

const elapsedSeconds = ref(0);
let elapsedTimer: ReturnType<typeof setInterval> | null = null;
let activeEventSource: EventSource | null = null;

const isRunning = computed(
  () =>
    activeRecord.value?.status === "running" ||
    activeRecord.value?.status === "planning" ||
    activeRecord.value?.status === "queued",
);

const isAwaitingApproval = computed(
  () => activeRecord.value?.status === "awaiting_approval",
);

const finalReport = computed(
  () => activeRecord.value?.report_final || activeRecord.value?.report_v1 || null,
);

const finalCitation = computed(
  () => activeRecord.value?.citation_final || activeRecord.value?.citation_v1 || null,
);

const sourceMap = computed(() => {
  const map: Record<string, SourceItem> = {};
  for (const s of activeRecord.value?.sources ?? []) {
    map[s.source_id] = s;
  }
  return map;
});

const doneTasksCount = computed(
  () => activeRecord.value?.tasks.filter((t) => t.status === "done").length ?? 0,
);

function syncEditablePlanFromRecord(rec: RunRecord | null) {
  if (!rec?.plan) return;
  editableGoal.value = rec.plan.research_goal;
  editableSubagents.value = rec.plan.subagents.map((s) => ({
    id: s.subagent_id,
    name: s.name,
    focus: s.focus,
    queriesText: s.queries.join(", "),
    expected_output: s.expected_output,
  }));
}

function addEditableSubagent() {
  if (editableSubagents.value.length >= 5) return;
  const nextIdx = editableSubagents.value.length + 1;
  editableSubagents.value.push({
    id: `SA-${nextIdx}`,
    name: `Nhánh nghiên cứu bổ sung ${nextIdx}`,
    focus: "Đào sâu thêm một góc nhìn hoặc bằng chứng thực tế mới",
    queriesText: activeRecord.value?.query.slice(0, 55) || "",
    expected_output: "Tóm tắt phát hiện kèm [S#]",
  });
}

function removeEditableSubagent(index: number) {
  if (editableSubagents.value.length <= 1) return;
  editableSubagents.value.splice(index, 1);
}

function stopStreaming() {
  if (activeEventSource) {
    activeEventSource.close();
    activeEventSource = null;
  }
  if (elapsedTimer) {
    clearInterval(elapsedTimer);
    elapsedTimer = null;
  }
}

function startElapsedClock() {
  if (elapsedTimer) clearInterval(elapsedTimer);
  const start = Date.now();
  elapsedSeconds.value = 0;
  elapsedTimer = setInterval(() => {
    elapsedSeconds.value = (Date.now() - start) / 1000;
  }, 150);
}

function openNewResearch() {
  screen.value = "new";
  errorBanner.value = "";
}

function applyStarterPrompt(item: StarterPrompt) {
  queryInput.value = item.query;
}

async function onAttachFiles(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = Array.from(input.files ?? []).slice(0, 4);
  for (const file of files) {
    const text = await file.text();
    if (text.trim()) {
      internalDocs.value.push({
        name: file.name,
        content: text.slice(0, 15000),
      });
    }
  }
  input.value = "";
}

function removeInternalDoc(name: string) {
  internalDocs.value = internalDocs.value.filter((d) => d.name !== name);
}

function connectStream(runId: string) {
  stopStreaming();
  startElapsedClock();

  if (typeof EventSource === "undefined") {
    void pollUntilSettled(runId);
    return;
  }

  const es = new EventSource(streamRunUrl(runId));
  activeEventSource = es;

  es.onmessage = (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      if (msg.type === "snapshot" && msg.record) {
        activeRecord.value = msg.record as RunRecord;
        if (msg.record.status === "awaiting_approval") {
          syncEditablePlanFromRecord(activeRecord.value);
          stopStreaming();
          void refreshHistory();
          return;
        }
        if (["completed", "cancelled", "failed"].includes(msg.record.status)) {
          stopStreaming();
          void refreshHistory();
        }
        return;
      }

      if (activeRecord.value) {
        if (Array.isArray(msg.tasks)) activeRecord.value.tasks = msg.tasks;
        if (msg.metrics) activeRecord.value.metrics = msg.metrics;
        if (msg.plan) activeRecord.value.plan = msg.plan;
        if (msg.status) activeRecord.value.status = msg.status;
        if (msg.event) {
          const exists = activeRecord.value.events.some(
            (e) => e.seq === msg.event.seq,
          );
          if (!exists) activeRecord.value.events.push(msg.event);
        }
        if (
          msg.type === "plan_ready" ||
          msg.type === "run_completed" ||
          msg.type === "run_cancelled" ||
          msg.type === "run_failed"
        ) {
          void fetchRun(runId).then((full) => {
            activeRecord.value = full;
            if (full.status === "awaiting_approval") {
              syncEditablePlanFromRecord(full);
            }
            stopStreaming();
            void refreshHistory();
          });
        }
      }
    } catch {
      /* Bỏ qua gói lỗi */
    }
  };

  es.onerror = () => {
    es.close();
    activeEventSource = null;
    void fetchRun(runId)
      .then((full) => {
        activeRecord.value = full;
        if (full.status === "awaiting_approval") {
          syncEditablePlanFromRecord(full);
        }
        if (["completed", "cancelled", "failed", "awaiting_approval"].includes(full.status)) {
          stopStreaming();
          void refreshHistory();
        }
      })
      .catch(() => stopStreaming());
  };
}

async function pollUntilSettled(runId: string) {
  for (let i = 0; i < 60; i++) {
    const full = await fetchRun(runId);
    activeRecord.value = full;
    if (["completed", "cancelled", "failed", "awaiting_approval"].includes(full.status)) {
      if (full.status === "awaiting_approval") syncEditablePlanFromRecord(full);
      stopStreaming();
      await refreshHistory();
      return;
    }
    await new Promise((r) => setTimeout(r, 600));
  }
}

async function handleLaunch() {
  if (!queryInput.value.trim()) {
    errorBanner.value = "Hãy nhập câu hỏi nghiên cứu bất kỳ hoặc chọn 1 gợi ý bên dưới.";
    return;
  }
  errorBanner.value = "";
  launching.value = true;
  selectedAgentId.value = null;
  try {
    const res = await startRun({
      query: queryInput.value.trim(),
      require_plan_approval: requirePlanApproval.value,
      max_subagents: Number(maxSubagents.value) || 4,
      use_ai: useAi.value,
      use_web_search: useWebSearch.value,
      simulate_citation_demo: simulateCitationDemo.value,
      internal_docs: internalDocs.value,
    });
    activeRecord.value = res.record;
    screen.value = "workspace";
    workspaceView.value = "live";
    connectStream(res.run_id);
  } catch (err) {
    errorBanner.value =
      err instanceof Error ? err.message : "Không thể khởi chạy phiên nghiên cứu.";
  } finally {
    launching.value = false;
  }
}

async function handleApprovePlan() {
  if (!activeRecord.value) return;
  const subagents: SubagentSpec[] = editableSubagents.value
    .map((item, idx) => ({
      subagent_id: `SA-${idx + 1}`,
      name: item.name.trim() || `Subagent ${idx + 1}`,
      focus: item.focus.trim() || activeRecord.value!.query,
      queries: item.queriesText
        .split(/[\n,]+/)
        .map((q) => q.trim())
        .filter(Boolean)
        .slice(0, 3),
      expected_output: item.expected_output.trim() || "Tóm tắt phát hiện kèm [S#]",
    }))
    .map((s) => ({
      ...s,
      queries: s.queries.length ? s.queries : [activeRecord.value!.query.slice(0, 60)],
    }));

  if (!subagents.length) {
    errorBanner.value = "Cần ít nhất 1 Subagent trong kế hoạch.";
    return;
  }

  errorBanner.value = "";
  approvingPlan.value = true;
  try {
    const res = await approvePlan(activeRecord.value.run_id, {
      research_goal: editableGoal.value.trim() || activeRecord.value.query,
      subagents,
    });
    activeRecord.value = res.record;
    workspaceView.value = "live";
    connectStream(res.run_id);
  } catch (err) {
    errorBanner.value =
      err instanceof Error ? err.message : "Không thể duyệt kế hoạch Subagent.";
  } finally {
    approvingPlan.value = false;
  }
}

async function handleCancel() {
  if (!activeRecord.value) return;
  try {
    await cancelRun(activeRecord.value.run_id);
  } catch {
    /* ignore */
  }
}

async function openRun(runId: string) {
  stopStreaming();
  selectedAgentId.value = null;
  errorBanner.value = "";
  const full = await fetchRun(runId);
  activeRecord.value = full;
  if (full.status === "awaiting_approval") {
    syncEditablePlanFromRecord(full);
  }
  screen.value = "workspace";
  workspaceView.value = "live";
  if (["running", "planning", "queued"].includes(full.status)) {
    connectStream(runId);
  }
}

async function handleDeleteRun(runId: string) {
  await deleteRun(runId);
  if (activeRecord.value?.run_id === runId) {
    stopStreaming();
    activeRecord.value = null;
    screen.value = "new";
  }
  await refreshHistory();
}

async function handleRunEval() {
  runningEval.value = true;
  try {
    evalResult.value = await runGoldenEval();
    await nextTick();
    const el = evalDialogRef.value;
    if (el && typeof el.showModal === "function" && !el.open) {
      el.showModal();
    }
  } catch (err) {
    errorBanner.value =
      err instanceof Error ? err.message : "Không chạy được Golden Eval.";
  } finally {
    runningEval.value = false;
  }
}

async function copyMarkdown() {
  if (!activeRecord.value?.markdown_report) return;
  try {
    await navigator.clipboard.writeText(activeRecord.value.markdown_report);
    copiedMd.value = true;
    setTimeout(() => (copiedMd.value = false), 1800);
  } catch {
    /* ignore */
  }
}

function downloadMarkdown() {
  if (!activeRecord.value?.markdown_report) return;
  const blob = new Blob([activeRecord.value.markdown_report], {
    type: "text/markdown;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${activeRecord.value.run_id}-deep-research.md`;
  a.click();
  URL.revokeObjectURL(url);
}

function extractCitations(text: string): string[] {
  const matches = text.match(/\[(S\d+)\]/g) ?? [];
  return [...new Set(matches.map((m) => m.slice(1, -1)))];
}

async function inspectCitation(code: string) {
  highlightedSource.value = sourceMap.value[code] ?? null;
  if (!highlightedSource.value) return;
  await nextTick();
  const el = sourceDialogRef.value;
  if (el && typeof el.showModal === "function" && !el.open) {
    el.showModal();
  }
}

function closeDialog(el: HTMLDialogElement | null) {
  if (el && el.open) el.close();
}

function dismissOnOutside(ev: MouseEvent, el: HTMLDialogElement | null) {
  if (!el) return;
  const r = el.getBoundingClientRect();
  if (
    ev.clientX < r.left ||
    ev.clientX > r.right ||
    ev.clientY < r.top ||
    ev.clientY > r.bottom
  ) {
    el.close();
  }
}

function toggleAgentFilter(agentId: string) {
  selectedAgentId.value = selectedAgentId.value === agentId ? null : agentId;
}

async function refreshHistory() {
  try {
    runs.value = await fetchRuns();
  } catch {
    /* ignore */
  }
}

onMounted(async () => {
  try {
    const [h, prompts, hist] = await Promise.all([
      fetchHealth(),
      fetchStarterPrompts(),
      fetchRuns(),
    ]);
    health.value = h;
    starterPrompts.value = prompts;
    runs.value = hist;
    if (!h.cloudflare_ai_ready) useAi.value = false;
    if (hist.length > 0) {
      await openRun(hist[0].run_id);
    } else {
      screen.value = "new";
    }
  } catch (err) {
    errorBanner.value =
      err instanceof Error
        ? `Chưa kết nối được API Mây Research (:8024): ${err.message}`
        : "Chưa kết nối được API Mây Research.";
  }
});

onBeforeUnmount(() => stopStreaming());
</script>

<template>
  <div class="app-layout" :class="{ collapsed: sidebarCollapsed }">
    <!-- SIDEBAR TRÁI GỌN GÀNG -->
    <aside class="sidebar">
      <div class="sidebar-top">
        <div class="brand-row">
          <span class="brand-mark">MR</span>
          <div v-if="!sidebarCollapsed" class="brand-text">
            <strong>Mây Research</strong>
            <small>Anthropic Orchestrator</small>
          </div>
        </div>
        <button
          type="button"
          class="icon-btn"
          :title="sidebarCollapsed ? 'Mở thanh bên' : 'Thu gọn thanh bên'"
          :aria-label="sidebarCollapsed ? 'Mở thanh bên' : 'Thu gọn thanh bên'"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          <PanelLeftOpen v-if="sidebarCollapsed" :size="16" />
          <PanelLeftClose v-else :size="16" />
        </button>
      </div>

      <button
        type="button"
        class="new-run-btn"
        :class="{ active: screen === 'new' }"
        :title="sidebarCollapsed ? 'Nghiên cứu mới' : undefined"
        @click="openNewResearch"
      >
        <Plus :size="16" />
        <span v-if="!sidebarCollapsed">Nghiên cứu mới</span>
      </button>

      <div v-if="!sidebarCollapsed" class="history-section">
        <div class="history-label">Phiên gần đây ({{ runs.length }})</div>
        <div class="history-list">
          <div
            v-for="item in runs"
            :key="item.run_id"
            class="history-item"
            :class="{ active: screen === 'workspace' && activeRecord?.run_id === item.run_id }"
          >
            <button type="button" class="history-open" @click="openRun(item.run_id)">
              <span class="history-title">{{ item.query }}</span>
              <span class="history-sub">
                <span class="mini-dot" :class="item.status"></span>
                {{ item.subagents_count }} SA · {{ item.sources_count }} nguồn
                <template v-if="item.grounding_score !== null"> · {{ item.grounding_score }}/100</template>
              </span>
            </button>
            <button
              type="button"
              class="history-del"
              aria-label="Xóa phiên"
              @click="handleDeleteRun(item.run_id)"
            >
              <Trash2 :size="13" />
            </button>
          </div>
          <p v-if="!runs.length" class="empty-history">
            Chưa có phiên nào. Nhập câu hỏi bất kỳ bên phải để thả Subagent chạy song song!
          </p>
        </div>
      </div>

      <div class="sidebar-footer">
        <button
          type="button"
          class="eval-trigger"
          :disabled="runningEval"
          :title="sidebarCollapsed ? 'Chạy Golden Eval (4/4)' : undefined"
          @click="handleRunEval"
        >
          <FlaskConical :size="15" />
          <span v-if="!sidebarCollapsed">{{ runningEval ? "Đang chấm Eval…" : "Golden Eval (4/4)" }}</span>
        </button>
        <div v-if="!sidebarCollapsed" class="ai-status-line">
          <span class="mini-dot" :class="health?.cloudflare_ai_ready ? 'completed' : 'cancelled'"></span>
          <span>{{ health?.cloudflare_ai_ready ? "Routing: 70B + 8B" : "Chế độ Extractive Web" }}</span>
        </div>
      </div>
    </aside>

    <!-- KHÔNG GIAN LÀM VIỆC CHÍNH -->
    <main class="main-stage">
      <div v-if="errorBanner" class="alert-bar" role="alert">
        <span><AlertTriangle :size="15" /> {{ errorBanner }}</span>
        <button type="button" aria-label="Đóng lỗi" @click="errorBanner = ''"><X :size="14" /></button>
      </div>

      <!-- MÀN HÌNH 1: COMPOSER NGHIÊN CỨU MỞ (MỌI CHỦ ĐỀ) -->
      <section v-if="screen === 'new'" class="composer-page">
        <div class="composer-hero">
          <span class="hero-kicker"><Sparkles :size="13" /> MINI ANTHROPIC ORCHESTRATOR–WORKER DEEP RESEARCH</span>
          <h1>Bạn muốn đội Subagent nghiên cứu sâu câu hỏi nào?</h1>
          <p>
            Đặt bất kỳ câu hỏi mở nào (công nghệ, thị trường, so sánh giải pháp, pháp lý…). Lead Orchestrator sẽ tự đánh giá độ khó để đẻ 2–5 Subagent chạy song song, nén ngữ cảnh web thật và kiểm định trích dẫn độc lập.
          </p>
        </div>

        <div class="composer-box">
          <textarea
            v-model="queryInput"
            rows="3"
            placeholder="Ví dụ: So sánh LangGraph và CrewAI trong production; hoặc Hiện trạng thị trường xe điện tại Việt Nam 2026…"
          ></textarea>

          <div class="composer-actions">
            <div class="quick-toggles">
              <label class="pill-toggle">
                <input v-model="requirePlanApproval" type="checkbox" />
                <span>Duyệt kế hoạch (HITL)</span>
              </label>
              <label class="pill-toggle">
                <input v-model="useWebSearch" type="checkbox" />
                <span>Tìm Web thật</span>
              </label>
              <label class="pill-toggle">
                <input v-model="useAi" type="checkbox" :disabled="!health?.cloudflare_ai_ready" />
                <span>Model Routing 70B+8B</span>
              </label>
              <label class="pill-toggle">
                <input v-model="simulateCitationDemo" type="checkbox" />
                <span>Demo Citation sửa V1→V2</span>
              </label>
            </div>

            <button
              type="button"
              class="primary-run-btn"
              :disabled="launching"
              @click="handleLaunch"
            >
              <Play :size="15" />
              {{ launching ? "Đang lập kế hoạch…" : requirePlanApproval ? "Lập kế hoạch Subagent" : "Bắt đầu Deep Research" }}
            </button>
          </div>

          <details class="advanced-panel">
            <summary>
              <SlidersHorizontal :size="14" />
              Tùy chọn nâng cao (Tối đa {{ maxSubagents }} Subagent · {{ internalDocs.length }} tài liệu nội bộ)
            </summary>
            <div class="advanced-grid">
              <label class="adv-field">
                <span>Trần Subagent (Effort Scaling)</span>
                <select v-model.number="maxSubagents">
                  <option :value="2">Tối đa 2 Subagent (Nhanh)</option>
                  <option :value="3">Tối đa 3 Subagent (Cân bằng)</option>
                  <option :value="4">Tối đa 4 Subagent (Chuyên sâu)</option>
                  <option :value="5">Tối đa 5 Subagent (Toàn diện)</option>
                </select>
              </label>
              <div class="adv-field">
                <span>Tài liệu nội bộ (.md / .txt)</span>
                <label class="file-btn">
                  <Paperclip :size="13" /> Đính kèm tệp ({{ internalDocs.length }})
                  <input type="file" accept=".md,.txt,.csv,.json" multiple hidden @change="onAttachFiles" />
                </label>
              </div>
            </div>
            <div v-if="internalDocs.length" class="attached-row">
              <span v-for="doc in internalDocs" :key="doc.name" class="attached-tag">
                <FileText :size="12" /> {{ doc.name }}
                <button type="button" @click="removeInternalDoc(doc.name)"><X :size="11" /></button>
              </span>
            </div>
          </details>
        </div>

        <div class="scenario-section">
          <div class="scenario-section-title">Hoặc bấm chọn 1 câu hỏi gợi ý đa lĩnh vực (100% tìm web thật, 0 dữ liệu bịa sẵn)</div>
          <div class="scenario-cards">
            <button
              v-for="item in starterPrompts"
              :key="item.id"
              type="button"
              class="scenario-card"
              :class="{ active: queryInput === item.query }"
              @click="applyStarterPrompt(item)"
            >
              <span class="sc-meta">{{ item.category }}</span>
              <strong>{{ item.title }}</strong>
              <p>{{ item.query }}</p>
            </button>
          </div>
        </div>
      </section>

      <!-- MÀN HÌNH 2: WORKSPACE PHIÊN NGHIÊN CỨU -->
      <template v-else-if="activeRecord">
        <header class="ws-header">
          <div class="ws-title-block">
            <div class="ws-title-row">
              <h1>{{ activeRecord.query }}</h1>
              <span class="status-badge" :class="activeRecord.status">
                {{
                  isAwaitingApproval
                    ? "Chờ duyệt kế hoạch (HITL)"
                    : isRunning
                      ? `Đang chạy · ${doneTasksCount}/${activeRecord.tasks.length} task`
                      : activeRecord.status === "completed"
                        ? `Hoàn tất · Grounding ${finalCitation?.grounding_score ?? 0}/100`
                        : activeRecord.status === "cancelled"
                          ? "Đã dừng"
                          : "Lỗi"
                }}
              </span>
            </div>
            <p class="ws-sub">
              Anthropic Orchestrator–Worker ·
              <template v-if="activeRecord.plan">
                Effort: <strong>{{ activeRecord.plan.complexity }}</strong> ({{ activeRecord.plan.subagents.length }} Subagent)
              </template>
              <template v-if="activeRecord.metrics.raw_chars_total > 0">
                · Nén ngữ cảnh {{ activeRecord.metrics.compression_ratio_pct.toFixed(0) }}%
              </template>
            </p>
          </div>

          <div class="ws-header-actions">
            <button v-if="isRunning" type="button" class="danger-btn" @click="handleCancel">
              <Square :size="12" /> Dừng phiên
            </button>
            <template v-else-if="activeRecord.markdown_report">
              <button type="button" class="ghost-btn" @click="copyMarkdown">
                <Check v-if="copiedMd" :size="14" /><Copy v-else :size="14" />
                {{ copiedMd ? "Đã copy" : "Copy .md" }}
              </button>
              <button type="button" class="ghost-btn" @click="downloadMarkdown">
                <Download :size="14" /> Tải về
              </button>
            </template>
          </div>
        </header>

        <!-- Thanh 3 góc nhìn -->
        <nav class="view-tabs" aria-label="Góc nhìn phiên nghiên cứu">
          <button
            type="button"
            :class="{ active: workspaceView === 'live' }"
            @click="workspaceView = 'live'"
          >
            <Layers :size="15" />
            Điều phối &amp; Kanban
            <span class="tab-count">{{ doneTasksCount }}/{{ activeRecord.tasks.length }}</span>
          </button>
          <button
            type="button"
            :class="{ active: workspaceView === 'report' }"
            @click="workspaceView = 'report'"
          >
            <FileText :size="15" />
            Báo cáo Deep Research
          </button>
          <button
            type="button"
            :class="{ active: workspaceView === 'critic' }"
            @click="workspaceView = 'critic'"
          >
            <ShieldCheck :size="15" />
            Kiểm định &amp; Kho nguồn
            <span class="tab-count">{{ activeRecord.sources.length }}</span>
          </button>
        </nav>

        <!-- GÓC NHÌN 1: ĐIỀU PHỐI + DUYỆT KẾ HOẠCH HITL + AUTO KANBAN -->
        <div v-if="workspaceView === 'live'" class="view-pane">
          <!-- HỘP DUYỆT KẾ HOẠCH HITL (HUMAN-IN-THE-LOOP) -->
          <section v-if="isAwaitingApproval && activeRecord.plan" class="hitl-card">
            <div class="hitl-head">
              <div>
                <span class="hitl-kicker">HUMAN-IN-THE-LOOP · DUYỆT KẾ HOẠCH TRƯỚC KHI CÀO WEB</span>
                <h2>Lead Orchestrator đề xuất {{ editableSubagents.length }} Subagent ({{ activeRecord.plan.complexity }})</h2>
                <p>{{ activeRecord.plan.effort_rationale }}</p>
              </div>
              <div class="hitl-actions">
                <button
                  type="button"
                  class="ghost-btn"
                  :disabled="editableSubagents.length >= 5"
                  @click="addEditableSubagent"
                >
                  <Plus :size="14" /> Thêm Subagent
                </button>
                <button
                  type="button"
                  class="primary-run-btn"
                  :disabled="approvingPlan"
                  @click="handleApprovePlan"
                >
                  <Play :size="14" />
                  {{ approvingPlan ? "Đang thả Subagent…" : "Duyệt & Chạy song song" }}
                </button>
              </div>
            </div>

            <label class="adv-field goal-field">
              <span>Mục tiêu nghiên cứu tổng thể</span>
              <input v-model="editableGoal" type="text" />
            </label>

            <div class="plan-subagents-list">
              <div
                v-for="(sa, idx) in editableSubagents"
                :key="sa.id + idx"
                class="plan-sub-row"
              >
                <div class="plan-sub-head">
                  <span class="sa-pill">SA-{{ idx + 1 }}</span>
                  <input v-model="sa.name" type="text" class="sa-name-input" placeholder="Tên nhánh Subagent" />
                  <button
                    type="button"
                    class="icon-btn"
                    title="Xóa Subagent này"
                    :disabled="editableSubagents.length <= 1"
                    @click="removeEditableSubagent(idx)"
                  >
                    <Trash2 :size="13" />
                  </button>
                </div>
                <div class="plan-sub-fields">
                  <label class="adv-field">
                    <span>Góc nhìn / Nhiệm vụ riêng</span>
                    <input v-model="sa.focus" type="text" />
                  </label>
                  <label class="adv-field">
                    <span>Từ khóa tìm web (ngăn cách bằng dấu phẩy)</span>
                    <input v-model="sa.queriesText" type="text" />
                  </label>
                </div>
              </div>
            </div>
          </section>

          <div v-if="activeRecord.status === 'completed' && finalReport" class="ready-banner">
            <span>
              <CheckCircle2 :size="16" />
              <strong>Hoàn tất {{ activeRecord.metrics.subagents_spawned }} Subagent</strong>
              — Đọc {{ activeRecord.sources.length }} nguồn thật, nén {{ activeRecord.metrics.compression_ratio_pct.toFixed(0) }}% nhiễu ngữ cảnh, Grounding {{ finalCitation?.grounding_score ?? 0 }}/100.
            </span>
            <button type="button" class="ready-cta" @click="workspaceView = 'report'">
              Đọc Báo cáo Deep Research <ArrowRight :size="14" />
            </button>
          </div>

          <AgentSimulationStage
            :record="activeRecord"
            :elapsed-seconds="elapsedSeconds"
            :selected-agent-id="selectedAgentId"
            @select-agent="toggleAgentFilter"
          />

          <AutoKanbanBoard
            :tasks="activeRecord.tasks"
            :selected-agent-id="selectedAgentId"
            @clear-filter="selectedAgentId = null"
          />
        </div>

        <!-- GÓC NHÌN 2: BÁO CÁO DEEP RESEARCH MỞ -->
        <div v-else-if="workspaceView === 'report'" class="view-pane report-pane">
          <div v-if="!finalReport" class="empty-state-box">
            {{
              isAwaitingApproval
                ? "Phiên đang tạm dừng ở cổng Duyệt Kế Hoạch (HITL). Quay lại tab Điều phối & Kanban để duyệt và thả Subagent chạy."
                : "Đội Subagent đang tìm kiếm, nén ngữ cảnh và tổng hợp báo cáo…"
            }}
          </div>
          <template v-else>
            <!-- Thẻ minh bạch Model Routing & Nguồn thật -->
            <div class="provenance-strip" :class="{ ai: activeRecord.metrics.llm_used }">
              <span class="prov-badge" :class="{ ai: activeRecord.metrics.llm_used }">
                {{ activeRecord.metrics.llm_used ? "Cloudflare AI (70B Lead + 8B Worker)" : "Extractive Web Mode (0 LLM)" }}
              </span>
              <span class="prov-detail">
                Lead: <strong>{{ activeRecord.metrics.lead_model_name || "Offline" }}</strong> ·
                Worker: <strong>{{ activeRecord.metrics.worker_model_name || "Offline" }}</strong> ·
                Web thật: <strong>{{ activeRecord.metrics.web_sources_count }} bài</strong> (đọc sâu {{ activeRecord.metrics.deep_pages_fetched }} trang)
              </span>
            </div>

            <!-- 4 KPI cốt lõi của Anthropic Deep Research -->
            <div class="kpi-strip">
              <div class="kpi-tile">
                <small>Citation Grounding</small>
                <strong class="emerald">{{ finalCitation?.grounding_score ?? 0 }}/100</strong>
                <span>{{ finalCitation?.decision ?? "—" }} · Khớp ngữ cảnh {{ finalCitation?.claim_overlap_pct ?? 100 }}%</span>
              </div>
              <div class="kpi-tile">
                <small>Đội hình Subagent động</small>
                <strong>{{ activeRecord.metrics.subagents_spawned }} Subagent</strong>
                <span>
                  {{ activeRecord.metrics.followup_spawned ? `+${activeRecord.metrics.followup_spawned} nhánh bổ sung lỗ hổng` : "Đủ độ phủ từ vòng đầu" }}
                </span>
              </div>
              <div class="kpi-tile">
                <small>Nén ngữ cảnh (Compression)</small>
                <strong class="blue">{{ activeRecord.metrics.compression_ratio_pct.toFixed(1) }}%</strong>
                <span>{{ activeRecord.metrics.raw_chars_total.toLocaleString() }} → {{ activeRecord.metrics.compressed_chars_total.toLocaleString() }} ký tự</span>
              </div>
              <div class="kpi-tile">
                <small>Kho nguồn kiểm chứng</small>
                <strong>{{ activeRecord.sources.length }} nguồn</strong>
                <span>Tiết kiệm song song {{ (activeRecord.metrics.parallel_saved_ms / 1000).toFixed(1) }}s</span>
              </div>
            </div>

            <!-- Câu trả lời tổng quan -->
            <section class="doc-card">
              <h2>{{ finalReport.title }}</h2>
              <p class="lead-p">{{ finalReport.executive_answer }}</p>
              <div v-if="extractCitations(finalReport.executive_answer).length" class="cite-row">
                <button
                  v-for="code in extractCitations(finalReport.executive_answer)"
                  :key="code"
                  type="button"
                  class="cite-btn"
                  @click="inspectCitation(code)"
                >
                  [{{ code }}]
                </button>
              </div>
            </section>

            <!-- Các phần phân tích chuyên sâu theo từng góc nhìn -->
            <section v-for="(sec, idx) in finalReport.sections" :key="idx" class="doc-card">
              <h3>{{ idx + 1 }}. {{ sec.heading }}</h3>
              <p class="body-p">{{ sec.content }}</p>
              <ul v-if="sec.key_points.length" class="claims-list">
                <li v-for="(kp, kIdx) in sec.key_points" :key="kIdx">
                  <span>{{ kp }}</span>
                  <span class="cite-inline">
                    <button
                      v-for="code in extractCitations(kp)"
                      :key="code"
                      type="button"
                      class="cite-btn"
                      @click="inspectCitation(code)"
                    >
                      [{{ code }}]
                    </button>
                  </span>
                </li>
              </ul>
            </section>

            <!-- Kết luận & Giới hạn -->
            <div class="split-2">
              <section v-if="finalReport.key_takeaways.length" class="doc-card">
                <h3>Kết luận &amp; Điểm nhấn cốt lõi</h3>
                <ul class="claims-list">
                  <li v-for="(item, i) in finalReport.key_takeaways" :key="i">
                    <span>{{ item }}</span>
                    <span class="cite-inline">
                      <button
                        v-for="code in extractCitations(item)"
                        :key="code"
                        type="button"
                        class="cite-btn"
                        @click="inspectCitation(code)"
                      >
                        [{{ code }}]
                      </button>
                    </span>
                  </li>
                </ul>
              </section>

              <section class="doc-card">
                <h3>Giới hạn dữ liệu &amp; Câu hỏi mở</h3>
                <ul v-if="finalReport.limitations.length" class="claims-list">
                  <li v-for="(lim, i) in finalReport.limitations" :key="i">{{ lim }}</li>
                </ul>
                <p v-else class="muted-p">Không ghi nhận khoảng trống nguồn lớn ở phiên này.</p>
              </section>
            </div>

            <!-- Khác biệt / Mâu thuẫn giữa các nguồn nếu có -->
            <section v-if="finalReport.conflicts.length" class="doc-card">
              <h3>Điểm khác biệt / Mâu thuẫn giữa các nguồn</h3>
              <div v-for="(cf, i) in finalReport.conflicts" :key="i" class="mini-box">
                <strong>{{ cf.topic }}</strong>
                <div class="conflict-cols">
                  <div><button type="button" class="cite-btn" @click="inspectCitation(cf.source_a)">[{{ cf.source_a }}]</button> {{ cf.view_a }}</div>
                  <div><button type="button" class="cite-btn" @click="inspectCitation(cf.source_b)">[{{ cf.source_b }}]</button> {{ cf.view_b }}</div>
                </div>
                <p class="muted-p">{{ cf.note }}</p>
              </div>
            </section>

            <!-- Xem chi tiết gói nén của từng Subagent (Context Compression) -->
            <details v-if="activeRecord.subagent_briefs.length" class="logs-disclosure">
              <summary>
                <Minimize2 :size="14" />
                Xem chi tiết bản nén ngữ cảnh của {{ activeRecord.subagent_briefs.length }} Subagent gửi về Lead
              </summary>
              <div class="briefs-grid">
                <div v-for="b in activeRecord.subagent_briefs" :key="b.subagent_id" class="mini-box">
                  <div class="mini-box-head">
                    <span class="sa-pill">{{ b.subagent_id }}</span>
                    <strong>{{ b.name }}</strong>
                    <span class="deep-badge">Nén {{ b.compression_ratio_pct.toFixed(0) }}%</span>
                  </div>
                  <p class="muted-p">
                    Đọc {{ b.raw_chars_read.toLocaleString() }} → Nén còn {{ b.compressed_chars.toLocaleString() }} ký tự ·
                    {{ b.source_ids.length }} nguồn · Model: <code>{{ b.model_used }}</code>
                  </p>
                  <p>{{ b.compressed_summary }}</p>
                </div>
              </div>
            </details>
          </template>
        </div>

        <!-- GÓC NHÌN 3: KIỂM ĐỊNH TRÍCH DẪN & KHO NGUỒN THẬT -->
        <div v-else class="view-pane">
          <div v-if="activeRecord.citation_v1" class="split-2">
            <section class="verdict-box" :class="activeRecord.citation_v1.decision.toLowerCase()">
              <div class="verdict-head">
                <span class="phase-tag">Citation Verifier V1</span>
                <strong>{{ activeRecord.citation_v1.decision }} · {{ activeRecord.citation_v1.grounding_score }}/100</strong>
              </div>
              <p>{{ activeRecord.citation_v1.summary }}</p>
              <ul v-if="activeRecord.citation_v1.issues.length" class="issue-list">
                <li v-for="(iss, i) in activeRecord.citation_v1.issues" :key="i">
                  <ShieldAlert :size="13" />
                  <span><strong>{{ iss.detail }}</strong> → {{ iss.fix_instruction }}</span>
                </li>
              </ul>
            </section>

            <section
              v-if="activeRecord.citation_final && activeRecord.citation_final.version > 1"
              class="verdict-box"
              :class="activeRecord.citation_final.decision.toLowerCase()"
            >
              <div class="verdict-head">
                <span class="phase-tag">Citation Verifier V2 (Sau T-FIX)</span>
                <strong>{{ activeRecord.citation_final.decision }} · {{ activeRecord.citation_final.grounding_score }}/100</strong>
              </div>
              <p>{{ activeRecord.citation_final.summary }}</p>
              <p class="ok-line">
                <CheckCircle2 :size="14" /> Nguồn hợp lệ đã đối chiếu:
                <code>{{ activeRecord.citation_final.valid_citations.join(", ") || "Không có" }}</code>
              </p>
            </section>
          </div>

          <section class="doc-card">
            <h3>Kho nguồn thật đã thu thập ({{ activeRecord.sources.length }} nguồn)</h3>
            <div class="stack-sm">
              <div v-for="src in activeRecord.sources" :key="src.source_id" class="mini-box">
                <div class="mini-box-head">
                  <span class="cite-btn solid">[{{ src.source_id }}]</span>
                  <strong>{{ src.title }}</strong>
                  <span v-if="src.found_by_subagent" class="sa-pill subtle">{{ src.found_by_subagent }}</span>
                  <span v-if="src.fetched_full_page" class="deep-badge">Đọc sâu trang</span>
                  <a
                    v-if="src.url.startsWith('http')"
                    :href="src.url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="ext-link"
                  >
                    {{ src.domain }} <ExternalLink :size="12" />
                  </a>
                </div>
                <p>{{ src.snippet }}</p>
              </div>
              <p v-if="!activeRecord.sources.length" class="muted-p">
                Chưa có nguồn nào được thu thập (hãy bật Tìm Web thật hoặc đính kèm tài liệu nội bộ).
              </p>
            </div>
          </section>

          <details class="logs-disclosure">
            <summary>Xem nhật ký sự kiện chi tiết ({{ activeRecord.events.length }} sự kiện SSE)</summary>
            <div class="logs-list">
              <div v-for="ev in activeRecord.events" :key="ev.seq" class="log-row">
                <span class="log-seq">#{{ ev.seq }}</span>
                <span class="log-type">{{ ev.event_type }}</span>
                <span><strong>{{ ev.title }}</strong><template v-if="ev.detail"> — {{ ev.detail }}</template></span>
              </div>
            </div>
          </details>
        </div>
      </template>
    </main>

    <!-- DIALOG XEM NGUỒN TRÍCH DẪN [S#] -->
    <dialog
      ref="sourceDialogRef"
      class="clean-dialog"
      closedby="any"
      aria-labelledby="source-dialog-title"
      @close="highlightedSource = null"
      @click="(e) => dismissOnOutside(e, sourceDialogRef)"
    >
      <div v-if="highlightedSource" class="dialog-pad">
        <div class="dialog-head">
          <div class="dialog-title-row">
            <span class="cite-btn solid">[{{ highlightedSource.source_id }}]</span>
            <h1 id="source-dialog-title">{{ highlightedSource.title }}</h1>
          </div>
          <button type="button" class="icon-btn" aria-label="Đóng nguồn" autofocus @click="closeDialog(sourceDialogRef)">
            <X :size="16" />
          </button>
        </div>
        <p class="dialog-body-p">{{ highlightedSource.snippet }}</p>
        <p v-if="highlightedSource.full_excerpt" class="dialog-excerpt">
          <strong>Đoạn đọc sâu từ trang gốc:</strong> {{ highlightedSource.full_excerpt.slice(0, 600) }}…
        </p>
        <a
          v-if="highlightedSource.url.startsWith('http')"
          :href="highlightedSource.url"
          target="_blank"
          rel="noopener noreferrer"
          class="ext-link"
        >
          Mở trang gốc ({{ highlightedSource.domain }}) <ExternalLink :size="13" />
        </a>
      </div>
    </dialog>

    <!-- DIALOG KẾT QUẢ GOLDEN EVAL 4/4 -->
    <dialog
      ref="evalDialogRef"
      class="clean-dialog"
      closedby="any"
      aria-labelledby="eval-dialog-title"
      @click="(e) => dismissOnOutside(e, evalDialogRef)"
    >
      <div v-if="evalResult" class="dialog-pad">
        <div class="dialog-head">
          <h1 id="eval-dialog-title">
            Golden Eval: {{ evalResult.passed }}/{{ evalResult.total }} đạt ({{ Math.round(evalResult.pass_rate * 100) }}%)
          </h1>
          <button type="button" class="icon-btn" aria-label="Đóng Golden Eval" autofocus @click="closeDialog(evalDialogRef)">
            <X :size="16" />
          </button>
        </div>
        <div class="stack-sm">
          <div v-for="c in evalResult.cases" :key="c.id" class="eval-item">
            <span class="eval-tag" :class="{ ok: c.passed }">{{ c.passed ? "PASS" : "FAIL" }}</span>
            <div>
              <strong>{{ c.title }}</strong>
              <small>{{ c.detail }}</small>
            </div>
          </div>
        </div>
      </div>
    </dialog>
  </div>
</template>

<style>
* {
  box-sizing: border-box;
}
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: #f8fafc;
  color: #0f172a;
}
</style>

<style scoped>
.app-layout {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 268px minmax(0, 1fr);
}
.app-layout.collapsed {
  grid-template-columns: 62px minmax(0, 1fr);
}
@media (max-width: 820px) {
  .app-layout,
  .app-layout.collapsed {
    grid-template-columns: 1fr;
  }
}

/* SIDEBAR */
.sidebar {
  background: #ffffff;
  border-right: 1px solid #e2e8f0;
  padding: 14px 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  position: sticky;
  top: 0;
  height: 100vh;
}
@media (max-width: 820px) {
  .sidebar {
    position: static;
    height: auto;
    border-right: 0;
    border-bottom: 1px solid #e2e8f0;
  }
}
.sidebar-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.brand-row {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
}
.brand-mark {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: linear-gradient(135deg, #0284c7, #4f46e5);
  color: #ffffff;
  font-size: 13px;
  font-weight: 800;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}
.brand-text strong {
  font-size: 14.5px;
}
.brand-text small {
  font-size: 11px;
  color: #64748b;
}
.icon-btn {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #475569;
  display: grid;
  place-items: center;
  cursor: pointer;
  flex-shrink: 0;
}
.icon-btn:hover:not(:disabled) {
  background: #eff6ff;
  color: #1d4ed8;
}
.new-run-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 9px 12px;
  border-radius: 10px;
  border: 1px solid #2563eb;
  background: #2563eb;
  color: #ffffff;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}
.new-run-btn:hover {
  background: #1d4ed8;
}
.history-section {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.history-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #64748b;
  padding: 0 4px;
}
.history-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.history-item {
  display: flex;
  align-items: center;
  gap: 4px;
  border-radius: 9px;
  border: 1px solid transparent;
  padding: 6px 7px;
}
.history-item:hover {
  background: #f8fafc;
}
.history-item.active {
  background: #eff6ff;
  border-color: #bfdbfe;
}
.history-open {
  flex: 1;
  min-width: 0;
  text-align: left;
  border: 0;
  background: transparent;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 0;
}
.history-title {
  font-size: 12.5px;
  font-weight: 600;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.history-sub {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: #64748b;
}
.mini-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: #94a3b8;
  flex-shrink: 0;
}
.mini-dot.completed {
  background: #10b981;
}
.mini-dot.awaiting_approval {
  background: #f59e0b;
}
.mini-dot.running,
.mini-dot.planning,
.mini-dot.queued {
  background: #2563eb;
}
.mini-dot.failed {
  background: #ef4444;
}
.history-del {
  border: 0;
  background: transparent;
  color: #94a3b8;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  display: grid;
  place-items: center;
  cursor: pointer;
  opacity: 0.6;
}
.history-del:hover {
  opacity: 1;
  background: #fee2e2;
  color: #b91c1c;
}
.empty-history {
  font-size: 12px;
  color: #94a3b8;
  padding: 8px 4px;
  margin: 0;
  line-height: 1.5;
}
.sidebar-footer {
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.eval-trigger {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 8px 10px;
  border-radius: 9px;
  border: 1px solid #cbd5e1;
  background: #f8fafc;
  color: #1e293b;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}
.eval-trigger:hover:not(:disabled) {
  background: #eff6ff;
  border-color: #93c5fd;
  color: #1d4ed8;
}
.ai-status-line {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
  color: #64748b;
  padding: 0 4px;
}

/* MAIN AREA */
.main-stage {
  padding: 20px 26px 42px;
  max-width: 1180px;
  width: 100%;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.alert-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  border-radius: 10px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #b91c1c;
  font-size: 13px;
}
.alert-bar span {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.alert-bar button {
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
}

/* COMPOSER PAGE */
.composer-page {
  max-width: 840px;
  width: 100%;
  margin: 18px auto 0;
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.composer-hero {
  text-align: center;
}
.hero-kicker {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 11px;
  border-radius: 999px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1d4ed8;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.04em;
}
.composer-hero h1 {
  margin: 12px 0 8px;
  font-size: 26px;
  letter-spacing: -0.02em;
}
.composer-hero p {
  margin: 0 auto;
  max-width: 660px;
  font-size: 14px;
  line-height: 1.6;
  color: #475569;
}
.composer-box {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 16px;
  padding: 16px;
  box-shadow: 0 8px 28px rgba(15, 23, 42, 0.05);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.composer-box textarea {
  width: 100%;
  border: 0;
  resize: vertical;
  font: inherit;
  font-size: 15px;
  line-height: 1.55;
  color: #0f172a;
  outline: none;
}
.composer-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
}
.quick-toggles {
  display: flex;
  gap: 7px;
  flex-wrap: wrap;
}
.pill-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  border-radius: 999px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
}
.primary-run-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 10px 18px;
  border-radius: 10px;
  border: 0;
  background: #2563eb;
  color: #ffffff;
  font-size: 13.5px;
  font-weight: 700;
  cursor: pointer;
}
.primary-run-btn:hover:not(:disabled) {
  background: #1d4ed8;
}
.advanced-panel {
  border-top: 1px dashed #e2e8f0;
  padding-top: 10px;
}
.advanced-panel summary {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  font-weight: 600;
  color: #475569;
  cursor: pointer;
  list-style: none;
}
.advanced-grid {
  margin-top: 12px;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
@media (max-width: 600px) {
  .advanced-grid {
    grid-template-columns: 1fr;
  }
}
.adv-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.adv-field span {
  font-size: 11.5px;
  font-weight: 600;
  color: #64748b;
}
.adv-field input,
.adv-field select {
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  font-size: 13px;
  background: #ffffff;
}
.file-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px dashed #94a3b8;
  background: #f8fafc;
  font-size: 12.5px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
}
.attached-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 10px;
}
.attached-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1d4ed8;
  font-size: 11.5px;
  font-weight: 600;
}
.attached-tag button {
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
  padding: 0;
}
.scenario-section-title {
  font-size: 12px;
  font-weight: 700;
  color: #64748b;
  margin-bottom: 10px;
}
.scenario-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
@media (max-width: 640px) {
  .scenario-cards {
    grid-template-columns: 1fr;
  }
}
.scenario-card {
  text-align: left;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 13px 14px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.scenario-card:hover {
  border-color: #93c5fd;
  transform: translateY(-1px);
}
.scenario-card.active {
  border-color: #2563eb;
  background: #eff6ff;
}
.scenario-card strong {
  font-size: 13.5px;
  color: #0f172a;
}
.scenario-card p {
  margin: 0;
  font-size: 12px;
  line-height: 1.45;
  color: #475569;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.sc-meta {
  font-size: 10.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #2563eb;
}

/* WORKSPACE */
.ws-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 14px;
  flex-wrap: wrap;
}
.ws-title-block {
  flex: 1;
  min-width: 260px;
}
.ws-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.ws-title-row h1 {
  margin: 0;
  font-size: 18px;
  line-height: 1.35;
}
.ws-sub {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: #64748b;
}
.status-badge {
  font-size: 11.5px;
  font-weight: 700;
  padding: 3px 10px;
  border-radius: 999px;
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
  white-space: nowrap;
}
.status-badge.completed {
  background: #ecfdf5;
  color: #047857;
  border-color: #a7f3d0;
}
.status-badge.awaiting_approval {
  background: #fffbeb;
  color: #b45309;
  border-color: #fcd34d;
}
.status-badge.cancelled {
  background: #f1f5f9;
  color: #475569;
  border-color: #cbd5e1;
}
.status-badge.failed {
  background: #fef2f2;
  color: #b91c1c;
  border-color: #fecaca;
}
.ws-header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.ghost-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 12px;
  border-radius: 9px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #1e293b;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}
.ghost-btn:hover:not(:disabled) {
  border-color: #93c5fd;
  background: #f8fafc;
}
.danger-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border-radius: 9px;
  border: 1px solid #fecaca;
  background: #fef2f2;
  color: #b91c1c;
  font-size: 12.5px;
  font-weight: 700;
  cursor: pointer;
}
.view-tabs {
  display: inline-flex;
  align-self: flex-start;
  background: #e2e8f0;
  padding: 4px;
  border-radius: 11px;
  gap: 4px;
  flex-wrap: wrap;
}
.view-tabs button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border-radius: 8px;
  border: 0;
  background: transparent;
  color: #475569;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.view-tabs button.active {
  background: #ffffff;
  color: #0f172a;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.09);
}
.tab-count {
  font-size: 11px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 999px;
  background: #f1f5f9;
  color: #475569;
}
.view-pane {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* HITL PLAN APPROVAL */
.hitl-card {
  background: #fffbeb;
  border: 1.5px solid #f59e0b;
  border-radius: 15px;
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.hitl-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}
.hitl-kicker {
  font-size: 10.5px;
  font-weight: 800;
  letter-spacing: 0.05em;
  color: #b45309;
}
.hitl-head h2 {
  margin: 4px 0 4px;
  font-size: 16.5px;
  color: #0f172a;
}
.hitl-head p {
  margin: 0;
  font-size: 13px;
  color: #78350f;
}
.hitl-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.plan-subagents-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.plan-sub-row {
  background: #ffffff;
  border: 1px solid #fde68a;
  border-radius: 11px;
  padding: 11px 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.plan-sub-head {
  display: flex;
  align-items: center;
  gap: 8px;
}
.sa-pill {
  font-size: 11px;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 6px;
  background: #4f46e5;
  color: #ffffff;
  white-space: nowrap;
}
.sa-pill.subtle {
  background: #eef2ff;
  color: #4338ca;
}
.sa-name-input {
  flex: 1;
  padding: 6px 9px;
  border-radius: 7px;
  border: 1px solid #cbd5e1;
  font-size: 13px;
  font-weight: 700;
}
.plan-sub-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
@media (max-width: 720px) {
  .plan-sub-fields {
    grid-template-columns: 1fr;
  }
}

.ready-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 11px 14px;
  border-radius: 12px;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  font-size: 13px;
}
.ready-banner span {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.ready-cta {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border-radius: 8px;
  border: 0;
  background: #059669;
  color: #ffffff;
  font-size: 12.5px;
  font-weight: 700;
  cursor: pointer;
}

/* REPORT */
.provenance-strip {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 9px 13px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  font-size: 12.5px;
  color: #334155;
}
.provenance-strip.ai {
  background: #ecfdf5;
  border-color: #a7f3d0;
  color: #065f46;
}
.prov-badge {
  font-size: 11px;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 999px;
  background: #e2e8f0;
  color: #1e293b;
}
.prov-badge.ai {
  background: #059669;
  color: #ffffff;
}
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}
@media (max-width: 820px) {
  .kpi-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.kpi-tile {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 13px 14px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.kpi-tile small {
  font-size: 11.5px;
  font-weight: 600;
  color: #64748b;
}
.kpi-tile strong {
  font-size: 20px;
  color: #0f172a;
}
.kpi-tile strong.emerald {
  color: #047857;
}
.kpi-tile strong.blue {
  color: #1d4ed8;
}
.kpi-tile span {
  font-size: 11.5px;
  color: #64748b;
}
.doc-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 16px 18px;
}
.doc-card h2 {
  margin: 0 0 8px;
  font-size: 17px;
}
.doc-card h3 {
  margin: 0 0 10px;
  font-size: 15px;
}
.lead-p {
  margin: 0 0 10px;
  font-size: 14.5px;
  line-height: 1.65;
  color: #1e293b;
}
.body-p {
  margin: 0 0 10px;
  font-size: 13.8px;
  line-height: 1.6;
  color: #334155;
}
.muted-p {
  margin: 0 0 8px;
  font-size: 12.5px;
  color: #64748b;
}
.cite-row,
.cite-inline {
  display: inline-flex;
  gap: 5px;
  flex-wrap: wrap;
}
.cite-btn {
  border: 1px solid #bfdbfe;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 6px;
  cursor: pointer;
}
.cite-btn.solid {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
}
.claims-list {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 13.5px;
  line-height: 1.55;
}
.split-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
@media (max-width: 860px) {
  .split-2 {
    grid-template-columns: 1fr;
  }
}
.stack-sm {
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.briefs-grid {
  margin-top: 10px;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
@media (max-width: 820px) {
  .briefs-grid {
    grid-template-columns: 1fr;
  }
}
.mini-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 11px 12px;
  font-size: 13px;
}
.mini-box p {
  margin: 4px 0 0;
  line-height: 1.5;
  color: #334155;
}
.mini-box-head {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}
.phase-tag {
  font-size: 11px;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 6px;
  background: #0f172a;
  color: #ffffff;
}
.verdict-box {
  border-radius: 14px;
  padding: 15px 16px;
  border: 1px solid #e2e8f0;
  font-size: 13.5px;
}
.verdict-box.approve {
  background: #f0fdf4;
  border-color: #86efac;
}
.verdict-box.revise {
  background: #fffbeb;
  border-color: #fcd34d;
}
.verdict-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.issue-list {
  list-style: none;
  padding: 0;
  margin: 8px 0 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12.5px;
  color: #92400e;
}
.issue-list li {
  display: flex;
  gap: 6px;
  align-items: flex-start;
}
.ok-line {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #047857;
  font-weight: 600;
  margin-bottom: 0;
}
.conflict-cols {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin: 8px 0;
}
.ext-link {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #2563eb;
  font-size: 12.5px;
  font-weight: 600;
  text-decoration: none;
}
.deep-badge {
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 999px;
  background: #ecfdf5;
  color: #047857;
  border: 1px solid #a7f3d0;
}
.logs-disclosure {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 12px 14px;
}
.logs-disclosure summary {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 700;
  color: #334155;
  cursor: pointer;
}
.logs-list {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.log-row {
  display: flex;
  gap: 8px;
  align-items: baseline;
  font-size: 12px;
  padding: 6px 8px;
  border-radius: 7px;
  background: #f8fafc;
}
.log-seq {
  font-weight: 800;
  color: #64748b;
}
.log-type {
  font-size: 10.5px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 5px;
  background: #e2e8f0;
  color: #1e293b;
}
.empty-state-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 24px;
  text-align: center;
  font-size: 14px;
  color: #64748b;
}

/* NATIVE DIALOGS */
.clean-dialog {
  width: min(580px, calc(100vw - 32px));
  padding: 0;
  border: 1px solid #cbd5e1;
  border-radius: 16px;
  background: #ffffff;
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22);
}
.clean-dialog:modal {
  overscroll-behavior: contain;
}
.clean-dialog::backdrop {
  background: rgba(15, 23, 42, 0.4);
  overflow: hidden;
  overscroll-behavior: contain;
}
.dialog-pad {
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.dialog-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}
.dialog-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.dialog-head h1 {
  margin: 0;
  font-size: 16px;
}
.dialog-body-p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.6;
  color: #334155;
}
.dialog-excerpt {
  margin: 0;
  padding: 10px 12px;
  border-radius: 9px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  font-size: 12.5px;
  line-height: 1.55;
  color: #475569;
}
.eval-item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 9px 11px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  font-size: 12.5px;
}
.eval-item div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.eval-item small {
  color: #64748b;
}
.eval-tag {
  font-size: 11px;
  font-weight: 800;
  padding: 2px 7px;
  border-radius: 6px;
  background: #dc2626;
  color: #ffffff;
}
.eval-tag.ok {
  background: #16a34a;
}
</style>
