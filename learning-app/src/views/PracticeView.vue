<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { loadFlashcards, normalize, readerPath } from "../services/content";
import {
  QUIZ_BANK,
  QUIZ_STAGES,
  type Difficulty,
  type QuizQuestion,
  type QuizType,
} from "../data/quiz-bank";
import {
  INTERVIEW_BANK,
  INTERVIEW_CATEGORIES,
  type InterviewCategory,
  type InterviewLevel,
} from "../data/interview-bank";
import type { Flashcard } from "../types";
import AppIcon from "../components/AppIcon.vue";
import InlineText from "../components/InlineText.vue";

type PracticeTab = "exam" | "interview" | "drills";
type QuizMode = "practice" | "mock";
type OptionKey = "A" | "B" | "C" | "D";

const STORAGE_QUIZ = "ai-path-quiz-solved-v1";
const STORAGE_BEST_MOCK = "ai-path-mock-best-v1";
const STORAGE_INTERVIEW = "ai-path-interview-done-v1";
const STORAGE_DRILLS = "ai-path-flashcards-known-v1";

function loadSet(key: string): Set<string> {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return new Set();
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed)
      ? new Set(parsed.filter((item): item is string => typeof item === "string"))
      : new Set();
  } catch {
    return new Set();
  }
}

function saveSet(key: string, value: Set<string>) {
  try {
    localStorage.setItem(key, JSON.stringify([...value]));
  } catch {
    /* Trình duyệt chặn localStorage. */
  }
}

const route = useRoute();
const router = useRouter();

function parseTab(raw: unknown): PracticeTab {
  if (raw === "interview" || raw === "drills") return raw;
  return "exam";
}

const activeTab = ref<PracticeTab>(parseTab(route.query.tab));
watch(
  () => route.query.tab,
  (next) => {
    activeTab.value = parseTab(next);
  },
);

function selectTab(tab: PracticeTab) {
  activeTab.value = tab;
  router.replace({
    path: "/practice",
    query: tab === "exam" ? {} : { tab },
  });
}

/* =========================================================
   TAB 1: THI TRẮC NGHIỆM & TỰ LUẬN (LUYỆN TỪNG CÂU + THI THỬ)
   ========================================================= */
const quizMode = ref<QuizMode>("practice");
const stageFilter = ref("all");
const typeFilter = ref<"all" | QuizType>("all");
const difficultyFilter = ref<"all" | Difficulty>("all");
const onlyUnsolved = ref(false);
const shuffledQuizIds = ref<string[] | null>(null);
const solvedIds = ref<Set<string>>(loadSet(STORAGE_QUIZ));

const practiceIndex = ref(0);
const practicePaletteOpen = ref(false);
const mockPaletteOpen = ref(false);
const selectedOptions = ref<Record<string, OptionKey[]>>({});
const writtenAnswers = ref<Record<string, string>>({});
const checkedPractice = ref<Record<string, boolean>>({});

const filteredQuiz = computed(() => {
  const list = QUIZ_BANK.filter((q) => {
    if (stageFilter.value !== "all" && q.stageId !== stageFilter.value)
      return false;
    if (typeFilter.value !== "all" && q.type !== typeFilter.value) return false;
    if (
      difficultyFilter.value !== "all" &&
      q.difficulty !== difficultyFilter.value
    )
      return false;
    if (onlyUnsolved.value && solvedIds.value.has(q.id)) return false;
    return true;
  });
  if (!shuffledQuizIds.value) return list;
  const rank = new Map(shuffledQuizIds.value.map((id, i) => [id, i]));
  return [...list].sort(
    (a, b) => (rank.get(a.id) ?? 9999) - (rank.get(b.id) ?? 9999),
  );
});

watch([stageFilter, typeFilter, difficultyFilter, onlyUnsolved], () => {
  practiceIndex.value = 0;
});
watch(filteredQuiz, (list) => {
  if (practiceIndex.value >= list.length)
    practiceIndex.value = Math.max(0, list.length - 1);
});

const currentQuiz = computed(() => filteredQuiz.value[practiceIndex.value] ?? null);

const solvedInFiltered = computed(
  () => filteredQuiz.value.filter((q) => solvedIds.value.has(q.id)).length,
);

const practiceProgressPercent = computed(() =>
  filteredQuiz.value.length
    ? Math.round((solvedInFiltered.value / filteredQuiz.value.length) * 100)
    : 0,
);

function jumpPractice(event: Event) {
  const raw = Number((event.target as HTMLInputElement).value);
  if (!Number.isFinite(raw) || !filteredQuiz.value.length) return;
  const clamped = Math.max(1, Math.min(filteredQuiz.value.length, Math.round(raw)));
  practiceIndex.value = clamped - 1;
}

function shufflePractice() {
  const ids = QUIZ_BANK.map((q) => q.id);
  for (let i = ids.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [ids[i], ids[j]] = [ids[j]!, ids[i]!];
  }
  shuffledQuizIds.value = ids;
  practiceIndex.value = 0;
}

function toggleOption(question: QuizQuestion, key: OptionKey) {
  if (quizMode.value === "practice" && checkedPractice.value[question.id]) return;
  if (quizMode.value === "mock" && mockSubmitted.value) return;
  const current = selectedOptions.value[question.id] ?? [];
  if (question.type === "single") {
    selectedOptions.value = { ...selectedOptions.value, [question.id]: [key] };
  } else {
    const exists = current.includes(key);
    const next = exists
      ? current.filter((item) => item !== key)
      : [...current, key].sort();
    selectedOptions.value = { ...selectedOptions.value, [question.id]: next };
  }
}

function evaluateRubric(question: QuizQuestion, answerText: string) {
  const norm = normalize(answerText || "");
  const items = (question.rubric ?? []).map((item) => ({
    label: item.label,
    hit: item.keywords.some((kw) => norm.includes(normalize(kw))),
  }));
  const hits = items.filter((item) => item.hit).length;
  return {
    items,
    hits,
    total: items.length,
    ratio: items.length ? hits / items.length : 0,
  };
}

function isChoiceCorrect(question: QuizQuestion): boolean {
  const picked = [...(selectedOptions.value[question.id] ?? [])].sort();
  const expected = [...(question.correctKeys ?? [])].sort();
  return (
    picked.length === expected.length &&
    picked.every((val, idx) => val === expected[idx])
  );
}

function questionScore(question: QuizQuestion): number {
  if (question.type === "written") {
    const text = (writtenAnswers.value[question.id] ?? "").trim();
    if (!text) return 0;
    const result = evaluateRubric(question, text);
    return result.ratio;
  }
  return isChoiceCorrect(question) ? 1 : 0;
}

function isQuestionAnswered(question: QuizQuestion): boolean {
  if (question.type === "written")
    return (writtenAnswers.value[question.id] ?? "").trim().length > 0;
  return (selectedOptions.value[question.id]?.length ?? 0) > 0;
}

function checkCurrentPractice() {
  const q = currentQuiz.value;
  if (!q) return;
  checkedPractice.value = { ...checkedPractice.value, [q.id]: true };
  if (questionScore(q) >= 0.6) {
    const next = new Set(solvedIds.value);
    next.add(q.id);
    solvedIds.value = next;
    saveSet(STORAGE_QUIZ, next);
  }
}

function markPracticeSolved(id: string, solved: boolean) {
  const next = new Set(solvedIds.value);
  if (solved) next.add(id);
  else next.delete(id);
  solvedIds.value = next;
  saveSet(STORAGE_QUIZ, next);
}

function resetPracticeQuestion(id: string) {
  const nextChecked = { ...checkedPractice.value };
  delete nextChecked[id];
  checkedPractice.value = nextChecked;
  const nextSel = { ...selectedOptions.value };
  delete nextSel[id];
  selectedOptions.value = nextSel;
  const nextWritten = { ...writtenAnswers.value };
  delete nextWritten[id];
  writtenAnswers.value = nextWritten;
}

function typeLabel(type: QuizType) {
  return type === "single"
    ? "Chọn 1 đáp án (A/B/C/D)"
    : type === "multi"
      ? "Chọn nhiều đáp án"
      : "Tự luận viết tay";
}

function optionState(
  question: QuizQuestion,
  key: OptionKey,
  showResult: boolean,
) {
  const picked = selectedOptions.value[question.id]?.includes(key) ?? false;
  if (!showResult) return picked ? "selected" : "";
  const isCorrect = question.correctKeys?.includes(key) ?? false;
  if (isCorrect && picked) return "correct";
  if (isCorrect && !picked) return "missed";
  if (!isCorrect && picked) return "wrong";
  return "";
}

/* ----- Mock Exam (Thi thử tính giờ) ----- */
const mockStage = ref("all");
const mockLength = ref(10);
const mockMix = ref<"all" | "choice">("all");
const mockActive = ref(false);
const mockSubmitted = ref(false);
const mockQuestions = ref<QuizQuestion[]>([]);
const mockIndex = ref(0);
const mockElapsed = ref(0);
const bestMockScore = ref<number | null>(
  (() => {
    try {
      const v = Number(localStorage.getItem(STORAGE_BEST_MOCK));
      return Number.isFinite(v) && v > 0 ? v : null;
    } catch {
      return null;
    }
  })(),
);
let mockTimer: ReturnType<typeof setInterval> | null = null;

function stopMockTimer() {
  if (mockTimer) {
    clearInterval(mockTimer);
    mockTimer = null;
  }
}

function startMockExam() {
  const pool = QUIZ_BANK.filter((q) => {
    if (mockStage.value !== "all" && q.stageId !== mockStage.value)
      return false;
    if (mockMix.value === "choice" && q.type === "written") return false;
    return true;
  });
  const copy = [...pool];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j]!, copy[i]!];
  }
  const picked = copy.slice(0, Math.min(mockLength.value, copy.length));
  // Reset answers for selected exam questions
  const nextSel = { ...selectedOptions.value };
  const nextWritten = { ...writtenAnswers.value };
  for (const q of picked) {
    delete nextSel[q.id];
    delete nextWritten[q.id];
  }
  selectedOptions.value = nextSel;
  writtenAnswers.value = nextWritten;
  mockQuestions.value = picked;
  mockIndex.value = 0;
  mockElapsed.value = 0;
  mockSubmitted.value = false;
  mockActive.value = true;
  stopMockTimer();
  mockTimer = setInterval(() => {
    mockElapsed.value++;
  }, 1000);
}

function submitMockExam() {
  stopMockTimer();
  mockSubmitted.value = true;
  const score10 = mockSummary.value.score10;
  if (bestMockScore.value === null || score10 > bestMockScore.value) {
    bestMockScore.value = score10;
    try {
      localStorage.setItem(STORAGE_BEST_MOCK, String(score10));
    } catch {
      /* Bỏ qua */
    }
  }
  const nextSolved = new Set(solvedIds.value);
  for (const q of mockQuestions.value) {
    if (questionScore(q) >= 0.6) nextSolved.add(q.id);
  }
  solvedIds.value = nextSolved;
  saveSet(STORAGE_QUIZ, nextSolved);
}

const currentMockQuestion = computed(
  () => mockQuestions.value[mockIndex.value] ?? null,
);

const mockAnsweredCount = computed(
  () => mockQuestions.value.filter((q) => isQuestionAnswered(q)).length,
);

const mockSummary = computed(() => {
  const total = mockQuestions.value.length || 1;
  let earned = 0;
  const byStage = new Map<
    string,
    { label: string; earned: number; total: number }
  >();
  for (const q of mockQuestions.value) {
    const s = questionScore(q);
    earned += s;
    const prev = byStage.get(q.stageId) ?? {
      label: q.stageLabel,
      earned: 0,
      total: 0,
    };
    prev.earned += s;
    prev.total += 1;
    byStage.set(q.stageId, prev);
  }
  const score10 = Math.round((earned / total) * 100) / 10;
  const percent = Math.round((earned / total) * 100);
  const verdict =
    percent >= 85
      ? "Xuất sắc — sẵn sàng phỏng vấn!"
      : percent >= 65
        ? "Khá vững — ôn thêm các chặng còn yếu"
        : "Cần ôn lại nền tảng và thử lại lượt mới";
  return {
    earned: Math.round(earned * 10) / 10,
    total,
    score10,
    percent,
    verdict,
    breakdown: [...byStage.values()].map((item) => ({
      ...item,
      percent: Math.round((item.earned / item.total) * 100),
    })),
  };
});

function formatDuration(seconds: number) {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

/* =========================================================
   TAB 2: NGÂN HÀNG CÂU HỎI PHỎNG VẤN AI ENGINEER
   ========================================================= */
const ivQuery = ref("");
const ivCategory = ref<"all" | InterviewCategory>("all");
const ivLevel = ref<"all" | InterviewLevel>("all");
const ivOnlyHot = ref(false);
const ivDoneIds = ref<Set<string>>(loadSet(STORAGE_INTERVIEW));
const ivOpenId = ref<string | null>(INTERVIEW_BANK[0]?.id ?? null);
const ivRevealIds = ref<Record<string, boolean>>({});
const ivDrafts = ref<Record<string, string>>({});

const filteredInterviews = computed(() => {
  const q = normalize(ivQuery.value);
  return INTERVIEW_BANK.filter((item) => {
    if (ivCategory.value !== "all" && item.category !== ivCategory.value)
      return false;
    if (ivLevel.value !== "all" && item.level !== ivLevel.value) return false;
    if (ivOnlyHot.value && !item.hot) return false;
    if (!q) return true;
    const haystack = normalize(
      `${item.question} ${item.category} ${item.interviewerIntent} ${item.answerStructure.join(" ")}`,
    );
    return q.split(/\s+/).every((term) => haystack.includes(term));
  });
});

function toggleInterviewDone(id: string) {
  const next = new Set(ivDoneIds.value);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  ivDoneIds.value = next;
  saveSet(STORAGE_INTERVIEW, next);
}

/* =========================================================
   TAB 3: LUYỆN VIẾT 425 CÂU TỰ KIỂM TRA THEO BÀI HỌC
   ========================================================= */
const drills = ref<Flashcard[]>([]);
const drillsLoading = ref(false);
const drillsError = ref("");
const drillGroup = ref("all");
const drillOnlyUnmastered = ref(false);
const drillShuffleOrder = ref<string[] | null>(null);
const drillIndex = ref(0);
const drillDraft = ref("");
const drillRevealed = ref(false);
const drillKnownIds = ref<Set<string>>(loadSet(STORAGE_DRILLS));

async function ensureDrillsLoaded() {
  if (drills.value.length || drillsLoading.value) return;
  drillsLoading.value = true;
  drillsError.value = "";
  try {
    drills.value = await loadFlashcards();
  } catch (cause) {
    drillsError.value =
      cause instanceof Error
        ? cause.message
        : "Chưa tải được bộ câu tự kiểm tra.";
  } finally {
    drillsLoading.value = false;
  }
}

watch(
  activeTab,
  (tab) => {
    if (tab === "drills") ensureDrillsLoaded();
  },
  { immediate: true },
);

const drillGroups = computed(() => {
  const map = new Map<string, { id: string; label: string; count: number }>();
  for (const card of drills.value) {
    const existing = map.get(card.courseId);
    if (existing) existing.count++;
    else
      map.set(card.courseId, {
        id: card.courseId,
        label: card.groupLabel,
        count: 1,
      });
  }
  return [...map.values()];
});

const drillDeck = computed(() => {
  const list = drills.value.filter((card) => {
    if (drillGroup.value !== "all" && card.courseId !== drillGroup.value)
      return false;
    if (drillOnlyUnmastered.value && drillKnownIds.value.has(card.id))
      return false;
    return true;
  });
  if (!drillShuffleOrder.value) return list;
  const rank = new Map(drillShuffleOrder.value.map((id, i) => [id, i]));
  return [...list].sort(
    (a, b) => (rank.get(a.id) ?? 99999) - (rank.get(b.id) ?? 99999),
  );
});

const currentDrill = computed(() => drillDeck.value[drillIndex.value] ?? null);

watch([drillGroup, drillOnlyUnmastered], () => {
  drillIndex.value = 0;
  drillDraft.value = "";
  drillRevealed.value = false;
});

function shuffleDrills() {
  const ids = drills.value.map((c) => c.id);
  for (let i = ids.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [ids[i], ids[j]] = [ids[j]!, ids[i]!];
  }
  drillShuffleOrder.value = ids;
  drillIndex.value = 0;
  drillDraft.value = "";
  drillRevealed.value = false;
}

function stepDrill(delta: number) {
  if (!drillDeck.value.length) return;
  drillIndex.value =
    (drillIndex.value + delta + drillDeck.value.length) %
    drillDeck.value.length;
  drillDraft.value = "";
  drillRevealed.value = false;
}

function markDrill(known: boolean) {
  const card = currentDrill.value;
  if (!card) return;
  const next = new Set(drillKnownIds.value);
  if (known) next.add(card.id);
  else next.delete(card.id);
  drillKnownIds.value = next;
  saveSet(STORAGE_DRILLS, next);
  drillDraft.value = "";
  drillRevealed.value = false;
  if (drillOnlyUnmastered.value && known) {
    if (drillIndex.value >= drillDeck.value.length) drillIndex.value = 0;
  } else {
    stepDrill(1);
  }
}

onMounted(() => {
  if (activeTab.value === "drills") ensureDrillsLoaded();
});
onBeforeUnmount(stopMockTimer);
</script>

<template>
  <div class="page practice-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">LUYỆN THI · TRẮC NGHIỆM · PHỎNG VẤN AI ENGINEER</p>
        <h1>Luyện thi &amp; Phỏng vấn<span class="heading-dot">.</span></h1>
        <p>
          Làm đề trắc nghiệm chọn 1 hoặc nhiều đáp án, viết tự luận chấm ý chính
          và ôn trọn bộ câu hỏi phỏng vấn thực tế theo từng cấp độ.
        </p>
      </div>
      <div class="knowledge-tabs" role="tablist" aria-label="Chế độ luyện tập">
        <button
          role="tab"
          :aria-selected="activeTab === 'exam'"
          :class="{ active: activeTab === 'exam' }"
          @click="selectTab('exam')"
        >
          <AppIcon name="ClipboardCheck" :size="15" />Trắc nghiệm &amp; Thi thử
          <span class="tab-pill">{{ QUIZ_BANK.length }}</span>
        </button>
        <button
          role="tab"
          :aria-selected="activeTab === 'interview'"
          :class="{ active: activeTab === 'interview' }"
          @click="selectTab('interview')"
        >
          <AppIcon name="MessageSquareQuote" :size="15" />Phỏng vấn AI Engineer
          <span class="tab-pill">{{ INTERVIEW_BANK.length }}</span>
        </button>
        <button
          role="tab"
          :aria-selected="activeTab === 'drills'"
          :class="{ active: activeTab === 'drills' }"
          @click="selectTab('drills')"
        >
          <AppIcon name="NotebookPen" :size="15" />Tự luận theo bài
          <span class="tab-pill">{{ drills.length || 425 }}</span>
        </button>
      </div>
    </div>

    <!-- ==================== TAB 1: QUIZ & MOCK EXAM ==================== -->
    <template v-if="activeTab === 'exam'">
      <div class="pr-mode-bar">
        <div class="pr-mode-switch" role="group" aria-label="Kiểu làm bài">
          <button
            type="button"
            :class="{ active: quizMode === 'practice' }"
            @click="quizMode = 'practice'"
          >
            <AppIcon name="CheckCircle2" :size="15" />Luyện từng câu (Chấm ngay)
          </button>
          <button
            type="button"
            :class="{ active: quizMode === 'mock' }"
            @click="quizMode = 'mock'"
          >
            <AppIcon name="Timer" :size="15" />Thi thử tính giờ (Nộp bài chấm điểm)
          </button>
        </div>

        <div class="pr-stats-pills">
          <span class="pr-stat-pill"
            ><AppIcon name="Award" :size="15" />Đã giải đúng:
            <strong>{{ solvedIds.size }} / {{ QUIZ_BANK.length }}</strong></span
          >
          <span v-if="bestMockScore !== null" class="pr-stat-pill accent"
            >Điểm thi thử cao nhất: <strong>{{ bestMockScore }} / 10</strong></span
          >
        </div>
      </div>

      <!-- SUB-MODE A: LUYỆN TỪNG CÂU -->
      <template v-if="quizMode === 'practice'">
        <div class="pr-filter-card">
          <div class="pr-filter-bar">
            <select v-model="stageFilter" aria-label="Lọc theo chặng">
              <option v-for="s in QUIZ_STAGES" :key="s.id" :value="s.id">
                {{ s.label }}
              </option>
            </select>
            <select v-model="typeFilter" aria-label="Lọc theo dạng câu hỏi">
              <option value="all">Tất cả 3 dạng câu hỏi</option>
              <option value="single">Chọn 1 đáp án (A/B/C/D)</option>
              <option value="multi">Chọn nhiều đáp án</option>
              <option value="written">Tự luận viết tay</option>
            </select>
            <select v-model="difficultyFilter" aria-label="Lọc theo độ khó">
              <option value="all">Mọi độ khó</option>
              <option value="Cơ bản">Cơ bản</option>
              <option value="Trung bình">Trung bình</option>
              <option value="Nâng cao">Nâng cao</option>
            </select>
            <label class="pr-check-inline">
              <input v-model="onlyUnsolved" type="checkbox" />
              <span>Chỉ câu chưa đạt</span>
            </label>
            <button type="button" class="pr-ghost-btn" @click="shufflePractice">
              <AppIcon name="Shuffle" :size="14" />Xáo đề
            </button>
          </div>

          <div v-if="filteredQuiz.length" class="pr-nav-strip">
            <div class="pr-nav-stepper">
              <button
                type="button"
                class="pr-step-btn"
                aria-label="Câu trước"
                :disabled="practiceIndex === 0"
                @click="practiceIndex--"
              >
                <AppIcon name="ArrowLeft" :size="15" />
              </button>
              <label class="pr-jump-wrap">
                <span>Câu</span>
                <input
                  type="number"
                  min="1"
                  :max="filteredQuiz.length"
                  :value="practiceIndex + 1"
                  aria-label="Nhập số thứ tự câu"
                  @change="jumpPractice"
                />
                <span>/ {{ filteredQuiz.length }}</span>
              </label>
              <button
                type="button"
                class="pr-step-btn"
                aria-label="Câu tiếp theo"
                :disabled="practiceIndex >= filteredQuiz.length - 1"
                @click="practiceIndex++"
              >
                <AppIcon name="ArrowRight" :size="15" />
              </button>
            </div>

            <div class="pr-nav-progress">
              <div class="pr-mini-track">
                <div
                  class="pr-mini-fill"
                  :style="{ width: practiceProgressPercent + '%' }"
                ></div>
              </div>
              <small
                >Đạt {{ solvedInFiltered }}/{{ filteredQuiz.length }} ({{
                  practiceProgressPercent
                }}%)</small
              >
            </div>

            <button
              type="button"
              class="pr-palette-toggle"
              :aria-expanded="practicePaletteOpen"
              @click="practicePaletteOpen = !practicePaletteOpen"
            >
              <AppIcon name="List" :size="14" />
              <span>{{
                practicePaletteOpen ? "Ẩn danh sách câu" : "Chọn nhanh câu"
              }}</span>
              <AppIcon
                :name="practicePaletteOpen ? 'ChevronDown' : 'ChevronRight'"
                :size="14"
              />
            </button>
          </div>

          <div
            v-if="filteredQuiz.length && practicePaletteOpen"
            class="pr-palette-drawer"
          >
            <div class="pr-palette-legend">
              <span><i class="lg-dot active"></i>Đang xem</span>
              <span><i class="lg-dot solved"></i>Đã đạt</span>
              <span><i class="lg-dot wrong"></i>Chưa đúng</span>
              <span><i class="lg-dot"></i>Chưa làm</span>
            </div>
            <div class="pr-question-map">
              <button
                v-for="(q, idx) in filteredQuiz"
                :key="q.id"
                type="button"
                class="pr-q-dot"
                :class="{
                  active: idx === practiceIndex,
                  solved: solvedIds.has(q.id),
                  wrong: checkedPractice[q.id] && questionScore(q) < 0.6,
                }"
                @click="
                  practiceIndex = idx;
                  practicePaletteOpen = false;
                "
              >
                {{ idx + 1 }}
              </button>
            </div>
          </div>
        </div>

        <article v-if="currentQuiz" class="pr-card">
          <header class="pr-card-head">
            <div class="pr-badges">
              <span class="pr-badge stage">{{ currentQuiz.stageLabel }}</span>
              <span class="pr-badge type">{{ typeLabel(currentQuiz.type) }}</span>
              <span class="pr-badge diff">{{ currentQuiz.difficulty }}</span>
            </div>
            <span class="pr-counter"
              >Câu {{ practiceIndex + 1 }} / {{ filteredQuiz.length }}</span
            >
          </header>

          <h2 class="pr-prompt"><InlineText :text="currentQuiz.prompt" /></h2>

          <!-- Options for single & multi -->
          <div v-if="currentQuiz.options" class="pr-options">
            <button
              v-for="opt in currentQuiz.options"
              :key="opt.key"
              type="button"
              class="pr-option"
              :class="[
                optionState(
                  currentQuiz,
                  opt.key,
                  !!checkedPractice[currentQuiz.id],
                ),
                { multi: currentQuiz.type === 'multi' },
              ]"
              @click="toggleOption(currentQuiz, opt.key)"
            >
              <span class="pr-opt-key">{{ opt.key }}</span>
              <span class="pr-opt-text"><InlineText :text="opt.text" /></span>
            </button>
          </div>

          <!-- Written free response -->
          <div v-else class="pr-written-box">
            <label class="sr-only" for="practice-written"
              >Câu trả lời tự luận</label
            >
            <textarea
              id="practice-written"
              :value="writtenAnswers[currentQuiz.id] ?? ''"
              rows="5"
              placeholder="Viết câu trả lời của bạn (gạch đầu dòng các ý chính càng rõ ràng càng tốt)..."
              @input="
                writtenAnswers = {
                  ...writtenAnswers,
                  [currentQuiz.id]: ($event.target as HTMLTextAreaElement).value,
                }
              "
            ></textarea>
            <small class="pr-written-hint"
              >Hệ thống sẽ tự đối chiếu các ý chính (rubric) trong bài viết của
              bạn với đáp án kỹ sư chuẩn.</small
            >
          </div>

          <!-- Result & Explanation -->
          <div v-if="checkedPractice[currentQuiz.id]" class="pr-feedback">
            <template v-if="currentQuiz.type !== 'written'">
              <div
                class="pr-verdict"
                :class="isChoiceCorrect(currentQuiz) ? 'ok' : 'bad'"
              >
                <AppIcon
                  :name="
                    isChoiceCorrect(currentQuiz)
                      ? 'CheckCircle2'
                      : 'AlertTriangle'
                  "
                  :size="18"
                />
                <strong v-if="isChoiceCorrect(currentQuiz)"
                  >Chính xác! Bạn chọn đúng đáp án
                  {{ currentQuiz.correctKeys?.join(", ") }}.</strong
                >
                <strong v-else
                  >Chưa chính xác — Đáp án đúng là:
                  {{ currentQuiz.correctKeys?.join(", ") }}.</strong
                >
              </div>
            </template>

            <template v-else>
              <div
                class="pr-verdict"
                :class="questionScore(currentQuiz) >= 0.6 ? 'ok' : 'warn'"
              >
                <AppIcon name="ClipboardCheck" :size="18" />
                <strong
                  >Đối chiếu ý chính tự động: đạt
                  {{
                    evaluateRubric(
                      currentQuiz,
                      writtenAnswers[currentQuiz.id] ?? "",
                    ).hits
                  }}
                  /
                  {{
                    evaluateRubric(
                      currentQuiz,
                      writtenAnswers[currentQuiz.id] ?? "",
                    ).total
                  }}
                  tiêu chí</strong
                >
              </div>
              <ul class="pr-rubric-list">
                <li
                  v-for="item in evaluateRubric(
                    currentQuiz,
                    writtenAnswers[currentQuiz.id] ?? '',
                  ).items"
                  :key="item.label"
                  :class="{ hit: item.hit }"
                >
                  <AppIcon
                    :name="item.hit ? 'CheckCircle2' : 'HelpCircle'"
                    :size="15"
                  />
                  <span>{{ item.label }}</span>
                </li>
              </ul>
              <div class="pr-sample-answer">
                <span>ĐÁP ÁN CHUẨN KỸ SƯ</span>
                <p><InlineText :text="currentQuiz.sampleAnswer ?? ''" /></p>
              </div>
            </template>

            <div class="pr-explanation">
              <strong>Giải thích:</strong>
              <InlineText :text="currentQuiz.explanation" />
            </div>

            <div class="pr-feedback-links">
              <RouterLink
                class="text-button"
                :to="readerPath(currentQuiz.sourcePath)"
                >Mở bài học gốc để ôn lại
                <AppIcon name="ArrowUpRight" :size="15"
              /></RouterLink>
              <button
                v-if="currentQuiz.type === 'written'"
                type="button"
                class="pr-ghost-btn"
                @click="
                  markPracticeSolved(
                    currentQuiz.id,
                    !solvedIds.has(currentQuiz.id),
                  )
                "
              >
                <AppIcon name="Check" :size="14" />{{
                  solvedIds.has(currentQuiz.id)
                    ? "Đã đánh dấu vững"
                    : "Tự đánh dấu đã vững"
                }}
              </button>
            </div>
          </div>

          <footer class="pr-card-foot">
            <div class="pr-foot-left">
              <button
                type="button"
                class="pr-ghost-btn"
                :disabled="practiceIndex === 0"
                @click="practiceIndex--"
              >
                <AppIcon name="ArrowLeft" :size="15" />Câu trước
              </button>
              <button
                type="button"
                class="pr-ghost-btn"
                :disabled="practiceIndex >= filteredQuiz.length - 1"
                @click="practiceIndex++"
              >
                Câu sau<AppIcon name="ArrowRight" :size="15" />
              </button>
            </div>
            <div class="pr-foot-right">
              <button
                v-if="checkedPractice[currentQuiz.id]"
                type="button"
                class="secondary-button"
                @click="resetPracticeQuestion(currentQuiz.id)"
              >
                <AppIcon name="RotateCcw" :size="15" />Làm lại câu này
              </button>
              <button
                v-else
                type="button"
                class="primary-button"
                :disabled="!isQuestionAnswered(currentQuiz)"
                @click="checkCurrentPractice"
              >
                <AppIcon name="Check" :size="16" />Kiểm tra đáp án
              </button>
            </div>
          </footer>
        </article>

        <div v-else class="empty-state">
          <AppIcon name="Award" :size="38" />
          <h2>Không còn câu nào khớp bộ lọc</h2>
          <p>
            Bạn đã làm hết các câu trong phạm vi này — tắt bộ lọc "Chỉ câu chưa
            đạt" để ôn lại.
          </p>
          <button
            type="button"
            class="primary-button"
            @click="
              stageFilter = 'all';
              typeFilter = 'all';
              difficultyFilter = 'all';
              onlyUnsolved = false;
            "
          >
            Hiện toàn bộ câu hỏi
          </button>
        </div>
      </template>

      <!-- SUB-MODE B: THI THỬ TÍNH GIỜ -->
      <template v-else>
        <!-- Setup Screen -->
        <section v-if="!mockActive" class="pr-mock-setup">
          <div class="pr-mock-hero">
            <span class="pr-mock-icon"><AppIcon name="Timer" :size="28" /></span>
            <div>
              <h2>Tạo đề thi thử AI Engineer</h2>
              <p>
                Đề thi trộn ngẫu nhiên nhiều dạng câu hỏi, bấm giờ làm bài và
                tự động phân tích điểm mạnh/yếu theo từng chặng sau khi nộp.
              </p>
            </div>
          </div>

          <div class="pr-mock-grid">
            <label class="pr-field">
              <span>Phạm vi kiến thức</span>
              <select v-model="mockStage">
                <option v-for="s in QUIZ_STAGES" :key="s.id" :value="s.id">
                  {{ s.label }}
                </option>
              </select>
            </label>
            <label class="pr-field">
              <span>Số câu trong đề</span>
              <select v-model.number="mockLength">
                <option :value="10">10 câu (Đề nhanh)</option>
                <option :value="20">20 câu (Đề chuẩn)</option>
                <option :value="30">30 câu (Đề nâng cao)</option>
                <option :value="50">50 câu (Đề tổng ôn)</option>
                <option :value="999">Toàn bộ câu phù hợp</option>
              </select>
            </label>
            <label class="pr-field">
              <span>Cấu trúc câu hỏi</span>
              <select v-model="mockMix">
                <option value="all">
                  Đủ 3 dạng (A/B/C/D + Chọn nhiều + Tự luận)
                </option>
                <option value="choice">Chỉ trắc nghiệm (Chọn 1 &amp; Chọn nhiều)</option>
              </select>
            </label>
          </div>

          <button
            type="button"
            class="primary-button"
            @click="startMockExam"
          >
            <AppIcon name="Play" :size="17" />Bắt đầu làm đề thi thử
          </button>
        </section>

        <!-- Active Exam Screen -->
        <template v-else-if="!mockSubmitted && currentMockQuestion">
          <div class="pr-exam-topbar">
            <div class="pr-exam-timer">
              <AppIcon name="Timer" :size="17" />
              <strong>{{ formatDuration(mockElapsed) }}</strong>
              <span
                >Đã làm {{ mockAnsweredCount }} /
                {{ mockQuestions.length }} câu</span
              >
            </div>
            <div class="pr-exam-actions">
              <button
                v-if="mockQuestions.length > 20"
                type="button"
                class="pr-palette-toggle"
                @click="mockPaletteOpen = !mockPaletteOpen"
              >
                <AppIcon name="List" :size="14" />{{
                  mockPaletteOpen ? "Ẩn danh sách" : "Bảng câu hỏi"
                }}
              </button>
              <button
                type="button"
                class="pr-ghost-btn"
                @click="
                  stopMockTimer();
                  mockActive = false;
                "
              >
                Hủy đề
              </button>
              <button
                type="button"
                class="primary-button"
                @click="submitMockExam"
              >
                <AppIcon name="CheckCheck" :size="16" />Nộp bài &amp; Chấm điểm
              </button>
            </div>
          </div>

          <div
            v-if="mockQuestions.length <= 20 || mockPaletteOpen"
            class="pr-palette-drawer compact"
          >
            <div class="pr-question-map">
              <button
                v-for="(q, idx) in mockQuestions"
                :key="q.id"
                type="button"
                class="pr-q-dot"
                :class="{
                  active: idx === mockIndex,
                  answered: isQuestionAnswered(q),
                }"
                @click="
                  mockIndex = idx;
                  mockPaletteOpen = false;
                "
              >
                {{ idx + 1 }}
              </button>
            </div>
          </div>

          <article class="pr-card">
            <header class="pr-card-head">
              <div class="pr-badges">
                <span class="pr-badge stage">{{
                  currentMockQuestion.stageLabel
                }}</span>
                <span class="pr-badge type">{{
                  typeLabel(currentMockQuestion.type)
                }}</span>
              </div>
              <span class="pr-counter"
                >Câu {{ mockIndex + 1 }} / {{ mockQuestions.length }}</span
              >
            </header>

            <h2 class="pr-prompt">
              <InlineText :text="currentMockQuestion.prompt" />
            </h2>

            <div v-if="currentMockQuestion.options" class="pr-options">
              <button
                v-for="opt in currentMockQuestion.options"
                :key="opt.key"
                type="button"
                class="pr-option"
                :class="[
                  optionState(currentMockQuestion, opt.key, false),
                  { multi: currentMockQuestion.type === 'multi' },
                ]"
                @click="toggleOption(currentMockQuestion, opt.key)"
              >
                <span class="pr-opt-key">{{ opt.key }}</span>
                <span class="pr-opt-text"><InlineText :text="opt.text" /></span>
              </button>
            </div>

            <div v-else class="pr-written-box">
              <textarea
                :value="writtenAnswers[currentMockQuestion.id] ?? ''"
                rows="5"
                placeholder="Viết câu trả lời tự luận của bạn vào đây..."
                @input="
                  writtenAnswers = {
                    ...writtenAnswers,
                    [currentMockQuestion.id]: (
                      $event.target as HTMLTextAreaElement
                    ).value,
                  }
                "
              ></textarea>
            </div>

            <footer class="pr-card-foot">
              <button
                type="button"
                class="pr-ghost-btn"
                :disabled="mockIndex === 0"
                @click="mockIndex--"
              >
                <AppIcon name="ArrowLeft" :size="15" />Câu trước
              </button>
              <button
                v-if="mockIndex < mockQuestions.length - 1"
                type="button"
                class="primary-button"
                @click="mockIndex++"
              >
                Câu tiếp theo<AppIcon name="ArrowRight" :size="16" />
              </button>
              <button
                v-else
                type="button"
                class="primary-button"
                @click="submitMockExam"
              >
                <AppIcon name="CheckCheck" :size="16" />Nộp bài &amp; Xem điểm
              </button>
            </footer>
          </article>
        </template>

        <!-- Exam Results Screen -->
        <section v-else class="pr-result-shell">
          <div class="pr-score-card">
            <div class="pr-score-circle">
              <strong>{{ mockSummary.score10 }}</strong>
              <small>/ 10 điểm</small>
            </div>
            <div class="pr-score-info">
              <span class="eyebrow">KẾT QUẢ BÀI THI THỬ</span>
              <h2>{{ mockSummary.verdict }}</h2>
              <p>
                Đạt <strong>{{ mockSummary.earned }} / {{ mockSummary.total }}</strong>
                điểm ({{ mockSummary.percent }}%) trong thời gian
                <strong>{{ formatDuration(mockElapsed) }}</strong>.
              </p>
              <div class="pr-score-actions">
                <button
                  type="button"
                  class="primary-button"
                  @click="startMockExam"
                >
                  <AppIcon name="RotateCcw" :size="16" />Làm đề mới
                </button>
                <button
                  type="button"
                  class="secondary-button"
                  @click="mockActive = false"
                >
                  Đổi cấu hình đề
                </button>
              </div>
            </div>
          </div>

          <div class="pr-breakdown">
            <h3>Phân tích điểm mạnh / yếu theo chặng</h3>
            <div class="pr-breakdown-grid">
              <div
                v-for="row in mockSummary.breakdown"
                :key="row.label"
                class="pr-b-row"
              >
                <div class="pr-b-head">
                  <span>{{ row.label }}</span>
                  <strong>{{ row.percent }}%</strong>
                </div>
                <div class="pr-b-track">
                  <div
                    class="pr-b-fill"
                    :class="
                      row.percent >= 75
                        ? 'good'
                        : row.percent >= 50
                          ? 'mid'
                          : 'low'
                    "
                    :style="{ width: row.percent + '%' }"
                  ></div>
                </div>
              </div>
            </div>
          </div>

          <div class="pr-review-list">
            <h3>Chi tiết từng câu &amp; Giải thích</h3>
            <article
              v-for="(q, idx) in mockQuestions"
              :key="q.id"
              class="pr-review-item"
              :class="questionScore(q) >= 0.6 ? 'ok' : 'bad'"
            >
              <div class="pr-review-head">
                <strong
                  >Câu {{ idx + 1 }} · {{ q.stageLabel }} ({{
                    typeLabel(q.type)
                  }})</strong
                >
                <span class="pr-review-score"
                  >{{ Math.round(questionScore(q) * 100) }}%</span
                >
              </div>
              <p class="pr-review-q">{{ q.prompt }}</p>
              <p v-if="q.options" class="pr-review-ans">
                Bạn chọn:
                <strong>{{
                  (selectedOptions[q.id] ?? []).join(", ") || "(Bỏ trống)"
                }}</strong>
                · Đáp án đúng:
                <strong>{{ q.correctKeys?.join(", ") }}</strong>
              </p>
              <div v-else class="pr-sample-answer">
                <span>BÀI VIẾT CỦA BẠN</span>
                <p>{{ writtenAnswers[q.id] || "(Chưa viết câu trả lời)" }}</p>
                <span>ĐÁP ÁN CHUẨN</span>
                <p>{{ q.sampleAnswer }}</p>
              </div>
              <p class="pr-review-exp">{{ q.explanation }}</p>
              <RouterLink class="text-button" :to="readerPath(q.sourcePath)"
                >Ôn lại bài gốc <AppIcon name="ArrowUpRight" :size="14"
              /></RouterLink>
            </article>
          </div>
        </section>
      </template>
    </template>

    <!-- ==================== TAB 2: INTERVIEW QUESTIONS ==================== -->
    <template v-else-if="activeTab === 'interview'">
      <div class="pr-iv-toolbar">
        <div class="pr-iv-search">
          <AppIcon name="Search" :size="17" />
          <input
            v-model="ivQuery"
            type="search"
            aria-label="Tìm câu hỏi phỏng vấn"
            placeholder="Tìm theo chủ đề: RAG, leakage, LoRA, ByteTrack, WebRTC, Docker, OOM…"
          />
        </div>
        <select v-model="ivLevel" aria-label="Lọc cấp độ phỏng vấn">
          <option value="all">Mọi cấp độ (Junior / Mid / Senior)</option>
          <option value="Junior">Junior / Fresher</option>
          <option value="Mid">Mid-level</option>
          <option value="Senior">Senior / System Design</option>
        </select>
        <label class="pr-check-inline">
          <input v-model="ivOnlyHot" type="checkbox" />
          <span>Chỉ câu Hay hỏi</span>
        </label>
        <span class="pr-stat-pill"
          ><AppIcon name="CheckCircle2" :size="15" />Đã luyện:
          <strong>{{ ivDoneIds.size }} / {{ INTERVIEW_BANK.length }}</strong></span
        >
      </div>

      <div class="pr-cat-pills" role="group" aria-label="Lọc nhóm phỏng vấn">
        <button
          v-for="cat in INTERVIEW_CATEGORIES"
          :key="cat"
          type="button"
          class="pr-cat-pill"
          :class="{ active: ivCategory === cat }"
          @click="ivCategory = cat"
        >
          {{ cat === "all" ? "Tất cả chủ đề" : cat }}
        </button>
      </div>

      <div v-if="filteredInterviews.length" class="pr-iv-list">
        <article
          v-for="item in filteredInterviews"
          :key="item.id"
          class="pr-iv-card"
          :class="{ open: ivOpenId === item.id, done: ivDoneIds.has(item.id) }"
        >
          <div
            class="pr-iv-head"
            role="button"
            tabindex="0"
            @click="ivOpenId = ivOpenId === item.id ? null : item.id"
            @keydown.enter="ivOpenId = ivOpenId === item.id ? null : item.id"
          >
            <div class="pr-iv-head-main">
              <div class="pr-badges">
                <span class="pr-badge stage">{{ item.category }}</span>
                <span
                  class="pr-badge level"
                  :class="'lvl-' + item.level.toLowerCase()"
                  >{{ item.level }}</span
                >
                <span v-if="item.hot" class="pr-badge hot"
                  ><AppIcon name="Flame" :size="12" />Hay hỏi</span
                >
              </div>
              <h3><InlineText :text="item.question" /></h3>
            </div>
            <div class="pr-iv-head-right" @click.stop>
              <button
                type="button"
                class="pr-done-toggle"
                :class="{ active: ivDoneIds.has(item.id) }"
                @click="toggleInterviewDone(item.id)"
              >
                <AppIcon name="Check" :size="14" />{{
                  ivDoneIds.has(item.id) ? "Đã luyện" : "Đánh dấu xong"
                }}
              </button>
              <button
                type="button"
                class="icon-button"
                :aria-label="
                  ivOpenId === item.id ? 'Thu gọn câu hỏi' : 'Mở câu hỏi'
                "
                @click="ivOpenId = ivOpenId === item.id ? null : item.id"
              >
                <AppIcon
                  :name="ivOpenId === item.id ? 'ChevronDown' : 'ChevronRight'"
                  :size="18"
                />
              </button>
            </div>
          </div>

          <div v-if="ivOpenId === item.id" class="pr-iv-body">
            <div class="pr-iv-intent">
              <AppIcon name="Target" :size="16" />
              <div>
                <strong>Người phỏng vấn đang kiểm tra gì?</strong>
                <p>{{ item.interviewerIntent }}</p>
              </div>
            </div>

            <div class="pr-written-box">
              <label :for="'draft-' + item.id" class="pr-draft-label"
                >Thử tự gạch ý trả lời trước khi mở gợi ý (không bắt buộc):</label
              >
              <textarea
                :id="'draft-' + item.id"
                :value="ivDrafts[item.id] ?? ''"
                rows="3"
                placeholder="Ghi nhanh 3 ý chính bạn sẽ nói với nhà tuyển dụng..."
                @input="
                  ivDrafts = {
                    ...ivDrafts,
                    [item.id]: ($event.target as HTMLTextAreaElement).value,
                  }
                "
              ></textarea>
            </div>

            <button
              type="button"
              class="secondary-button"
              @click="
                ivRevealIds = {
                  ...ivRevealIds,
                  [item.id]: !ivRevealIds[item.id],
                }
              "
            >
              <AppIcon name="Lightbulb" :size="16" />{{
                ivRevealIds[item.id]
                  ? "Ẩn khung trả lời chuẩn"
                  : "Xem khung trả lời chuẩn, bẫy hay mắc & câu hỏi xoáy"
              }}
            </button>

            <div v-if="ivRevealIds[item.id]" class="pr-iv-solution">
              <div class="pr-iv-block">
                <h4>Khung trả lời chuẩn kỹ sư</h4>
                <ol>
                  <li v-for="(step, idx) in item.answerStructure" :key="idx">
                    <InlineText :text="step" />
                  </li>
                </ol>
              </div>

              <div class="pr-iv-block redflags">
                <h4>
                  <AppIcon name="AlertTriangle" :size="15" />Bẫy thường gặp (Red
                  Flags khiến mất điểm)
                </h4>
                <ul>
                  <li v-for="(flag, idx) in item.redFlags" :key="idx">
                    <InlineText :text="flag" />
                  </li>
                </ul>
              </div>

              <div class="pr-iv-block followups">
                <h4>
                  <AppIcon name="HelpCircle" :size="15" />Câu hỏi xoáy tiếp theo
                  (Follow-up)
                </h4>
                <ul>
                  <li v-for="(fu, idx) in item.followUps" :key="idx">
                    <InlineText :text="fu" />
                  </li>
                </ul>
              </div>

              <div class="pr-iv-links">
                <span>Ôn sâu trong repo:</span>
                <RouterLink
                  v-for="link in item.relatedLinks"
                  :key="link.path"
                  :to="readerPath(link.path)"
                  class="pr-link-pill"
                >
                  {{ link.label }} <AppIcon name="ArrowUpRight" :size="13" />
                </RouterLink>
              </div>
            </div>
          </div>
        </article>
      </div>

      <div v-else class="empty-state">
        <AppIcon name="Search" :size="36" />
        <h2>Chưa tìm thấy câu hỏi phỏng vấn khớp từ khóa</h2>
        <button
          type="button"
          class="secondary-button"
          @click="
            ivQuery = '';
            ivCategory = 'all';
            ivLevel = 'all';
            ivOnlyHot = false;
          "
        >
          Đặt lại bộ lọc
        </button>
      </div>
    </template>

    <!-- ==================== TAB 3: WRITTEN DRILLS (425 LESSON Q&A) ==================== -->
    <template v-else>
      <div v-if="drillsLoading" class="content-loading">
        <div class="skeleton-line"></div>
        <div class="skeleton-line short"></div>
        <p>Đang nạp ngân hàng câu tự kiểm tra từ 7 chặng…</p>
      </div>
      <div v-else-if="drillsError" class="inline-notice" role="alert">
        {{ drillsError }}
      </div>
      <template v-else>
        <div class="pr-filter-bar">
          <select v-model="drillGroup" aria-label="Lọc câu tự kiểm tra theo chặng">
            <option value="all">Tất cả ({{ drills.length }} câu)</option>
            <option v-for="g in drillGroups" :key="g.id" :value="g.id">
              {{ g.label }} ({{ g.count }})
            </option>
          </select>
          <label class="pr-check-inline">
            <input v-model="drillOnlyUnmastered" type="checkbox" />
            <span>Chỉ câu chưa vững</span>
          </label>
          <button type="button" class="pr-ghost-btn" @click="shuffleDrills">
            <AppIcon name="Shuffle" :size="14" />Xáo trộn
          </button>
          <span class="pr-stat-pill"
            >Đã vững: <strong>{{ drillKnownIds.size }} / {{ drills.length }}</strong></span
          >
        </div>

        <article v-if="currentDrill" class="pr-card">
          <header class="pr-card-head">
            <div class="pr-badges">
              <span class="pr-badge stage">{{ currentDrill.groupLabel }}</span>
              <span class="pr-badge type">{{ currentDrill.code }}</span>
              <span
                v-if="drillKnownIds.has(currentDrill.id)"
                class="pr-badge ok"
                >Đã vững</span
              >
            </div>
            <span class="pr-counter"
              >Câu {{ drillIndex + 1 }} / {{ drillDeck.length }}</span
            >
          </header>

          <p class="pr-drill-topic">{{ currentDrill.topic }}</p>
          <h2 class="pr-prompt">{{ currentDrill.question }}</h2>

          <div class="pr-written-box">
            <textarea
              v-model="drillDraft"
              rows="4"
              placeholder="Viết ngắn gọn cách giải hoặc lập luận của bạn trước khi đối chiếu..."
            ></textarea>
          </div>

          <div v-if="drillRevealed" class="pr-sample-answer">
            <span>ĐÁP ÁN GỢI Ý TỪ BÀI HỌC</span>
            <p>{{ currentDrill.answer }}</p>
          </div>

          <footer class="pr-card-foot">
            <div class="pr-foot-left">
              <button
                type="button"
                class="pr-ghost-btn"
                @click="stepDrill(-1)"
              >
                <AppIcon name="ArrowLeft" :size="15" />Trước
              </button>
              <button type="button" class="pr-ghost-btn" @click="stepDrill(1)">
                Sau<AppIcon name="ArrowRight" :size="15" />
              </button>
              <RouterLink
                class="text-button"
                :to="readerPath(currentDrill.sourcePath)"
                >Mở bài gốc <AppIcon name="ArrowUpRight" :size="14"
              /></RouterLink>
            </div>
            <div class="pr-foot-right">
              <button
                v-if="!drillRevealed"
                type="button"
                class="primary-button"
                @click="drillRevealed = true"
              >
                <AppIcon name="Lightbulb" :size="16" />So đáp án gợi ý
              </button>
              <template v-else>
                <button
                  type="button"
                  class="pr-grade-review"
                  @click="markDrill(false)"
                >
                  Cần ôn lại
                </button>
                <button
                  type="button"
                  class="pr-grade-known"
                  @click="markDrill(true)"
                >
                  <AppIcon name="Check" :size="15" />Đã vững
                </button>
              </template>
            </div>
          </footer>
        </article>

        <div v-else class="empty-state">
          <AppIcon name="CheckCheck" :size="38" />
          <h2>Bạn đã nắm vững hết nhóm câu này!</h2>
          <button
            type="button"
            class="primary-button"
            @click="drillOnlyUnmastered = false"
          >
            Xem lại toàn bộ
          </button>
        </div>
      </template>
    </template>
  </div>
</template>
