import { computed, onBeforeUnmount, ref } from "vue";
import type { ImageDetail, ReviewDraft, Workspace } from "../types";
import { api, ApiError } from "../services/api";

export function useImages() {
  const workspace = ref<Workspace>(),
    current = ref<ImageDetail>();
  const draft = ref<ReviewDraft>({
    decision: "pending",
    reason: "",
    category: "",
    inspected: false,
  });
  const loading = ref(false),
    busy = ref(false),
    error = ref(""),
    notice = ref(""),
    conflict = ref(false);
  let version = 0;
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
      draft.value.reason.trim().length >= 5 &&
      draft.value.inspected &&
      !busy.value &&
      !loading.value,
  );
  function apply(image: ImageDetail) {
    current.value = image;
    draft.value = {
      decision: image.status,
      category: image.category,
      reason: image.reason,
      inspected: false,
    };
    conflict.value = false;
    if (workspace.value)
      workspace.value.images = [
        image,
        ...workspace.value.images.filter((item) => item.id !== image.id),
      ].sort((a, b) => b.created_at.localeCompare(a.created_at));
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
      const value = await api.workspace();
      if (attempt === version) workspace.value = value;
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
      "Đã phân tích ảnh mẫu. Kết quả đang chờ bạn xem và quyết định.",
    );
  }
  async function upload(file: File) {
    if (!mayLeave()) return false;
    return run(
      () => api.upload(file),
      "Đã phân tích và lưu ảnh chuẩn hóa. Chưa tự động duyệt ảnh.",
    );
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
      !mayLeave() ||
      !window.confirm(
        "Phân tích lại sẽ chuyển ảnh về chờ duyệt; kết quả cũ vẫn giữ trong lịch sử. Tiếp tục?",
      )
    )
      return;
    const { id, revision } = current.value;
    await run(
      () => api.reanalyze(id, revision),
      "Đã phân tích lại. Cần xem kết quả mới trước khi duyệt.",
    );
  }
  async function remove() {
    if (
      !current.value ||
      busy.value ||
      loading.value ||
      !window.confirm(
        "Xóa ảnh cùng mọi kết quả và lịch sử duyệt? Không khôi phục được.",
      )
    )
      return;
    const { id, revision } = current.value;
    busy.value = true;
    error.value = "";
    try {
      await api.remove(id, revision);
      current.value = undefined;
      draft.value = {
        decision: "pending",
        category: "",
        reason: "",
        inspected: false,
      };
      if (workspace.value)
        workspace.value.images = workspace.value.images.filter(
          (item) => item.id !== id,
        );
      notice.value = "Đã xóa ảnh và lịch sử liên quan.";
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
    window.removeEventListener("beforeunload", beforeUnload);
  });
  return {
    workspace,
    current,
    draft,
    loading,
    busy,
    error,
    notice,
    conflict,
    dirty,
    canSave,
    refresh,
    select,
    close,
    sample,
    upload,
    save,
    reanalyze,
    remove,
  };
}
