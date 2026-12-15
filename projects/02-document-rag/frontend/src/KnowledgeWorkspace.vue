<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import LibrarySidebar from "./components/LibrarySidebar.vue";
import UploadDialog from "./components/UploadDialog.vue";
import IndexPanel from "./components/IndexPanel.vue";
import AnswerPanel from "./components/AnswerPanel.vue";
import DocumentReader from "./components/DocumentReader.vue";
import { useLibrary } from "./composables/useLibrary";
import { useQuestions } from "./composables/useQuestions";
import { api } from "./services/api";
import type { Evidence, User } from "./types";
defineProps<{ user: User }>();
defineEmits<{ logout: [] }>();
const replaceId = ref<string | null>(null);
const library = useLibrary(),
  questions = useQuestions();
const {
  documents,
  selectedIds,
  workspace,
  system,
  mutating,
  indexing,
  error,
  notice,
  ready,
} = library;
const {
  history,
  total: historyTotal,
  result,
  activeId,
  active,
  asking,
  loading: loadingQuestion,
  error: questionError,
  pendingQuestion,
  lastRequest,
} = questions;
const draft = ref(""),
  topK = ref(3),
  minScore = ref(0.18);
const uploadOpen = ref(false),
  sidebarOpen = ref(false),
  indexOpen = ref(false),
  settingsOpen = ref(false);
const documentId = ref<string | null>(null),
  source = ref<Evidence | null>(null),
  textarea = ref<HTMLTextAreaElement>(),
  content = ref<HTMLElement>();
const waitingSeconds = ref(0);
let waitingTimer: number | undefined;
watch(asking, (value) => {
  if (waitingTimer !== undefined) window.clearInterval(waitingTimer);
  waitingSeconds.value = 0;
  if (value)
    waitingTimer = window.setInterval(() => {
      waitingSeconds.value += 1;
    }, 1000);
});
onUnmounted(() => {
  if (waitingTimer !== undefined) window.clearInterval(waitingTimer);
});
const disabled = computed(
  () =>
    !ready.value ||
    selectedIds.value.length === 0 ||
    asking.value ||
    indexing.value ||
    mutating.value,
);
onMounted(async () => {
  await library.initialize();
  await questions.refresh().catch(() => {});
});
watch(
  () => [result.value?.id, questionError.value],
  async () => {
    await nextTick();
    content.value?.scrollTo({ top: 0, behavior: "smooth" });
  },
);
function openUpload() {
  replaceId.value = null;
  error.value = "";
  uploadOpen.value = true;
  sidebarOpen.value = false;
}
function replaceDocument(id: string) {
  openUpload();
  replaceId.value = id;
}
async function upload(files: File[]) {
  if (!replaceId.value) {
    if (await library.upload(files)) uploadOpen.value = false;
    return;
  }
  if (files.length !== 1) {
    error.value = "Chọn đúng một file để tạo phiên bản mới.";
    return;
  }
  mutating.value = true;
  try {
    const response = await api.replace(replaceId.value, files[0]!);
    uploadOpen.value = false;
    notice.value = response.duplicate
      ? "Nội dung chưa thay đổi."
      : "Đã lưu phiên bản mới. Cập nhật chỉ mục để hỏi.";
    await library.refresh();
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa cập nhật được.";
  } finally {
    mutating.value = false;
  }
}
async function ask(value = draft.value) {
  const question = value.trim();
  if (question.length < 3 || question.length > 2000 || disabled.value) return;
  draft.value = "";
  await questions.ask({
    question,
    top_k: Number(topK.value),
    min_score: Number(minScore.value),
    document_ids:
      selectedIds.value.length === documents.value.length
        ? []
        : [...selectedIds.value],
    request_id: crypto.randomUUID(),
  });
  await library.refresh().catch(() => {});
}
function keydown(event: KeyboardEvent) {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    void ask();
  }
}
function read(id: string) {
  source.value = null;
  documentId.value = id;
  sidebarOpen.value = false;
}
function viewSource(value: Evidence) {
  source.value = value;
  documentId.value = value.document_id;
}
async function removeDocument(id: string) {
  if (
    !window.confirm(
      "Xóa mọi phiên bản của tài liệu cùng các lượt hỏi đã truy xuất chúng? Chỉ mục sẽ cần cập nhật lại.",
    )
  )
    return;
  if (await library.remove(id)) {
    questions.clear();
    documentId.value = null;
    source.value = null;
    await questions.refresh().catch(() => {});
  }
}
async function selectQuestion(id: string) {
  sidebarOpen.value = false;
  await questions.select(id);
}
async function removeQuestion() {
  if (activeId.value && window.confirm("Xóa lượt hỏi này khỏi lịch sử local?"))
    await questions.remove(activeId.value);
}
async function loadMore() {
  try {
    await questions.refresh(true);
  } catch {
    questionError.value = "Chưa tải được lịch sử.";
  }
}
async function retry() {
  if (!disabled.value) {
    await questions.retry();
    await library.refresh().catch(() => {});
  }
}
</script>
<template>
  <div class="knowledge-workspace">
    <div
      v-if="sidebarOpen"
      class="sidebar-scrim"
      @click="sidebarOpen = false"
    ></div>
    <LibrarySidebar
      :documents="documents"
      :selected-ids="selectedIds"
      :history="history"
      :history-total="historyTotal"
      :active-question-id="activeId"
      :busy="mutating || indexing"
      :open="sidebarOpen"
      @upload="openUpload"
      @toggle="library.toggle"
      @all="library.selectAll"
      @read="read"
      @replace="replaceDocument"
      @remove="removeDocument"
      @question="selectQuestion"
      @more="loadMore"
      @new-question="questions.clear"
    />
    <main class="knowledge-main">
      <header class="workspace-header">
        <div>
          <button
            class="icon-button menu-button"
            aria-label="Mở kho tài liệu"
            @click="sidebarOpen = true"
          >
            <AppIcon name="menu" /></button
          ><span class="breadcrumb"
            >Không gian làm việc<span>/</span
            ><strong>Hỏi đáp tài liệu</strong></span
          >
        </div>
        <div>
          <button
            class="icon-button index-toggle"
            aria-label="Mở bảng chỉ mục"
            @click="indexOpen = true"
          >
            <AppIcon name="layers" /></button
          ><span class="account-name">{{ user.name }}</span
          ><span class="workspace-avatar">{{
            user.name.slice(0, 1).toUpperCase()
          }}</span>
          <button class="logout-button" @click="$emit('logout')">
            Đăng xuất
          </button>
        </div>
      </header>
      <section class="workspace-heading">
        <div>
          <span class="eyebrow">MÂY KNOWLEDGE</span>
          <h1>
            Đặt câu hỏi.<br class="mobile-break" />
            Tìm câu trả lời có nguồn.
          </h1>
          <p>Biến tài liệu của bạn thành thông tin có thể đối chiếu.</p>
        </div>
        <button
          class="subtle-button"
          @click="
            questions.clear();
            draft = '';
          "
        >
          <AppIcon name="plus" :size="15" />Câu hỏi mới
        </button>
      </section>
      <div v-if="error && !uploadOpen" class="notice error" role="alert">
        <AppIcon name="info" :size="17" /><span>{{ error }}</span
        ><button class="icon-button" aria-label="Ẩn lỗi" @click="error = ''">
          <AppIcon name="close" :size="15" />
        </button>
      </div>
      <div v-if="notice" class="notice success" role="status">
        <AppIcon name="check" :size="16" /><span>{{ notice }}</span
        ><button
          class="icon-button"
          aria-label="Ẩn thông báo"
          @click="notice = ''"
        >
          <AppIcon name="close" :size="15" />
        </button>
      </div>
      <div class="corpus-bar">
        <div>
          <span class="status-dot" :class="{ ready }"></span
          ><strong>{{
            ready
              ? "Kho đã sẵn sàng"
              : workspace?.index?.state === "stale"
                ? "Tài liệu đã thay đổi"
                : "Chuẩn bị kho tài liệu"
          }}</strong
          ><span>{{
            documents.length
              ? `${selectedIds.length}/${documents.length} tài liệu được chọn`
              : "Chưa có tài liệu"
          }}</span>
        </div>
        <span v-if="workspace?.index" class="revision-label"
          >rev. {{ workspace.corpus_revision }}</span
        >
      </div>
      <section
        ref="content"
        class="content-scroll"
        aria-label="Kết quả hỏi đáp"
        aria-live="polite"
      >
        <div v-if="asking && !result" class="query-loading">
          <span class="loading-symbol"><AppIcon name="spark" :size="25" /></span
          ><span class="eyebrow">ĐANG XỬ LÝ CÂU HỎI</span>
          <h2>{{ pendingQuestion }}</h2>
          <p>Đang đọc các đoạn liên quan và viết câu trả lời có nguồn…</p>
          <span class="waiting-time" aria-live="off"
            >Đã chờ {{ waitingSeconds }} giây</span
          >
          <p v-if="waitingSeconds >= 10" class="waiting-hint">
            Lượt xử lý chưa hoàn tất. Bạn có thể chờ kết quả, không cần gửi lại.
          </p>
          <div class="loading-line"></div>
        </div>
        <div v-else-if="loadingQuestion" class="simple-loading">
          <span class="spinner"></span>Đang mở lượt hỏi…
        </div>
        <template v-else-if="result"
          ><AnswerPanel
            :result="result"
            :outdated="Boolean(active?.outdated)"
            @source="viewSource"
            @remove="removeQuestion"
        /></template>
        <div v-else-if="questionError" class="question-failure">
          <span class="failure-symbol"><AppIcon name="info" :size="28" /></span
          ><span class="eyebrow">LƯỢT HỎI CHƯA HOÀN TẤT</span>
          <h2>{{ pendingQuestion }}</h2>
          <p role="alert">{{ questionError }}</p>
          <div>
            <button
              v-if="lastRequest"
              class="primary-button"
              :disabled="disabled"
              @click="retry"
            >
              <AppIcon name="refresh" :size="16" />Thử lại cùng yêu cầu</button
            ><button class="subtle-button" @click="questions.clear()">
              Đặt câu hỏi mới
            </button>
          </div>
        </div>
        <div v-else class="empty-workspace">
          <div class="knowledge-symbol">
            <AppIcon name="book" :size="33" /><span
              ><AppIcon name="spark" :size="15"
            /></span>
          </div>
          <span class="eyebrow">MỖI CÂU TRẢ LỜI, MỘT NGUỒN TIN CẬY</span>
          <h2>Kho tri thức nhỏ.<br />Khả năng khám phá lớn.</h2>
          <p>
            Thêm tài liệu, lập chỉ mục và đặt câu hỏi.<br />Mây giúp bạn tìm lại
            thông tin cùng đoạn văn bản gốc.
          </p>
          <div v-if="!documents.length" class="empty-actions">
            <button class="primary-button" @click="openUpload">
              <AppIcon name="upload" :size="17" />Tải tài liệu lên
            </button>
          </div>
          <div v-else-if="!ready" class="next-step">
            <AppIcon name="layers" :size="23" />
            <div>
              <strong>{{
                workspace?.index
                  ? "Cập nhật chỉ mục để tiếp tục"
                  : "Tài liệu đã sẵn sàng để lập chỉ mục"
              }}</strong>
              <p>
                Tạo biểu diễn cho {{ workspace?.chunk_count }} đoạn trước khi
                truy vấn.
              </p>
            </div>
            <button
              class="primary-button"
              :disabled="indexing"
              @click="library.build()"
            >
              {{ indexing ? "Đang lập…" : "Lập chỉ mục" }}
            </button>
          </div>
          <div v-else class="ready-prompt">
            <span class="ready-dot"></span>Kho đã sẵn sàng. Nhập câu hỏi bên
            dưới để bắt đầu.
          </div>
          <div class="empty-footnote">
            <span
              ><AppIcon name="file" :size="14" />TXT, Markdown, PDF có chữ</span
            ><span
              ><AppIcon name="shield" :size="14" />Kho riêng theo tài
              khoản</span
            >
          </div>
        </div>
      </section>
      <section class="query-area">
        <div v-if="settingsOpen" class="query-settings">
          <label
            >Số đoạn chính<select v-model="topK">
              <option :value="1">Top 1</option>
              <option :value="3">Top 3</option>
              <option :value="5">Top 5</option>
              <option :value="8">Top 8</option>
            </select></label
          ><label
            >Ngưỡng cosine<input
              v-model.number="minScore"
              type="number"
              min="0"
              max="1"
              step="0.01"
              aria-label="Ngưỡng cosine"
          /></label>
          <p>
            Điểm tương đồng giúp chọn nguồn; không phải độ chính xác của câu trả
            lời.
          </p>
        </div>
        <form class="query-composer" @submit.prevent="ask()">
          <textarea
            ref="textarea"
            v-model="draft"
            rows="2"
            maxlength="2000"
            :placeholder="
              ready
                ? 'Hỏi điều gì đó từ tài liệu của bạn…'
                : 'Thêm tài liệu và lập chỉ mục để bắt đầu…'
            "
            aria-label="Câu hỏi từ tài liệu"
            :disabled="asking || indexing"
            @keydown="keydown"
          ></textarea>
          <div class="query-toolbar">
            <span class="mode-control"
              ><AppIcon name="spark" :size="14" />Trả lời có nguồn</span
            >
            <button
              class="settings-button"
              type="button"
              :class="{ active: settingsOpen }"
              @click="settingsOpen = !settingsOpen"
            >
              <AppIcon name="layers" :size="14" />Tùy chỉnh</button
            ><span class="character-count">{{ draft.length }}/2000</span
            ><button
              class="send-question"
              type="submit"
              aria-label="Gửi câu hỏi"
              :disabled="disabled || draft.trim().length < 3"
            >
              <span v-if="asking" class="spinner"></span
              ><AppIcon v-else name="arrow" :size="19" />
            </button>
          </div>
        </form>
        <div class="composer-note">
          <span>Enter để gửi · Shift + Enter để xuống dòng</span
          ><span v-if="ready && selectedIds.length === 0"
            >Chọn ít nhất một tài liệu bên trái.</span
          ><span v-else
            >Đối chiếu thông tin quan trọng với nguồn tài liệu.</span
          >
        </div>
      </section>
    </main>
    <IndexPanel
      :workspace="workspace"
      :system="system"
      :busy="mutating"
      :indexing="indexing"
      :result="result"
      :open="indexOpen"
      @build="library.build"
      @close="indexOpen = false"
    />
    <UploadDialog
      :open="uploadOpen"
      :busy="mutating"
      :error="error"
      :replacing="Boolean(replaceId)"
      @close="uploadOpen = false"
      @upload="upload"
    />
    <DocumentReader
      :document-id="documentId"
      :source="source"
      @close="documentId = null"
    />
  </div>
</template>
