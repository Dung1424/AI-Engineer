import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  DocumentDetail,
  FieldEdit,
  LineItemEdit,
  UploadKind,
  Workspace,
} from "../types";

function toLineItemEdits(document?: DocumentDetail): LineItemEdit[] {
  return (document?.line_items ?? []).map(
    ({ description, quantity, unit_price, amount, tax_rate }) => ({
      description,
      quantity: quantity ?? null,
      unit_price: unit_price ?? null,
      amount: amount ?? null,
      tax_rate: tax_rate ?? null,
    }),
  );
}

export function useDocuments() {
  const workspace = ref<Workspace>(),
    current = ref<DocumentDetail>(),
    draft = ref<FieldEdit[]>([]),
    draftLineItems = ref<LineItemEdit[]>([]);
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
        ) ||
      JSON.stringify(draftLineItems.value) !==
        JSON.stringify(toLineItemEdits(current.value)),
  );

  const canReviewDecision = computed(() => {
    const role = workspace.value?.user?.role;
    return !role || role === "reviewer" || role === "admin";
  });

  const canApprove = computed(
    () =>
      canReviewDecision.value &&
      !!current.value &&
      !dirty.value &&
      !busy.value &&
      current.value.status !== "approved" &&
      current.value.fields.every((field) => field.reviewed) &&
      !current.value.checks.some((check) => check.severity === "error"),
  );

  let sequence = 0;

  function reset() {
    sequence++;
    workspace.value = undefined;
    current.value = undefined;
    draft.value = [];
    draftLineItems.value = [];
    error.value = "";
    notice.value = "";
    conflict.value = false;
  }

  function apply(document: DocumentDetail) {
    current.value = document;
    draft.value = document.fields.map(({ key, value, reviewed }) => ({
      key,
      value,
      reviewed,
    }));
    draftLineItems.value = toLineItemEdits(document);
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

  async function upload(file: File, kind: UploadKind) {
    if (!mayLeave()) return false;
    return run(
      () => api.upload(file, kind),
      "Đã đọc và trích xuất tài liệu. Kết quả đang chờ bạn đối chiếu.",
    );
  }

  async function save() {
    if (!current.value) return;
    const { id, revision } = current.value;
    const fields = draft.value.map((field) => ({ ...field }));
    const includeItems =
      current.value.kind === "invoice" &&
      (draftLineItems.value.length > 0 ||
        (current.value.line_items?.length ?? 0) > 0);
    const items = includeItems
      ? draftLineItems.value.map((item) => ({ ...item }))
      : undefined;
    await run(
      () => api.review(id, revision, fields, items),
      "Đã lưu bản đối chiếu và tính lại các kiểm tra.",
    );
  }

  async function approve() {
    if (!current.value || !canApprove.value) return;
    const { id, revision } = current.value;
    await run(
      () => api.approve(id, revision),
      "Đã xác nhận bản này. Bạn có thể xuất JSON hoặc CSV.",
    );
  }

  async function reject(reason: string) {
    if (!current.value || !canReviewDecision.value) return false;
    const { id, revision } = current.value;
    return run(
      () => api.reject(id, revision, reason),
      "Đã đánh dấu từ chối và ghi lại lý do vào lịch sử.",
    );
  }

  async function remove(target?: { id: string; revision: number; name?: string }) {
    const item = target ?? current.value;
    if (!item || busy.value || loading.value) return;
    const label = item.name ? `"${item.name}"` : "tài liệu này";
    if (
      !window.confirm(
        `Xóa ${label}, file gốc và toàn bộ lịch sử đối chiếu của nó?`,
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
        workspace.value.documents = workspace.value.documents.filter(
          (doc) => doc.id !== id,
        );
      }
      notice.value = "Đã xóa tài liệu khỏi kho.";
      if (deletingCurrent) {
        current.value = undefined;
        draft.value = [];
        draftLineItems.value = [];
        const next = workspace.value?.documents[0];
        if (next) {
          busy.value = false;
          await select(next.id, true);
        }
      }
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
  onBeforeUnmount(() => window.removeEventListener("beforeunload", beforeUnload));

  return {
    workspace,
    current,
    draft,
    draftLineItems,
    busy,
    loading,
    error,
    notice,
    dirty,
    canApprove,
    canReviewDecision,
    conflict,
    reset,
    refresh,
    select,
    sample,
    upload,
    save,
    approve,
    reject,
    remove,
  };
}
