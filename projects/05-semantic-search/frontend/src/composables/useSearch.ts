import { computed, ref } from "vue";
import { api } from "../services/api";
import type {
  FeedbackVerdict,
  Kind,
  Mode,
  RegionBox,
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
  const selectedCategory = ref("");
  const selectedColor = ref("");
  const refineText = ref("");
  const textWeight = ref(0.35);
  const useRerank = ref(false);
  const cropBox = ref<[number, number, number, number] | null>(null);
  const detectedRegions = ref<RegionBox[]>([]);
  const queryPalette = ref<string[]>([]);
  const queryColorNames = ref<string[]>([]);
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
  const availableCategories = computed(() => workspace.value?.categories ?? []);
  const availableColors = computed(() => workspace.value?.colors ?? []);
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

  function toggleTag(tag: string) {
    const exists = selectedTags.value.includes(tag);
    selectedTags.value = exists
      ? selectedTags.value.filter((t) => t !== tag)
      : [...selectedTags.value, tag];
  }

  function toggleCategory(cat: string) {
    selectedCategory.value = selectedCategory.value === cat ? "" : cat;
  }

  function toggleColor(colorName: string) {
    selectedColor.value = selectedColor.value === colorName ? "" : colorName;
  }

  function clearFacets() {
    selectedTags.value = [];
    selectedCategory.value = "";
    selectedColor.value = "";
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
    run("Đang nạp bộ dữ liệu mẫu & lập chỉ mục đa vùng…", async () => {
      response.value = null;
      const result = await api.seed();
      await refresh();
      notice.value = result.added
        ? `Đã nạp ${result.added} tài nguyên mẫu và lập chỉ mục đa vùng — sẵn sàng thử tìm kiếm!`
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
        category: selectedCategory.value || null,
        color: selectedColor.value || null,
        top_k: topK.value,
        min_score: minScore.value,
      });
    });

  const searchByImage = (file: File) =>
    run(
      useRerank.value
        ? "Đang đối chiếu 3 tầng & VLM Re-rank…"
        : "Đang đối chiếu thị giác đa nhánh…",
      async () => {
        response.value = null;
        const res = await api.searchByImage(
          file,
          topK.value,
          minScore.value,
          selectedTags.value,
          {
            category: selectedCategory.value,
            color: selectedColor.value,
            refineText: refineText.value,
            textWeight: textWeight.value,
            cropBox: cropBox.value,
            useRerank: useRerank.value,
          },
        );
        response.value = res;
        if (res.query_analysis) {
          detectedRegions.value = res.query_analysis.regions || [];
          queryPalette.value = res.query_analysis.palette || [];
          queryColorNames.value = res.query_analysis.color_names || [];
        }
      },
    );

  const searchByImageUrl = (url: string) =>
    run("Đang tải ảnh từ URL & đối chiếu…", async () => {
      response.value = null;
      const res = await api.searchByImageUrl(url, {
        topK: topK.value,
        minScore: minScore.value,
        tags: selectedTags.value,
        category: selectedCategory.value,
        color: selectedColor.value,
        refineText: refineText.value,
        textWeight: textWeight.value,
        useRerank: useRerank.value,
      });
      response.value = res;
      if (res.query_analysis) {
        detectedRegions.value = res.query_analysis.regions || [];
        queryPalette.value = res.query_analysis.palette || [];
        queryColorNames.value = res.query_analysis.color_names || [];
      }
    });

  const sendFeedback = async (assetId: string, verdict: FeedbackVerdict) => {
    const qsig = response.value?.query_signature;
    if (!qsig) return;
    try {
      await api.recordFeedback(qsig, assetId, verdict);
      if (response.value) {
        response.value = {
          ...response.value,
          results: response.value.results.map((item) =>
            item.asset_id === assetId ? { ...item, feedback: verdict } : item,
          ),
        };
      }
      notice.value =
        verdict === "positive"
          ? "Đã ghi nhận đúng món (Hard Positive) — lần tìm tiếp theo sẽ ưu tiên hơn."
          : "Đã ghi nhận không khớp (Hard Negative) — lần tìm tiếp theo sẽ hạ điểm.";
    } catch (caught) {
      error.value =
        caught instanceof Error ? caught.message : "Chưa lưu được phản hồi.";
    }
  };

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
      const res = (await action()) as
        | { auto_indexed?: boolean; added?: number; duplicates?: number }
        | undefined;
      response.value = null;
      await refresh();
      if (res && typeof res.added === "number") {
        notice.value = `Đã nạp ${res.added} ảnh mới${res.duplicates ? ` (bỏ qua ${res.duplicates} ảnh trùng)` : ""} và tự động lập chỉ mục đa vùng!`;
      } else {
        notice.value = res?.auto_indexed
          ? "Đã lưu và tự động lập chỉ mục — tìm kiếm được ngay!"
          : "Đã lưu vào thư viện.";
      }
    });

  return {
    workspace,
    mode,
    strategy,
    query,
    sourceId,
    selectedTags,
    selectedCategory,
    selectedColor,
    refineText,
    textWeight,
    useRerank,
    cropBox,
    detectedRegions,
    queryPalette,
    queryColorNames,
    topK,
    minScore,
    busy,
    error,
    notice,
    response,
    kind,
    assets,
    textAssets,
    imageAssets,
    availableTags,
    availableCategories,
    availableColors,
    collection,
    model,
    indexed,
    needsReindexKind,
    toggleTag,
    toggleCategory,
    toggleColor,
    clearFacets,
    load,
    seed,
    buildIndex,
    search,
    searchByImage,
    searchByImageUrl,
    sendFeedback,
    changeMode,
    remove,
    add,
  };
}
