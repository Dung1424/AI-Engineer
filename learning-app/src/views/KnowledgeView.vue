<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useCatalog } from "../context";
import { filePath, normalize, readerPath } from "../services/content";
import { isReferenceDocument, referenceDocuments } from "../services/references";
import AppIcon from "../components/AppIcon.vue";

type KnowledgeTab = "guides" | "study-kit" | "files";

type TermGroup =
  | "all"
  | "ml"
  | "dl"
  | "llm"
  | "agent"
  | "mlops"
  | "multimodal";

interface QuickTerm {
  term: string;
  stage: string;
  group: Exclude<TermGroup, "all">;
  summary: string;
  lessonPath: string;
}

const TERM_GROUPS: { id: TermGroup; label: string }[] = [
  { id: "all", label: "Tất cả" },
  { id: "ml", label: "ML & Toán" },
  { id: "dl", label: "Deep Learning" },
  { id: "llm", label: "LLM & RAG" },
  { id: "agent", label: "Agent & Tool" },
  { id: "mlops", label: "MLOps & Tối ưu" },
  { id: "multimodal", label: "Voice & Vision" },
];

const QUICK_TERMS: QuickTerm[] = [
  // ML & Toán
  {
    term: "Data Leakage",
    stage: "Chặng 3 · ML",
    group: "ml",
    summary: "Thông tin từ tập validation/test lọt vào quá trình fit (scaler, imputer, feature), làm điểm đánh giá cao ảo.",
    lessonPath: "03-machine-learning/02-data-and-splitting/lessons/05-leakage-time-and-groups.md",
  },
  {
    term: "Precision / Recall / F1",
    stage: "Chặng 3 · ML",
    group: "ml",
    summary: "Precision đo độ chính xác trong số báo dương; Recall đo tỷ lệ bắt trúng ca dương thật; F1 cân bằng cả hai.",
    lessonPath: "03-machine-learning/04-classification/lessons/02-confusion-matrix.md",
  },
  {
    term: "Cosine Similarity & Dot Product",
    stage: "Chặng 2 · Toán",
    group: "ml",
    summary: "Đo góc giống nhau giữa 2 vector (bất biến theo độ dài); là phép toán cốt lõi của tìm kiếm ngữ nghĩa & RAG.",
    lessonPath: "02-math-for-ai/02-linear-algebra/lessons/04-cosine-similarity.md",
  },
  {
    term: "Bias–Variance Tradeoff",
    stage: "Chặng 3 · ML",
    group: "ml",
    summary: "Bias cao gây underfitting (mô hình quá đơn giản); Variance cao gây overfitting (học thuộc nhiễu tập train).",
    lessonPath: "03-machine-learning/06-validation-and-tuning/lessons/01-underfit-and-overfit.md",
  },
  {
    term: "PR-AUC vs ROC-AUC",
    stage: "Chặng 3 · ML",
    group: "ml",
    summary: "Khi dữ liệu mất cân bằng nặng (gian lận, lỗi hiếm), PR-AUC phản ánh chất lượng trung thực hơn ROC-AUC rất nhiều.",
    lessonPath: "03-machine-learning/04-classification/lessons/04-thresholds-and-ranking.md",
  },
  // Deep Learning
  {
    term: "Backpropagation & Autograd",
    stage: "Chặng 4 · DL",
    group: "dl",
    summary: "Áp quy tắc dây chuyền ngược từ Loss về từng trọng số để tính .grad; luôn gọi zero_grad() trước mỗi step.",
    lessonPath: "04-deep-learning/03-autograd-and-training/lessons/02-autograd-and-gradients.md",
  },
  {
    term: "eval() & inference_mode()",
    stage: "Chặng 4 · DL",
    group: "dl",
    summary: "eval() tắt Dropout và khóa thống kê BatchNorm; inference_mode() tắt Autograd để tiết kiệm RAM và chạy nhanh.",
    lessonPath: "04-deep-learning/04-validation-and-debugging/lessons/01-train-eval-and-inference.md",
  },
  {
    term: "Mixed Precision (FP16 / BF16)",
    stage: "Chặng 4 · DL",
    group: "dl",
    summary: "Tính toán phần lớn bằng 16-bit để tăng tốc 2× và giảm gần nửa VRAM GPU trong khi vẫn giữ ổn định hội tụ.",
    lessonPath: "docs/AI_COST_LATENCY_STACK.md",
  },
  {
    term: "Transfer Learning & Fine-tuning",
    stage: "Chặng 4 · DL",
    group: "dl",
    summary: "Tận dụng trọng số pretrained (ResNet, YOLO, BERT) rồi đóng băng backbone hoặc huấn luyện lại tầng cuối cho bài toán riêng.",
    lessonPath: "04-deep-learning/06-transfer-learning/lessons/01-pretrained-and-transfer.md",
  },
  // LLM & RAG
  {
    term: "Token & Context Window",
    stage: "Chặng 5 · LLM",
    group: "llm",
    summary: "LLM đọc mảnh token ID (tiếng Việt tốn ~1.5–2.2 token/từ); context chỉ là bộ nhớ tạm theo lượt, không cập nhật weights.",
    lessonPath: "05-llm-and-rag/01-language-model-basics/lessons/02-tokenization-and-ids.md",
  },
  {
    term: "Causal Self-Attention",
    stage: "Chặng 5 · LLM",
    group: "llm",
    summary: "Cơ chế Q/K/V giúp mỗi vị trí tổng hợp ngữ cảnh từ các token trước đó và che token tương lai bằng mặt nạ −∞.",
    lessonPath: "05-llm-and-rag/02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md",
  },
  {
    term: "Hybrid Search & RRF",
    stage: "Chặng 5 · RAG",
    group: "llm",
    summary: "Kết hợp BM25 (khớp từ khóa/mã đơn chính xác) với Vector Search (khớp ngữ nghĩa) bằng công thức Reciprocal Rank Fusion.",
    lessonPath: "05-llm-and-rag/04-embeddings-and-search/lessons/04-top-k-hybrid-and-reranking.md",
  },
  {
    term: "RAG & Abstention",
    stage: "Chặng 5 · RAG",
    group: "llm",
    summary: "Truy xuất đúng đoạn tài liệu làm căn cứ có citation ID, và chủ động từ chối có cấu trúc khi thiếu bằng chứng.",
    lessonPath: "05-llm-and-rag/06-rag-and-grounding/lessons/03-citations-and-abstention.md",
  },
  {
    term: "Recall@k & MRR",
    stage: "Chặng 5 · Eval",
    group: "llm",
    summary: "Recall@k đo độ phủ tài liệu đúng trong Top-k; MRR đo thứ hạng trung bình nghịch đảo của kết quả đúng đầu tiên.",
    lessonPath: "05-llm-and-rag/07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md",
  },
  {
    term: "Hallucination & Guardrails",
    stage: "Cẩm nang Eval",
    group: "llm",
    summary: "LLM nói trôi chảy nhưng sai sự thật; chặn bằng RAG có citation, hạ temperature, kiểm schema và xác minh code.",
    lessonPath: "docs/AI_EVAL_AND_SECURITY.md",
  },
  {
    term: "LoRA & QLoRA",
    stage: "Chặng 5 · Fine-tune",
    group: "llm",
    summary: "Chèn 2 ma trận hạng thấp (A, B) để fine-tune chỉ ~1% tham số thay vì cả model; QLoRA lượng tử hóa base model xuống 4-bit.",
    lessonPath: "docs/AI_COST_LATENCY_STACK.md",
  },
  // Agent & Tool
  {
    term: "Tool Calling & Allowlist",
    stage: "Chặng 6 · Agent",
    group: "agent",
    summary: "Model chỉ sinh JSON đề xuất; server mới kiểm allowlist theo bước, validate schema và tiêm trusted context.",
    lessonPath: "06-tools-and-workflows/02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md",
  },
  {
    term: "Idempotency & Stale Version",
    stage: "Chặng 6 · Workflow",
    group: "agent",
    summary: "Idempotency-Key chống tạo trùng khi retry; expected_version trả 409 Conflict khi hai request cập nhật cạnh tranh.",
    lessonPath: "06-tools-and-workflows/05-idempotency-and-transactions/lessons/01-request-keys.md",
  },
  {
    term: "MCP (Model Context Protocol)",
    stage: "Chặng 6 · Agent",
    group: "agent",
    summary: "Giao thức chuẩn hóa kết nối và mô tả tool/resource giữa ứng dụng AI và server ngoài — không phải Agent Planner.",
    lessonPath: "06-tools-and-workflows/06-bounded-agents/lessons/04-frameworks-and-mcp.md",
  },
  {
    term: "Human-in-the-Loop (HITL)",
    stage: "Chặng 6 · Agent",
    group: "agent",
    summary: "Tạm dừng workflow tại checkpoint trước các hành động nhạy cảm (hoàn tiền, xóa dữ liệu) để con người duyệt hoặc sửa.",
    lessonPath: "06-tools-and-workflows/03-workflow-and-state/lessons/03-snapshots-and-checkpoints.md",
  },
  {
    term: "Prompt Injection & RBAC",
    stage: "Cẩm nang Bảo mật",
    group: "agent",
    summary: "Kẻ xấu chèn lệnh ẩn vào input/tài liệu để chiếm quyền AI; phòng thủ bằng RBAC pre-filter và kiểm tra cứng ở backend.",
    lessonPath: "docs/AI_EVAL_AND_SECURITY.md",
  },
  // MLOps & Tối ưu
  {
    term: "KV Cache & PagedAttention (vLLM)",
    stage: "Chặng 7 · MLOps",
    group: "mlops",
    summary: "Lưu lại tensor Key/Value các token trước để không tính lại khi sinh token mới; vLLM phân trang KV Cache giúp phục vụ nhiều user.",
    lessonPath: "docs/AI_COST_LATENCY_STACK.md",
  },
  {
    term: "Quantization (FP8 / INT8 / Q4)",
    stage: "Chặng 7 · MLOps",
    group: "mlops",
    summary: "Giảm độ chính xác trọng số từ 16-bit xuống 8-bit hoặc 4-bit để cắt 50%–75% VRAM GPU mà chất lượng suy giảm rất ít.",
    lessonPath: "docs/AI_COST_LATENCY_STACK.md",
  },
  {
    term: "TTFT & p95 Latency",
    stage: "Chặng 7 · MLOps",
    group: "mlops",
    summary: "TTFT đo thời gian chờ tới token đầu tiên (quyết định cảm giác nhanh); p95 đo ngưỡng trễ của 95% lượt gọi thực tế.",
    lessonPath: "docs/AI_COST_LATENCY_STACK.md",
  },
  {
    term: "Data Drift & Chỉ số PSI",
    stage: "Chặng 7 · MLOps",
    group: "mlops",
    summary: "Population Stability Index đo mức dịch chuyển phân phối dữ liệu đầu vào: < 0.1 ổn định, > 0.25 là báo đỏ cần retrain.",
    lessonPath: "docs/AI_DEBUGGING_PLAYBOOK.md",
  },
  {
    term: "Canary & Shadow Deployment",
    stage: "Chặng 7 · MLOps",
    group: "mlops",
    summary: "Shadow chạy song song model mới không ảnh hưởng người dùng; Canary mở dần 5% → 25% → 100% traffic có rollback tự động.",
    lessonPath: "07-deployment-and-mlops/02-ci-cd-and-testing/lessons/03-smoke-tests-and-release-safety.md",
  },
  {
    term: "Golden Dataset & LLM-as-a-Judge",
    stage: "Cẩm nang Eval",
    group: "mlops",
    summary: "Bộ 50–100 ca test chuẩn chạy tự động trước mọi bản phát hành; kết hợp kiểm tra code xác định và model mạnh chấm theo rubric.",
    lessonPath: "docs/AI_EVAL_AND_SECURITY.md",
  },
  // Voice & Vision
  {
    term: "WebRTC & Barge-in (Voice AI)",
    stage: "Repo 11 · Voice",
    group: "multimodal",
    summary: "Truyền âm thanh 2 chiều độ trễ thấp (<800ms) qua LiveKit; Barge-in cho phép cắt tức thì tiếng AI ngay khi khách nói chen.",
    lessonPath: "docs/AI_COST_LATENCY_STACK.md",
  },
  {
    term: "Silero VAD (Voice Activity Detection)",
    stage: "Repo 11 · Voice",
    group: "multimodal",
    summary: "Model ONNX siêu nhẹ chạy trên CPU để phân biệt chính xác tiếng người nói với tạp âm nền và phát hiện điểm kết thúc câu.",
    lessonPath: "docs/AI_DEBUGGING_PLAYBOOK.md",
  },
  {
    term: "YOLO & ByteTrack (track_id)",
    stage: "Repo 12 · Vision",
    group: "multimodal",
    summary: "YOLO phát hiện vị trí vật thể từng khung hình; ByteTrack nối liên tiếp các khung thành 1 track_id bền vững để đếm & đo tốc độ.",
    lessonPath: "docs/AI_DEBUGGING_PLAYBOOK.md",
  },
  {
    term: "Perceptual dHash (Vân tay ảnh)",
    stage: "Repo 04 · Vision",
    group: "multimodal",
    summary: "Băm cấu trúc ảnh thành chuỗi 64-bit (<1ms) để phát hiện ảnh spam bị resize/đổi tên qua khoảng cách Hamming mà MD5 bó tay.",
    lessonPath: "docs/AI_MODELS_GUIDE.md",
  },
  {
    term: "ROI Polygon & Dwell Time",
    stage: "Repo 12 · Vision",
    group: "multimodal",
    summary: "Vùng cấm đa giác chuẩn hóa [0..1] kết hợp thời gian lưu trú tối thiểu (Dwell Time) để lọc sạch báo động giả do vật đi lướt qua.",
    lessonPath: "docs/AI_DEBUGGING_PLAYBOOK.md",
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
const termGroup = ref<TermGroup>("all");
const showAllTerms = ref(false);

const matchedTerms = computed(() => {
  const q = normalize(termQuery.value);
  return QUICK_TERMS.filter((item) => {
    if (termGroup.value !== "all" && item.group !== termGroup.value) return false;
    if (!q) return true;
    return normalize(`${item.term} ${item.stage} ${item.summary}`).includes(q);
  });
});

const filteredTerms = computed(() => {
  if (termQuery.value.trim() || termGroup.value !== "all" || showAllTerms.value) {
    return matchedTerms.value;
  }
  return matchedTerms.value.slice(0, 6);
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
            <strong>Tra cứu nhanh {{ QUICK_TERMS.length }} thuật ngữ cốt lõi</strong>
            <span>Lọc theo mảng hoặc gõ khái niệm để xem định nghĩa 1 dòng và nhảy thẳng vào bài gốc.</span>
          </div>
          <div class="glossary-quick-search">
            <AppIcon name="Search" :size="16" />
            <input
              v-model="termQuery"
              type="search"
              aria-label="Tìm nhanh thuật ngữ AI"
              placeholder="Ví dụ: VRAM, vLLM, PSI, leakage, MCP, ByteTrack…"
            />
          </div>
        </div>
        <div class="glossary-group-pills" role="group" aria-label="Lọc thuật ngữ theo chủ đề">
          <button
            v-for="g in TERM_GROUPS"
            :key="g.id"
            type="button"
            class="filter-pill"
            :class="{ active: termGroup === g.id }"
            @click="termGroup = g.id"
          >
            {{ g.label }}
          </button>
          <button
            v-if="!termQuery.trim() && termGroup === 'all' && matchedTerms.length > 6"
            type="button"
            class="glossary-expand-btn"
            @click="showAllTerms = !showAllTerms"
          >
            {{ showAllTerms ? "Thu gọn" : `Xem đủ ${matchedTerms.length} thẻ` }}
          </button>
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
          Chưa khớp trong {{ QUICK_TERMS.length }} thuật ngữ nổi bật — mở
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
