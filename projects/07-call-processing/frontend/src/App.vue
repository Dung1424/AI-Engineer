<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import AuthPanel from "./components/AuthPanel.vue";
import TranscriptPanel from "./components/TranscriptPanel.vue";
import NotesPanel from "./components/NotesPanel.vue";
import UploadDialog from "./components/UploadDialog.vue";
import { useCalls } from "./composables/useCalls";
import {
  api,
  audioUrl,
  csvExportUrl,
  exportUrl,
  formatTime,
} from "./services/api";
import type { AuthUser, CallRecord, UserRole } from "./types";

const {
  workspace,
  current,
  snapshot,
  selectedId,
  tab,
  busy,
  switching,
  error,
  notice,
  maskPii,
  editing,
  draftSegments,
  draftVersion,
  reviewNote,
  reviewStatus,
  reviewScore,
  reviewDirty,
  dirty,
  pendingJob,
  activeJob,
  transcript,
  report,
  locked,
  processBlocked,
  load,
  select,
  sample,
  upload,
  startJob,
  retryJob,
  startEdit,
  cancelEdit,
  saveEdit,
  saveReview,
  openSnapshot,
  returnCurrent,
  remove,
} = useCalls();

// Auth & Team modal state
const authReady = ref(false);
const user = ref<AuthUser | null>(null);
const teamOpen = ref(false);
const teamUsers = ref<AuthUser[]>([]);
const teamBusy = ref(false);
const teamError = ref("");
const newMember = ref({
  email: "",
  name: "",
  password: "",
  role: "reviewer" as UserRole,
});

// UI & QA priority filter state
const uploadOpen = ref(false),
  audio = ref<HTMLAudioElement>(),
  highlight = ref<number | null>(null),
  playback = ref(0);
const queueFilter = ref<
  "all" | "high_risk" | "negative" | "low_qa" | "pending"
>("all");
const callSearch = ref("");

const calls = computed(() => workspace.value?.calls ?? []);
const caps = computed(() => workspace.value?.capabilities);
const qaSummary = computed(() => workspace.value?.qa_summary);
const isReviewerRole = computed(
  () => user.value?.role === "admin" || user.value?.role === "reviewer",
);
const isAdminRole = computed(() => user.value?.role === "admin");

const filteredCalls = computed(() => {
  const q = callSearch.value.trim().toLowerCase();
  return calls.value.filter((item) => {
    if (queueFilter.value === "high_risk" && item.escalation_risk !== "high")
      return false;
    if (
      queueFilter.value === "negative" &&
      item.sentiment_label !== "negative" &&
      item.sentiment_label !== "frustrated"
    )
      return false;
    if (
      queueFilter.value === "low_qa" &&
      (item.qa_score === null ||
        item.qa_score === undefined ||
        item.qa_score >= 70)
    )
      return false;
    if (
      queueFilter.value === "pending" &&
      item.review_status !== "draft" &&
      item.review_status !== "needs_changes"
    )
      return false;
    if (!q) return true;
    return (
      item.title.toLowerCase().includes(q) ||
      (item.agent_name ?? "").toLowerCase().includes(q)
    );
  });
});

const roleLabels: Record<UserRole, string> = {
  admin: "Quản trị",
  reviewer: "QA Reviewer",
  agent: "Nhân viên",
};

const sourceLabels: Record<string, string> = {
  reference: "Tham chiếu · giọng máy",
  cloudflare_whisper: "Cloudflare Whisper v3",
  manual: "Đã hiệu chỉnh",
};

const jobLabels: Record<string, string> = {
  queued: "Đang chờ",
  running: "Đang xử lý",
  succeeded: "Hoàn tất",
  failed: "Chưa thành công",
  interrupted: "Bị gián đoạn",
};

const sampleButtonLabels: Record<string, string> = {
  vietnamese_escalation: "Khách bức xúc giao trễ (VI)",
  vietnamese: "Hỏi trạng thái đơn (VI)",
  english: "Theo dõi giao hàng (EN)",
};

const lastFailure = computed(() =>
  current.value?.jobs[0] &&
  ["failed", "interrupted"].includes(current.value.jobs[0].status)
    ? current.value.jobs[0]
    : null,
);

const rightTab = ref<"qa" | "history">("qa");

function sentimentShort(call: CallRecord): { label: string; cls: string } | null {
  const s = call.sentiment_label;
  if (!s) return null;
  if (s === "positive") return { label: "Tích cực", cls: "pos" };
  if (s === "neutral") return { label: "Trung tính", cls: "neu" };
  if (s === "negative") return { label: "Tiêu cực", cls: "neg" };
  return { label: "Bức xúc", cls: "frust" };
}

function scoreTone(score: number | null | undefined): string {
  if (score === null || score === undefined) return "neu";
  if (score >= 85) return "pos";
  if (score >= 70) return "warn";
  return "frust";
}

function showLibrary() {
  document
    .querySelector("#call-library")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}

function focusContent() {
  if (window.matchMedia("(max-width: 960px)").matches)
    document
      .querySelector("#call-content")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function chooseCall(id: string) {
  if (await select(id)) {
    rightTab.value = "qa";
    focusContent();
  }
}

async function chooseSample(id: string) {
  if (await sample(id)) {
    rightTab.value = "qa";
    focusContent();
  }
}

function openUpload() {
  if (dirty.value) {
    error.value = "Lưu hoặc hủy phần đang sửa trước khi thêm bản ghi khác.";
    return;
  }
  error.value = "";
  uploadOpen.value = true;
}

function updateSegment(id: number, text: string) {
  const segment = draftSegments.value.find((item) => item.id === id);
  if (segment) segment.text = text;
}

function updateSpeaker(id: number, speaker: "agent" | "customer" | "unknown") {
  const segment = draftSegments.value.find((item) => item.id === id);
  if (segment) segment.speaker = speaker;
}

async function seek(id: number) {
  const segment = transcript.value?.segments.find((item) => item.id === id);
  if (!segment) return;
  highlight.value = id;
  await nextTick();
  try {
    if (audio.value) {
      audio.value.currentTime = segment.start;
      await audio.value.play();
    }
  } catch {
    notice.value =
      "Đã định vị đoạn nguồn. Bấm phát trên trình nghe nếu trình duyệt chặn tự phát.";
  }
  document
    .querySelector(`#segment-${id}`)
    ?.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function initAuth() {
  try {
    const me = await api.authMe();
    user.value = me.user;
    if (me.user) {
      await load();
    }
  } catch {
    user.value = null;
  } finally {
    authReady.value = true;
  }
}

async function onAuthenticated(authed: AuthUser) {
  user.value = authed;
  await load();
}

async function logout() {
  try {
    await api.logout();
  } finally {
    user.value = null;
    workspace.value = null;
    current.value = null;
    selectedId.value = null;
  }
}

async function openTeamModal() {
  teamOpen.value = true;
  teamError.value = "";
  teamBusy.value = true;
  try {
    const res = await api.listUsers();
    teamUsers.value = res.items;
  } catch (caught) {
    teamError.value =
      caught instanceof Error ? caught.message : "Chưa tải được danh sách.";
  } finally {
    teamBusy.value = false;
  }
}

async function addTeamMember() {
  teamBusy.value = true;
  teamError.value = "";
  try {
    await api.createUser({
      email: newMember.value.email.trim(),
      name: newMember.value.name.trim(),
      password: newMember.value.password,
      role: newMember.value.role,
    });
    newMember.value = { email: "", name: "", password: "", role: "reviewer" };
    const res = await api.listUsers();
    teamUsers.value = res.items;
  } catch (caught) {
    teamError.value =
      caught instanceof Error ? caught.message : "Chưa tạo được tài khoản.";
  } finally {
    teamBusy.value = false;
  }
}

watch(selectedId, () => {
  highlight.value = null;
  playback.value = 0;
});
watch(
  () => transcript.value?.version,
  () => {
    highlight.value = null;
  },
);
watch(tab, (val) => {
  if (val === "history") rightTab.value = "history";
  else if (val === "notes") rightTab.value = "qa";
});

onMounted(initAuth);
</script>

<template>
  <div v-if="!authReady" class="auth-screen">
    <div class="loading-banner"><span class="spinner" />Đang khởi tạo Mây Notes…</div>
  </div>

  <AuthPanel v-else-if="!user" @authenticated="onAuthenticated" />

  <template v-else>
    <header class="topbar qa-topbar">
      <a class="brand" href="/">
        <span class="brand-mark"><AppIcon name="audio" :size="24" /></span>
        <span>
          Mây<span class="brand-light">Notes</span>
          <small>CALL QA &amp; SENTIMENT WORKSTATION</small>
        </span>
      </a>

      <div class="topbar-right">
        <button class="mobile-library-button" @click="showLibrary">
          <AppIcon name="file" :size="16" />Hàng đợi ({{ calls.length }})
        </button>

        <details class="ai-status-menu">
          <summary
            class="engine-pill"
            :class="{ ready: caps?.cloudflare?.ready }"
          >
            <i />
            <span>{{
              caps?.cloudflare?.ready
                ? "Cloudflare AI sẵn sàng"
                : "Chưa bật Cloudflare AI"
            }}</span>
            <AppIcon name="down" :size="13" />
          </summary>
          <div class="ai-status-popover">
            <p class="eyebrow">TRẠNG THÁI AI &amp; MODEL ĐANG DÙNG</p>
            <div class="capability-list compact model-status-list">
              <div class="model-status-row">
                <span class="status-dot" :class="{ ready: caps?.cloudflare?.ready }" />
                <div class="model-status-info">
                  <strong>Chép lời (ASR)</strong>
                  <code :title="caps?.cloudflare?.asr_model">{{
                    caps?.cloudflare?.asr_model || "Chưa cấu hình"
                  }}</code>
                </div>
                <span class="model-state" :class="{ ready: caps?.cloudflare?.ready }">{{
                  caps?.cloudflare?.ready ? "Sẵn sàng" : "Chưa bật"
                }}</span>
              </div>
              <div class="model-status-row">
                <span class="status-dot" :class="{ ready: caps?.cloudflare?.ready }" />
                <div class="model-status-info">
                  <strong>Phân tích QA (LLM)</strong>
                  <code :title="caps?.cloudflare?.llm_model">{{
                    caps?.cloudflare?.llm_model || "Chưa cấu hình"
                  }}</code>
                </div>
                <span class="model-state" :class="{ ready: caps?.cloudflare?.ready }">{{
                  caps?.cloudflare?.ready ? "Sẵn sàng" : "Chưa bật"
                }}</span>
              </div>
              <div class="model-status-row">
                <span class="status-dot" :class="{ ready: caps?.ffmpeg }" />
                <div class="model-status-info">
                  <strong>Chuẩn hóa audio</strong>
                  <code>FFmpeg 16 kHz mono</code>
                </div>
                <span class="model-state" :class="{ ready: caps?.ffmpeg }">{{
                  caps?.ffmpeg ? "Sẵn sàng" : "Thiếu"
                }}</span>
              </div>
            </div>
          </div>
        </details>

        <button
          v-if="isAdminRole"
          class="button subtle-btn"
          @click="openTeamModal"
        >
          <AppIcon name="users" :size="15" />Đội ngũ
        </button>

        <span class="user-chip">
          <AppIcon name="user" :size="14" />
          <strong>{{ user.name }}</strong>
          <em>{{ roleLabels[user.role] }}</em>
        </span>

        <button class="button subtle-btn" @click="logout">Đăng xuất</button>
        <a href="/api/docs" target="_blank" rel="noopener" class="api-link">
          API<AppIcon name="external" :size="13" />
        </a>
      </div>
    </header>

    <div class="qa-shell">
      <!-- COLUMN 1: QA QUEUE SIDEBAR -->
      <aside id="call-library" class="call-library qa-sidebar">
        <div class="library-heading">
          <div>
            <p class="eyebrow">HÀNG ĐỢI KIỂM SOÁT CHẤT LƯỢNG</p>
            <h2>
              Cuộc gọi <span>{{ calls.length }}</span>
            </h2>
          </div>
          <div class="inline-actions">
            <a
              v-if="calls.length"
              :href="csvExportUrl(maskPii)"
              class="icon-button"
              title="Xuất bảng điểm QA (CSV)"
              aria-label="Xuất bảng điểm QA (CSV)"
              download
            >
              <AppIcon name="download" :size="16" />
            </a>
            <button
              class="icon-button"
              :disabled="!!busy"
              aria-label="Tải lại kho cuộc gọi"
              @click="load"
            >
              <AppIcon name="refresh" :size="16" />
            </button>
          </div>
        </div>

        <!-- COMPACT QA KPI STRIP -->
        <div v-if="qaSummary" class="kpi-grid">
          <div class="kpi-tile">
            <small>Điểm QA TB</small>
            <strong>{{
              qaSummary.avg_qa_score !== null ? `${qaSummary.avg_qa_score}` : "—"
            }}</strong>
          </div>
          <div class="kpi-tile warn">
            <small>Rủi ro cao</small>
            <strong>{{ qaSummary.high_risk_calls }}</strong>
          </div>
          <div class="kpi-tile">
            <small>Chờ duyệt</small>
            <strong>{{ qaSummary.pending_review_calls }}</strong>
          </div>
          <div class="kpi-tile good">
            <small>Đã duyệt</small>
            <strong>{{ qaSummary.reviewed_calls }}</strong>
          </div>
        </div>

        <button
          class="button primary upload-button"
          :disabled="!!busy || !!pendingJob"
          @click="openUpload"
        >
          <AppIcon name="plus" :size="17" />Tải file / Ghi âm Micro
        </button>

        <!-- SEARCH + QA PRIORITY FILTERS -->
        <div class="queue-controls">
          <div class="queue-search">
            <AppIcon name="search" :size="14" />
            <input
              v-model="callSearch"
              type="search"
              placeholder="Tìm tiêu đề, nhân viên…"
              aria-label="Tìm cuộc gọi"
            />
          </div>
          <div class="filter-pills">
            <button
              type="button"
              :class="{ active: queueFilter === 'all' }"
              @click="queueFilter = 'all'"
            >
              Tất cả
            </button>
            <button
              type="button"
              :class="{ active: queueFilter === 'high_risk' }"
              @click="queueFilter = 'high_risk'"
            >
              Rủi ro cao
            </button>
            <button
              type="button"
              :class="{ active: queueFilter === 'negative' }"
              @click="queueFilter = 'negative'"
            >
              Cảm xúc xấu
            </button>
            <button
              type="button"
              :class="{ active: queueFilter === 'low_qa' }"
              @click="queueFilter = 'low_qa'"
            >
              QA &lt; 70
            </button>
            <button
              type="button"
              :class="{ active: queueFilter === 'pending' }"
              @click="queueFilter = 'pending'"
            >
              Chờ duyệt
            </button>
          </div>
        </div>

        <div class="call-list">
          <button
            v-for="call in filteredCalls"
            :key="call.id"
            class="call-row qa-call-row"
            :class="{ active: selectedId === call.id }"
            :disabled="!!busy || !!pendingJob"
            @click="chooseCall(call.id)"
          >
            <div class="qa-row-top">
              <strong class="qa-row-title">{{ call.title }}</strong>
              <span
                v-if="call.qa_score !== null && call.qa_score !== undefined"
                class="mini-score"
                :class="scoreTone(call.qa_score)"
              >
                {{ call.qa_score }}đ
              </span>
            </div>
            <div class="qa-row-meta">
              <span v-if="call.agent_name">{{ call.agent_name }} · </span>
              <span>{{ formatTime(call.duration_ms / 1000) }}</span>
              <span
                v-if="sentimentShort(call)"
                class="mini-dot"
                :class="sentimentShort(call)!.cls"
              >
                · {{ sentimentShort(call)!.label }}
              </span>
              <span v-if="call.escalation_risk === 'high'" class="mini-risk">
                · Nguy cơ cao
              </span>
            </div>
          </button>

          <div v-if="!filteredCalls.length" class="library-empty">
            <AppIcon name="audio" :size="26" />
            <p>{{ calls.length ? "Không có cuộc gọi khớp bộ lọc" : "Kho cuộc gọi đang trống" }}</p>
            <span>{{
              calls.length
                ? "Thử chọn lại bộ lọc Tất cả."
                : "Tải file audio, ghi âm micro hoặc nạp mẫu bên dưới."
            }}</span>
          </div>
        </div>

        <!-- SAMPLES -->
        <div class="sample-box">
          <h3>Cuộc gọi mẫu kiểm thử</h3>
          <p>Audio tổng hợp có sẵn lời tham chiếu để thử nhanh toàn bộ quy trình QA.</p>
          <button
            v-for="item in workspace?.samples ?? []"
            :key="item.id"
            :disabled="!!busy || !!pendingJob"
            @click="chooseSample(item.id)"
          >
            {{ sampleButtonLabels[item.id] ?? item.title }}
            <AppIcon name="right" :size="14" />
          </button>
        </div>
      </aside>

      <!-- MAIN WORKSPACE (COLUMNS 2 & 3) -->
      <main id="call-content" class="qa-main" :class="{ 'is-switching': switching }">
        <div v-if="error && !uploadOpen" class="alert error" role="alert">
          <AppIcon name="info" :size="16" /><span>{{ error }}</span>
          <button :disabled="!!busy" @click="load">Tải lại</button>
        </div>
        <div v-if="pendingJob" class="alert warning">
          <AppIcon name="clock" :size="16" />
          <span>Chưa rõ tác vụ đã vào hàng đợi hay chưa. Gửi lại cùng mã để tránh chạy trùng.</span>
          <button :disabled="!!busy" @click="retryJob">Thử lại</button>
        </div>
        <div v-if="notice" class="notice" role="status">
          <AppIcon name="check" :size="15" />{{ notice }}
        </div>
        <div v-if="busy" class="loading-banner" role="status">
          <span class="spinner" />{{ busy }}
        </div>

        <template v-if="current">
          <!-- COMPACT CALL HEADER + INLINE AUDIO BAR -->
          <section class="record-header qa-header">
            <div class="qa-header-top">
              <div class="qa-header-title">
                <h2 :title="current.title">{{ current.title }}</h2>
                <span class="qa-header-meta">
                  <template v-if="current.agent_name">NV: {{ current.agent_name }} · </template>
                  {{ formatTime(current.duration_ms / 1000) }} ·
                  {{ new Date(current.created_at).toLocaleDateString("vi-VN") }}
                </span>
              </div>
              <div class="inline-actions qa-header-actions">
                <button
                  type="button"
                  class="button btn-compact pii-toggle"
                  :class="{ active: maskPii }"
                  @click="maskPii = !maskPii"
                >
                  <AppIcon name="hide" :size="14" />
                  {{ maskPii ? "Đang che PII" : "Che PII" }}
                </button>
                <button
                  class="button btn-compact"
                  :disabled="processBlocked || !caps?.cloudflare?.ready"
                  title="Chép lời lại bằng Cloudflare Whisper v3 rồi tự phân tích QA"
                  @click="startJob('transcribe')"
                >
                  <AppIcon name="refresh" :size="14" />Chép lại
                </button>
                <button
                  class="button primary btn-compact"
                  :disabled="
                    processBlocked ||
                    !caps?.cloudflare?.ready ||
                    !current.transcript?.segments.length
                  "
                  @click="startJob('summarize')"
                >
                  <AppIcon name="spark" :size="14" />Phân tích lại
                </button>
                <button
                  v-if="isReviewerRole"
                  class="icon-button danger btn-compact-icon"
                  :disabled="locked || editing || dirty"
                  aria-label="Xóa cuộc gọi"
                  title="Xóa cuộc gọi"
                  @click="remove"
                >
                  <AppIcon name="trash" :size="15" />
                </button>
              </div>
            </div>

            <div class="qa-audio-bar">
              <AppIcon name="headphones" :size="15" class="qa-audio-icon" />
              <audio
                ref="audio"
                :key="current.id"
                :src="audioUrl(current.id)"
                controls
                preload="metadata"
                @timeupdate="playback = audio?.currentTime ?? 0"
              />
              <span class="player-time">
                {{ formatTime(playback) }} /
                {{ formatTime(current.duration_ms / 1000) }}
              </span>
            </div>
          </section>

          <div v-if="activeJob" class="job-banner" role="status">
            <span class="spinner" />
            <div>
              <strong>{{
                activeJob.status === "queued"
                  ? "Đang chờ xử lý"
                  : activeJob.kind === "transcribe"
                    ? "Đang chép lời bằng Cloudflare Whisper v3…"
                    : "Đang chấm điểm QA & phân tích cảm xúc…"
              }}</strong>
              <p>Bạn vẫn có thể nghe lại audio và đọc dữ liệu đã lưu trong lúc chờ.</p>
            </div>
          </div>

          <div v-if="lastFailure" class="alert warning">
            <AppIcon name="info" :size="16" />
            <span>{{ lastFailure.error_message }} Dữ liệu cũ vẫn được giữ an toàn.</span>
          </div>

          <div v-if="snapshot" class="historical-banner">
            <AppIcon name="clock" :size="16" />
            <span>Đang xem phiên bản lịch sử v{{ snapshot.transcript.version }}. Thao tác chỉnh sửa tạm khóa.</span>
            <button @click="returnCurrent">Về bản hiện hành</button>
          </div>

          <!-- 2-PANE WORKSTATION SPLIT: TRANSCRIPT (LEFT) + QA & NOTES / HISTORY (RIGHT) -->
          <div class="workstation-split">
            <div class="pane-card">
              <TranscriptPanel
                :transcript="transcript"
                :speaker-map="report?.content.speaker_labels"
                :editing="editing"
                :draft="draftSegments"
                :draft-version="draftVersion"
                :disabled="!!busy || !!activeJob || !!pendingJob"
                :can-edit="!locked && !reviewDirty"
                :highlight="highlight"
                :playback-time="playback"
                :mask-pii="maskPii"
                @edit="startEdit"
                @cancel="cancelEdit"
                @save="saveEdit"
                @seek="seek"
                @change="updateSegment"
                @change-speaker="updateSpeaker"
              />
            </div>

            <div class="pane-card">
              <div class="pane-top-switch">
                <button
                  type="button"
                  :class="{ active: rightTab === 'qa' }"
                  @click="rightTab = 'qa'"
                >
                  <AppIcon name="spark" :size="15" />QA, Cảm xúc &amp; Tóm tắt
                </button>
                <button
                  type="button"
                  :class="{ active: rightTab === 'history' }"
                  @click="rightTab = 'history'"
                >
                  <AppIcon name="clock" :size="15" />Lịch sử &amp; Audit ({{
                    (current.review_events?.length ?? 0) + current.versions.length
                  }})
                </button>
                <span v-if="dirty" class="unsaved-label">Chưa lưu</span>
              </div>

              <NotesPanel
                v-if="rightTab === 'qa'"
                :report="report"
                :historical="!!snapshot"
                :disabled="locked || editing"
                :review-note="reviewNote"
                :review-status="reviewStatus"
                :review-score="reviewScore"
                :can-review="!locked && !editing && isReviewerRole"
                :is-reviewer-role="isReviewerRole"
                :export-link="
                  report ? exportUrl(current.id, report.id, 'json', maskPii) : ''
                "
                :markdown-export-link="
                  report
                    ? exportUrl(current.id, report.id, 'markdown', maskPii)
                    : ''
                "
                :mask-pii="maskPii"
                @update:review-note="reviewNote = $event"
                @update:review-status="reviewStatus = $event"
                @update:review-score="reviewScore = $event"
                @review="saveReview"
                @seek="seek"
              />

              <section v-else class="history-panel">
                <div class="panel-heading">
                  <div>
                    <p class="eyebrow">TRUY VẾT PHIÊN BẢN &amp; AUDIT TRAIL</p>
                    <h2>Lịch sử đối chiếu</h2>
                  </div>
                  <span class="muted small">Rev {{ current.revision }}</span>
                </div>

                <h3>Nhật ký phê duyệt QA</h3>
                <div v-if="!current.review_events?.length" class="empty-note">
                  Chưa có lượt phê duyệt QA nào.
                </div>
                <div
                  v-for="ev in current.review_events ?? []"
                  :key="ev.id"
                  class="history-row"
                >
                  <span class="history-symbol"><AppIcon name="shield" :size="16" /></span>
                  <div>
                    <strong>
                      {{ ev.actor_email }} ({{ roleLabels[ev.actor_role] }})
                      <span v-if="ev.final_qa_score !== null">
                        · Chốt {{ ev.final_qa_score }}/100
                      </span>
                    </strong>
                    <p>{{ ev.note }}</p>
                    <p class="muted small">
                      {{ ev.status === "reviewed" ? "Đã duyệt QA" : "Cần cải thiện" }} ·
                      {{ new Date(ev.created_at).toLocaleString("vi-VN") }}
                    </p>
                  </div>
                </div>

                <h3>Phiên bản bản chép</h3>
                <div v-if="!current.versions.length" class="empty-note">
                  Chưa có bản chép.
                </div>
                <div
                  v-for="version in current.versions"
                  :key="version.version"
                  class="history-row"
                >
                  <span class="history-symbol"><AppIcon name="file" :size="16" /></span>
                  <div>
                    <strong>Bản chép v{{ version.version }}</strong>
                    <p>
                      {{ sourceLabels[version.source] ?? version.source }} ·
                      {{ new Date(version.created_at).toLocaleString("vi-VN") }}
                    </p>
                  </div>
                  <button
                    class="text-button"
                    :disabled="!!busy"
                    @click="openSnapshot(version.version)"
                  >
                    Mở nguồn<AppIcon name="right" :size="14" />
                  </button>
                </div>

                <h3>Báo cáo QA đã tạo</h3>
                <div v-if="!current.reports.length" class="empty-note">
                  Chưa có báo cáo.
                </div>
                <div
                  v-for="item in current.reports"
                  :key="item.id"
                  class="history-row"
                >
                  <span class="history-symbol"><AppIcon name="book" :size="16" /></span>
                  <div>
                    <strong>
                      {{ item.provider }} · nguồn v{{ item.transcript_version }}
                      <span v-if="item.qa_score !== null && item.qa_score !== undefined">
                        · {{ item.final_qa_score ?? item.qa_score }}/100
                      </span>
                    </strong>
                    <p>{{ new Date(item.created_at).toLocaleString("vi-VN") }}</p>
                  </div>
                  <button
                    class="text-button"
                    :disabled="!!busy"
                    @click="openSnapshot(undefined, item.id)"
                  >
                    Mở cùng nguồn<AppIcon name="right" :size="14" />
                  </button>
                </div>

                <details class="tech-details">
                  <summary>Nhật ký tác vụ kỹ thuật ({{ current.jobs.length }})</summary>
                  <div
                    v-for="job in current.jobs"
                    :key="job.id"
                    class="history-row job-row"
                  >
                    <div>
                      <strong>{{ job.kind }} · {{ job.provider }}</strong>
                      <p>
                        {{ new Date(job.created_at).toLocaleString("vi-VN") }}
                        {{ job.duration_ms ? ` · ${(job.duration_ms / 1000).toFixed(1)}s` : "" }}
                      </p>
                      <p v-if="job.error_message" class="job-error">
                        {{ job.error_message }}
                      </p>
                    </div>
                    <span class="job-status" :class="job.status">
                      {{ jobLabels[job.status] ?? job.status }}
                    </span>
                  </div>
                </details>
              </section>
            </div>
          </div>
        </template>

        <section v-else class="welcome-panel">
          <p class="eyebrow">CALL CENTER INTELLIGENCE &amp; GROUNDED QA</p>
          <h2>Từ cuộc gọi thực tế<br />đến điểm QA &amp; cảm xúc có căn cứ.</h2>
          <p>
            Tải file audio hoặc ghi âm trực tiếp bằng micro: hệ thống tự chép lời, chấm điểm nhân viên 5 tiêu chí và theo dõi diễn biến cảm xúc khách hàng, không cần chọn engine.
          </p>
          <div class="inline-actions" style="justify-content: center; margin-top: 18px">
            <button class="button primary" :disabled="!!busy" @click="openUpload">
              <AppIcon name="upload" :size="16" />Tải file / Ghi âm
            </button>
            <button
              class="button"
              :disabled="!!busy"
              @click="chooseSample('vietnamese_escalation')"
            >
              Thử ngay mẫu khách bức xúc
            </button>
          </div>
        </section>
      </main>
    </div>

    <UploadDialog
      :open="uploadOpen"
      :busy="!!busy"
      :error="error"
      :upload="upload"
      @close="
        uploadOpen = false;
        error = '';
      "
    />

    <!-- ADMIN TEAM RBAC MODAL -->
    <div v-if="teamOpen" class="modal-backdrop" @click.self="teamOpen = false">
      <div class="team-modal" role="dialog" aria-labelledby="team-title">
        <header class="panel-heading">
          <div>
            <p class="eyebrow">QUẢN TRỊ PHÂN QUYỀN WORKSPACE</p>
            <h2 id="team-title">Đội ngũ QA &amp; Nhân viên</h2>
          </div>
          <button class="icon-button" @click="teamOpen = false">
            <AppIcon name="close" :size="16" />
          </button>
        </header>

        <div v-if="teamError" class="alert error">{{ teamError }}</div>

        <form class="team-form" @submit.prevent="addTeamMember">
          <input
            v-model="newMember.name"
            type="text"
            required
            placeholder="Họ tên"
            :disabled="teamBusy"
          />
          <input
            v-model="newMember.email"
            type="email"
            required
            placeholder="Email"
            :disabled="teamBusy"
          />
          <input
            v-model="newMember.password"
            type="password"
            required
            minlength="8"
            placeholder="Mật khẩu (>=8 ký tự)"
            :disabled="teamBusy"
          />
          <select v-model="newMember.role" :disabled="teamBusy">
            <option value="reviewer">QA Reviewer</option>
            <option value="agent">Nhân viên</option>
            <option value="admin">Admin</option>
          </select>
          <button type="submit" class="button primary" :disabled="teamBusy">
            Thêm thành viên
          </button>
        </form>

        <div class="team-list">
          <div v-for="member in teamUsers" :key="member.id" class="team-row">
            <div>
              <strong>{{ member.name }}</strong>
              <p class="muted small">{{ member.email }}</p>
            </div>
            <span class="role-pill">{{ roleLabels[member.role] }}</span>
          </div>
        </div>
      </div>
    </div>
  </template>
</template>
