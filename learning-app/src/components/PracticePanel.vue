<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  onBeforeUnmount,
  ref,
  watch,
} from "vue";
import { useCatalog, useLearning } from "../context";
import { loadText, readerPath } from "../services/content";
import { highlight } from "../services/markdown";
import {
  buildChallengeScript,
  getModuleLab,
  parseChallengeOutput,
  type LabChallenge,
  type ParsedTestResult,
} from "../data/module-labs";
import { getRun, runCode } from "../services/runner";
import type { LearningDocument } from "../types";
import AppIcon from "./AppIcon.vue";
import InlineText from "./InlineText.vue";
import MarkdownContent from "./MarkdownContent.vue";

const CodeEditor = defineAsyncComponent(
  () => import("./code-lab/CodeEditor.vue"),
);
const CodeLab = defineAsyncComponent(() => import("./code-lab/CodeLab.vue"));

const PASSED_KEY = "ai-path-lab-passed-v1";

function loadPassedSet(): Set<string> {
  try {
    const raw = localStorage.getItem(PASSED_KEY);
    if (!raw) return new Set();
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed)
      ? new Set(parsed.filter((item): item is string => typeof item === "string"))
      : new Set();
  } catch {
    return new Set();
  }
}

function savePassedSet(set: Set<string>) {
  try {
    localStorage.setItem(PASSED_KEY, JSON.stringify([...set]));
  } catch {
    /* Trình duyệt chặn storage. */
  }
}

const props = defineProps<{ document: LearningDocument }>();
const catalog = useCatalog();
const learning = useLearning();

const moduleLab = computed(() =>
  getModuleLab(props.document.courseId, props.document.moduleId),
);

const moduleInfo = computed(() =>
  catalog.courses
    .find((course) => course.id === props.document.courseId)
    ?.modules.find((mod) => mod.id === props.document.moduleId),
);

const fallbackFile = computed(() => moduleInfo.value?.practice[0] ?? null);
const fallbackSource = ref("");

const activeIdx = ref(0);
const currentChallenge = computed<LabChallenge | null>(
  () => moduleLab.value?.challenges[activeIdx.value] ?? null,
);

const code = ref("");
const passedIds = ref<Set<string>>(loadPassedSet());
const showHint = ref(false);
const showAnswerGate = ref(false);
const revealedAnswer = ref(false);

const running = ref(false);
const runError = ref("");
const testResults = ref<ParsedTestResult[] | null>(null);
const rawOutput = ref("");
const printLogs = ref("");
const durationMs = ref(0);

const answerPath = computed(
  () => props.document.courseId + "/WORKBOOK_ANSWERS.md",
);
const hasWorkbookAnswers = computed(
  () => props.document.primary && learning.documentMap.has(answerPath.value),
);
const workbookAnswer = ref("");
const showWorkbook = ref(false);

let disposed = false;
let runSeq = 0;

function draftStorageKey(id: string) {
  return `ai-path-lab-draft-v1:${id}`;
}

function loadChallengeState(challenge: LabChallenge | null) {
  showHint.value = false;
  showAnswerGate.value = false;
  revealedAnswer.value = false;
  runError.value = "";
  testResults.value = null;
  rawOutput.value = "";
  printLogs.value = "";
  if (!challenge) {
    code.value = "";
    return;
  }
  try {
    const saved = localStorage.getItem(draftStorageKey(challenge.id));
    code.value = saved && saved.trim() ? saved : challenge.starterCode;
  } catch {
    code.value = challenge.starterCode;
  }
}

watch(
  () => props.document.path,
  async () => {
    activeIdx.value = 0;
    workbookAnswer.value = "";
    showWorkbook.value = false;
    fallbackSource.value = "";
    loadChallengeState(moduleLab.value?.challenges[0] ?? null);
    if (!moduleLab.value && fallbackFile.value) {
      try {
        fallbackSource.value = await loadText(fallbackFile.value);
      } catch {
        fallbackSource.value = "";
      }
    }
  },
  { immediate: true },
);

watch(currentChallenge, (challenge) => {
  loadChallengeState(challenge);
});

watch(code, (val) => {
  const challenge = currentChallenge.value;
  if (!challenge) return;
  try {
    localStorage.setItem(draftStorageKey(challenge.id), val);
  } catch {
    /* Bỏ qua nếu đầy storage. */
  }
});

const passedCount = computed(() =>
  testResults.value ? testResults.value.filter((t) => t.passed).length : 0,
);
const allPassed = computed(
  () =>
    !!testResults.value &&
    testResults.value.length > 0 &&
    passedCount.value === testResults.value.length,
);

function resetCode() {
  if (!currentChallenge.value) return;
  code.value = currentChallenge.value.starterCode;
  testResults.value = null;
  runError.value = "";
  printLogs.value = "";
}

function applySolutionToEditor() {
  if (!currentChallenge.value) return;
  code.value = currentChallenge.value.solutionCode;
  testResults.value = null;
  runError.value = "";
}

async function runAndGrade() {
  const challenge = currentChallenge.value;
  if (!challenge || running.value) return;
  const seq = ++runSeq;
  running.value = true;
  runError.value = "";
  testResults.value = null;
  rawOutput.value = "";
  printLogs.value = "";

  try {
    const script = buildChallengeScript(code.value, challenge);
    const initial = await runCode({
      request_id: crypto.randomUUID().replaceAll("-", ""),
      path: props.document.path,
      code: script,
      language: "python",
      mode: "run",
      snippet: true,
      stdin: "",
      arguments: "",
      timeout: 20,
    });

    let finalResult = initial;
    while (finalResult.status === "running" && !disposed && seq === runSeq) {
      await new Promise((resolve) => setTimeout(resolve, 350));
      finalResult = await getRun(initial.id);
    }
    if (disposed || seq !== runSeq) return;

    durationMs.value = finalResult.durationMs;
    const parsed = parseChallengeOutput(finalResult.output || "");
    printLogs.value = parsed.logs;

    if (parsed.results) {
      testResults.value = parsed.results;
      if (
        parsed.results.length > 0 &&
        parsed.results.every((item) => item.passed)
      ) {
        const next = new Set(passedIds.value);
        next.add(challenge.id);
        passedIds.value = next;
        savePassedSet(next);
      }
    } else {
      rawOutput.value =
        finalResult.output ||
        finalResult.message ||
        "Code có lỗi cú pháp hoặc lỗi runtime trước khi chạy test.";
      runError.value = "Code chưa chạy tới bước chấm test — xem chi tiết lỗi bên dưới.";
    }
  } catch (cause) {
    if (!disposed && seq === runSeq) {
      runError.value =
        cause instanceof Error
          ? cause.message
          : "Chưa kết nối được bộ chạy Python local.";
    }
  } finally {
    if (!disposed && seq === runSeq) running.value = false;
  }
}

async function openWorkbookAnswer() {
  showWorkbook.value = true;
  if (workbookAnswer.value || !hasWorkbookAnswers.value) return;
  try {
    const text = await loadText(answerPath.value);
    const codeNum = props.document.lessonNumber;
    const blocks = text.split(/(?=^##\s)/m);
    workbookAnswer.value =
      blocks.find((block) =>
        new RegExp("^##\\s+" + codeNum?.replace(".", "\\.") + "\\s").test(
          block,
        ),
      ) ?? "Lời giải chi tiết cho bài này nằm trong tài liệu đáp án đầy đủ.";
  } catch (cause) {
    runError.value =
      cause instanceof Error ? cause.message : "Chưa tải được lời giải.";
  }
}

onBeforeUnmount(() => {
  disposed = true;
  runSeq++;
});
</script>

<template>
  <section class="practice-panel lab-studio">
    <!-- ==================== GIAO DIỆN THỬ THÁCH TƯƠNG TÁC MỚI ==================== -->
    <template v-if="moduleLab && currentChallenge">
      <div class="ls-header">
        <p class="ls-summary">{{ moduleLab.summary }}</p>
        <div
          class="ls-challenge-tabs"
          role="tablist"
          aria-label="Chọn thử thách thực hành"
        >
          <button
            v-for="(item, idx) in moduleLab.challenges"
            :key="item.id"
            type="button"
            role="tab"
            class="ls-tab"
            :aria-selected="idx === activeIdx"
            :class="{
              active: idx === activeIdx,
              passed: passedIds.has(item.id),
            }"
            @click="activeIdx = idx"
          >
            <span class="ls-tab-badge">
              <AppIcon
                v-if="passedIds.has(item.id)"
                name="Check"
                :size="13"
              />
              <template v-else>{{ idx + 1 }}</template>
            </span>
            <span>{{ item.title }}</span>
          </button>
        </div>
      </div>

      <article class="ls-card">
        <header class="ls-card-head">
          <div>
            <span class="ls-eyebrow"
              >THỬ THÁCH {{ activeIdx + 1 }} / {{ moduleLab.challenges.length }}</span
            >
            <h2>{{ currentChallenge.title }}</h2>
          </div>
          <span
            v-if="passedIds.has(currentChallenge.id)"
            class="ls-passed-pill"
          >
            <AppIcon name="CheckCircle2" :size="15" />Đã vượt qua
          </span>
        </header>

        <p class="ls-scenario">
          <InlineText :text="currentChallenge.scenario" />
        </p>

        <!-- Bảng Ví dụ Đầu vào -> Kết quả mong đợi -->
        <div class="ls-examples">
          <div class="ls-examples-label">VÍ DỤ ĐẦU VÀO → KẾT QUẢ MONG ĐỢI</div>
          <div class="ls-example-list">
            <div
              v-for="(ex, i) in currentChallenge.examples"
              :key="i"
              class="ls-example-row"
            >
              <code class="ls-ex-in">{{ ex.input }}</code>
              <span class="ls-ex-arrow">→</span>
              <code class="ls-ex-out">{{ ex.output }}</code>
              <small v-if="ex.note" class="ls-ex-note">{{ ex.note }}</small>
            </div>
          </div>
        </div>

        <!-- Khung viết code gọn gàng -->
        <div class="ls-editor-wrap">
          <div class="ls-editor-bar">
            <span><AppIcon name="Code2" :size="14" />Code Python của bạn</span>
            <button type="button" class="ls-reset-btn" @click="resetCode">
              <AppIcon name="RotateCcw" :size="13" />Khôi phục khung mẫu
            </button>
          </div>
          <CodeEditor
            v-model="code"
            language="python"
            :label="`Code cho thử thách ${currentChallenge.title}`"
            @run="runAndGrade"
          />
        </div>

        <!-- Thanh nút hành động rõ ràng -->
        <div class="ls-actions">
          <button
            type="button"
            class="primary-button"
            :disabled="running"
            @click="runAndGrade"
          >
            <AppIcon name="Play" :size="15" />{{
              running ? "Đang chấm bài…" : "Chạy & Chấm bài ngay"
            }}
          </button>

          <button
            type="button"
            class="ls-util-btn"
            :class="{ active: showHint }"
            @click="showHint = !showHint"
          >
            <AppIcon name="Lightbulb" :size="15" />{{
              showHint ? "Ẩn gợi ý" : "Gợi ý tư duy"
            }}
          </button>

          <button
            type="button"
            class="ls-util-btn answer"
            :class="{ active: showAnswerGate || revealedAnswer }"
            @click="
              if (revealedAnswer) {
                revealedAnswer = false;
                showAnswerGate = false;
              } else {
                showAnswerGate = !showAnswerGate;
              }
            "
          >
            <AppIcon name="ShieldCheck" :size="15" />{{
              revealedAnswer ? "Ẩn đáp án" : "Xem đáp án & giải thích"
            }}
          </button>
        </div>

        <!-- Gợi ý tư duy -->
        <div v-if="showHint" class="ls-hint-box">
          <AppIcon name="Lightbulb" :size="16" />
          <p><InlineText :text="currentChallenge.hint" /></p>
        </div>

        <!-- Chốt chặn & Đáp án kèm giải thích từng dòng -->
        <div v-if="showAnswerGate && !revealedAnswer" class="answer-gate">
          <AppIcon name="ShieldCheck" :size="28" />
          <h3>Thử tự viết trước khi mở đáp án nhé</h3>
          <p>
            Bạn đã thử bấm <strong>Gợi ý tư duy</strong> chưa? Tự gõ lại dù sai
            1–2 lần vẫn giúp nhớ sâu hơn đọc lướt đáp án.
          </p>
          <button
            type="button"
            class="secondary-button"
            @click="revealedAnswer = true"
          >
            Tôi đã thử — mở đáp án &amp; giải thích
          </button>
        </div>

        <div v-if="revealedAnswer" class="ls-solution-box">
          <div class="ls-solution-head">
            <strong><AppIcon name="CheckCircle2" :size="16" />Đáp án tham khảo</strong>
            <button
              type="button"
              class="ls-apply-btn"
              @click="applySolutionToEditor"
            >
              Nạp vào khung code để chạy thử
            </button>
          </div>
          <pre
            class="ls-solution-code"
          ><code class="hljs" v-html="highlight(currentChallenge.solutionCode, 'python')"></code></pre>
          <div class="ls-solution-explain">
            <span>GIẢI THÍCH DỄ HIỂU</span>
            <ul>
              <li
                v-for="(line, i) in currentChallenge.explanation"
                :key="i"
              >
                <InlineText :text="line" />
              </li>
            </ul>
          </div>
        </div>

        <!-- Kết quả chấm từng Test Case Xanh / Đỏ -->
        <div v-if="runError" class="ls-error-box" role="alert">
          <strong><AppIcon name="AlertTriangle" :size="16" />{{ runError }}</strong>
          <pre v-if="rawOutput">{{ rawOutput }}</pre>
        </div>

        <div v-if="testResults" class="ls-results" aria-live="polite">
          <div class="ls-results-head" :class="allPassed ? 'ok' : 'fail'">
            <strong>
              <AppIcon
                :name="allPassed ? 'CheckCircle2' : 'AlertTriangle'"
                :size="18"
              />
              {{
                allPassed
                  ? `Tuyệt vời! Đạt toàn bộ ${passedCount}/${testResults.length} test case.`
                  : `Đạt ${passedCount}/${testResults.length} test case — kiểm tra các mục màu đỏ bên dưới.`
              }}
            </strong>
            <small>{{ (durationMs / 1000).toFixed(2) }}s</small>
          </div>

          <ul class="ls-test-list">
            <li
              v-for="(t, i) in testResults"
              :key="i"
              class="ls-test-item"
              :class="t.passed ? 'ok' : 'fail'"
            >
              <AppIcon
                :name="t.passed ? 'CheckCircle2' : 'X'"
                :size="16"
              />
              <div>
                <strong>{{ t.label }}</strong>
                <small v-if="!t.passed">{{ t.detail }}</small>
              </div>
            </li>
          </ul>

          <div v-if="printLogs" class="ls-print-logs">
            <span>Đầu ra print():</span>
            <pre>{{ printLogs }}</pre>
          </div>
        </div>
      </article>
    </template>

    <!-- Trường hợp phần 00-setup (chỉ có script kiểm tra môi trường) -->
    <template v-else-if="fallbackFile && fallbackSource">
      <div class="ls-header">
        <p class="ls-summary">
          Chạy script kiểm tra nhanh các thư viện Python cần thiết cho chặng học
          này trên máy của bạn.
        </p>
      </div>
      <div class="practice-code">
        <CodeLab
          :key="fallbackFile"
          :path="fallbackFile"
          :source="fallbackSource"
          language="python"
          compact
        />
      </div>
    </template>

    <div v-else class="inline-notice">
      Bài học này thực hành trực tiếp ngay trong phần <strong>Nội dung bài</strong>.
    </div>

    <!-- Lời giải tính tay (WORKBOOK_ANSWERS.md của Chặng 2 & 3 nếu có) -->
    <section v-if="hasWorkbookAnswers" class="lesson-answer">
      <h3>
        <AppIcon name="NotebookPen" :size="18" />Đối chiếu lời giải tính tay
        (Bài {{ document.lessonNumber }})
      </h3>
      <button
        v-if="!showWorkbook"
        type="button"
        class="secondary-button"
        @click="openWorkbookAnswer"
      >
        Tôi đã thử — xem lời giải bài {{ document.lessonNumber }}
      </button>
      <template v-else>
        <MarkdownContent
          v-if="workbookAnswer"
          :source="workbookAnswer"
          :path="answerPath"
        />
        <RouterLink :to="readerPath(answerPath)" class="text-button">
          Mở toàn bộ lời giải của chặng
          <AppIcon name="ArrowUpRight" :size="15" />
        </RouterLink>
      </template>
    </section>
  </section>
</template>

<style scoped>
.lab-studio {
  display: grid;
  gap: 16px;
}
.ls-header {
  display: grid;
  gap: 10px;
}
.ls-summary {
  margin: 0;
  font-size: 13.5px;
  color: var(--muted);
  line-height: 1.55;
}
.ls-challenge-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.ls-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 14px;
  border-radius: 12px;
  border: 1.5px solid var(--line);
  background: #fff;
  color: var(--text);
  font-size: 13px;
  font-weight: 600;
  transition: all 0.14s ease;
}
.ls-tab:hover {
  border-color: #bfd4fb;
  background: #f6f9ff;
}
.ls-tab.active {
  border-color: #2554c7;
  background: #eef4ff;
  color: #1e40af;
}
.ls-tab-badge {
  width: 22px;
  height: 22px;
  border-radius: 999px;
  background: #edf2fa;
  color: #475569;
  font-size: 11.5px;
  font-weight: 700;
  display: grid;
  place-items: center;
}
.ls-tab.active .ls-tab-badge {
  background: #2554c7;
  color: #fff;
}
.ls-tab.passed .ls-tab-badge {
  background: #10b981;
  color: #fff;
}
.ls-card {
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 20px 22px;
  display: grid;
  gap: 15px;
}
.ls-card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}
.ls-eyebrow {
  display: block;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #2554c7;
  margin-bottom: 4px;
}
.ls-card-head h2 {
  margin: 0;
  font-size: 18px;
}
.ls-passed-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 11px;
  border-radius: 999px;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #047857;
  font-size: 12px;
  font-weight: 700;
}
.ls-scenario {
  margin: 0;
  font-size: 14.5px;
  line-height: 1.6;
  color: var(--text);
}
.ls-examples {
  background: #f7faff;
  border: 1px solid #dbe6fa;
  border-radius: 12px;
  padding: 12px 14px;
  display: grid;
  gap: 8px;
}
.ls-examples-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: #3b5998;
}
.ls-example-list {
  display: grid;
  gap: 6px;
}
.ls-example-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}
.ls-ex-in,
.ls-ex-out {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12.5px;
  padding: 3px 8px;
  border-radius: 7px;
}
.ls-ex-in {
  background: #fff;
  border: 1px solid #d5e2f7;
  color: #1e3a8a;
}
.ls-ex-out {
  background: #ecfdf5;
  border: 1px solid #bbf7d0;
  color: #065f46;
  font-weight: 600;
}
.ls-ex-arrow {
  color: var(--muted);
  font-weight: 700;
}
.ls-ex-note {
  color: var(--muted);
  font-size: 12px;
}
.ls-editor-wrap {
  border: 1px solid #d5e0f0;
  border-radius: 13px;
  overflow: hidden;
  background: #fff;
}
.ls-editor-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 13px;
  background: #f2f6fc;
  border-bottom: 1px solid #dfe7f2;
  font-size: 12px;
  font-weight: 600;
  color: #475569;
}
.ls-editor-bar span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.ls-reset-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: transparent;
  color: #475569;
  font-size: 12px;
  font-weight: 600;
}
.ls-reset-btn:hover {
  color: #2554c7;
}
.ls-editor-wrap :deep(.cm-editor) {
  min-height: 170px;
}
.ls-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.ls-util-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 13px;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: #fff;
  color: var(--text);
  font-size: 13px;
  font-weight: 600;
}
.ls-util-btn:hover,
.ls-util-btn.active {
  background: #fffbeb;
  border-color: #fde68a;
  color: #b45309;
}
.ls-util-btn.answer:hover,
.ls-util-btn.answer.active {
  background: #ecfdf5;
  border-color: #a7f3d0;
  color: #047857;
}
.ls-hint-box {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 12px 14px;
  border-radius: 12px;
  background: #fffdf4;
  border: 1px solid #fde68a;
  color: #92400e;
}
.ls-hint-box p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--text);
}
.ls-solution-box {
  border-radius: 14px;
  border: 1px solid #b7e4d8;
  background: #f5fcf9;
  padding: 14px 16px;
  display: grid;
  gap: 10px;
}
.ls-solution-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.ls-solution-head strong {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #047857;
  font-size: 14px;
}
.ls-apply-btn {
  padding: 6px 11px;
  border-radius: 8px;
  border: 1px solid #a7f3d0;
  background: #fff;
  color: #047857;
  font-size: 12px;
  font-weight: 600;
}
.ls-apply-btn:hover {
  background: #d1fae5;
}
.ls-solution-code {
  margin: 0;
  padding: 12px 14px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid #d5e7e0;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.55;
}
.ls-solution-explain span {
  display: block;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: #047857;
  margin-bottom: 6px;
}
.ls-solution-explain ul {
  margin: 0;
  padding-left: 18px;
  display: grid;
  gap: 4px;
  font-size: 13.5px;
  line-height: 1.55;
}
.ls-error-box {
  border-radius: 12px;
  border: 1px solid #fecaca;
  background: #fef2f2;
  padding: 12px 14px;
  display: grid;
  gap: 8px;
  color: #b91c1c;
}
.ls-error-box strong {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13.5px;
}
.ls-error-box pre {
  margin: 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: #fff;
  border: 1px solid #fecaca;
  font-size: 12px;
  white-space: pre-wrap;
  overflow-x: auto;
}
.ls-results {
  border-radius: 14px;
  border: 1px solid var(--line);
  background: #fbfcff;
  overflow: hidden;
}
.ls-results-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 14px;
  font-size: 13.5px;
}
.ls-results-head strong {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.ls-results-head.ok {
  background: #ecfdf5;
  color: #047857;
}
.ls-results-head.fail {
  background: #fff7ed;
  color: #c2410c;
}
.ls-test-list {
  list-style: none;
  margin: 0;
  padding: 8px 14px 12px;
  display: grid;
  gap: 8px;
}
.ls-test-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 9px;
  font-size: 13px;
}
.ls-test-item.ok {
  background: #f0fdf4;
  color: #166534;
}
.ls-test-item.fail {
  background: #fef2f2;
  color: #991b1b;
}
.ls-test-item div {
  display: grid;
  gap: 2px;
}
.ls-test-item small {
  font-size: 12px;
  opacity: 0.85;
}
.ls-print-logs {
  border-top: 1px solid var(--line);
  padding: 10px 14px;
  font-size: 12px;
  color: var(--muted);
}
.ls-print-logs pre {
  margin: 6px 0 0;
  padding: 8px 10px;
  border-radius: 8px;
  background: #fff;
  border: 1px solid var(--line);
  color: var(--text);
  white-space: pre-wrap;
}
</style>
