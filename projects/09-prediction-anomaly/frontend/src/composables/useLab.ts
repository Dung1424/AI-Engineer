import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  BatchPredictionResult,
  DatasetDetail,
  Features,
  OpsBrief,
  Prediction,
  RowsPage,
  RunDetail,
  ScoreRow,
  Workspace,
} from "../types";
const defaults: Features = {
  hour: 10,
  day_of_week: 1,
  active_users: 1700,
  requests_per_minute: 260,
  error_rate: 0.015,
  latency_ms: 170,
  previous_tickets: 105,
};
export function useLab() {
  const workspace = ref<Workspace | null>(null),
    current = ref<DatasetDetail | null>(null),
    run = ref<RunDetail | null>(null),
    rows = ref<RowsPage | null>(null);
  const busy = ref(""),
    error = ref(""),
    notice = ref(""),
    tab = ref<"data" | "training" | "scores" | "predict" | "history">("data");
  const tail = ref(5),
    split = ref("test"),
    mode = ref("all");
  const predictionForm = ref<Features>({ ...defaults }),
    predictionBase = ref(JSON.stringify(defaults)),
    prediction = ref<Prediction | null>(null),
    opsBrief = ref<OpsBrief | null>(null),
    batchResult = ref<BatchPredictionResult | null>(null);
  const reviewRow = ref<ScoreRow | null>(null),
    reviewText = ref(""),
    reviewStatus = ref("needs_context"),
    reviewRevision = ref(0);
  const pendingTrain = ref<{ id: string; key: string; tail: number } | null>(
      null,
    ),
    pendingPrediction = ref<{
      id: string;
      key: string;
      features: Features;
    } | null>(null);
  const activeRun = computed(() =>
    current.value?.runs.find(
      (r) => r.status === "queued" || r.status === "running",
    ),
  );
  const report = computed(() => run.value?.report ?? null);
  const ready = computed(() => run.value?.status === "ready" && !!report.value);
  const predictionDirty = computed(
    () => JSON.stringify(predictionForm.value) !== predictionBase.value,
  );
  const reviewDirty = computed(
    () =>
      !!reviewRow.value &&
      (reviewText.value !== (reviewRow.value.review?.note ?? "") ||
        reviewStatus.value !==
          (reviewRow.value.review?.status ?? "needs_context")),
  );
  const dirty = computed(() => predictionDirty.value || reviewDirty.value);
  const locked = computed(
    () => !!busy.value || !!pendingTrain.value || !!pendingPrediction.value,
  );
  let timer: ReturnType<typeof setTimeout> | undefined;
  let sequence = 0;
  let runSequence = 0;
  function stopPolling() {
    if (timer) clearTimeout(timer);
    timer = undefined;
    sequence++;
  }
  function schedule(id: string, token: number) {
    if (activeRun.value && token === sequence)
      timer = setTimeout(() => poll(id, token), 1000);
  }
  async function poll(id: string, token: number) {
    if (busy.value) {
      schedule(id, token);
      return;
    }
    try {
      const data = await api.dataset(id, current.value?.page ?? 1);
      if (token !== sequence || current.value?.dataset.id !== id) return;
      current.value = data;
      const selected = run.value;
      if (
        selected &&
        (selected.status === "queued" || selected.status === "running")
      ) {
        const selectedToken = runSequence;
        const next = await api.run(selected.id);
        if (
          token !== sequence ||
          selectedToken !== runSequence ||
          run.value?.id !== selected.id
        )
          return;
        run.value = next;
        if (next.status === "ready") {
          const nextRows = await api.rows(next.id, split.value, mode.value);
          if (
            token !== sequence ||
            selectedToken !== runSequence ||
            run.value?.id !== next.id
          )
            return;
          rows.value = nextRows;
          notice.value =
            "Huấn luyện hoàn tất. Xem validation, test và các cảnh báo trước khi dự đoán.";
        }
      }
      schedule(id, token);
    } catch (caught) {
      if (token === sequence)
        error.value =
          caught instanceof Error
            ? caught.message
            : "Chưa đọc được trạng thái; tải lại để kiểm tra.";
    }
  }
  async function action(label: string, fn: () => Promise<void>) {
    if (busy.value) return false;
    busy.value = label;
    error.value = "";
    notice.value = "";
    try {
      await fn();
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
        "Bỏ đầu vào dự đoán/ghi chú đối chiếu chưa lưu để mở nội dung khác?",
      )
    );
  }
  function resetPrediction() {
    predictionForm.value = { ...defaults };
    predictionBase.value = JSON.stringify(predictionForm.value);
    prediction.value = null;
  }
  function clear() {
    stopPolling();
    runSequence++;
    run.value = null;
    rows.value = null;
    reviewRow.value = null;
    opsBrief.value = null;
    batchResult.value = null;
    resetPrediction();
    split.value = "test";
    mode.value = "all";
  }
  async function openRun(id: string) {
    const token = ++runSequence;
    opsBrief.value = null;
    batchResult.value = null;
    const detail = await api.run(id);
    if (token !== runSequence) return;
    run.value = detail;
    const nextRows =
      detail.status === "ready"
        ? await api.rows(id, split.value, mode.value)
        : null;
    if (token === runSequence && run.value?.id === id) rows.value = nextRows;
  }
  async function openDataset(id: string) {
    clear();
    current.value = await api.dataset(id);
    tab.value = "data";
    if (current.value.runs[0]) await openRun(current.value.runs[0].id);
    schedule(id, sequence);
  }
  async function load() {
    if (locked.value || !guard()) return false;
    return action("Đang tải phòng mô hình…", async () => {
      workspace.value = await api.workspace();
      const id = current.value?.dataset.id;
      if (id && workspace.value.datasets.some((d) => d.id === id))
        await openDataset(id);
      else if (workspace.value.datasets[0])
        await openDataset(workspace.value.datasets[0].id);
      else {
        clear();
        current.value = null;
      }
    });
  }
  const selectDataset = (id: string) =>
    locked.value || !guard()
      ? Promise.resolve(false)
      : action("Đang mở dữ liệu…", () => openDataset(id));
  async function add(
    fn: () => Promise<{ dataset: { id: string }; duplicate: boolean }>,
  ) {
    if (locked.value || !guard()) return false;
    return action("Đang kiểm schema và chuỗi thời gian…", async () => {
      const result = await fn();
      workspace.value = await api.workspace();
      await openDataset(result.dataset.id);
      notice.value = result.duplicate
        ? "Dữ liệu này đã có; giữ các lần huấn luyện trước."
        : "Đã lưu chuỗi giờ. Có thể bắt đầu huấn luyện.";
    });
  }
  const sample = (id: string) => add(() => api.sample(id));
  const upload = (title: string, file: File) =>
    add(() => api.upload(title, file));
  const dataPage = (page: number) =>
    action("Đang đọc trang nguồn…", async () => {
      stopPolling();
      if (current.value) {
        current.value = await api.dataset(current.value.dataset.id, page);
        schedule(current.value.dataset.id, sequence);
      }
    });
  async function selectRun(id: string) {
    if (locked.value || !guard()) return false;
    return action("Đang mở phiên bản model…", async () => {
      stopPolling();
      reviewRow.value = null;
      resetPrediction();
      try {
        await openRun(id);
        tab.value = "training";
      } finally {
        if (current.value) schedule(current.value.dataset.id, sequence);
      }
    });
  }
  async function submitTraining(command: {
    id: string;
    key: string;
    tail: number;
  }) {
    pendingTrain.value = command;
    let ack: { run_id: string; duplicate: boolean };
    try {
      ack = await api.train(command.id, command.key, command.tail);
      pendingTrain.value = null;
    } catch (caught) {
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pendingTrain.value = null;
      throw caught;
    }
    current.value = await api.dataset(command.id);
    reviewRow.value = null;
    resetPrediction();
    await openRun(ack.run_id);
    tab.value = "training";
    stopPolling();
    schedule(command.id, sequence);
    notice.value =
      "Đã nhận tác vụ. Model chỉ fit trên train, chọn bằng validation.";
  }
  function startTraining() {
    if (!current.value || locked.value || activeRun.value || !guard())
      return Promise.resolve(false);
    return action("Đang tạo lần huấn luyện…", () =>
      submitTraining({
        id: current.value!.dataset.id,
        key: crypto.randomUUID().replaceAll("-", ""),
        tail: tail.value,
      }),
    );
  }
  const retryTraining = () =>
    pendingTrain.value
      ? action("Đang xác nhận lại tác vụ…", () =>
          submitTraining({ ...pendingTrain.value! }),
        )
      : Promise.resolve(false);
  async function reloadRun() {
    if (!run.value || locked.value || !guard()) return false;
    return action("Đang tải trạng thái mới…", async () => {
      const id = run.value!.id;
      current.value = await api.dataset(
        current.value!.dataset.id,
        current.value!.page,
      );
      reviewRow.value = null;
      await openRun(id);
      stopPolling();
      schedule(current.value.dataset.id, sequence);
    });
  }
  async function loadRows(
    nextSplit = split.value,
    nextMode = mode.value,
    page = 1,
  ) {
    if (!run.value || locked.value) return false;
    return action("Đang đọc điểm đã chấm…", async () => {
      const result = await api.rows(run.value!.id, nextSplit, nextMode, page);
      rows.value = result;
      split.value = nextSplit;
      mode.value = nextMode;
    });
  }
  function useRow(row: ScoreRow) {
    if (locked.value || !guard()) return;
    predictionForm.value = { ...row.features };
    predictionBase.value = JSON.stringify(predictionForm.value);
    prediction.value = null;
    tab.value = "predict";
    notice.value = `Đã nạp đầu vào bản ghi #${row.record}. Khi dự đoán lại, không gửi actual hoặc incident cho model.`;
  }
  async function submitPrediction(command: {
    id: string;
    key: string;
    features: Features;
  }) {
    pendingPrediction.value = command;
    let result;
    try {
      result = await api.predict(command.id, command.key, command.features);
      pendingPrediction.value = null;
    } catch (caught) {
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pendingPrediction.value = null;
      throw caught;
    }
    prediction.value = result.prediction;
    predictionForm.value = { ...result.prediction.features };
    predictionBase.value = JSON.stringify(predictionForm.value);
    run.value = await api.run(command.id);
    notice.value =
      "Đã lưu dự đoán cùng model fingerprint và đầu vào. Chưa có kết quả thật cho yêu cầu mới này.";
  }
  function makePrediction() {
    if (!ready.value || locked.value) return Promise.resolve(false);
    if (
      Object.values(predictionForm.value).some(
        (v) => typeof v !== "number" || !Number.isFinite(v),
      )
    ) {
      error.value = "Điền đủ các đặc trưng bằng số hữu hạn.";
      return Promise.resolve(false);
    }
    return action("Model đang suy luận…", () =>
      submitPrediction({
        id: run.value!.id,
        key: crypto.randomUUID().replaceAll("-", ""),
        features: { ...predictionForm.value },
      }),
    );
  }
  const retryPrediction = () =>
    pendingPrediction.value
      ? action("Đang xác nhận dự đoán…", () =>
          submitPrediction({
            ...pendingPrediction.value!,
            features: { ...pendingPrediction.value!.features },
          }),
        )
      : Promise.resolve(false);
  function openPrediction(item: Prediction) {
    if (locked.value || !guard()) return;
    prediction.value = item;
    predictionForm.value = { ...item.features };
    predictionBase.value = JSON.stringify(item.features);
    tab.value = "predict";
  }
  function beginReview(row: ScoreRow) {
    if (!row.is_alert || locked.value || !guard()) return;
    if (predictionDirty.value) resetPrediction();
    reviewRow.value = {
      ...row,
      features: { ...row.features },
      review: row.review ? { ...row.review } : null,
    };
    reviewText.value = row.review?.note ?? "";
    reviewStatus.value = row.review?.status ?? "needs_context";
    reviewRevision.value = row.review?.revision ?? 0;
  }
  function cancelReview() {
    if (reviewDirty.value && !window.confirm("Bỏ ghi chú đối chiếu chưa lưu?"))
      return;
    reviewRow.value = null;
  }
  const saveReview = () =>
    action("Đang lưu đối chiếu cảnh báo…", async () => {
      if (!run.value || !reviewRow.value) return;
      const id = run.value.id;
      const saved = await api.review(
        id,
        reviewRow.value.record,
        reviewRevision.value,
        reviewStatus.value,
        reviewText.value,
      );
      reviewRow.value = { ...reviewRow.value, review: saved };
      reviewRevision.value = saved.revision;
      rows.value = await api.rows(
        id,
        split.value,
        mode.value,
        rows.value?.page ?? 1,
      );
      run.value = await api.run(id);
      notice.value =
        "Đã lưu đối chiếu; nhãn incident và metric gốc không thay đổi.";
    });
  async function generateBrief(
    briefMode: "auto" | "cloudflare" | "deterministic" = "auto",
  ) {
    if (!ready.value || locked.value || !run.value) return false;
    return action(
      briefMode === "deterministic"
        ? "Đang tổng hợp khuyến nghị vận hành xác định…"
        : "Cloudflare AI đang phân tích kết quả & Data Drift…",
      async () => {
        opsBrief.value = await api.brief(run.value!.id, briefMode);
        notice.value = "Đã tạo bản tóm tắt đánh giá & khuyến nghị vận hành.";
      },
    );
  }
  async function runBatchPredict(file: File) {
    if (!ready.value || locked.value || !run.value) return false;
    return action(
      "Đang chấm điểm hàng loạt CSV & đo PSI Data Drift…",
      async () => {
        batchResult.value = await api.batchPredict(run.value!.id, file);
        const s = batchResult.value.summary;
        notice.value = `Đã quét ${s.total_rows} giờ: phát hiện ${s.alert_count} cảnh báo (${s.critical_count} nghiêm trọng), PSI tối đa ${batchResult.value.drift.max_psi.toFixed(2)}.`;
      },
    );
  }
  const remove = () =>
    !current.value ||
    locked.value ||
    activeRun.value ||
    !guard() ||
    !window.confirm(
      "Xóa dữ liệu, model đã học, dự đoán và đối chiếu liên quan?",
    )
      ? Promise.resolve(false)
      : action("Đang xóa dữ liệu…", async () => {
          await api.remove(current.value!.dataset.id);
          clear();
          current.value = null;
          workspace.value = await api.workspace();
        });
  function beforeUnload(event: BeforeUnloadEvent) {
    if (dirty.value || pendingTrain.value || pendingPrediction.value) {
      event.preventDefault();
      event.returnValue = "";
    }
  }
  window.addEventListener("beforeunload", beforeUnload);
  onBeforeUnmount(() => {
    stopPolling();
    runSequence++;
    window.removeEventListener("beforeunload", beforeUnload);
  });
  return {
    workspace,
    current,
    run,
    report,
    rows,
    busy,
    error,
    notice,
    tab,
    tail,
    split,
    mode,
    predictionForm,
    prediction,
    predictionDirty,
    opsBrief,
    batchResult,
    generateBrief,
    runBatchPredict,
    reviewRow,
    reviewText,
    reviewStatus,
    reviewDirty,
    pendingTrain,
    pendingPrediction,
    activeRun,
    ready,
    locked,
    load,
    selectDataset,
    selectRun,
    sample,
    upload,
    dataPage,
    startTraining,
    retryTraining,
    reloadRun,
    loadRows,
    useRow,
    makePrediction,
    retryPrediction,
    openPrediction,
    beginReview,
    cancelReview,
    saveReview,
    resetPrediction,
    remove,
  };
}
