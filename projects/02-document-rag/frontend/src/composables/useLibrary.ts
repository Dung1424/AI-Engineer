import { computed, ref } from "vue";
import { api } from "../services/api";
import type {
  LibraryDocument,
  RetrievalBackend,
  SystemInfo,
  Workspace,
} from "../types";
export function useLibrary() {
  const documents = ref<LibraryDocument[]>([]),
    selectedIds = ref<string[]>([]),
    workspace = ref<Workspace | null>(null),
    system = ref<SystemInfo | null>(null);
  const loading = ref(false),
    mutating = ref(false),
    indexing = ref(false),
    error = ref(""),
    notice = ref("");
  const ready = computed(
    () =>
      workspace.value?.index?.state === "ready" && documents.value.length > 0,
  );
  let refreshVersion = 0;
  function report(cause: unknown) {
    error.value =
      cause instanceof Error
        ? cause.message
        : "Có lỗi xảy ra. Vui lòng thử lại.";
  }
  async function refresh() {
    const version = ++refreshVersion;
    const [files, status] = await Promise.all([
      api.documents(),
      api.workspace(),
    ]);
    if (version !== refreshVersion) return;
    const allSelected =
      documents.value.length === 0 ||
      selectedIds.value.length === documents.value.length;
    documents.value = files.items;
    workspace.value = status;
    selectedIds.value = allSelected
      ? files.items.map((row) => row.id)
      : selectedIds.value.filter((id) =>
          files.items.some((row) => row.id === id),
        );
  }
  async function initialize() {
    loading.value = true;
    try {
      const [info] = await Promise.all([api.system(), refresh()]);
      system.value = info;
    } catch (cause) {
      report(cause);
    } finally {
      loading.value = false;
    }
  }
  async function samples() {
    mutating.value = true;
    error.value = "";
    notice.value = "";
    try {
      await api.samples();
      await refresh();
      notice.value =
        "Đã nạp tài liệu Thư viện Mây. Bước tiếp theo: lập chỉ mục.";
    } catch (cause) {
      report(cause);
      await refresh().catch(() => {});
    } finally {
      mutating.value = false;
    }
  }
  async function upload(files: File[]) {
    mutating.value = true;
    error.value = "";
    notice.value = "";
    let added = 0,
      duplicates = 0;
    try {
      for (const file of files) {
        const result = await api.upload(file);
        result.duplicate ? duplicates++ : added++;
      }
      notice.value = `Đã thêm ${added} tài liệu${duplicates ? `; ${duplicates} file đã có trong kho` : ""}.`;
      return true;
    } catch (cause) {
      report(cause);
      return false;
    } finally {
      await refresh().catch(report);
      mutating.value = false;
    }
  }
  async function build(backend: RetrievalBackend) {
    indexing.value = true;
    error.value = "";
    notice.value = "";
    try {
      const result = await api.buildIndex(backend);
      await refresh();
      notice.value = `Đã lập chỉ mục ${result.index?.chunk_count} đoạn, ${result.index?.dimension} chiều.`;
    } catch (cause) {
      report(cause);
      await refresh().catch(() => {});
    } finally {
      indexing.value = false;
    }
  }
  async function remove(id: string) {
    error.value = "";
    try {
      await api.removeDocument(id);
      await refresh();
      notice.value =
        "Đã xóa tài liệu và các lượt hỏi đã sử dụng nó. Cần cập nhật chỉ mục.";
      return true;
    } catch (cause) {
      report(cause);
      return false;
    }
  }
  function toggle(id: string) {
    selectedIds.value = selectedIds.value.includes(id)
      ? selectedIds.value.filter((value) => value !== id)
      : [...selectedIds.value, id];
  }
  function selectAll() {
    selectedIds.value =
      selectedIds.value.length === documents.value.length
        ? []
        : documents.value.map((row) => row.id);
  }
  return {
    documents,
    selectedIds,
    workspace,
    system,
    loading,
    mutating,
    indexing,
    error,
    notice,
    ready,
    initialize,
    refresh,
    samples,
    upload,
    build,
    remove,
    toggle,
    selectAll,
  };
}
