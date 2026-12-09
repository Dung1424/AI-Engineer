import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  AnalysisDetail,
  DatasetDetail,
  Evidence,
  Note,
  Query,
  Workspace,
} from "../types";

export function useReports() {
  const workspace = ref<Workspace | null>(null),
    current = ref<DatasetDetail | null>(null),
    report = ref<AnalysisDetail | null>(null),
    evidence = ref<Evidence | null>(null);
  const busy = ref(""),
    error = ref(""),
    notice = ref(""),
    tab = ref<"data" | "analysis" | "history">("data");
  const form = ref<Query>({
      metric: "count",
      value_column: "",
      group_by: "",
      invalid_policy: "reject",
      filters: [],
    }),
    baseForm = ref("");
  const reviewText = ref(""),
    reviewStatus = ref("reviewed"),
    reviewBase = ref<Note | null>(null);
  const provider = ref("template"),
    pending = ref<{ id: string; key: string; provider: string } | null>(null);
  const evidenceScope = ref("used"),
    evidenceGroup = ref(""),
    evidenceOpen = ref(false);
  let timer: ReturnType<typeof setTimeout> | undefined;
  let sequence = 0;
  const analysis = computed(() => report.value?.analysis ?? null);
  const selectedNoteId = ref("");
  const latestNote = computed(() => {
    const id = reviewDirty.value ? reviewBase.value?.id : selectedNoteId.value;
    return (
      report.value?.notes.find((n) => n.status === "ready" && n.id === id) ??
      report.value?.notes.find((n) => n.status === "ready") ??
      null
    );
  });
  const activeNote = computed(() =>
    report.value?.notes.find(
      (n) => n.status === "running" || n.status === "queued",
    ),
  );
  const reviewDirty = computed(
    () =>
      !!reviewBase.value &&
      (reviewText.value !== reviewBase.value.review_note ||
        reviewStatus.value !==
          (reviewBase.value.review_status === "needs_changes"
            ? "needs_changes"
            : "reviewed")),
  );
  const formDirty = computed(
    () => !!baseForm.value && JSON.stringify(form.value) !== baseForm.value,
  );
  const queryChanged = computed(
    () =>
      !!analysis.value &&
      JSON.stringify(form.value) !== JSON.stringify(analysis.value.query),
  );
  const dirty = computed(() => formDirty.value || reviewDirty.value);
  const locked = computed(() => !!busy.value || !!pending.value);
  function stopPolling() {
    if (timer) clearTimeout(timer);
    timer = undefined;
    sequence++;
  }
  function resetReview() {
    reviewBase.value = null;
    const n = latestNote.value;
    reviewBase.value = n
      ? { ...n, selected_fact_ids: [...n.selected_fact_ids] }
      : null;
    reviewText.value = n?.review_note ?? "";
    reviewStatus.value =
      n?.review_status === "needs_changes" ? "needs_changes" : "reviewed";
  }
  function applyReport(data: AnalysisDetail, force = false) {
    const preserve = reviewDirty.value && !force;
    report.value = data;
    if (!preserve) resetReview();
  }
  function schedule(id: string, token: number) {
    if (activeNote.value && sequence === token)
      timer = setTimeout(() => poll(id, token), 1000);
  }
  async function poll(id: string, token: number) {
    try {
      const data = await api.analysis(id);
      if (token !== sequence || analysis.value?.id !== id) return;
      applyReport(data);
      schedule(id, token);
    } catch (caught) {
      if (token === sequence)
        error.value =
          caught instanceof Error
            ? caught.message
            : "Không đọc được trạng thái; hãy tải lại.";
    }
  }
  async function fetchReport(id: string) {
    stopPolling();
    const token = sequence;
    const data = await api.analysis(id);
    if (token !== sequence) return;
    applyReport(data, true);
    schedule(id, token);
  }
  async function run(label: string, action: () => Promise<void>) {
    if (busy.value) return false;
    busy.value = label;
    error.value = "";
    notice.value = "";
    try {
      await action();
      return true;
    } catch (caught) {
      error.value =
        caught instanceof Error ? caught.message : "Chưa hoàn tất yêu cầu.";
      return false;
    } finally {
      busy.value = "";
    }
  }
  function guard() {
    return (
      !dirty.value ||
      window.confirm(
        "Bỏ cấu hình/ghi chú đối chiếu chưa lưu để mở nội dung khác?",
      )
    );
  }
  function clear() {
    stopPolling();
    report.value = null;
    selectedNoteId.value = "";
    evidence.value = null;
    evidenceOpen.value = false;
    reviewBase.value = null;
    reviewText.value = "";
  }
  function setForm(query: Query) {
    form.value = { ...query, filters: query.filters.map((f) => ({ ...f })) };
    baseForm.value = JSON.stringify(form.value);
  }
  function resetForm() {
    if (baseForm.value && !locked.value)
      form.value = JSON.parse(baseForm.value) as Query;
  }
  function defaultForm(data: DatasetDetail) {
    const columns = data.dataset.columns;
    const number =
      columns.find((c) => c.name === "amount" && c.numbers > 0) ??
      columns.find((c) => c.numbers > 0);
    const group =
      columns.find((c) => c.name === "category") ??
      columns.find((c) => c.kind === "text");
    setForm({
      metric: number ? "sum" : "count",
      value_column: number?.name ?? "",
      group_by: group?.name ?? "",
      invalid_policy: "reject",
      filters: [],
    });
  }
  async function openDataset(id: string) {
    clear();
    current.value = await api.dataset(id);
    defaultForm(current.value);
    tab.value = "data";
  }
  async function load() {
    if (!guard() || pending.value) return false;
    return run("Đang tải không gian dữ liệu…", async () => {
      workspace.value = await api.workspace();
      const id = current.value?.dataset.id;
      if (id && workspace.value.datasets.some((d) => d.id === id)) {
        await openDataset(id);
      } else if (workspace.value.datasets[0])
        await openDataset(workspace.value.datasets[0].id);
      else {
        clear();
        current.value = null;
        baseForm.value = "";
      }
    });
  }
  async function select(id: string) {
    if (locked.value || !guard()) return false;
    return run("Đang mở CSV…", () => openDataset(id));
  }
  async function add(
    action: () => Promise<{ dataset: { id: string }; duplicate: boolean }>,
  ) {
    if (!guard() || pending.value) return false;
    return run("Đang kiểm tra và lưu CSV…", async () => {
      const data = await action();
      workspace.value = await api.workspace();
      await openDataset(data.dataset.id);
      notice.value = data.duplicate
        ? "CSV và dấu phân cách này đã có; giữ nguyên các báo cáo đã lưu."
        : "CSV đã được kiểm cấu trúc. Xem hồ sơ cột trước khi phân tích.";
    });
  }
  const sample = (id: string) => add(() => api.sample(id));
  const upload = (title: string, delimiter: string, file: File) =>
    add(() => api.upload(title, delimiter, file));
  async function changePage(page: number) {
    if (!current.value) return false;
    return run("Đang đọc trang dữ liệu…", async () => {
      current.value = await api.dataset(current.value!.dataset.id, page);
    });
  }
  async function analyze() {
    if (!current.value || pending.value || reviewDirty.value) return false;
    return run("Go đang tính trên dữ liệu nguồn…", async () => {
      const data = await api.analyze(current.value!.dataset.id, {
        ...form.value,
        filters: form.value.filters.map((f) => ({ ...f })),
      });
      clear();
      await fetchReport(data.analysis.id);
      setForm(data.analysis.query);
      current.value = await api.dataset(current.value!.dataset.id);
      tab.value = "analysis";
      notice.value = data.duplicate
        ? "Mở lại snapshot của cấu hình đã tính, không tạo bản trùng."
        : "Đã tính và lưu snapshot; có thể xem từng dòng đóng góp.";
    });
  }
  async function openAnalysis(id: string) {
    if (locked.value || !guard()) return false;
    return run("Đang mở snapshot báo cáo…", async () => {
      clear();
      await fetchReport(id);
      setForm(analysis.value!.query);
      tab.value = "analysis";
    });
  }
  async function showEvidence(scope = "used", groupId = "", page = 1) {
    if (!analysis.value) return false;
    return run("Đang mở dòng nguồn…", async () => {
      evidence.value = await api.evidence(
        analysis.value!.id,
        scope,
        groupId,
        page,
      );
      evidenceScope.value = scope;
      evidenceGroup.value = groupId;
      evidenceOpen.value = true;
    });
  }
  function closeEvidence() {
    evidenceOpen.value = false;
  }
  async function submitNote(command: {
    id: string;
    key: string;
    provider: string;
  }) {
    pending.value = command;
    try {
      await api.note(command.id, command.key, command.provider);
      pending.value = null;
    } catch (caught) {
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pending.value = null;
      throw caught;
    }
    await fetchReport(command.id);
    notice.value =
      "Đã nhận tác vụ chọn kết quả cho nhận xét. Số liệu vẫn do Go tính.";
  }
  async function createNote() {
    if (
      !analysis.value ||
      activeNote.value ||
      pending.value ||
      queryChanged.value ||
      reviewDirty.value
    )
      return false;
    selectedNoteId.value = "";
    const command = {
      id: analysis.value.id,
      key: crypto.randomUUID().replaceAll("-", ""),
      provider: provider.value,
    };
    return run("Đang tạo nhận xét…", () => submitNote(command));
  }
  const retryNote = () =>
    pending.value
      ? run("Đang xác nhận lại tác vụ…", () =>
          submitNote({ ...pending.value! }),
        )
      : Promise.resolve(false);
  async function reloadReport() {
    if (!analysis.value || !guard() || pending.value) return false;
    return run("Đang đọc trạng thái mới…", async () => {
      await fetchReport(analysis.value!.id);
    });
  }
  async function saveReview() {
    if (!reviewBase.value || pending.value) return false;
    return run("Đang lưu đối chiếu…", async () => {
      await api.review(reviewBase.value!, reviewStatus.value, reviewText.value);
      await fetchReport(analysis.value!.id);
      notice.value = "Đã lưu ghi chú đối chiếu.";
    });
  }
  function chooseNote(id: string) {
    if (
      locked.value ||
      (reviewDirty.value && !window.confirm("Bỏ ghi chú đối chiếu chưa lưu?"))
    )
      return;
    reviewBase.value = null;
    selectedNoteId.value = id;
    resetReview();
  }
  async function remove() {
    if (
      !current.value ||
      locked.value ||
      !guard() ||
      !window.confirm("Xóa CSV và toàn bộ báo cáo/nhận xét liên quan?")
    )
      return false;
    return run("Đang xóa CSV…", async () => {
      await api.remove(current.value!.dataset.id);
      clear();
      current.value = null;
      baseForm.value = "";
      workspace.value = await api.workspace();
    });
  }
  function beforeUnload(event: BeforeUnloadEvent) {
    if (dirty.value || pending.value) {
      event.preventDefault();
      event.returnValue = "";
    }
  }
  window.addEventListener("beforeunload", beforeUnload);
  onBeforeUnmount(() => {
    stopPolling();
    window.removeEventListener("beforeunload", beforeUnload);
  });
  return {
    workspace,
    current,
    report,
    analysis,
    evidence,
    busy,
    error,
    notice,
    tab,
    form,
    formDirty,
    resetForm,
    queryChanged,
    reviewText,
    reviewStatus,
    reviewDirty,
    latestNote,
    chooseNote,
    activeNote,
    provider,
    pending,
    evidenceScope,
    evidenceGroup,
    evidenceOpen,
    locked,
    load,
    select,
    sample,
    upload,
    changePage,
    analyze,
    openAnalysis,
    showEvidence,
    closeEvidence,
    createNote,
    retryNote,
    reloadReport,
    saveReview,
    remove,
  };
}
