import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  CallDetail,
  JobInput,
  Segment,
  Snapshot,
  Workspace,
} from "../types";

export function useCalls() {
  const workspace = ref<Workspace | null>(null),
    current = ref<CallDetail | null>(null),
    snapshot = ref<Snapshot | null>(null);
  const selectedId = ref<string | null>(null),
    tab = ref<"transcript" | "notes" | "history">("transcript");
  const busy = ref(""),
    error = ref(""),
    notice = ref("");
  const language = ref<"vi" | "en" | "auto">("vi"),
    provider = ref<"extractive" | "ollama">("extractive");
  const editing = ref(false),
    draftSegments = ref<Segment[]>([]),
    draftRevision = ref(0),
    draftVersion = ref(0);
  const reviewNote = ref(""),
    reviewStatus = ref<"reviewed" | "needs_changes">("reviewed");
  const reviewBase = ref<{
    id: string;
    revision: number;
    note: string;
    status: string;
  } | null>(null);
  const pendingJob = ref<{ id: string; input: JobInput } | null>(null);
  let timer: ReturnType<typeof setTimeout> | undefined;
  let sequence = 0;
  const activeJob = computed(() =>
    current.value?.jobs.find(
      (job) => job.status === "queued" || job.status === "running",
    ),
  );
  const transcript = computed(() =>
    snapshot.value
      ? snapshot.value.transcript
      : (current.value?.transcript ?? null),
  );
  const report = computed(() =>
    snapshot.value ? snapshot.value.report : (current.value?.report ?? null),
  );
  const transcriptDirty = computed(
    () =>
      editing.value &&
      JSON.stringify(draftSegments.value.map((s) => s.text)) !==
        JSON.stringify(current.value?.transcript?.segments.map((s) => s.text)),
  );
  const reviewDirty = computed(
    () =>
      !!reviewBase.value &&
      (reviewNote.value !== reviewBase.value.note ||
        reviewStatus.value !== reviewBase.value.status),
  );
  const dirty = computed(() => transcriptDirty.value || reviewDirty.value);
  const locked = computed(
    () =>
      !!busy.value ||
      !!activeJob.value ||
      !!pendingJob.value ||
      !!snapshot.value,
  );
  const processBlocked = computed(
    () => locked.value || editing.value || dirty.value,
  );
  function resetReview(detail: CallDetail) {
    const item = detail.report;
    const status =
      item?.review_status === "needs_changes" ? "needs_changes" : "reviewed";
    reviewNote.value = item?.review_note ?? "";
    reviewStatus.value = status;
    reviewBase.value = item
      ? {
          id: item.id,
          revision: detail.revision,
          note: reviewNote.value,
          status,
        }
      : null;
  }
  function applyDetail(detail: CallDetail, force = false) {
    const preserve = reviewDirty.value && !force;
    current.value = detail;
    if (workspace.value) {
      workspace.value.calls = workspace.value.calls.map((row) =>
        row.id === detail.id
          ? {
              ...row,
              revision: detail.revision,
              current_version: detail.current_version,
            }
          : row,
      );
    }
    if (!preserve) resetReview(detail);
  }
  function stopPolling() {
    if (timer) clearTimeout(timer);
    timer = undefined;
    sequence++;
  }
  function schedule(id: string, token: number) {
    if (activeJob.value && selectedId.value === id && token === sequence)
      timer = setTimeout(() => poll(id, token), 1000);
  }
  async function poll(id: string, token: number) {
    try {
      const detail = await api.detail(id);
      if (token !== sequence || selectedId.value !== id) return;
      const hadActive = !!activeJob.value;
      applyDetail(detail);
      if (hadActive && !activeJob.value)
        notice.value =
          detail.jobs[0]?.status === "succeeded"
            ? "Tác vụ hoàn tất. Có thể mở kết quả để đối chiếu."
            : "Tác vụ đã dừng. Xem thông báo trong lịch sử xử lý.";
      schedule(id, token);
    } catch (caught) {
      if (token === sequence)
        error.value =
          caught instanceof Error
            ? caught.message
            : "Chưa đọc được trạng thái. Tải lại để kiểm tra.";
    }
  }
  async function fetchDetail(id: string, force = false) {
    stopPolling();
    const token = sequence;
    const detail = await api.detail(id);
    if (token !== sequence || selectedId.value !== id) return;
    applyDetail(detail, force);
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
  function discardGuard() {
    return (
      !dirty.value ||
      window.confirm(
        "Bỏ phần hiệu chỉnh/đối chiếu chưa lưu để tải nội dung khác?",
      )
    );
  }
  function clearDrafts() {
    editing.value = false;
    draftSegments.value = [];
    reviewBase.value = null;
    reviewNote.value = "";
  }
  async function load() {
    if (!discardGuard()) return false;
    return run("Đang tải bản ghi…", async () => {
      clearDrafts();
      snapshot.value = null;
      workspace.value = await api.workspace();
      if (!workspace.value.calls.some((row) => row.id === selectedId.value))
        selectedId.value = workspace.value.calls[0]?.id ?? null;
      if (selectedId.value) await fetchDetail(selectedId.value, true);
      else {
        current.value = null;
        stopPolling();
      }
    });
  }
  async function select(id: string) {
    if (busy.value || pendingJob.value || !discardGuard()) return false;
    return run("Đang mở bản ghi…", async () => {
      clearDrafts();
      snapshot.value = null;
      selectedId.value = id;
      tab.value = "transcript";
      await fetchDetail(id, true);
    });
  }
  async function add(
    action: () => Promise<{ call: { id: string }; duplicate: boolean }>,
  ) {
    if (!discardGuard()) return false;
    return run("Đang chuẩn hóa và lưu âm thanh…", async () => {
      const result = await action();
      clearDrafts();
      snapshot.value = null;
      workspace.value = await api.workspace();
      selectedId.value = result.call.id;
      await fetchDetail(result.call.id, true);
      tab.value = "transcript";
      notice.value = result.duplicate
        ? "Bản ghi này đã có trong phiên; giữ nguyên phiên bản và lịch sử."
        : "Đã lưu âm thanh mono 16 kHz. Có thể chạy chép lời.";
    });
  }
  const sample = (id: string) => add(() => api.sample(id));
  const upload = (title: string, file: File) =>
    add(() => api.upload(title, file));
  async function submitJob(command: { id: string; input: JobInput }) {
    pendingJob.value = command;
    try {
      await api.job(command.id, command.input);
      pendingJob.value = null;
    } catch (caught) {
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pendingJob.value = null;
      throw caught;
    }
    await fetchDetail(command.id);
    notice.value = "Đã nhận tác vụ. Bạn có thể đọc dữ liệu cũ trong lúc chờ.";
  }
  function startJob(kind: "transcribe" | "summarize") {
    if (processBlocked.value || !current.value) return Promise.resolve(false);
    const command = {
      id: current.value.id,
      input: {
        revision: current.value.revision,
        request_id: crypto.randomUUID().replaceAll("-", ""),
        kind,
        provider: kind === "transcribe" ? ("whisper" as const) : provider.value,
        language: language.value,
      },
    };
    return run("Đang tạo tác vụ…", () => submitJob(command));
  }
  const retryJob = () =>
    pendingJob.value
      ? run("Đang xác nhận lại tác vụ…", () =>
          submitJob({ ...pendingJob.value! }),
        )
      : Promise.resolve(false);
  function startEdit() {
    if (locked.value || !current.value?.transcript || reviewDirty.value) return;
    editing.value = true;
    draftSegments.value = current.value.transcript.segments.map((segment) => ({
      ...segment,
      flags: [...segment.flags],
    }));
    draftRevision.value = current.value.revision;
    draftVersion.value = current.value.current_version;
  }
  function cancelEdit() {
    if (transcriptDirty.value && !window.confirm("Bỏ câu chữ đang hiệu chỉnh?"))
      return;
    editing.value = false;
    draftSegments.value = [];
  }
  const saveEdit = () =>
    run("Đang lưu phiên bản bản chép…", async () => {
      if (!current.value) return;
      const detail = await api.edit(
        current.value.id,
        draftRevision.value,
        draftSegments.value.map((s) => ({ id: s.id, text: s.text })),
      );
      editing.value = false;
      draftSegments.value = [];
      applyDetail(detail, true);
      notice.value =
        "Đã tạo phiên bản bản chép mới. Tạo lại ghi chú để dùng nguồn mới.";
    });
  const saveReview = () =>
    run("Đang lưu đối chiếu…", async () => {
      if (!current.value || !reviewBase.value) return;
      const detail = await api.review(
        current.value.id,
        reviewBase.value.id,
        reviewBase.value.revision,
        reviewStatus.value,
        reviewNote.value,
      );
      applyDetail(detail, true);
      notice.value = "Đã lưu trạng thái đối chiếu và ghi chú của bạn.";
    });
  async function openSnapshot(version?: number, reportId?: string) {
    if (!current.value || busy.value || !discardGuard()) return false;
    return run("Đang mở phiên bản nguồn…", async () => {
      clearDrafts();
      snapshot.value = reportId
        ? await api.report(current.value!.id, reportId)
        : await api.snapshot(current.value!.id, version!);
      tab.value = reportId ? "notes" : "transcript";
    });
  }
  function returnCurrent() {
    snapshot.value = null;
    tab.value = "transcript";
    if (current.value) resetReview(current.value);
  }
  async function remove() {
    if (
      !current.value ||
      locked.value ||
      !discardGuard() ||
      !window.confirm(
        "Xóa bản ghi, âm thanh và toàn bộ phiên bản/lịch sử của bản ghi này?",
      )
    )
      return false;
    return run("Đang xóa bản ghi…", async () => {
      await api.remove(current.value!.id, current.value!.revision);
      clearDrafts();
      stopPolling();
      current.value = null;
      selectedId.value = null;
      workspace.value = await api.workspace();
    });
  }
  function beforeUnload(event: BeforeUnloadEvent) {
    if (dirty.value || pendingJob.value) {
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
    snapshot,
    selectedId,
    tab,
    busy,
    error,
    notice,
    language,
    provider,
    editing,
    draftSegments,
    draftVersion,
    reviewNote,
    reviewStatus,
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
  };
}
