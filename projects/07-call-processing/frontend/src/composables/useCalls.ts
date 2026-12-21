import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError, type UploadResult } from "../services/api";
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
    tab = ref<"transcript" | "notes" | "history">("notes");
  const busy = ref(""),
    switching = ref(false),
    error = ref(""),
    notice = ref("");
  const language = ref<"vi" | "en" | "auto">("vi");
  // Mốc thời gian (ms) đến khi còn chờ hệ thống tự chép lời + phân tích xong.
  const autoWaitUntil = ref(0);
  const maskPii = ref(false);
  const editing = ref(false),
    draftSegments = ref<Segment[]>([]),
    draftRevision = ref(0),
    draftVersion = ref(0);
  const reviewNote = ref(""),
    reviewStatus = ref<"reviewed" | "needs_changes">("reviewed"),
    reviewScore = ref<number | null>(null);
  const reviewBase = ref<{
    id: string;
    revision: number;
    note: string;
    status: string;
    score: number | null;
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
      JSON.stringify(
        draftSegments.value.map((s) => [s.text, s.speaker ?? ""]),
      ) !==
        JSON.stringify(
          current.value?.transcript?.segments.map((s) => [
            s.text,
            s.speaker ?? "",
          ]),
        ),
  );
  const reviewDirty = computed(
    () =>
      !!reviewBase.value &&
      (reviewNote.value !== reviewBase.value.note ||
        reviewStatus.value !== reviewBase.value.status ||
        reviewScore.value !== reviewBase.value.score),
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
    reviewScore.value =
      item?.final_qa_score ?? item?.qa_score ?? null;
    reviewBase.value = item
      ? {
          id: item.id,
          revision: detail.revision,
          note: reviewNote.value,
          status,
          score: reviewScore.value,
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
              agent_name: detail.agent_name,
              revision: detail.revision,
              current_version: detail.current_version,
              review_status: detail.review_status,
              qa_score: detail.qa_score,
              ai_qa_score: detail.ai_qa_score,
              final_qa_score: detail.final_qa_score,
              sentiment_label: detail.sentiment_label,
              sentiment_score: detail.sentiment_score,
              escalation_risk: detail.escalation_risk,
              report_provider: detail.report_provider,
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

  function autoWaiting() {
    const latest = current.value?.jobs[0];
    const failed = !!latest && ["failed", "interrupted"].includes(latest.status);
    if (current.value?.report || failed) autoWaitUntil.value = 0;
    return autoWaitUntil.value > Date.now();
  }

  function schedule(id: string, token: number) {
    if (
      selectedId.value === id &&
      token === sequence &&
      (activeJob.value || autoWaiting())
    )
      timer = setTimeout(() => poll(id, token), 1000);
  }

  async function refreshWorkspaceQuiet() {
    try {
      const ws = await api.workspace();
      workspace.value = ws;
    } catch {
      // Giữ trạng thái hiện tại nếu làm mới ngầm gặp lỗi tạm
    }
  }

  async function poll(id: string, token: number) {
    try {
      const detail = await api.detail(id);
      if (token !== sequence || selectedId.value !== id) return;
      const hadActive = !!activeJob.value;
      applyDetail(detail);
      if (hadActive && !activeJob.value && !autoWaiting()) {
        notice.value =
          detail.jobs[0]?.status === "succeeded"
            ? "Phân tích hoàn tất. Kết quả mới đã sẵn sàng để đối chiếu."
            : "Tác vụ đã dừng. Xem chi tiết trong tab Lịch sử.";
        await refreshWorkspaceQuiet();
      }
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
    reviewScore.value = null;
  }

  async function load() {
    if (!discardGuard()) return false;
    return run("Đang tải kho cuộc gọi…", async () => {
      clearDrafts();
      snapshot.value = null;
      const ws = await api.workspace();
      workspace.value = ws;
      if (!ws.calls.some((row) => row.id === selectedId.value))
        selectedId.value = ws.calls[0]?.id ?? null;
      if (selectedId.value) await fetchDetail(selectedId.value, true);
      else {
        current.value = null;
        stopPolling();
      }
    });
  }

  async function select(id: string) {
    if (busy.value || pendingJob.value || !discardGuard()) return false;
    switching.value = true;
    error.value = "";
    notice.value = "";
    try {
      clearDrafts();
      snapshot.value = null;
      selectedId.value = id;
      await fetchDetail(id, true);
      return true;
    } catch (caught) {
      error.value =
        caught instanceof Error ? caught.message : "Chưa mở được cuộc gọi.";
      return false;
    } finally {
      switching.value = false;
    }
  }

  async function add(action: () => Promise<UploadResult>) {
    if (!discardGuard()) return false;
    return run("Đang chuẩn hóa âm thanh mono 16 kHz…", async () => {
      const result = await action();
      clearDrafts();
      snapshot.value = null;
      const ws = await api.workspace();
      workspace.value = ws;
      selectedId.value = result.call.id;
      if (result.auto_started) autoWaitUntil.value = Date.now() + 5 * 60 * 1000;
      await fetchDetail(result.call.id, true);
      if (result.duplicate)
        notice.value =
          "Bản ghi này đã có trong kho; giữ nguyên phiên bản và lịch sử.";
      else if (result.auto_started)
        notice.value =
          "Đã tải lên. Hệ thống đang tự chép lời và chấm điểm QA, bạn chỉ cần chờ trong giây lát.";
      else if (result.reason === "cloudflare_unavailable")
        notice.value =
          "Đã lưu âm thanh nhưng chưa bật Cloudflare AI nên chưa thể tự xử lý.";
      else notice.value = "Đã lưu cuộc gọi.";
    });
  }

  const sample = (id: string) => add(() => api.sample(id));
  const upload = (
    title: string,
    file: File,
    agentName = "",
    uploadLanguage: "vi" | "en" | "auto" = "vi",
  ) => add(() => api.upload(title, file, agentName, uploadLanguage));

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
    notice.value =
      command.input.kind === "transcribe"
        ? "Đang chép lời… Bạn vẫn có thể nghe lại audio trong lúc chờ."
        : "Đang chấm điểm QA, cảm xúc & tóm tắt có trích dẫn…";
  }

  function startJob(kind: "transcribe" | "summarize") {
    if (processBlocked.value || !current.value) return Promise.resolve(false);
    // Luôn dùng Cloudflare; chép lại sẽ tự phân tích tiếp, không cần chọn engine.
    const command = {
      id: current.value.id,
      input: {
        revision: current.value.revision,
        request_id: crypto.randomUUID().replaceAll("-", ""),
        kind,
        provider:
          kind === "transcribe"
            ? ("cloudflare_whisper" as const)
            : ("cloudflare_llm" as const),
        language: language.value,
        ...(kind === "transcribe" ? { auto_summarize: true } : {}),
      },
    };
    if (kind === "transcribe")
      autoWaitUntil.value = Date.now() + 5 * 60 * 1000;
    return run("Đang gửi tác vụ…", () => submitJob(command));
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
        draftSegments.value.map((s) => ({
          id: s.id,
          text: s.text,
          ...(s.speaker ? { speaker: s.speaker } : {}),
        })),
      );
      editing.value = false;
      draftSegments.value = [];
      stopPolling();
      applyDetail(detail, true);
      if (activeJob.value) {
        autoWaitUntil.value = Date.now() + 5 * 60 * 1000;
        schedule(detail.id, sequence);
        notice.value =
          "Đã lưu bản chép mới. Hệ thống đang tự động phân tích và chấm điểm lại…";
      } else {
        notice.value =
          "Đã tạo phiên bản bản chép mới. Bấm Phân tích lại để cập nhật điểm QA.";
      }
      await refreshWorkspaceQuiet();
    });

  const saveReview = () =>
    run("Đang lưu kết quả đối chiếu QA…", async () => {
      if (!current.value || !reviewBase.value) return;
      const detail = await api.review(
        current.value.id,
        reviewBase.value.id,
        reviewBase.value.revision,
        reviewStatus.value,
        reviewNote.value,
        reviewScore.value,
      );
      applyDetail(detail, true);
      await refreshWorkspaceQuiet();
      notice.value = "Đã lưu điểm QA chốt và ghi nhận vào lịch sử audit.";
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
    if (current.value) resetReview(current.value);
  }

  async function remove() {
    if (
      !current.value ||
      locked.value ||
      !discardGuard() ||
      !window.confirm(
        "Xóa bản ghi, âm thanh và toàn bộ lịch sử QA của cuộc gọi này?",
      )
    )
      return false;
    return run("Đang xóa bản ghi…", async () => {
      await api.remove(current.value!.id, current.value!.revision);
      clearDrafts();
      stopPolling();
      const ws = await api.workspace();
      workspace.value = ws;
      selectedId.value = ws.calls[0]?.id ?? null;
      if (selectedId.value) await fetchDetail(selectedId.value, true);
      else current.value = null;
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
    switching,
    error,
    notice,
    language,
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
  };
}
