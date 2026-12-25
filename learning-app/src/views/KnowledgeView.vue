<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useCatalog } from "../context";
import { filePath, normalize, readerPath } from "../services/content";
import { isReferenceDocument, referenceDocuments } from "../services/references";
import AppIcon from "../components/AppIcon.vue";

type KnowledgeTab = "guides" | "study-kit" | "files";

interface QuickTerm {
  term: string;
  stage: string;
  summary: string;
  lessonPath: string;
}

const QUICK_TERMS: QuickTerm[] = [
  {
    term: "Data Leakage",
    stage: "Chặng 3 · ML",
    summary: "Thông tin từ tập validation/test lọt vào quá trình fit (scaler, imputer, feature), làm điểm đánh giá cao ảo.",
    lessonPath: "03-machine-learning/02-data-and-splitting/lessons/05-leakage-time-and-groups.md",
  },
  {
    term: "Precision / Recall / F1",
    stage: "Chặng 3 · ML",
    summary: "Precision đo độ chính xác trong số báo dương; Recall đo tỷ lệ bắt trúng ca dương thật; F1 cân bằng cả hai.",
    lessonPath: "03-machine-learning/04-classification/lessons/02-confusion-matrix.md",
  },
  {
    term: "Backpropagation & Autograd",
    stage: "Chặng 4 · DL",
    summary: "Áp quy tắc dây chuyền ngược từ Loss về từng trọng số để tính .grad; luôn gọi zero_grad() trước mỗi step.",
    lessonPath: "04-deep-learning/03-autograd-and-training/lessons/02-autograd-and-gradients.md",
  },
  {
    term: "eval() & inference_mode()",
    stage: "Chặng 4 · DL",
    summary: "eval() tắt Dropout và khóa thống kê BatchNorm; inference_mode() tắt Autograd để tiết kiệm RAM và chạy nhanh.",
    lessonPath: "04-deep-learning/04-validation-and-debugging/lessons/01-train-eval-and-inference.md",
  },
  {
    term: "Token & Context Window",
    stage: "Chặng 5 · LLM",
    summary: "LLM đọc mảnh token ID (không phải len ký tự); context chỉ là bộ nhớ tạm theo lượt, không cập nhật weights.",
    lessonPath: "05-llm-and-rag/01-language-model-basics/lessons/02-tokenization-and-ids.md",
  },
  {
    term: "Causal Self-Attention",
    stage: "Chặng 5 · LLM",
    summary: "Cơ chế Q/K/V giúp mỗi vị trí tổng hợp ngữ cảnh từ các token trước đó và che token tương lai bằng mặt nạ −∞.",
    lessonPath: "05-llm-and-rag/02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md",
  },
  {
    term: "RAG & Abstention",
    stage: "Chặng 5 · RAG",
    summary: "Truy xuất đúng đoạn tài liệu làm căn cứ có citation ID, và chủ động từ chối có cấu trúc khi thiếu bằng chứng.",
    lessonPath: "05-llm-and-rag/06-rag-and-grounding/lessons/03-citations-and-abstention.md",
  },
  {
    term: "Recall@k & MRR",
    stage: "Chặng 5 · Eval",
    summary: "Recall@k đo độ phủ tài liệu đúng trong Top-k; MRR đo thứ hạng trung bình nghịch đảo của kết quả đúng đầu tiên.",
    lessonPath: "05-llm-and-rag/07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md",
  },
  {
    term: "Tool Calling & Allowlist",
    stage: "Chặng 6 · Agent",
    summary: "Model chỉ sinh JSON đề xuất; server mới kiểm allowlist theo bước, validate schema và tiêm trusted context.",
    lessonPath: "06-tools-and-workflows/02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md",
  },
  {
    term: "Idempotency & Stale Version",
    stage: "Chặng 6 · Workflow",
    summary: "Idempotency-Key chống tạo trùng khi retry; expected_version trả 409 Conflict khi hai request cập nhật cạnh tranh.",
    lessonPath: "06-tools-and-workflows/05-idempotency-and-transactions/lessons/01-request-keys.md",
  },
  {
    term: "MCP (Model Context Protocol)",
    stage: "Chặng 6 · Agent",
    summary: "Giao thức chuẩn hóa kết nối và mô tả tool/resource giữa ứng dụng AI và server ngoài — không phải Agent Planner.",
    lessonPath: "06-tools-and-workflows/06-bounded-agents/lessons/04-frameworks-and-mcp.md",
  },
  {
    term: "Hallucination & Guardrails",
    stage: "Tổng quan AI",
    summary: "LLM nói trôi chảy nhưng sai sự thật; giảm thiểu bằng RAG có nguồn, hạ temperature, kiểm schema và xác minh code.",
    lessonPath: "docs/GLOSSARY.md",
  },
];

const catalog = useCatalog();
const route = useRoute();
const router = useRouter();
const references = referenceDocuments(catalog);
const docMap = new Map(catalog.documents.map((doc) => [doc.path, doc]));

function parseTab(raw: unknown): KnowledgeTab {
  if (raw === "study-kit" || raw === "files") return raw;
  return "guides";
}

const activeTab = ref<KnowledgeTab>(parseTab(route.query.tab));
watch(
  () => route.query.tab,
  (next) => {
    activeTab.value = parseTab(next);
  },
);

function selectTab(tab: KnowledgeTab) {
  activeTab.value = tab;
  if (route.path === "/knowledge") {
    router.replace({ path: "/knowledge", query: tab === "guides" ? {} : { tab } });
  }
}

/* ===== Tab 1: Quick Glossary Filter ===== */
const termQuery = ref("");
const filteredTerms = computed(() => {
  const q = normalize(termQuery.value);
  if (!q) return QUICK_TERMS.slice(0, 6);
  return QUICK_TERMS.filter((item) =>
    normalize(`${item.term} ${item.stage} ${item.summary}`).includes(q),
  );
});

/* ===== Tab 2: Curated Study Kits per Stage ===== */
const KIT_FILES: { file: string; label: string; icon: string }[] = [
  { file: "README.md", label: "Tổng quan chặng", icon: "Compass" },
  { file: "START_HERE.md", label: "Kiểm tra đầu vào", icon: "Play" },
  { file: "WORKBOOK.md", label: "Bài luyện tập", icon: "NotebookPen" },
  { file: "WORKBOOK_ANSWERS.md", label: "Đáp án chi tiết", icon: "CheckCircle2" },
  { file: "GLOSSARY.md", label: "Từ vựng chặng", icon: "BookOpen" },
  { file: "FOUNDATIONS.md", label: "Ôn nền tảng", icon: "Sigma" },
  { file: "ARCHITECTURE_MAP.md", label: "Bản đồ kiến trúc", icon: "Workflow" },
  { file: "PROGRESS.md", label: "Bảng tiến độ", icon: "ListChecks" },
];

const stageStudyKits = computed(() =>
  catalog.courses.map((course) => {
    const items = KIT_FILES.map((spec) => {
      const fullPath = `${course.id}/${spec.file}`;
      const doc = docMap.get(fullPath);
      return doc ? { ...spec, path: doc.path } : null;
    }).filter((item): item is { file: string; label: string; icon: string; path: string } => !!item);
    return { course, items };
  }),
);

/* ===== Tab 3: Smart File Explorer (replaces raw /library dump) ===== */
const fileQuery = ref("");
const scopeFilter = ref("all");
const kindFilter = ref("markdown");
const showConfigFiles = ref(false);
const fileLimit = ref(36);

const CONFIG_NOISE_RE =
  /(package-lock\.json|tsconfig.*\.json|vite\.config\.|\.eslintrc|\.prettierrc|requirements.*\.txt|pyproject\.toml|\.env\.example|\.gitignore|\.css$)/i;

const allFiles = computed(() =>
  catalog.documents.filter((document) => !isReferenceDocument(document.path)),
);

const filteredFiles = computed(() =>
  allFiles.value.filter((document) => {
    if (!showConfigFiles.value && CONFIG_NOISE_RE.test(document.path)) {
      return false;
    }
    const matchScope =
      scopeFilter.value === "all" ||
      (scopeFilter.value === "projects"
        ? document.path.startsWith("projects/")
        : document.courseId === scopeFilter.value);
    const matchKind = kindFilter.value === "all" || document.kind === kindFilter.value;
    if (!matchScope || !matchKind) return false;
    const q = normalize(fileQuery.value);
    if (!q) return true;
    const text = normalize(`${document.title} ${document.path} ${document.excerpt}`);
    return q.split(/\s+/).every((term) => text.includes(term));
  }),
);

watch([fileQuery, scopeFilter, kindFilter, showConfigFiles], () => {
  fileLimit.value = 36;
});

const kindLabels: Record<string, string> = {
  markdown: "Bài đọc",
  code: "Code & dữ liệu",
  image: "Hình minh họa",
  download: "Tải về",
};
</script>

<template>
  <div class="page knowledge-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">TRA CỨU NHANH · CẨM NANG · KHO TÀI LIỆU</p>
        <h1>Kho kiến thức<span class="heading-dot">.</span></h1>
        <p>
          Gom gọn cẩm nang tổng quan, tra cứu thuật ngữ tức thì, bộ bài tập–đáp án {{ catalog.courses.length }} chặng và kho mã nguồn vào một nơi.
        </p>
      </div>
      <div class="knowledge-tabs" role="tablist" aria-label="Phân mục kho kiến thức">
        <button
          role="tab"
          :aria-selected="activeTab === 'guides'"
          :class="{ active: activeTab === 'guides' }"
          @click="selectTab('guides')"
        >
          <AppIcon name="Compass" :size="15" />Cẩm nang & Thuật ngữ
        </button>
        <button
          role="tab"
          :aria-selected="activeTab === 'study-kit'"
          :class="{ active: activeTab === 'study-kit' }"
          @click="selectTab('study-kit')"
        >
          <AppIcon name="NotebookPen" :size="15" />Ôn tập & Đáp án
        </button>
        <button
          role="tab"
          :aria-selected="activeTab === 'files'"
          :class="{ active: activeTab === 'files' }"
          @click="selectTab('files')"
        >
          <AppIcon name="Files" :size="15" />Duyệt kho file
        </button>
      </div>
    </div>

    <!-- TAB 1: Curated Guides + Instant Glossary -->
    <template v-if="activeTab === 'guides'">
      <section class="glossary-quick" aria-label="Tra cứu nhanh thuật ngữ AI">
        <div class="glossary-quick-head">
          <div>
            <strong>Tra cứu nhanh thuật ngữ cốt lõi</strong>
            <span>Gõ khái niệm để xem định nghĩa 1 dòng và nhảy thẳng vào bài học gốc.</span>
          </div>
          <div class="glossary-quick-search">
            <AppIcon name="Search" :size="16" />
            <input
              v-model="termQuery"
              type="search"
              aria-label="Tìm nhanh thuật ngữ AI"
              placeholder="Ví dụ: RAG, leakage, eval, MCP, idempotency…"
            />
          </div>
        </div>
        <div v-if="filteredTerms.length" class="glossary-chip-grid">
          <RouterLink
            v-for="item in filteredTerms"
            :key="item.term"
            :to="readerPath(item.lessonPath)"
            class="glossary-chip"
          >
            <div class="glossary-chip-top">
              <strong>{{ item.term }}</strong>
              <span>{{ item.stage }}</span>
            </div>
            <p>{{ item.summary }}</p>
          </RouterLink>
        </div>
        <p v-else class="glossary-empty">
          Chưa khớp trong 12 thuật ngữ nổi bật — mở
          <RouterLink :to="readerPath('docs/GLOSSARY.md')">Sổ tay thuật ngữ đầy đủ</RouterLink>,
          <RouterLink to="/practice">Luyện thi &amp; Phỏng vấn</RouterLink>
          hoặc nhấn <strong>⌘ K</strong> để tìm toàn bộ {{ catalog.stats.lessons }} bài.
        </p>
      </section>

      <div class="knowledge-section-title">
        <h2>Tài liệu cẩm nang chuyên sâu</h2>
        <span>{{ references.length }} tài liệu gốc</span>
      </div>

      <div class="knowledge-grid">
        <article
          v-for="reference in references"
          :key="reference.document.path"
          class="knowledge-card"
          :class="'tone-' + reference.color"
        >
          <div class="knowledge-card-top">
            <span class="knowledge-icon"
              ><AppIcon :name="reference.icon" :size="24"
            /></span>
            <span class="knowledge-topic">{{ reference.topic }}</span>
          </div>
          <h2>{{ reference.title }}</h2>
          <p>{{ reference.description }}</p>
          <div class="knowledge-meta">
            <span v-if="reference.document.kind === 'markdown'"
              ><AppIcon name="Clock" :size="14" />Khoảng
              {{ reference.document.readingMinutes }} phút đọc</span
            >
            <span v-else><AppIcon name="Files" :size="14" />Bản Word</span>
            <span v-if="reference.language">{{ reference.language }}</span>
          </div>
          <div class="knowledge-card-footer">
            <RouterLink
              v-if="reference.document.kind === 'markdown'"
              class="knowledge-read-link"
              :to="readerPath(reference.document.path)"
              >Đọc tài liệu <AppIcon name="ArrowRight" :size="17"
            /></RouterLink>
            <a
              v-else
              class="knowledge-read-link"
              :href="filePath(reference.document.path)"
              download
              >Tải bản Word <AppIcon name="ArrowDownToLine" :size="17"
            /></a>
            <span>{{
              reference.document.kind === "markdown"
                ? "Đọc ngay trên web"
                : "Mở bằng ứng dụng trên máy"
            }}</span>
          </div>
        </article>
      </div>
    </template>

    <!-- TAB 2: Curated Study Kits by Stage -->
    <template v-else-if="activeTab === 'study-kit'">
      <div class="study-kit-grid">
        <article
          v-for="{ course, items } in stageStudyKits"
          :key="course.id"
          class="study-kit-card"
          :class="'tone-' + course.color"
        >
          <div class="study-kit-head">
            <span class="knowledge-icon">
              <AppIcon :name="course.icon" :size="21" />
            </span>
            <div>
              <small>CHẶNG {{ String(course.number).padStart(2, "0") }}</small>
              <h2>{{ course.title }}</h2>
            </div>
            <RouterLink :to="'/learn/' + course.id" class="study-kit-open">
              Vào chặng <AppIcon name="ArrowRight" :size="14" />
            </RouterLink>
          </div>
          <div class="study-kit-links">
            <RouterLink
              v-for="item in items"
              :key="item.path"
              :to="readerPath(item.path)"
              class="study-kit-pill"
            >
              <AppIcon :name="item.icon" :size="14" />
              <span>{{ item.label }}</span>
            </RouterLink>
          </div>
        </article>
      </div>
    </template>

    <!-- TAB 3: Smart File Explorer (replaces raw /library dump) -->
    <template v-else>
      <div class="library-tools">
        <div class="library-search">
          <AppIcon name="Search" :size="19" />
          <label class="sr-only" for="library-search">Tìm theo tên tài liệu hoặc file</label>
          <input
            id="library-search"
            v-model="fileQuery"
            placeholder="Tìm theo tên bài, hàm Python hoặc đường dẫn file…"
          />
        </div>
        <label class="sr-only" for="course-filter">Lọc theo phạm vi</label>
        <select id="course-filter" v-model="scopeFilter">
          <option value="all">Tất cả chặng & Repo</option>
          <option v-for="course in catalog.courses" :key="course.id" :value="course.id">
            Chặng {{ course.number }} · {{ course.shortTitle }}
          </option>
          <option value="projects">12 Repo ứng dụng</option>
        </select>
      </div>

      <div class="library-filter-bar">
        <div class="library-filter-tabs">
          <button
            v-for="item in [
              { id: 'markdown', label: 'Bài đọc & tài liệu' },
              { id: 'code', label: 'Code & bài tập' },
              { id: 'image', label: 'Hình minh họa' },
              { id: 'all', label: 'Tất cả' },
            ]"
            :key="item.id"
            :class="{ active: kindFilter === item.id }"
            @click="kindFilter = item.id"
          >
            {{ item.label }}
          </button>
        </div>
        <label class="library-noise-toggle">
          <input v-model="showConfigFiles" type="checkbox" />
          <span>Hiện file cấu hình (.json/.css/.toml)</span>
        </label>
      </div>

      <div class="library-count">
        <span>{{ filteredFiles.length }} file phù hợp</span>
        <span>Mặc định ẩn file cấu hình phụ cho gọn</span>
      </div>

      <div class="library-list">
        <RouterLink
          v-for="document in filteredFiles.slice(0, fileLimit)"
          :key="document.path"
          :to="readerPath(document.path)"
          class="library-row"
        >
          <span class="library-file-icon" :class="'file-' + document.kind">
            <AppIcon
              :name="
                document.kind === 'markdown'
                  ? 'BookOpen'
                  : document.kind === 'code'
                    ? 'FileCode2'
                    : 'Files'
              "
              :size="19"
            />
          </span>
          <span class="library-file-info">
            <strong>{{ document.title }}</strong>
            <small>{{ document.path }}</small>
          </span>
          <span class="file-kind">{{ kindLabels[document.kind] }}</span>
          <AppIcon name="ArrowUpRight" :size="16" />
        </RouterLink>
      </div>

      <div v-if="!filteredFiles.length" class="empty-state">
        <AppIcon name="Search" :size="36" />
        <h2>Chưa thấy file phù hợp</h2>
        <p>Thử từ khóa ngắn hơn hoặc bật thêm bộ lọc.</p>
        <button
          class="secondary-button"
          @click="
            fileQuery = '';
            scopeFilter = 'all';
            kindFilter = 'all';
          "
        >
          Đặt lại bộ lọc
        </button>
      </div>
      <div v-else-if="filteredFiles.length > fileLimit" class="load-more">
        <button class="secondary-button" @click="fileLimit += 36">
          Xem thêm {{ Math.min(filteredFiles.length - fileLimit, 36) }} file
          <AppIcon name="ChevronDown" :size="17" />
        </button>
        <small>Đang hiển thị {{ Math.min(fileLimit, filteredFiles.length) }} / {{ filteredFiles.length }}</small>
      </div>
    </template>
  </div>
</template>
