import { onUnmounted, ref } from "vue";
import { api } from "../services/api";
import type {
  AnswerResult,
  AskParameters,
  QuestionDetail,
  QuestionSummary,
} from "../types";
export function useQuestions() {
  const history = ref<QuestionSummary[]>([]),
    total = ref(0),
    result = ref<AnswerResult | null>(null),
    activeId = ref<string | null>(null);
  const active = ref<QuestionDetail | null>(null),
    asking = ref(false),
    loading = ref(false),
    error = ref(""),
    pendingQuestion = ref("");
  const lastRequest = ref<AskParameters | null>(null);
  let disposed = false;
  let viewVersion = 0,
    listVersion = 0;
  function report(cause: unknown) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa xử lý được câu hỏi.";
  }
  async function refresh(append = false) {
    if (disposed) return;
    const version = ++listVersion;
    const page = await api.questions(append ? history.value.length : 0);
    if (disposed || version !== listVersion) return;
    history.value = append ? [...history.value, ...page.items] : page.items;
    total.value = page.total;
  }
  async function select(id: string) {
    const version = ++viewVersion;
    activeId.value = id;
    result.value = null;
    active.value = null;
    loading.value = true;
    error.value = "";
    try {
      const detail = await api.question(id);
      if (version !== viewVersion) return;
      active.value = detail;
      result.value = detail.result;
      lastRequest.value = detail.parameters;
      pendingQuestion.value = detail.question;
      error.value = detail.error_message ?? "";
    } catch (cause) {
      if (version === viewVersion) report(cause);
    } finally {
      if (version === viewVersion) loading.value = false;
    }
  }
  function clear() {
    ++viewVersion;
    activeId.value = null;
    active.value = null;
    result.value = null;
    error.value = "";
    pendingQuestion.value = "";
    lastRequest.value = null;
  }
  async function ask(parameters: AskParameters) {
    if (asking.value) return false;
    const version = ++viewVersion;
    asking.value = true;
    error.value = "";
    result.value = null;
    active.value = null;
    activeId.value = null;
    lastRequest.value = parameters;
    pendingQuestion.value = parameters.question;
    try {
      const answer = await api.ask(parameters);
      if (version === viewVersion) {
        result.value = answer;
        activeId.value = answer.id;
      }
      return true;
    } catch (cause) {
      if (version === viewVersion) report(cause);
      return false;
    } finally {
      asking.value = false;
      await refresh().catch(report);
    }
  }
  async function retry() {
    if (lastRequest.value) await ask(lastRequest.value);
  }
  async function remove(id: string) {
    try {
      await api.removeQuestion(id);
      if (activeId.value === id) clear();
      await refresh();
    } catch (cause) {
      report(cause);
    }
  }
  function forgetDocument(id: string) {
    if (result.value?.retrieved.some((source) => source.document_id === id))
      clear();
  }
  const polling = window.setInterval(() => {
    if (active.value?.status === "running" && !asking.value && activeId.value)
      void select(activeId.value);
  }, 3000);
  onUnmounted(() => {
    disposed = true;
    ++viewVersion;
    ++listVersion;
    window.clearInterval(polling);
  });
  return {
    history,
    total,
    result,
    activeId,
    active,
    asking,
    loading,
    error,
    pendingQuestion,
    lastRequest,
    refresh,
    select,
    clear,
    ask,
    retry,
    remove,
    forgetDocument,
  };
}
