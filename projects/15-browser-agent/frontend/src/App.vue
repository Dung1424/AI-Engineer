<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ClipboardCopy,
  Code2,
  Compass,
  Download,
  ExternalLink,
  Eye,
  FileSpreadsheet,
  Globe,
  History,
  KeyRound,
  Layers,
  Loader2,
  Monitor,
  Play,
  Plus,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ShoppingCart,
  SlidersHorizontal,
  Sparkles,
  Square,
  Table2,
  Terminal,
  Trash2,
  XCircle,
} from "lucide-vue-next";
import {
  API_BASE,
  cancelRun,
  clearAllRuns,
  closeBrowserWindow,
  createRun,
  deleteRun,
  exportScriptUrl,
  fetchHealth,
  fetchRun,
  fetchRuns,
  fetchStarterTasks,
  openRunStream,
  resetPersistentProfile,
  resolveMediaUrl,
  runGoldenEval,
  sendRemoteInteract,
  submitApproval,
} from "./api";
import type {
  BrowserChoice,
  EvalResult,
  HealthResponse,
  ProviderChoice,
  RunRecord,
  RunSummary,
  StarterTask,
} from "./types";

const health = ref<HealthResponse | null>(null);
const starterTasks = ref<StarterTask[]>([]);
const runs = ref<RunSummary[]>([]);
const activeRun = ref<RunRecord | null>(null);
const selectedStepIndex = ref<number | null>(null);
const rightTab = ref<"steps" | "data" | "events">("steps");
const showAdvanced = ref(false);

// Composer state (để trống URL để tự động tìm/mở đúng trang web thật theo yêu cầu)
const startUrl = ref("");
const goal = ref("");
const browser = ref<BrowserChoice>("chrome");
const headed = ref(false);
const keepOpen = ref(true);
const usePersistentProfile = ref(false);
const maxSteps = ref(12);
const requireHitl = ref(true);
const useVision = ref(true);
const provider = ref<ProviderChoice>("auto");

// Remote interactive viewport input
const remoteText = ref("");
const remoteBusy = ref(false);
const profileNotice = ref("");

// UI state
const isSubmitting = ref(false);
const approvalNote = ref("");
const isApproving = ref(false);
const errorBanner = ref("");
const copiedToast = ref(false);

// Golden Eval dialog
const evalDialog = ref<HTMLDialogElement | null>(null);
const evalLoading = ref(false);
const evalResult = ref<EvalResult | null>(null);

let activeStream: EventSource | null = null;

interface DisplayStarter {
  task: StarterTask;
  shortTitle: string;
  subtitle: string;
  tag: string;
  kind: "shop" | "table" | "form" | "web";
}

const displayStarters = computed<DisplayStarter[]>(() =>
  starterTasks.value.map((task) => {
    if (task.id === "public-vn-news") {
      return {
        task,
        shortTitle: "Đọc tin nóng Việt Nam hôm nay",
        subtitle: "Tự mở VnExpress thật, bấm vào bài nóng nhất và tóm tắt nội dung.",
        tag: "Web thật",
        kind: "web",
      };
    }
    if (task.id === "shop-hitl-checkout") {
      return {
        task,
        shortTitle: "Mua bàn phím rẻ nhất + HITL",
        subtitle: "Tự lọc, sắp xếp giá, thêm giỏ rồi dừng khoanh đỏ trước nút Thanh toán.",
        tag: "Cổng duyệt HITL",
        kind: "shop",
      };
    }
    if (task.id === "portal-gpu-extract") {
      return {
        task,
        shortTitle: "Trích bảng giá Cloud GPU",
        subtitle: "Đọc bảng 4 gói GPU trên Mây Portal và xuất sẵn JSON / CSV.",
        tag: "Trích xuất bảng",
        kind: "table",
      };
    }
    return {
      task,
      shortTitle: "Đọc tin công nghệ Hacker News",
      subtitle: "Mở trang chủ Hacker News thật, gắn nhãn [1..N] và gom bài nổi bật.",
      tag: "Web công khai",
      kind: "form",
    };
  }),
);

const detectedBrowserNames = computed(() => Object.keys(health.value?.browsers ?? {}));

const isRunning = computed(
  () =>
    activeRun.value?.status === "queued" ||
    activeRun.value?.status === "running" ||
    activeRun.value?.status === "awaiting_approval" ||
    (activeRun.value?.status === "blocked_captcha" && !!activeRun.value?.pending_approval),
);

const totalSteps = computed(() => activeRun.value?.steps.length ?? 0);

const currentStepObj = computed(() => {
  const run = activeRun.value;
  if (!run || !run.steps.length) return null;
  if (selectedStepIndex.value !== null) {
    return run.steps.find((s) => s.step_index === selectedStepIndex.value) ?? run.steps[run.steps.length - 1];
  }
  return run.steps[run.steps.length - 1];
});

const displayedScreenshot = computed(() => {
  const run = activeRun.value;
  if (!run) return "";
  if (run.status === "awaiting_approval" && run.pending_approval?.screenshot_url && selectedStepIndex.value === null) {
    return resolveMediaUrl(run.pending_approval.screenshot_url);
  }
  if (selectedStepIndex.value !== null && currentStepObj.value?.screenshot_url) {
    return resolveMediaUrl(currentStepObj.value.screenshot_url);
  }
  if (run.latest_screenshot_url) {
    return resolveMediaUrl(run.latest_screenshot_url);
  }
  return currentStepObj.value?.screenshot_url ? resolveMediaUrl(currentStepObj.value.screenshot_url) : "";
});

const displayedUrl = computed(() => {
  if (selectedStepIndex.value !== null && currentStepObj.value?.url) {
    return currentStepObj.value.url;
  }
  return activeRun.value?.current_url || activeRun.value?.start_url || startUrl.value;
});

const activeStepCursor = computed(() => {
  if (selectedStepIndex.value !== null) return selectedStepIndex.value;
  return totalSteps.value;
});

const extractedColumns = computed(() => {
  const items = activeRun.value?.extracted_items ?? [];
  if (!items.length) return [];
  const keys = new Set<string>();
  for (const row of items) {
    Object.keys(row).forEach((k) => keys.add(k));
  }
  return Array.from(keys);
});

interface TextSegment {
  text: string;
  href?: string;
}

function splitTextWithLinks(text: string): TextSegment[] {
  if (!text) return [];
  const re = /(https?:\/\/[^\s)>"']+)/g;
  const out: TextSegment[] = [];
  let last = 0;
  for (const match of text.matchAll(re)) {
    const idx = match.index ?? 0;
    if (idx > last) {
      out.push({ text: text.slice(last, idx) });
    }
    const rawUrl = match[1];
    const cleanUrl = rawUrl.replace(/[.,;!?]+$/, "");
    const trailing = rawUrl.slice(cleanUrl.length);
    out.push({ text: cleanUrl, href: cleanUrl });
    if (trailing) out.push({ text: trailing });
    last = idx + rawUrl.length;
  }
  if (last < text.length) {
    out.push({ text: text.slice(last) });
  }
  return out;
}

function isHttpUrl(val: unknown): boolean {
  return typeof val === "string" && /^https?:\/\/\S+/.test(val.trim());
}

interface QuickResultLink {
  title: string;
  subtitle: string;
  url: string;
}

const quickResultLinks = computed<QuickResultLink[]>(() => {
  const items = activeRun.value?.extracted_items ?? [];
  const out: QuickResultLink[] = [];
  for (const row of items) {
    let url = "";
    for (const v of Object.values(row)) {
      if (isHttpUrl(v)) {
        url = String(v).trim();
        break;
      }
    }
    if (!url) continue;
    const titleVal =
      row["tên"] ??
      row["name"] ??
      row["title"] ??
      row["tiêu_đề"] ??
      row["sản_phẩm"] ??
      row["product"] ??
      row["gói"] ??
      Object.values(row).find((v) => typeof v === "string" && !isHttpUrl(v) && String(v).trim().length > 2) ??
      url;
    const priceVal = row["giá"] ?? row["price"] ?? row["giá_ưu_đãi"] ?? row["mức_giá"] ?? "";
    const noteVal = row["ghi_chú"] ?? row["mô_tả"] ?? row["thông_số"] ?? row["specs"] ?? "";
    const subParts = [priceVal, noteVal].map((x) => String(x ?? "").trim()).filter(Boolean);
    out.push({
      title: String(titleVal),
      subtitle: subParts.join(" · "),
      url,
    });
  }
  return out.slice(0, 8);
});

watch(
  () => activeRun.value?.status,
  (st) => {
    if (st === "awaiting_approval") {
      selectedStepIndex.value = null;
    }
    if (st === "completed" && (activeRun.value?.extracted_items.length ?? 0) > 0 && rightTab.value === "events") {
      rightTab.value = "data";
    }
  },
);

function closeStream(): void {
  if (activeStream) {
    activeStream.close();
    activeStream = null;
  }
}

async function refreshActiveRun(runId: string): Promise<void> {
  try {
    const rec = await fetchRun(runId);
    activeRun.value = rec;
    runs.value = await fetchRuns();
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  }
}

function attachStream(runId: string): void {
  closeStream();
  activeStream = openRunStream(
    runId,
    () => {
      void refreshActiveRun(runId);
    },
    () => {
      void refreshActiveRun(runId);
    },
  );
}

async function loadInitial(): Promise<void> {
  try {
    const [h, tasks, history] = await Promise.all([
      fetchHealth(),
      fetchStarterTasks(),
      fetchRuns(),
    ]);
    health.value = h;
    starterTasks.value = tasks;
    runs.value = history;
    if (h.default_browser) {
      browser.value = h.default_browser;
    }
  } catch (err) {
    errorBanner.value = `Không kết nối được Backend Mây Pilot (${API_BASE}): ${
      err instanceof Error ? err.message : String(err)
    }`;
  }
}

function goHome(): void {
  closeStream();
  activeRun.value = null;
  selectedStepIndex.value = null;
  goal.value = "";
  startUrl.value = "";
  errorBanner.value = "";
  rightTab.value = "steps";
}

async function launchRun(
  customGoal?: string,
  customUrl?: string,
  customMaxSteps?: number,
  customHitl?: boolean,
  customHeaded?: boolean,
): Promise<void> {
  const finalGoal = (customGoal ?? goal.value).trim();
  const finalUrl = (customUrl ?? startUrl.value).trim();
  if (!finalGoal) return;

  goal.value = finalGoal;
  startUrl.value = finalUrl;
  if (customHeaded !== undefined) {
    headed.value = customHeaded;
  }
  errorBanner.value = "";
  isSubmitting.value = true;
  selectedStepIndex.value = null;
  rightTab.value = "steps";

  try {
    const created = await createRun({
      goal: finalGoal,
      start_url: finalUrl,
      browser: browser.value,
      headed: customHeaded ?? headed.value,
      keep_open: keepOpen.value,
      use_persistent_profile: usePersistentProfile.value,
      max_steps: customMaxSteps ?? maxSteps.value,
      require_hitl: customHitl ?? requireHitl.value,
      use_ai: provider.value !== "heuristic",
      use_vision: useVision.value && provider.value !== "heuristic",
      provider: provider.value,
    });
    activeRun.value = created;
    runs.value = await fetchRuns();
    attachStream(created.run_id);
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  } finally {
    isSubmitting.value = false;
  }
}

function runStarterNow(task: StarterTask): void {
  void launchRun(task.goal, task.start_url, task.max_steps, task.require_hitl);
}

async function handleCancelRun(): Promise<void> {
  if (!activeRun.value) return;
  try {
    await cancelRun(activeRun.value.run_id);
    await refreshActiveRun(activeRun.value.run_id);
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  }
}

async function handleCloseBrowser(): Promise<void> {
  if (!activeRun.value) return;
  try {
    await closeBrowserWindow(activeRun.value.run_id);
    await refreshActiveRun(activeRun.value.run_id);
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  }
}

async function handleViewportClick(ev: MouseEvent): Promise<void> {
  if (!activeRun.value?.browser_open || remoteBusy.value) return;
  const img = ev.currentTarget as HTMLImageElement | null;
  if (!img) return;
  const rect = img.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  const x = ((ev.clientX - rect.left) / rect.width) * 1280;
  const y = ((ev.clientY - rect.top) / rect.height) * 800;
  remoteBusy.value = true;
  selectedStepIndex.value = null;
  try {
    await sendRemoteInteract(activeRun.value.run_id, { action: "click", x, y });
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  } finally {
    remoteBusy.value = false;
  }
}

async function handleRemoteType(): Promise<void> {
  if (!activeRun.value?.browser_open || !remoteText.value.trim() || remoteBusy.value) return;
  remoteBusy.value = true;
  selectedStepIndex.value = null;
  try {
    await sendRemoteInteract(activeRun.value.run_id, {
      action: "type",
      text: remoteText.value,
      key: "Enter",
    });
    remoteText.value = "";
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  } finally {
    remoteBusy.value = false;
  }
}

async function handleRemoteScroll(deltaY: number): Promise<void> {
  if (!activeRun.value?.browser_open || remoteBusy.value) return;
  remoteBusy.value = true;
  selectedStepIndex.value = null;
  try {
    await sendRemoteInteract(activeRun.value.run_id, { action: "scroll", delta_y: deltaY });
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  } finally {
    remoteBusy.value = false;
  }
}

async function handleClearAllRuns(): Promise<void> {
  try {
    await clearAllRuns();
    if (activeRun.value && !isRunning.value) {
      goHome();
    }
    runs.value = await fetchRuns();
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  }
}

async function handleResetProfile(): Promise<void> {
  try {
    const res = await resetPersistentProfile();
    profileNotice.value = res.message;
    setTimeout(() => {
      profileNotice.value = "";
    }, 3000);
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  }
}

async function handleApproval(approved: boolean): Promise<void> {
  if (!activeRun.value) return;
  isApproving.value = true;
  try {
    await submitApproval(activeRun.value.run_id, approved, approvalNote.value.trim());
    approvalNote.value = "";
    selectedStepIndex.value = null;
    await refreshActiveRun(activeRun.value.run_id);
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
  } finally {
    isApproving.value = false;
  }
}

async function selectRunFromHistory(runId: string): Promise<void> {
  closeStream();
  selectedStepIndex.value = null;
  errorBanner.value = "";
  rightTab.value = "steps";
  const rec = await fetchRun(runId);
  activeRun.value = rec;
  if (
    rec.status === "running" ||
    rec.status === "queued" ||
    rec.status === "awaiting_approval" ||
    rec.browser_open ||
    (rec.status === "blocked_captcha" && !!rec.pending_approval)
  ) {
    attachStream(runId);
  }
}

async function handleDeleteRun(runId: string, ev: Event): Promise<void> {
  ev.stopPropagation();
  await deleteRun(runId);
  if (activeRun.value?.run_id === runId) {
    goHome();
  }
  runs.value = await fetchRuns();
}

function stepReplayNav(delta: number): void {
  if (totalSteps.value <= 0) return;
  const cur = activeStepCursor.value || totalSteps.value;
  const next = Math.min(totalSteps.value, Math.max(1, cur + delta));
  selectedStepIndex.value = next;
}

async function handleRunGoldenEval(): Promise<void> {
  evalResult.value = null;
  evalLoading.value = true;
  evalDialog.value?.showModal();
  try {
    evalResult.value = await runGoldenEval();
    runs.value = await fetchRuns();
  } catch (err) {
    errorBanner.value = err instanceof Error ? err.message : String(err);
    evalDialog.value?.close();
  } finally {
    evalLoading.value = false;
  }
}

function copyExtractedJson(): void {
  const items = activeRun.value?.extracted_items ?? [];
  void navigator.clipboard?.writeText(JSON.stringify(items, null, 2));
  copiedToast.value = true;
  setTimeout(() => {
    copiedToast.value = false;
  }, 1800);
}

function downloadCsv(): void {
  const items = activeRun.value?.extracted_items ?? [];
  const cols = extractedColumns.value;
  if (!items.length || !cols.length) return;
  const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [
    cols.map(esc).join(","),
    ...items.map((row) => cols.map((c) => esc(row[c])).join(",")),
  ];
  const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${activeRun.value?.run_id || "may-pilot"}-extracted.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    queued: "Đang khởi động",
    running: "Đang điều khiển",
    awaiting_approval: "Chờ bạn duyệt",
    blocked_captcha: "Dừng do CAPTCHA",
    completed: "Hoàn tất",
    cancelled: "Đã dừng",
    failed: "Lỗi",
  };
  return map[status] ?? status;
}

function actionVerb(action: string): string {
  const map: Record<string, string> = {
    click: "Bấm",
    type: "Nhập chữ",
    select: "Chọn mục",
    scroll: "Cuộn trang",
    navigate: "Mở URL",
    extract: "Trích xuất",
    done: "Hoàn tất",
  };
  return map[action] ?? action.toUpperCase();
}

onMounted(() => {
  void loadInitial();
});

onBeforeUnmount(() => {
  closeStream();
});
</script>

<template>
  <div class="app-layout">
    <!-- Sleek Left Rail -->
    <aside class="rail">
      <div class="rail-header">
        <button type="button" class="brand-btn" @click="goHome">
          <span class="brand-orb">
            <Compass :size="17" />
          </span>
          <span class="brand-copy">
            <strong>Mây Pilot</strong>
            <small>Browser Agent</small>
          </span>
        </button>

        <button type="button" class="btn-primary-rail" @click="goHome">
          <Plus :size="15" /> Tác vụ mới
        </button>
      </div>

      <div class="rail-history">
        <div class="rail-section-label">
          <History :size="13" />
          <span>Gần đây</span>
          <span class="count-pill">{{ runs.length }}</span>
          <button
            v-if="runs.length"
            type="button"
            class="clear-all-btn"
            title="Dọn sạch lịch sử & ảnh chụp cũ"
            @click="handleClearAllRuns"
          >
            Dọn hết
          </button>
        </div>

        <div class="history-scroll">
          <button
            v-for="item in runs"
            :key="item.run_id"
            type="button"
            class="hist-row"
            :class="{ active: activeRun?.run_id === item.run_id }"
            @click="selectRunFromHistory(item.run_id)"
          >
            <span class="status-dot" :class="`st-${item.status}`"></span>
            <span class="hist-body">
              <span class="hist-title">{{ item.goal }}</span>
              <span class="hist-sub">{{ statusLabel(item.status) }} · {{ item.steps_executed }} bước</span>
            </span>
            <span class="hist-del" title="Xóa phiên" @click="handleDeleteRun(item.run_id, $event)">
              <Trash2 :size="13" />
            </span>
          </button>

          <p v-if="!runs.length" class="hist-empty">
            Lịch sử các phiên Chrome / Cốc Cốc sẽ lưu tự động tại đây.
          </p>
        </div>
      </div>

      <div class="rail-footer">
        <div class="engine-badge">
          <span class="pulse-green"></span>
          <span>
            {{
              detectedBrowserNames.length
                ? detectedBrowserNames
                    .map((n) => (n === "chrome" ? "Chrome" : n === "coccoc" ? "Cốc Cốc" : n))
                    .join(" · ")
                : "Đang dò trình duyệt..."
            }}
          </span>
        </div>
        <div class="rail-footer-links">
          <button type="button" class="footer-btn" @click="handleRunGoldenEval">
            <ShieldCheck :size="14" /> Golden Eval 4/4
          </button>
          <a :href="`${API_BASE}/sandbox/`" target="_blank" rel="noreferrer" class="footer-btn">
            <ExternalLink :size="14" /> Sandbox
          </a>
        </div>
      </div>
    </aside>

    <!-- Main Surface -->
    <main class="stage">
      <div v-if="errorBanner" class="toast-error">
        <AlertTriangle :size="16" />
        <span>{{ errorBanner }}</span>
        <button type="button" @click="errorBanner = ''">Đóng</button>
      </div>

      <!-- VIEW A: CLEAN OPERATOR HOME LAUNCHER (when no run selected) -->
      <section v-if="!activeRun" class="home-view">
        <div class="home-inner">
          <div class="hero-kicker">
            <Sparkles :size="13" /> Dùng trực tiếp Chrome &amp; Cốc Cốc trên máy · Hồ sơ cách ly an toàn
          </div>
          <h1 class="hero-title">Giao việc trên trình duyệt cho Mây Pilot</h1>
          <p class="hero-desc">
            Gắn nhãn trực quan <code>[1..N]</code>, tự thao tác trên trang thật và luôn <strong>khoanh đỏ chờ bạn duyệt</strong> trước khi thanh toán hay gửi đơn.
          </p>

          <!-- Unified Clean Prompt Card -->
          <div class="prompt-box">
            <textarea
              v-model="goal"
              rows="2"
              class="prompt-textarea"
              placeholder="Ví dụ: Lọc bàn phím rẻ nhất trên Mây Shop, thêm vào giỏ rồi dừng trước khi thanh toán..."
              aria-label="Mục tiêu nhiệm vụ"
              @keydown.meta.enter="launchRun()"
              @keydown.ctrl.enter="launchRun()"
            ></textarea>

            <div class="prompt-bottom">
              <div class="url-pill">
                <Globe :size="14" class="url-icon" />
                <input
                  v-model="startUrl"
                  type="text"
                  class="url-inline-input"
                  placeholder="URL tùy chọn (để trống = tự động tìm & mở trang web thật)"
                  aria-label="URL khởi đầu"
                />
              </div>

              <button
                type="button"
                class="btn-launch"
                :disabled="isSubmitting || !goal.trim()"
                @click="launchRun()"
              >
                <Loader2 v-if="isSubmitting" :size="15" class="spin" />
                <Play v-else :size="15" />
                <span>Chạy Agent</span>
              </button>
            </div>
          </div>

          <!-- Compact Segmented Quick Controls -->
          <div class="quick-bar">
            <div class="seg-group" role="group" aria-label="Chọn trình duyệt">
              <button
                type="button"
                class="seg-btn"
                :class="{ active: browser === 'chrome' }"
                @click="browser = 'chrome'"
              >
                Chrome
              </button>
              <button
                type="button"
                class="seg-btn"
                :class="{ active: browser === 'coccoc' }"
                @click="browser = 'coccoc'"
              >
                Cốc Cốc
              </button>
            </div>

            <div class="seg-group" role="group" aria-label="Chế độ hiển thị">
              <button
                type="button"
                class="seg-btn"
                :class="{ active: !headed }"
                @click="headed = false"
              >
                Live Viewport
              </button>
              <button
                type="button"
                class="seg-btn"
                :class="{ active: headed }"
                @click="headed = true"
              >
                Hiện cửa sổ thật
              </button>
            </div>

            <button
              type="button"
              class="hitl-toggle-pill"
              :class="{ on: keepOpen }"
              title="Giữ sống phiên trình duyệt sau khi Agent xong để bạn tương tác trực tiếp (trên cửa sổ thật hoặc click/gõ ngay trên Live Viewport)"
              @click="keepOpen = !keepOpen"
            >
              <Monitor :size="14" />
              <span>Giữ tương tác: {{ keepOpen ? "Bật" : "Tắt" }}</span>
            </button>

            <button
              type="button"
              class="hitl-toggle-pill"
              :class="{ on: usePersistentProfile }"
              title="Dùng hồ sơ lưu đăng nhập riêng của Mây Pilot (tách biệt Chrome cá nhân) để đăng nhập Shopee/Gmail 1 lần dùng xuyên phiên"
              @click="usePersistentProfile = !usePersistentProfile"
            >
              <KeyRound :size="14" />
              <span>Lưu đăng nhập: {{ usePersistentProfile ? "Bật" : "Tắt" }}</span>
            </button>

            <button
              type="button"
              class="hitl-toggle-pill"
              :class="{ on: requireHitl }"
              @click="requireHitl = !requireHitl"
            >
              <ShieldCheck :size="14" />
              <span>Duyệt HITL: {{ requireHitl ? "Bật" : "Tắt" }}</span>
            </button>

            <button
              type="button"
              class="vision-toggle-pill"
              :class="{ on: useVision }"
              title="Gửi ảnh chụp màn hình PNG gắn nhãn [1..N] cho model AI nhìn trực tiếp (Gemini / Llama 4 Vision / Ollama VL)"
              @click="useVision = !useVision"
            >
              <Eye :size="14" />
              <span>Vision ảnh: {{ useVision ? "Bật" : "Tắt" }}</span>
            </button>

            <button
              type="button"
              class="adv-toggle"
              @click="showAdvanced = !showAdvanced"
            >
              <SlidersHorizontal :size="13" />
              <span>{{ showAdvanced ? "Ẩn tùy chọn" : "Nâng cao" }}</span>
            </button>
          </div>

          <div v-if="showAdvanced" class="advanced-drawer">
            <label>
              <span>Bộ lập kế hoạch AI</span>
              <select v-model="provider">
                <option value="auto">Tự động (LLM → Smart Heuristic)</option>
                <option value="heuristic">Smart Heuristic (nhanh 0ms, không tốn quota)</option>
                <option value="gemini">Google Gemini</option>
                <option value="groq">Groq Llama 3.3</option>
                <option value="ollama">Ollama Local</option>
                <option value="cloudflare">Cloudflare Workers AI</option>
              </select>
            </label>
            <label>
              <span>Số bước tối đa</span>
              <input v-model.number="maxSteps" type="number" min="2" max="16" />
            </label>
            <div class="adv-profile-row">
              <span>Hồ sơ đăng nhập riêng của Mây Pilot (không đụng Chrome cá nhân)</span>
              <button type="button" class="btn-soft" @click="handleResetProfile">
                Xóa cookie Mây Pilot
              </button>
              <span v-if="profileNotice" class="adv-notice">{{ profileNotice }}</span>
            </div>
          </div>

          <!-- 4 Clean One-Click Starter Cards -->
          <div class="starters-wrap">
            <div class="starters-heading">Hoặc bấm 1 kịch bản bên dưới để chạy thử ngay</div>
            <div class="starter-grid">
              <button
                v-for="item in displayStarters"
                :key="item.task.id"
                type="button"
                class="starter-card"
                :disabled="isSubmitting"
                @click="runStarterNow(item.task)"
              >
                <div class="sc-top">
                  <span class="sc-icon" :class="`kind-${item.kind}`">
                    <ShoppingCart v-if="item.kind === 'shop'" :size="16" />
                    <Table2 v-else-if="item.kind === 'table'" :size="16" />
                    <FileSpreadsheet v-else-if="item.kind === 'form'" :size="16" />
                    <Globe v-else :size="16" />
                  </span>
                  <span class="sc-tag">{{ item.tag }}</span>
                </div>
                <strong class="sc-title">{{ item.shortTitle }}</strong>
                <p class="sc-desc">{{ item.subtitle }}</p>
                <span class="sc-cta">
                  Chạy ngay <ArrowRight :size="13" />
                </span>
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- VIEW B: FOCUSED LIVE MISSION CONTROL (when a run is active/selected) -->
      <section v-else class="mission-view">
        <!-- Slim Single-Line Top Bar -->
        <header class="mission-topbar">
          <button type="button" class="btn-back" @click="goHome">
            <ChevronLeft :size="15" /> Mới
          </button>
          <div class="mission-goal-wrap">
            <span class="state-chip" :class="`st-${activeRun.status}`">
              <Loader2 v-if="activeRun.status === 'running' || activeRun.status === 'queued'" :size="12" class="spin" />
              <ShieldAlert v-else-if="activeRun.status === 'awaiting_approval'" :size="12" />
              <CheckCircle2 v-else-if="activeRun.status === 'completed'" :size="12" />
              {{ statusLabel(activeRun.status) }}
            </span>
            <h2 class="mission-goal" :title="activeRun.goal">{{ activeRun.goal }}</h2>
          </div>

          <div class="mission-meta-actions">
            <span class="meta-pill">{{ activeRun.metrics.browser_used || activeRun.browser }}</span>
            <a
              v-if="activeRun.steps.length > 0"
              :href="exportScriptUrl(activeRun.run_id)"
              class="btn-rerun-sm"
              title="Tải mã Python Playwright độc lập chạy lại 0 token AI"
            >
              <Code2 :size="12" /> Mã .py
            </a>
            <button
              v-if="isRunning"
              type="button"
              class="btn-stop-sm"
              @click="handleCancelRun"
            >
              <Square :size="12" /> Dừng
            </button>
            <button
              v-else
              type="button"
              class="btn-rerun-sm"
              @click="launchRun(activeRun.goal, activeRun.start_url, activeRun.max_steps, activeRun.require_hitl)"
            >
              <RefreshCw :size="12" /> Chạy lại
            </button>
          </div>
        </header>

        <!-- Clean 2-Column Theater (65% Viewport / 35% Copilot Rail) -->
        <div class="mission-grid">
          <!-- Left: Browser Theater -->
          <div class="theater-col">
            <div class="browser-window">
              <!-- macOS-style Browser Chrome -->
              <div class="bw-bar">
                <div class="bw-dots">
                  <span></span><span></span><span></span>
                </div>
                <div class="bw-url" :title="displayedUrl">
                  <Monitor :size="13" />
                  <span>{{ displayedUrl }}</span>
                </div>
                <a
                  v-if="isHttpUrl(displayedUrl)"
                  :href="displayedUrl"
                  target="_blank"
                  rel="noreferrer"
                  class="bw-open-link"
                  title="Mở trang hiện tại trên tab mới"
                >
                  Mở trang <ExternalLink :size="11" />
                </a>
                <span v-if="totalSteps > 0" class="bw-step-pill">
                  Bước {{ activeStepCursor }}/{{ totalSteps }}
                </span>
              </div>

              <!-- Screenshot Stage + Floating HITL Dock -->
              <div class="bw-viewport">
                <img
                  v-if="displayedScreenshot"
                  :src="displayedScreenshot"
                  alt="Màn hình trình duyệt trực tiếp Set-of-Mark"
                  class="bw-img"
                  :class="{ interactive: activeRun.browser_open }"
                  :title="activeRun.browser_open ? 'Bấm trực tiếp lên ảnh để click vào trang web từ xa' : ''"
                  @click="handleViewportClick"
                />
                <div v-else-if="isRunning" class="bw-loading">
                  <Loader2 :size="28" class="spin" />
                  <p>Đang khởi chạy trình duyệt và gắn nhãn Set-of-Mark [1..N]...</p>
                </div>
                <div v-else class="bw-blocked">
                  <ShieldAlert :size="36" class="bw-blocked-icon" />
                  <h3>
                    {{
                      activeRun.status === "failed"
                        ? "Đã chặn / Dừng trước khi mở trình duyệt"
                        : activeRun.status === "cancelled"
                          ? "Phiên đã dừng an toàn"
                          : "Không có ảnh chụp bước này"
                    }}
                  </h3>
                  <p>{{ activeRun.error || activeRun.final_answer || "Phiên đã kết thúc." }}</p>
                </div>

                <!-- Floating HITL Approval Dock (Nút nhạy cảm) -->
                <div
                  v-if="activeRun.status === 'awaiting_approval' && activeRun.pending_approval"
                  class="hitl-dock"
                >
                  <div class="hitl-dock-info">
                    <div class="hitl-dock-badge">
                      <ShieldAlert :size="15" /> CẦN BẠN PHÊ DUYỆT TRƯỚC KHI BẤM
                    </div>
                    <div class="hitl-dock-target">
                      Nút khoanh đỏ: <code>{{ activeRun.pending_approval.element_summary }}</code>
                    </div>
                  </div>
                  <div class="hitl-dock-actions">
                    <button
                      type="button"
                      class="btn-hitl-reject"
                      :disabled="isApproving"
                      @click="handleApproval(false)"
                    >
                      <XCircle :size="15" /> Từ chối
                    </button>
                    <button
                      type="button"
                      class="btn-hitl-approve"
                      :disabled="isApproving"
                      @click="handleApproval(true)"
                    >
                      <Check :size="15" /> Duyệt cho bấm
                    </button>
                  </div>
                </div>

                <!-- Floating Manual CAPTCHA Handoff Dock (Khi đang mở cửa sổ thật) -->
                <div
                  v-else-if="activeRun.status === 'blocked_captcha' && activeRun.pending_approval"
                  class="hitl-dock captcha-dock"
                >
                  <div class="hitl-dock-info">
                    <div class="hitl-dock-badge captcha-badge">
                      <AlertTriangle :size="15" /> GẶP CAPTCHA — MỜI BẠN XÁC MINH TRỰC TIẾP TRÊN CỬA SỔ TRÌNH DUYỆT
                    </div>
                    <div class="hitl-dock-target">
                      Cửa sổ <strong>{{ activeRun.metrics.browser_used || activeRun.browser }}</strong> vẫn đang mở sẵn.
                      Hãy bấm xác minh con người trên cửa sổ đó rồi bấm <strong>Tiếp tục</strong>.
                    </div>
                  </div>
                  <div class="hitl-dock-actions">
                    <button
                      type="button"
                      class="btn-hitl-reject"
                      :disabled="isApproving"
                      @click="handleApproval(false)"
                    >
                      <XCircle :size="15" /> Dừng
                    </button>
                    <button
                      type="button"
                      class="btn-hitl-approve"
                      :disabled="isApproving"
                      @click="handleApproval(true)"
                    >
                      <Check :size="15" /> Đã xác minh xong — Tiếp tục
                    </button>
                  </div>
                </div>

                <!-- Floating Quick Switch Dock (Khi gặp CAPTCHA lúc chạy ngầm headless) -->
                <div
                  v-else-if="activeRun.status === 'blocked_captcha' && !activeRun.pending_approval"
                  class="hitl-dock captcha-dock"
                >
                  <div class="hitl-dock-info">
                    <div class="hitl-dock-badge captcha-badge">
                      <AlertTriangle :size="15" /> GẶP CAPTCHA KHI ĐANG CHẠY NGẦM
                    </div>
                    <div class="hitl-dock-target">
                      Chế độ chạy ngầm không hiện cửa sổ để bạn tự bấm CAPTCHA. Bấm nút bên phải để mở cửa sổ thật và tự xác minh.
                    </div>
                  </div>
                  <div class="hitl-dock-actions">
                    <button
                      type="button"
                      class="btn-hitl-approve"
                      @click="launchRun(activeRun.goal, activeRun.current_url || activeRun.start_url, activeRun.max_steps, activeRun.require_hitl, true)"
                    >
                      <Monitor :size="15" /> Mở cửa sổ thật để tự bấm CAPTCHA
                    </button>
                  </div>
                </div>

                <!-- Floating Live Takeover Dock (Giữ phiên trình duyệt sống: click/gõ trực tiếp ngay trên Live Viewport HOẶC trên cửa sổ thật) -->
                <div
                  v-else-if="activeRun.browser_open"
                  class="hitl-dock takeover-dock"
                >
                  <div class="hitl-dock-info">
                    <div class="hitl-dock-badge takeover-badge">
                      <CheckCircle2 :size="15" /> CHẾ ĐỘ TƯƠNG TÁC TRỰC TIẾP — CLICK THẲNG LÊN ẢNH HOẶC DÙNG CỬA SỔ THẬT
                    </div>
                    <div class="remote-bar">
                      <input
                        v-model="remoteText"
                        type="text"
                        class="remote-input"
                        placeholder="Gõ chữ vào ô đang chọn rồi Enter..."
                        @keydown.enter="handleRemoteType"
                      />
                      <button type="button" class="btn-mini-ctl" :disabled="remoteBusy || !remoteText.trim()" @click="handleRemoteType">
                        Gửi
                      </button>
                      <button type="button" class="btn-mini-ctl" :disabled="remoteBusy" @click="handleRemoteScroll(-420)">
                        ↑ Lên
                      </button>
                      <button type="button" class="btn-mini-ctl" :disabled="remoteBusy" @click="handleRemoteScroll(420)">
                        ↓ Xuống
                      </button>
                    </div>
                  </div>
                  <div class="hitl-dock-actions">
                    <button
                      type="button"
                      class="btn-hitl-reject"
                      @click="handleCloseBrowser"
                    >
                      <XCircle :size="15" /> Đóng trình duyệt
                    </button>
                  </div>
                </div>
              </div>

              <!-- Clean Step Replay Pill Bar -->
              <div v-if="totalSteps > 0" class="replay-strip">
                <button
                  type="button"
                  class="nav-arrow"
                  :disabled="activeStepCursor <= 1"
                  aria-label="Bước trước"
                  @click="stepReplayNav(-1)"
                >
                  <ChevronLeft :size="14" />
                </button>

                <div class="step-pills">
                  <button
                    v-for="s in activeRun.steps"
                    :key="s.step_index"
                    type="button"
                    class="step-dot-btn"
                    :class="{
                      active: activeStepCursor === s.step_index,
                      hitl: s.status === 'approved' || s.status === 'rejected',
                    }"
                    @click="selectedStepIndex = s.step_index"
                  >
                    {{ s.step_index }}
                  </button>
                </div>

                <button
                  type="button"
                  class="nav-arrow"
                  :disabled="activeStepCursor >= totalSteps"
                  aria-label="Bước sau"
                  @click="stepReplayNav(1)"
                >
                  <ChevronRight :size="14" />
                </button>

                <button
                  v-if="selectedStepIndex !== null"
                  type="button"
                  class="btn-live-pill"
                  @click="selectedStepIndex = null"
                >
                  Trực tiếp
                </button>
              </div>
            </div>

            <!-- Result Summary Strip -->
            <div
              v-if="activeRun.final_answer || activeRun.error"
              class="summary-card"
              :class="`sum-${activeRun.status}`"
            >
              <div class="sum-text">{{ activeRun.final_answer || activeRun.error }}</div>
              <div class="sum-meta">
                <span>{{ (activeRun.metrics.total_duration_ms / 1000).toFixed(1) }}s</span>
                <span>·</span>
                <span>{{ activeRun.metrics.steps_executed }} bước</span>
                <template v-if="(activeRun.metrics.vision_calls ?? 0) > 0">
                  <span>·</span>
                  <span>Vision {{ activeRun.metrics.vision_calls }} lượt</span>
                </template>
                <span>·</span>
                <span>HITL {{ activeRun.metrics.hitl_approved }}/{{ activeRun.metrics.hitl_pauses }}</span>
              </div>
            </div>
          </div>

          <!-- Right: Copilot Trace & Data Panel -->
          <aside class="copilot-col">
            <div class="copilot-tabs">
              <button
                type="button"
                class="ctab"
                :class="{ active: rightTab === 'steps' }"
                @click="rightTab = 'steps'"
              >
                <Layers :size="14" /> Tiến trình
                <span class="ctab-num">{{ activeRun.steps.length }}</span>
              </button>
              <button
                type="button"
                class="ctab"
                :class="{ active: rightTab === 'data' }"
                @click="rightTab = 'data'"
              >
                <Table2 :size="14" /> Bảng dữ liệu
                <span class="ctab-num">{{ activeRun.extracted_items.length }}</span>
              </button>
              <button
                type="button"
                class="ctab"
                :class="{ active: rightTab === 'events' }"
                @click="rightTab = 'events'"
              >
                <Terminal :size="14" /> SSE
              </button>
            </div>

            <!-- Steps Timeline -->
            <div v-if="rightTab === 'steps'" class="copilot-body">
              <div
                v-if="activeRun.final_answer"
                class="answer-card"
              >
                <div class="answer-head">
                  <CheckCircle2 :size="14" />
                  <span>Kết quả Mây Pilot đọc được</span>
                  <button
                    v-if="activeRun.extracted_items.length"
                    type="button"
                    class="answer-jump"
                    @click="rightTab = 'data'"
                  >
                    Xem bảng ({{ activeRun.extracted_items.length }})
                  </button>
                </div>
                <div class="answer-body">
                  <template v-for="(seg, sIdx) in splitTextWithLinks(activeRun.final_answer)" :key="sIdx">
                    <a
                      v-if="seg.href"
                      :href="seg.href"
                      target="_blank"
                      rel="noreferrer"
                      class="inline-url"
                    >
                      {{ seg.text }}
                    </a>
                    <template v-else>{{ seg.text }}</template>
                  </template>
                </div>

                <!-- Thẻ sản phẩm / bài viết bấm mở link trực tiếp -->
                <div v-if="quickResultLinks.length" class="quick-links-list">
                  <a
                    v-for="(lk, lIdx) in quickResultLinks"
                    :key="lIdx"
                    :href="lk.url"
                    target="_blank"
                    rel="noreferrer"
                    class="quick-link-card"
                  >
                    <div class="ql-text">
                      <strong>{{ lk.title }}</strong>
                      <span v-if="lk.subtitle">{{ lk.subtitle }}</span>
                    </div>
                    <span class="ql-open">Mở <ExternalLink :size="12" /></span>
                  </a>
                </div>
              </div>

              <button
                v-for="step in activeRun.steps"
                :key="step.step_index"
                type="button"
                class="timeline-item"
                :class="{
                  selected: activeStepCursor === step.step_index,
                  approved: step.status === 'approved',
                  rejected: step.status === 'rejected',
                }"
                @click="selectedStepIndex = step.step_index"
              >
                <div class="tl-left">
                  <span class="tl-badge">{{ step.step_index }}</span>
                </div>
                <div class="tl-content">
                  <div class="tl-head">
                    <span class="tl-verb">{{ actionVerb(step.action.action) }}</span>
                    <code v-if="step.action.element_id !== null" class="tl-som">[{{ step.action.element_id }}]</code>
                    <span v-if="step.used_vision" class="tl-vision">Vision PNG</span>
                    <span v-if="step.status === 'approved'" class="tl-hitl ok">Đã duyệt HITL</span>
                    <span v-if="step.status === 'rejected'" class="tl-hitl no">Từ chối HITL</span>
                    <span class="tl-ms">{{ step.duration_ms }}ms</span>
                  </div>
                  <p class="tl-thought">{{ step.thought || step.result_note }}</p>
                </div>
              </button>

              <div v-if="!activeRun.steps.length && !activeRun.final_answer" class="copilot-empty">
                <template v-if="isRunning">
                  <Loader2 :size="18" class="spin" />
                  <span>Đang quan sát trang và lên bước đầu tiên...</span>
                </template>
                <div v-else-if="activeRun.error" class="blocked-note-card">
                  <ShieldAlert :size="16" />
                  <div>
                    <strong>Tường lửa / Hệ thống đã chặn an toàn</strong>
                    <p>{{ activeRun.error }}</p>
                  </div>
                </div>
                <span v-else>Phiên kết thúc (0 bước).</span>
              </div>
            </div>

            <!-- Extracted Data Table -->
            <div v-else-if="rightTab === 'data'" class="copilot-body">
              <div v-if="activeRun.extracted_items.length" class="data-head">
                <span>{{ activeRun.extracted_items.length }} dòng dữ liệu</span>
                <div class="data-btns">
                  <button type="button" class="btn-soft" @click="copyExtractedJson">
                    <ClipboardCopy :size="13" /> {{ copiedToast ? "Đã copy" : "JSON" }}
                  </button>
                  <button type="button" class="btn-soft primary" @click="downloadCsv">
                    <Download :size="13" /> Tải CSV
                  </button>
                </div>
              </div>

              <div v-if="activeRun.extracted_items.length" class="clean-table-wrap">
                <table class="clean-table">
                  <thead>
                    <tr>
                      <th v-for="col in extractedColumns" :key="col">{{ col }}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(row, idx) in activeRun.extracted_items" :key="idx">
                      <td v-for="col in extractedColumns" :key="col">
                        <a
                          v-if="isHttpUrl(row[col])"
                          :href="String(row[col])"
                          target="_blank"
                          rel="noreferrer"
                          class="table-link"
                        >
                          Mở link <ExternalLink :size="11" />
                        </a>
                        <template v-else>{{ row[col] }}</template>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div v-else class="copilot-empty">
                Chưa có bảng dữ liệu rút trích cho phiên này.
              </div>
            </div>

            <!-- SSE Events -->
            <div v-else class="copilot-body">
              <div v-for="ev in activeRun.events" :key="ev.seq" class="log-item">
                <span class="log-seq">#{{ ev.seq }}</span>
                <div>
                  <div class="log-title">{{ ev.title }}</div>
                  <div v-if="ev.detail" class="log-sub">{{ ev.detail }}</div>
                </div>
              </div>
            </div>
          </aside>
        </div>
      </section>
    </main>

    <!-- Native <dialog> Golden Eval 4/4 -->
    <dialog ref="evalDialog" closedby="any" class="eval-modal">
      <div class="modal-head">
        <div>
          <h3>Golden Eval · 4 kịch bản thực chiến</h3>
          <p>Kiểm chứng Chrome thật, HITL khoanh đỏ, trích xuất bảng, SSRF &amp; CAPTCHA Guard</p>
        </div>
        <button type="button" class="modal-close" @click="evalDialog?.close()">Đóng</button>
      </div>

      <div v-if="evalLoading" class="modal-loading">
        <Loader2 :size="20" class="spin" />
        <span>Đang chạy 4 bài kiểm thử trực tiếp trên trình duyệt...</span>
      </div>

      <div v-else-if="evalResult" class="modal-body">
        <div class="eval-banner" :class="evalResult.all_passed ? 'pass' : 'fail'">
          <CheckCircle2 v-if="evalResult.all_passed" :size="18" />
          <strong>{{ evalResult.passed }} / {{ evalResult.total }} kịch bản ĐẠT</strong>
        </div>

        <div v-for="c in evalResult.cases" :key="c.id" class="eval-row">
          <span class="eval-tag" :class="c.passed ? 'ok' : 'no'">{{ c.passed ? "ĐẠT" : "LỖI" }}</span>
          <div class="eval-copy">
            <strong>{{ c.title }}</strong>
            <span>{{ c.detail }}</span>
          </div>
        </div>
      </div>
    </dialog>
  </div>
</template>

<style scoped>
:global(*) {
  box-sizing: border-box;
}
:global(body) {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif;
  background: #fafafa;
  color: #111827;
  -webkit-font-smoothing: antialiased;
}

.app-layout {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  height: 100vh;
  overflow: hidden;
}

/* ── Left Rail ── */
.rail {
  background: #f4f5f7;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  padding: 14px 12px;
  gap: 14px;
  min-height: 0;
}
.rail-header {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.brand-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  border: 0;
  background: transparent;
  padding: 4px 6px;
  cursor: pointer;
  text-align: left;
  border-radius: 10px;
}
.brand-btn:hover {
  background: rgba(15, 23, 42, 0.04);
}
.brand-orb {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background: #111827;
  color: #fff;
  display: grid;
  place-items: center;
}
.brand-copy {
  display: flex;
  flex-direction: column;
}
.brand-copy strong {
  font-size: 14.5px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #111827;
}
.brand-copy small {
  font-size: 11px;
  color: #6b7280;
}

.btn-primary-rail {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 8px 12px;
  border-radius: 9px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  color: #111827;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
}
.btn-primary-rail:hover {
  background: #f9fafb;
  border-color: #9ca3af;
}

.rail-history {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.rail-section-label {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 6px;
  font-size: 11.5px;
  font-weight: 600;
  color: #6b7280;
}
.count-pill {
  margin-left: auto;
  background: #e5e7eb;
  color: #4b5563;
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 99px;
}
.clear-all-btn {
  border: 0;
  background: transparent;
  color: #dc2626;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  padding: 2px 5px;
  border-radius: 5px;
}
.clear-all-btn:hover {
  background: #fee2e2;
}
.history-scroll {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.hist-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 8px 8px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  cursor: pointer;
  text-align: left;
  transition: background 0.14s;
}
.hist-row:hover {
  background: rgba(17, 24, 39, 0.05);
}
.hist-row.active {
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 99px;
  background: #9ca3af;
  flex-shrink: 0;
}
.status-dot.st-completed {
  background: #10b981;
}
.status-dot.st-running,
.status-dot.st-queued {
  background: #2563eb;
}
.status-dot.st-awaiting_approval {
  background: #ef4444;
}
.status-dot.st-cancelled,
.status-dot.st-blocked_captcha {
  background: #f59e0b;
}
.hist-body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}
.hist-title {
  font-size: 12.5px;
  font-weight: 500;
  color: #111827;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hist-sub {
  font-size: 11px;
  color: #6b7280;
}
.hist-del {
  color: #9ca3af;
  opacity: 0;
  padding: 3px;
  border-radius: 5px;
}
.hist-row:hover .hist-del {
  opacity: 1;
}
.hist-del:hover {
  color: #dc2626;
  background: #fee2e2;
}
.hist-empty {
  margin: 4px 6px;
  font-size: 12px;
  color: #9ca3af;
  line-height: 1.5;
}

.rail-footer {
  border-top: 1px solid #e5e7eb;
  padding-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.engine-badge {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 5px 8px;
  border-radius: 8px;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  font-size: 11.5px;
  font-weight: 600;
  color: #374151;
}
.pulse-green {
  width: 7px;
  height: 7px;
  border-radius: 99px;
  background: #10b981;
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.18);
}
.rail-footer-links {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 6px;
}
.footer-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 6px 9px;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  color: #374151;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
}
.footer-btn:hover {
  background: #f9fafb;
  color: #111827;
}

/* ── Main Stage ── */
.stage {
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 100vh;
  overflow: hidden;
  background: #ffffff;
}
.toast-error {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 12px 20px 0;
  padding: 9px 14px;
  border-radius: 10px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  font-size: 13px;
}
.toast-error button {
  margin-left: auto;
  border: 0;
  background: #fee2e2;
  color: #991b1b;
  padding: 4px 9px;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
}

/* ── VIEW A: Operator Home Launcher ── */
.home-view {
  flex: 1;
  overflow-y: auto;
  display: grid;
  place-items: center;
  padding: 28px 24px 48px;
  background: radial-gradient(circle at 50% 0%, #f1f5f9 0%, #ffffff 55%);
}
.home-inner {
  width: 100%;
  max-width: 740px;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.hero-kicker {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: 99px;
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
  font-size: 12px;
  font-weight: 600;
  color: #374151;
  margin-bottom: 14px;
}
.hero-title {
  margin: 0;
  font-size: 30px;
  font-weight: 800;
  letter-spacing: -0.03em;
  color: #0f172a;
  text-align: center;
}
.hero-desc {
  margin: 10px 0 24px;
  font-size: 14.5px;
  color: #4b5563;
  text-align: center;
  max-width: 560px;
  line-height: 1.55;
}
.hero-desc code {
  background: #fef3c7;
  color: #92400e;
  padding: 1px 5px;
  border-radius: 5px;
  font-weight: 700;
}

.prompt-box {
  width: 100%;
  background: #ffffff;
  border: 1.5px solid #d1d5db;
  border-radius: 16px;
  padding: 14px 14px 12px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
  transition: border-color 0.16s, box-shadow 0.16s;
}
.prompt-box:focus-within {
  border-color: #111827;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.1);
}
.prompt-textarea {
  width: 100%;
  border: 0;
  outline: none;
  resize: none;
  font-family: inherit;
  font-size: 15px;
  line-height: 1.5;
  color: #111827;
  background: transparent;
}
.prompt-textarea::placeholder {
  color: #9ca3af;
}
.prompt-bottom {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #f3f4f6;
}
.url-pill {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 6px 10px;
  border-radius: 9px;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
}
.url-icon {
  color: #6b7280;
  flex-shrink: 0;
}
.url-inline-input {
  width: 100%;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 12.5px;
  color: #374151;
}
.btn-launch {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 18px;
  border-radius: 10px;
  border: 0;
  background: #111827;
  color: #ffffff;
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-launch:hover:not(:disabled) {
  background: #1f2937;
}
.btn-launch:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.quick-bar {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 14px;
}
.seg-group {
  display: inline-flex;
  background: #f3f4f6;
  padding: 3px;
  border-radius: 9px;
  border: 1px solid #e5e7eb;
}
.seg-btn {
  border: 0;
  background: transparent;
  padding: 5px 11px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #6b7280;
  cursor: pointer;
}
.seg-btn.active {
  background: #ffffff;
  color: #111827;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
}
.hitl-toggle-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 11px;
  border-radius: 9px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  font-size: 12px;
  font-weight: 600;
  color: #6b7280;
  cursor: pointer;
}
.hitl-toggle-pill.on {
  border-color: #a7f3d0;
  background: #ecfdf5;
  color: #065f46;
}
.vision-toggle-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 11px;
  border-radius: 9px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  font-size: 12px;
  font-weight: 600;
  color: #6b7280;
  cursor: pointer;
}
.vision-toggle-pill.on {
  border-color: #c4b5fd;
  background: #f5f3ff;
  color: #5b21b6;
}
.adv-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 10px;
  border-radius: 9px;
  border: 0;
  background: transparent;
  font-size: 12px;
  font-weight: 600;
  color: #6b7280;
  cursor: pointer;
}
.adv-toggle:hover {
  color: #111827;
}

.advanced-drawer {
  width: 100%;
  margin-top: 10px;
  padding: 12px 14px;
  border-radius: 12px;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  display: grid;
  grid-template-columns: 1fr 140px;
  gap: 12px;
}
.advanced-drawer label {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 12px;
  font-weight: 600;
  color: #4b5563;
}
.advanced-drawer select,
.advanced-drawer input {
  padding: 7px 9px;
  border-radius: 8px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  font-size: 12.5px;
}
.adv-profile-row {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding-top: 8px;
  border-top: 1px solid #e5e7eb;
  font-size: 12px;
  color: #4b5563;
}
.adv-notice {
  color: #059669;
  font-weight: 600;
}

.starters-wrap {
  width: 100%;
  margin-top: 28px;
}
.starters-heading {
  font-size: 12px;
  font-weight: 600;
  color: #6b7280;
  margin-bottom: 10px;
  text-align: center;
}
.starter-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.starter-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  text-align: left;
  padding: 14px 15px;
  border-radius: 13px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  cursor: pointer;
  transition: border-color 0.15s, transform 0.15s, box-shadow 0.15s;
}
.starter-card:hover {
  border-color: #111827;
  transform: translateY(-1px);
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.06);
}
.sc-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.sc-icon {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: grid;
  place-items: center;
}
.sc-icon.kind-shop {
  background: #fee2e2;
  color: #b91c1c;
}
.sc-icon.kind-table {
  background: #dbeafe;
  color: #1d4ed8;
}
.sc-icon.kind-form {
  background: #fef3c7;
  color: #b45309;
}
.sc-icon.kind-web {
  background: #d1fae5;
  color: #047857;
}
.sc-tag {
  font-size: 11px;
  font-weight: 600;
  color: #6b7280;
  background: #f3f4f6;
  padding: 2px 8px;
  border-radius: 99px;
}
.sc-title {
  font-size: 14px;
  font-weight: 700;
  color: #111827;
  margin-top: 2px;
}
.sc-desc {
  margin: 0;
  font-size: 12.5px;
  color: #6b7280;
  line-height: 1.45;
}
.sc-cta {
  margin-top: 4px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 600;
  color: #111827;
}

/* ── VIEW B: Focused Live Mission Control ── */
.mission-view {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.mission-topbar {
  height: 54px;
  flex-shrink: 0;
  border-bottom: 1px solid #e5e7eb;
  padding: 0 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  background: #ffffff;
}
.btn-back {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  color: #374151;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-back:hover {
  background: #f9fafb;
}
.mission-goal-wrap {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}
.state-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 99px;
  font-size: 11.5px;
  font-weight: 700;
  background: #f3f4f6;
  color: #374151;
  white-space: nowrap;
}
.state-chip.st-running,
.state-chip.st-queued {
  background: #eff6ff;
  color: #1d4ed8;
}
.state-chip.st-awaiting_approval {
  background: #fef2f2;
  color: #dc2626;
}
.state-chip.st-completed {
  background: #ecfdf5;
  color: #047857;
}
.state-chip.st-cancelled,
.state-chip.st-blocked_captcha {
  background: #fffbeb;
  color: #b45309;
}
.mission-goal {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #111827;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.mission-meta-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.meta-pill {
  font-size: 11.5px;
  font-weight: 600;
  color: #6b7280;
  background: #f3f4f6;
  padding: 4px 9px;
  border-radius: 7px;
  white-space: nowrap;
}
.btn-stop-sm {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 0;
  background: #dc2626;
  color: #ffffff;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-rerun-sm {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  color: #111827;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-rerun-sm:hover {
  background: #f9fafb;
}

.mission-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) 370px;
  background: #f8fafc;
}

/* Theater Left Column */
.theater-col {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}
.browser-window {
  flex: 1;
  min-height: 0;
  background: #0f172a;
  border-radius: 14px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: 0 14px 36px rgba(15, 23, 42, 0.14);
  border: 1px solid #1e293b;
}
.bw-bar {
  height: 40px;
  padding: 0 12px;
  background: #1e293b;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}
.bw-dots {
  display: flex;
  gap: 6px;
}
.bw-dots span {
  width: 10px;
  height: 10px;
  border-radius: 99px;
}
.bw-dots span:nth-child(1) {
  background: #f87171;
}
.bw-dots span:nth-child(2) {
  background: #fbbf24;
}
.bw-dots span:nth-child(3) {
  background: #34d399;
}
.bw-url {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  background: #0f172a;
  color: #cbd5e1;
  padding: 4px 10px;
  border-radius: 7px;
  font-size: 12px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.bw-open-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
  color: #93c5fd;
  background: rgba(59, 130, 246, 0.16);
  padding: 3px 8px;
  border-radius: 6px;
  text-decoration: none;
  white-space: nowrap;
}
.bw-open-link:hover {
  background: rgba(59, 130, 246, 0.3);
  color: #ffffff;
}
.bw-step-pill {
  font-size: 11px;
  font-weight: 700;
  color: #e2e8f0;
  background: #334155;
  padding: 3px 8px;
  border-radius: 6px;
}

.bw-viewport {
  position: relative;
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 10px;
  background: #0b1120;
}
.bw-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 6px;
  background: #ffffff;
}
.bw-img.interactive {
  cursor: crosshair;
  outline: 2px solid rgba(16, 185, 129, 0.7);
}
.remote-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  flex-wrap: wrap;
}
.remote-input {
  flex: 1;
  min-width: 170px;
  padding: 5px 9px;
  border-radius: 7px;
  border: 1px solid #a7f3d0;
  font-size: 12px;
  background: #ffffff;
}
.btn-mini-ctl {
  padding: 5px 9px;
  border-radius: 7px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  color: #111827;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-mini-ctl:hover:not(:disabled) {
  background: #f3f4f6;
}
.btn-mini-ctl:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.bw-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  color: #94a3b8;
  font-size: 13px;
}
.bw-blocked {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
  max-width: 420px;
  padding: 24px 28px;
  border-radius: 14px;
  background: rgba(220, 38, 38, 0.12);
  border: 1px solid rgba(248, 113, 113, 0.4);
  color: #f8fafc;
}
.bw-blocked-icon {
  color: #f87171;
}
.bw-blocked h3 {
  margin: 0;
  font-size: 15.5px;
  font-weight: 700;
}
.bw-blocked p {
  margin: 0;
  font-size: 13px;
  color: #fecaca;
  line-height: 1.5;
}
.blocked-note-card {
  width: 100%;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  text-align: left;
  padding: 11px 12px;
  border-radius: 10px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}
.blocked-note-card strong {
  display: block;
  font-size: 12.5px;
}
.blocked-note-card p {
  margin: 3px 0 0;
  font-size: 12px;
  color: #7f1d1d;
  line-height: 1.45;
}

/* Floating HITL Dock over Browser */
.hitl-dock {
  position: absolute;
  left: 16px;
  right: 16px;
  bottom: 16px;
  background: rgba(255, 255, 255, 0.97);
  backdrop-filter: blur(10px);
  border: 2px solid #dc2626;
  border-radius: 13px;
  padding: 12px 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  box-shadow: 0 18px 40px rgba(220, 38, 38, 0.28);
}
.hitl-dock-info {
  min-width: 0;
}
.hitl-dock-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  font-weight: 800;
  color: #dc2626;
}
.captcha-dock {
  border-color: #d97706;
  box-shadow: 0 18px 40px rgba(217, 119, 6, 0.25);
}
.captcha-badge {
  color: #b45309;
}
.takeover-dock {
  border-color: #059669;
  box-shadow: 0 18px 40px rgba(5, 150, 105, 0.22);
}
.takeover-badge {
  color: #047857;
}
.hitl-dock-target {
  margin-top: 4px;
  font-size: 12.5px;
  color: #1f2937;
}
.hitl-dock-target code {
  background: #fef2f2;
  color: #991b1b;
  padding: 2px 6px;
  border-radius: 5px;
  font-weight: 700;
}
.hitl-dock-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}
.btn-hitl-approve,
.btn-hitl-reject {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 8px 14px;
  border-radius: 9px;
  border: 0;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}
.btn-hitl-approve {
  background: #059669;
  color: #ffffff;
}
.btn-hitl-approve:hover {
  background: #047857;
}
.btn-hitl-reject {
  background: #fee2e2;
  color: #b91c1c;
}
.btn-hitl-reject:hover {
  background: #fecaca;
}

/* Step Replay Strip */
.replay-strip {
  height: 42px;
  flex-shrink: 0;
  background: #1e293b;
  border-top: 1px solid #334155;
  padding: 0 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.nav-arrow {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  border: 1px solid #475569;
  background: transparent;
  color: #e2e8f0;
  display: grid;
  place-items: center;
  cursor: pointer;
}
.nav-arrow:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.step-pills {
  display: flex;
  align-items: center;
  gap: 5px;
  overflow-x: auto;
  flex: 1;
}
.step-dot-btn {
  min-width: 26px;
  height: 24px;
  padding: 0 7px;
  border-radius: 6px;
  border: 1px solid #475569;
  background: #0f172a;
  color: #cbd5e1;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
}
.step-dot-btn.hitl {
  border-color: #f87171;
  color: #fca5a5;
}
.step-dot-btn.active {
  background: #ffffff;
  color: #0f172a;
  border-color: #ffffff;
}
.btn-live-pill {
  border: 0;
  background: #2563eb;
  color: #ffffff;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
}

.summary-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-left: 4px solid #10b981;
  border-radius: 10px;
  padding: 10px 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.summary-card.sum-cancelled,
.summary-card.sum-blocked_captcha,
.summary-card.sum-failed {
  border-left-color: #f59e0b;
}
.sum-text {
  font-size: 13px;
  font-weight: 600;
  color: #111827;
}
.sum-meta {
  display: flex;
  gap: 6px;
  font-size: 11.5px;
  color: #6b7280;
  white-space: nowrap;
}

/* Right Copilot Column */
.copilot-col {
  background: #ffffff;
  border-left: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.copilot-tabs {
  display: flex;
  padding: 8px 10px;
  gap: 4px;
  border-bottom: 1px solid #e5e7eb;
}
.ctab {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 7px 8px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  font-size: 12px;
  font-weight: 600;
  color: #6b7280;
  cursor: pointer;
}
.ctab.active {
  background: #f3f4f6;
  color: #111827;
}
.ctab-num {
  font-size: 10.5px;
  padding: 1px 5px;
  border-radius: 99px;
  background: #e5e7eb;
  color: #374151;
}

.copilot-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.answer-card {
  border: 1px solid #a7f3d0;
  background: #f0fdf4;
  border-radius: 11px;
  padding: 11px 12px;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.answer-head {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 700;
  color: #065f46;
}
.answer-jump {
  margin-left: auto;
  border: 1px solid #6ee7b7;
  background: #ffffff;
  color: #047857;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
}
.answer-body {
  font-size: 12.5px;
  line-height: 1.55;
  color: #111827;
  white-space: pre-line;
  word-break: break-word;
}
.inline-url {
  color: #1d4ed8;
  font-weight: 600;
  text-decoration: underline;
  word-break: break-all;
}
.quick-links-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 4px;
  padding-top: 8px;
  border-top: 1px solid #bbf7d0;
}
.quick-link-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  background: #ffffff;
  border: 1px solid #d1fae5;
  text-decoration: none;
  color: #111827;
  transition: border-color 0.14s, background 0.14s;
}
.quick-link-card:hover {
  border-color: #059669;
  background: #ecfdf5;
}
.ql-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.ql-text strong {
  font-size: 12px;
  color: #111827;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ql-text span {
  font-size: 11px;
  color: #059669;
  font-weight: 600;
}
.ql-open {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 700;
  color: #1d4ed8;
  background: #eff6ff;
  padding: 4px 8px;
  border-radius: 6px;
  white-space: nowrap;
  flex-shrink: 0;
}
.table-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #1d4ed8;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
}
.table-link:hover {
  text-decoration: underline;
}
.timeline-item {
  display: flex;
  gap: 10px;
  width: 100%;
  text-align: left;
  padding: 10px 11px;
  border-radius: 10px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  cursor: pointer;
  transition: border-color 0.14s, background 0.14s;
}
.timeline-item:hover {
  border-color: #cbd5e1;
  background: #f9fafb;
}
.timeline-item.selected {
  border-color: #111827;
  background: #f8fafc;
}
.timeline-item.approved {
  border-left: 3px solid #10b981;
}
.timeline-item.rejected {
  border-left: 3px solid #dc2626;
}
.tl-badge {
  width: 22px;
  height: 22px;
  border-radius: 99px;
  background: #f3f4f6;
  color: #111827;
  font-size: 11px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.timeline-item.selected .tl-badge {
  background: #111827;
  color: #ffffff;
}
.tl-content {
  min-width: 0;
  flex: 1;
}
.tl-head {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}
.tl-verb {
  font-size: 12px;
  font-weight: 700;
  color: #111827;
}
.tl-som {
  font-size: 11px;
  font-weight: 700;
  background: #fef3c7;
  color: #92400e;
  padding: 1px 5px;
  border-radius: 5px;
}
.tl-vision {
  font-size: 10.5px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 99px;
  background: #f5f3ff;
  color: #6d28d9;
}
.tl-hitl {
  font-size: 10.5px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 99px;
}
.tl-hitl.ok {
  background: #ecfdf5;
  color: #047857;
}
.tl-hitl.no {
  background: #fef2f2;
  color: #b91c1c;
}
.tl-ms {
  margin-left: auto;
  font-size: 11px;
  color: #9ca3af;
}
.tl-thought {
  margin: 5px 0 0;
  font-size: 12.5px;
  color: #4b5563;
  line-height: 1.45;
}

.copilot-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 28px 14px;
  color: #6b7280;
  font-size: 12.5px;
  text-align: center;
}

.data-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  font-weight: 600;
  color: #4b5563;
}
.data-btns {
  display: flex;
  gap: 6px;
}
.btn-soft {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 9px;
  border-radius: 7px;
  border: 1px solid #d1d5db;
  background: #ffffff;
  color: #111827;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-soft.primary {
  background: #111827;
  border-color: #111827;
  color: #ffffff;
}
.clean-table-wrap {
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  overflow-x: auto;
}
.clean-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}
.clean-table th,
.clean-table td {
  padding: 8px 9px;
  border-bottom: 1px solid #f3f4f6;
  text-align: left;
}
.clean-table th {
  background: #f9fafb;
  font-weight: 600;
  color: #374151;
}

.log-item {
  display: flex;
  gap: 8px;
  font-size: 12px;
  padding: 6px 4px;
  border-bottom: 1px solid #f3f4f6;
}
.log-seq {
  font-family: ui-monospace, monospace;
  color: #9ca3af;
  font-size: 11px;
}
.log-title {
  font-weight: 600;
  color: #111827;
}
.log-sub {
  font-size: 11px;
  color: #6b7280;
}

/* Native Modal */
.eval-modal {
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 20px;
  max-width: 580px;
  width: 92vw;
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.2);
}
.eval-modal::backdrop {
  background: rgba(15, 23, 42, 0.45);
  backdrop-filter: blur(2px);
}
.modal-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}
.modal-head h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
}
.modal-head p {
  margin: 3px 0 0;
  font-size: 12.5px;
  color: #6b7280;
}
.modal-close {
  border: 1px solid #d1d5db;
  background: #ffffff;
  border-radius: 8px;
  padding: 5px 10px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.modal-loading {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 18px 0;
  font-size: 13px;
  color: #374151;
}
.eval-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 10px;
  margin-bottom: 12px;
  font-size: 13.5px;
}
.eval-banner.pass {
  background: #ecfdf5;
  color: #065f46;
}
.eval-banner.fail {
  background: #fef2f2;
  color: #991b1b;
}
.eval-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  margin-bottom: 8px;
}
.eval-tag {
  font-size: 10.5px;
  font-weight: 800;
  padding: 2px 7px;
  border-radius: 6px;
  flex-shrink: 0;
}
.eval-tag.ok {
  background: #d1fae5;
  color: #065f46;
}
.eval-tag.no {
  background: #fee2e2;
  color: #b91c1c;
}
.eval-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.eval-copy strong {
  font-size: 12.5px;
  color: #111827;
}
.eval-copy span {
  font-size: 11px;
  color: #6b7280;
  font-family: ui-monospace, monospace;
}

.spin {
  animation: spin 1s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 1080px) {
  .app-layout {
    grid-template-columns: 1fr;
    height: auto;
    overflow: auto;
  }
  .stage {
    height: auto;
    overflow: visible;
  }
  .mission-grid {
    grid-template-columns: 1fr;
  }
  .starter-grid {
    grid-template-columns: 1fr;
  }
}
</style>
