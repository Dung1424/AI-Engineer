import { computed, ref } from "vue";
import { api } from "../services/api";
import type {
  Kind,
  Mode,
  SearchResponse,
  SearchStrategy,
  Workspace,
} from "../types";

export function useSearch() {
  const workspace = ref<Workspace | null>(null);
  const mode = ref<Mode>("all");
  const strategy = ref<SearchStrategy>("hybrid");
  const query = ref("");
  const sourceId = ref<string | null>(null);
  const selectedTags = ref<string[]>([]);
  const topK = ref(6);
  const minScore = ref<number | null>(null);
  const busy = ref("");
  const error = ref("");
  const notice = ref("");
  const response = ref<SearchResponse | null>(null);

  const kind = computed<Kind>(() =>
    mode.value === "description" ||
    mode.value === "similar" ||
    mode.value === "visual"
      ? "image"
      : "text",
  );
  const canEdit = computed(() => {
    const role = workspace.value?.user?.role;
    return !role || role === "admin" || role === "editor";
  });
  const assets = computed(() => {
    const all = workspace.value?.assets ?? [];
    if (mode.value === "all") return all;
    return all.filter((item) => item.kind === kind.value);
  });
  const textAssets = computed(
    () => workspace.value?.assets.filter((item) => item.kind === "text") ?? [],
  );
  const imageAssets = computed(
    () => workspace.value?.assets.filter((item) => item.kind === "image") ?? [],
  );
  const availableTags = computed(() => workspace.value?.tags ?? []);
  const collection = computed(() =>
    workspace.value?.collections.find((item) => item.kind === kind.value),
  );
  const model = computed(() => workspace.value?.models[kind.value]);

  function isKindIndexed(target: Kind) {
    const col = workspace.value?.collections.find((c) => c.kind === target);
    const mod = workspace.value?.models[target];
    return (
      !!col &&
      !!mod?.ready &&
      col.revision === col.indexed_revision &&
      col.fingerprint === mod.fingerprint
    );
  }

  const indexed = computed(() => {
    if (mode.value === "all") {
      return (
        (textAssets.value.length > 0 && isKindIndexed("text")) ||
        (imageAssets.value.length > 0 && isKindIndexed("image"))
      );
    }
    return isKindIndexed(kind.value);
  });

  const needsReindexKind = computed<Kind | null>(() => {
    if (
      textAssets.value.length > 0 &&
      workspace.value?.models.text?.ready &&
      !isKindIndexed("text")
    ) {
      return "text";
    }
    if (
      imageAssets.value.length > 0 &&
      workspace.value?.models.image?.ready &&
      !isKindIndexed("image")
    ) {
      return "image";
    }
    return null;
  });

  function reset() {
    workspace.value = null;
    response.value = null;
    sourceId.value = null;
    selectedTags.value = [];
    error.value = "";
    notice.value = "";
  }

  function toggleTag(tag: string) {
    const exists = selectedTags.value.includes(tag);
    selectedTags.value = exists
      ? selectedTags.value.filter((t) => t !== tag)
      : [...selectedTags.value, tag];
  }

  async function refresh() {
    const prevResponse = response.value;
    workspace.value = await api.workspace();
    if (prevResponse) {
      const colKind: Kind =
        prevResponse.mode === "description" ||
        prevResponse.mode === "similar" ||
        prevResponse.mode === "visual"
          ? "image"
          : "text";
      const col = workspace.value.collections.find((c) => c.kind === colKind);
      if (
        prevResponse.mode !== "all" &&
        col &&
        col.revision !== prevResponse.revision
      ) {
        response.value = null;
      }
    }
    if (
      sourceId.value &&
      !workspace.value.assets.some((item) => item.id === sourceId.value)
    ) {
      sourceId.value = null;
    }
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

  function changeMode(next: Mode) {
    if (busy.value) return;
    mode.value = next;
    response.value = null;
    error.value = "";
    notice.value = "";
  }

  const load = () => run("Đang tải thư viện…", refresh);

  const seed = () =>
    run("Đang nạp bộ dữ liệu mẫu & tự lập chỉ mục…", async () => {
      response.value = null;
      const result = await api.seed();
      await refresh();
      notice.value = result.added
        ? `Đã nạp ${result.added} tài nguyên mẫu và tự động lập chỉ mục — tìm kiếm được ngay!`
        : "Bộ dữ liệu mẫu đã sẵn sàng trong thư viện.";
    });

  const buildIndex = (targetKind?: Kind) =>
    run("Đang lập chỉ mục vector…", async () => {
      const k = targetKind ?? kind.value;
      const col = workspace.value?.collections.find((c) => c.kind === k);
      if (!col) return;
      response.value = null;
      const result = await api.index(k, col.revision);
      await refresh();
      notice.value = `Đã cập nhật ${result.vectors} vector trong ${(result.duration_ms / 1000).toFixed(2)} giây.`;
    });

  const search = () =>
    run("Đang tìm kiếm…", async () => {
      if (mode.value === "visual") return;
      response.value = null;
      response.value = await api.search({
        mode: mode.value,
        strategy: strategy.value,
        query: query.value.trim(),
        asset_id: sourceId.value,
        tags: selectedTags.value,
        top_k: topK.value,
        min_score: minScore.value,
      });
    });

  const searchByImage = (file: File) =>
    run("Đang đối chiếu hình ảnh…", async () => {
      response.value = null;
      response.value = await api.searchByImage(
        file,
        topK.value,
        minScore.value,
        selectedTags.value,
      );
    });

  const remove = (id: string) =>
    run("Đang xóa tài nguyên…", async () => {
      const asset = workspace.value?.assets.find((item) => item.id === id);
      const state = workspace.value?.collections.find(
        (item) => item.kind === asset?.kind,
      );
      if (!state) return;
      await api.remove(id, state.revision);
      response.value = null;
      await refresh();
      notice.value = "Đã xóa tài nguyên và tự đồng bộ chỉ mục.";
    });

  const add = (action: () => Promise<unknown>) =>
    run("Đang lưu và cập nhật chỉ mục…", async () => {
      const res = (await action()) as { auto_indexed?: boolean } | undefined;
      response.value = null;
      await refresh();
      notice.value = res?.auto_indexed
        ? "Đã lưu và tự động lập chỉ mục — tìm kiếm được ngay!"
        : "Đã lưu vào thư viện.";
    });

  return {
    workspace,
    mode,
    strategy,
    query,
    sourceId,
    selectedTags,
    topK,
    minScore,
    busy,
    error,
    notice,
    response,
    kind,
    canEdit,
    assets,
    textAssets,
    imageAssets,
    availableTags,
    collection,
    model,
    indexed,
    needsReindexKind,
    reset,
    toggleTag,
    load,
    seed,
    buildIndex,
    search,
    searchByImage,
    changeMode,
    remove,
    add,
  };
}
