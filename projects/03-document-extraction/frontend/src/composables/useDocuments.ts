import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  DocumentDetail,
  DocumentKind,
  FieldEdit,
  Workspace,
} from "../types";

export function useDocuments() {
  const workspace = ref<Workspace>(),
    current = ref<DocumentDetail>(),
    draft = ref<FieldEdit[]>([]);
  const busy = ref(false),
    loading = ref(false),
    error = ref(""),
    notice = ref(""),
    conflict = ref(false);
  const dirty = computed(
    () =>
      JSON.stringify(draft.value) !==
      JSON.stringify(
        current.value?.fields.map(({ key, value, reviewed }) => ({
          key,
          value,
          reviewed,
        })) ?? [],
      ),
  );
  const canApprove = computed(
    () =>
      !!current.value &&
      !dirty.value &&
      !busy.value &&
      current.value.status !== "approved" &&
      current.value.fields.every((field) => field.reviewed) &&
      !current.value.checks.some((check) => check.severity === "error"),
  );
  let sequence = 0;
  function apply(document: DocumentDetail) {
    current.value = document;
    draft.value = document.fields.map(({ key, value, reviewed }) => ({
      key,
      value,
      reviewed,
    }));
    conflict.value = false;
    if (workspace.value) {
      const others = workspace.value.documents.filter(
        (item) => item.id !== document.id,
      );
      workspace.value.documents = [document, ...others].sort((a, b) =>
        b.created_at.localeCompare(a.created_at),
      );
    }
  }
  function report(cause: unknown) {
    error.value =
      cause instanceof Error
        ? cause.message
        : "Có lỗi xảy ra. Vui lòng thử lại.";
    conflict.value =
      cause instanceof ApiError && cause.code === "revision_conflict";
  }
  function mayLeave() {
    return (
      !dirty.value ||
      window.confirm(
        "Bạn có thay đổi chưa lưu. Bỏ thay đổi và chuyển tài liệu?",
      )
    );
  }
  async function refresh() {
    const attempt = ++sequence;
    loading.value = true;
    error.value = "";
    try {
      const value = await api.workspace();
      if (attempt !== sequence) return;
      workspace.value = value;
      if (!current.value && value.documents[0]) {
        const document = await api.document(value.documents[0].id);
        if (attempt === sequence) apply(document);
      }
    } catch (cause) {
      if (attempt === sequence) report(cause);
    } finally {
      if (attempt === sequence) loading.value = false;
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
    const attempt = ++sequence;
    loading.value = true;
    error.value = "";
    notice.value = "";
    try {
      const document = await api.document(id);
      if (attempt === sequence) apply(document);
    } catch (cause) {
      if (attempt === sequence) report(cause);
    } finally {
      if (attempt === sequence) loading.value = false;
    }
  }
  async function run(
    operation: () => Promise<DocumentDetail>,
    message: string,
  ) {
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
      "Đã mở tài liệu mẫu. Hãy bấm vào từng nguồn để đối chiếu.",
    );
  }
  async function upload(file: File, kind: DocumentKind) {
    if (!mayLeave()) return false;
    return run(
      () => api.upload(file, kind),
      "Đã đọc tài liệu. Kết quả đang chờ bạn đối chiếu.",
    );
  }
  async function save() {
    if (!current.value) return;
    const { id, revision } = current.value;
    const fields = draft.value.map((field) => ({ ...field }));
    await run(
      () => api.review(id, revision, fields),
      "Đã lưu bản đối chiếu và tính lại các kiểm tra.",
    );
  }
  async function approve() {
    if (!current.value || !canApprove.value) return;
    const { id, revision } = current.value;
    await run(
      () => api.approve(id, revision),
      "Đã xác nhận bản này. Bạn có thể tải dữ liệu JSON.",
    );
  }
  async function remove() {
    if (
      !current.value ||
      busy.value ||
      loading.value ||
      !window.confirm(
        "Xóa tài liệu cùng file gốc và lịch sử duyệt? Thao tác không khôi phục được.",
      )
    )
      return;
    const { id, revision } = current.value;
    busy.value = true;
    error.value = "";
    try {
      await api.remove(id, revision);
      current.value = undefined;
      draft.value = [];
      notice.value = "Đã xóa tài liệu.";
      if (workspace.value)
        workspace.value.documents = workspace.value.documents.filter(
          (item) => item.id !== id,
        );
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
    sequence++;
    window.removeEventListener("beforeunload", beforeUnload);
  });
  return {
    workspace,
    current,
    draft,
    busy,
    loading,
    error,
    notice,
    conflict,
    dirty,
    canApprove,
    refresh,
    select,
    sample,
    upload,
    save,
    approve,
    remove,
  };
}
