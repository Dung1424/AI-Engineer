import { computed, onBeforeUnmount, ref } from "vue";
import type {
  ImageDetail,
  ImageSummary,
  PolicyConfig,
  ReviewDraft,
  SortMode,
  Workspace,
} from "../types";
import { api, ApiError } from "../services/api";

function sortImages(items: ImageSummary[], mode: SortMode): ImageSummary[] {
  const copy = [...items];
  if (mode === "recent") {
    return copy.sort((a, b) => b.created_at.localeCompare(a.created_at));
  }
  const statusRank: Record<string, number> = {
    pending: 0,
    rejected: 1,
    approved: 2,
  };
  const prioRank: Record<string, number> = {
    critical: 0,
    high: 1,
    normal: 2,
  };
  return copy.sort((a, b) => {
    const sDiff = (statusRank[a.status] ?? 3) - (statusRank[b.status] ?? 3);
    if (sDiff !== 0) return sDiff;
    const pDiff =
      (prioRank[a.priority ?? "normal"] ?? 3) -
      (prioRank[b.priority ?? "normal"] ?? 3);
    if (pDiff !== 0) return pDiff;
    const rDiff = (b.risk_score ?? 0) - (a.risk_score ?? 0);
    if (rDiff !== 0) return rDiff;
    return b.created_at.localeCompare(a.created_at);
  });
}

function isInFlight(state?: string) {
  return state === "queued" || state === "running";
}

export function useImages() {
  const workspace = ref<Workspace>();
  const current = ref<ImageDetail>();
  const sortMode = ref<SortMode>("priority");
  const draft = ref<ReviewDraft>({
    decision: "pending",
    reason: "",
    category: "",
    inspected: false,
  });
  const loading = ref(false);
  const busy = ref(false);
  const error = ref("");
  const notice = ref("");
  const conflict = ref(false);
  let version = 0;
  let pollTimer: ReturnType<typeof setInterval> | null = null;
  let pollingBusy = false;

  const canModerate = computed(() => {
    const role = workspace.value?.user?.role;
    return !role || role === "moderator" || role === "admin";
  });
  const canEditPolicy = computed(
    () => workspace.value?.user?.role === "admin",
  );
  const hasActiveJobs = computed(() => {
    const stats = workspace.value?.queue_stats;
    if (stats && (stats.queued > 0 || stats.running > 0)) return true;
    if (isInFlight(current.value?.processing_state)) return true;
    return (
      workspace.value?.images.some((img) => isInFlight(img.processing_state)) ??
      false
    );
  });
  const dirty = computed(
    () =>
      !!current.value &&
      (draft.value.decision !== current.value.status ||
        draft.value.reason !== current.value.reason ||
        draft.value.category !== current.value.category ||
        draft.value.inspected),
  );
  const canSave = computed(
    () =>
      !!current.value &&
      canModerate.value &&
      draft.value.reason.trim().length >= 5 &&
      draft.value.inspected &&
      !busy.value &&
      !loading.value,
  );

  function canDelete(item: Pick<ImageSummary, "status">) {
    const role = workspace.value?.user?.role;
    return !(role === "uploader" && item.status !== "pending");
  }

  function stopPolling() {
    if (pollTimer !== null) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  function syncPolling() {
    if (hasActiveJobs.value) {
      if (pollTimer === null) {
        pollTimer = setInterval(() => {
          void pollTick();
        }, 1000);
      }
    } else {
      stopPolling();
    }
  }

  async function pollTick() {
    if (pollingBusy || busy.value || loading.value) return;
    pollingBusy = true;
    try {
      const value = await api.workspace(sortMode.value);
      value.images = sortImages(value.images, sortMode.value);
      workspace.value = value;
      if (current.value) {
        const match = value.images.find((i) => i.id === current.value?.id);
        if (
          match &&
          (match.updated_at !== current.value.updated_at ||
            match.processing_state !== current.value.processing_state ||
            match.processing_stage !== current.value.processing_stage ||
            match.revision !== current.value.revision)
        ) {
          const fresh = await api.image(current.value.id);
          if (current.value?.id === fresh.id) {
            if (dirty.value) {
              // Giữ bản nháp người dùng đang gõ, chỉ cập nhật analysis & trạng thái xử lý.
              current.value = fresh;
            } else {
              apply(fresh);
            }
          }
        }
      }
      syncPolling();
    } catch {
      // Bỏ qua lỗi mạng thoáng qua trong vòng poll nền.
    } finally {
      pollingBusy = false;
    }
  }

  function reset() {
    version++;
    stopPolling();
    workspace.value = undefined;
    current.value = undefined;
    draft.value = {
      decision: "pending",
      reason: "",
      category: "",
      inspected: false,
    };
    error.value = "";
    notice.value = "";
    conflict.value = false;
  }

  function apply(image: ImageDetail) {
    current.value = image;
    draft.value = {
      decision: image.status,
      category: image.category,
      reason: image.reason,
      inspected: false,
    };
    conflict.value = false;
    if (workspace.value) {
      workspace.value.images = sortImages(
        [
          image,
          ...workspace.value.images.filter((item) => item.id !== image.id),
        ],
        sortMode.value,
      );
    }
    syncPolling();
  }

  function setSortMode(mode: SortMode) {
    sortMode.value = mode;
    if (workspace.value) {
      workspace.value.images = sortImages(workspace.value.images, mode);
    }
  }

  function report(cause: unknown) {
    error.value =
      cause instanceof Error
        ? cause.message
        : "Có lỗi xảy ra, vui lòng thử lại.";
    conflict.value =
      cause instanceof ApiError && cause.code === "revision_conflict";
  }

  function mayLeave() {
    return (
      !dirty.value ||
      window.confirm("Có quyết định chưa lưu. Bỏ thay đổi và chuyển ảnh?")
    );
  }

  async function refresh() {
    if (busy.value || loading.value) return;
    const attempt = ++version;
    loading.value = true;
    error.value = "";
    try {
      const value = await api.workspace(sortMode.value);
      if (attempt === version) {
        value.images = sortImages(value.images, sortMode.value);
        workspace.value = value;
        syncPolling();
      }
    } catch (cause) {
      if (attempt === version) report(cause);
    } finally {
      if (attempt === version) loading.value = false;
    }
  }

  async function select(id: string, force = false) {
    if (
      busy.value ||
      loading.value ||
      (!force && current.value?.id === id) ||
      !mayLeave()
    )
      return;
    const attempt = ++version;
    loading.value = true;
    error.value = "";
    notice.value = "";
    try {
      const image = await api.image(id);
      if (attempt === version) apply(image);
    } catch (cause) {
      if (attempt === version) report(cause);
    } finally {
      if (attempt === version) loading.value = false;
    }
  }

  function close() {
    if (!busy.value && !loading.value && mayLeave()) {
      current.value = undefined;
      draft.value = {
        decision: "pending",
        category: "",
        reason: "",
        inspected: false,
      };
    }
  }

  async function run(operation: () => Promise<ImageDetail>, message: string) {
    if (busy.value || loading.value) return false;
    busy.value = true;
    error.value = "";
    notice.value = "";
    try {
      apply(await operation());
      notice.value = message;
      return true;
    } catch (cause) {
      report(cause);
      return false;
    } finally {
      busy.value = false;
    }
  }

  async function sample(id: string) {
    if (!mayLeave()) return false;
    return run(
      () => api.sample(id),
      "Đã tiếp nhận ảnh mẫu và xếp hàng phân tích đa tầng.",
    );
  }

  async function upload(file: File) {
    if (!mayLeave()) return false;
    return run(
      () => api.upload(file),
      "Đã tiếp nhận ảnh chuẩn hóa (202) — worker nền đang chạy Tầng 0 → 1 → 2 → 3.",
    );
  }

  async function uploadMany(files: File[]) {
    if (!files.length || !mayLeave() || busy.value || loading.value) return false;
    if (files.length === 1) return upload(files[0]!);
    busy.value = true;
    error.value = "";
    notice.value = "";
    let okCount = 0;
    let lastImage: ImageDetail | undefined;
    try {
      for (const file of files) {
        lastImage = await api.upload(file);
        okCount += 1;
        if (workspace.value) {
          workspace.value.images = sortImages(
            [
              lastImage,
              ...workspace.value.images.filter((i) => i.id !== lastImage!.id),
            ],
            sortMode.value,
          );
        }
      }
      if (lastImage) apply(lastImage);
      notice.value = `Đã tiếp nhận nhanh ${okCount}/${files.length} ảnh — worker nền đang xử lý song song và tự cập nhật.`;
      syncPolling();
      return true;
    } catch (cause) {
      report(cause);
      if (okCount > 0) {
        notice.value = `Đã tiếp nhận ${okCount}/${files.length} ảnh trước khi gặp lỗi.`;
        syncPolling();
      }
      return false;
    } finally {
      busy.value = false;
    }
  }

  async function save() {
    if (!current.value || !canSave.value) return;
    const { id, revision } = current.value;
    const payload = { ...draft.value };
    await run(
      () => api.review(id, revision, payload),
      "Đã lưu quyết định và lý do vào lịch sử.",
    );
  }

  async function reanalyze() {
    if (
      !current.value ||
      !canModerate.value ||
      !mayLeave() ||
      !window.confirm(
        "Phân tích lại sẽ xếp hàng chạy lại toàn bộ Tầng 0 → 3 theo Policy hiện tại và chuyển ảnh về chờ duyệt. Tiếp tục?",
      )
    )
      return;
    const { id, revision } = current.value;
    await run(
      () => api.reanalyze(id, revision),
      "Đã xếp hàng phân tích lại theo Policy hiện tại.",
    );
  }

  async function escalateVision() {
    if (!current.value || !canModerate.value || !mayLeave()) return;
    const { id, revision } = current.value;
    await run(
      () => api.escalateVision(id, revision),
      "Đã gửi yêu cầu leo thang thủ công tới Cloudflare Vision AI.",
    );
  }

  async function retryJob() {
    if (!current.value || !canModerate.value) return;
    const { id } = current.value;
    await run(
      () => api.retryJob(id),
      "Đã xếp hàng thử phân tích lại ảnh.",
    );
  }

  async function updatePolicy(policy: Omit<PolicyConfig, "version">) {
    if (!canEditPolicy.value || busy.value) return false;
    busy.value = true;
    error.value = "";
    notice.value = "";
    try {
      const saved = await api.updatePolicy(policy);
      if (workspace.value) workspace.value.policy = saved;
      notice.value =
        "Đã lưu cấu hình Policy mới cho kho. Dùng 'Phân tích lại' trên ảnh cũ hoặc tải ảnh mới để áp dụng.";
      return true;
    } catch (cause) {
      report(cause);
      return false;
    } finally {
      busy.value = false;
    }
  }

  async function remove(target?: {
    id: string;
    revision: number;
    name?: string;
  }) {
    const item = target ?? current.value;
    if (!item || busy.value || loading.value) return;
    const label = item.name ? `"${item.name}"` : "ảnh này";
    if (
      !window.confirm(
        `Xóa ${label} cùng mọi snapshot và lịch sử duyệt? Không khôi phục được.`,
      )
    )
      return;
    const { id, revision } = item;
    const deletingCurrent = current.value?.id === id;
    busy.value = true;
    error.value = "";
    notice.value = "";
    try {
      await api.remove(id, revision);
      if (workspace.value) {
        workspace.value.images = workspace.value.images.filter(
          (img) => img.id !== id,
        );
      }
      if (deletingCurrent) {
        current.value = undefined;
        draft.value = {
          decision: "pending",
          category: "",
          reason: "",
          inspected: false,
        };
      }
      notice.value = "Đã xóa ảnh và lịch sử liên quan.";
      syncPolling();
    } catch (cause) {
      report(cause);
    } finally {
      busy.value = false;
    }
  }

  function beforeUnload(event: BeforeUnloadEvent) {
    if (dirty.value) {
      event.preventDefault();
      event.returnValue = "";
    }
  }
  window.addEventListener("beforeunload", beforeUnload);
  onBeforeUnmount(() => {
    version++;
    stopPolling();
    window.removeEventListener("beforeunload", beforeUnload);
  });

  return {
    workspace,
    current,
    sortMode,
    draft,
    loading,
    busy,
    error,
    notice,
    conflict,
    dirty,
    canSave,
    canModerate,
    canEditPolicy,
    canDelete,
    hasActiveJobs,
    setSortMode,
    reset,
    refresh,
    select,
    close,
    sample,
    upload,
    uploadMany,
    save,
    reanalyze,
    escalateVision,
    retryJob,
    updatePolicy,
    remove,
  };
}
