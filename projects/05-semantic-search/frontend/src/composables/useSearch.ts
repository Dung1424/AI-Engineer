import { computed, ref } from "vue";
import { api } from "../services/api";
import type { Kind, Mode, SearchResponse, Workspace } from "../types";

export function useSearch() {
  const workspace = ref<Workspace | null>(null);
  const mode = ref<Mode>("text");
  const query = ref("");
  const sourceId = ref<string | null>(null);
  const topK = ref(5);
  const minScore = ref(-1);
  const busy = ref("");
  const error = ref("");
  const notice = ref("");
  const response = ref<SearchResponse | null>(null);
  const kind = computed<Kind>(() => (mode.value === "text" ? "text" : "image"));
  const assets = computed(
    () =>
      workspace.value?.assets.filter((item) => item.kind === kind.value) ?? [],
  );
  const collection = computed(() =>
    workspace.value?.collections.find((item) => item.kind === kind.value),
  );
  const model = computed(() => workspace.value?.models[kind.value]);
  const indexed = computed(
    () =>
      !!collection.value &&
      !!model.value?.ready &&
      collection.value.revision === collection.value.indexed_revision &&
      collection.value.fingerprint === model.value.fingerprint,
  );

  async function refresh() {
    workspace.value = await api.workspace();
    if (response.value) {
      const resultKind = response.value.mode === "text" ? "text" : "image";
      const current = workspace.value.collections.find(
        (item) => item.kind === resultKind,
      );
      if (
        current?.revision !== response.value.revision ||
        current?.indexed_revision !== response.value.revision ||
        current.fingerprint !== response.value.fingerprint
      )
        response.value = null;
    }
    if (
      sourceId.value &&
      !workspace.value.assets.some((item) => item.id === sourceId.value)
    )
      sourceId.value = null;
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
    query.value = "";
    response.value = null;
    error.value = "";
    notice.value = "";
  }
  const load = () => run("Đang tải thư viện…", refresh);
  const seed = () =>
    run("Đang thêm bộ dữ liệu mẫu…", async () => {
      response.value = null;
      const result = await api.seed();
      await refresh();
      notice.value = result.added
        ? `Đã thêm ${result.added} tài nguyên. Tạo chỉ mục để bắt đầu tìm.`
        : "Bộ dữ liệu mẫu đã có trong thư viện.";
    });
  const buildIndex = () =>
    run("Đang tạo chỉ mục bằng model local…", async () => {
      if (!collection.value) return;
      response.value = null;
      const result = await api.index(kind.value, collection.value.revision);
      await refresh();
      notice.value = `Đã tạo ${result.vectors} vector trong ${(result.duration_ms / 1000).toFixed(1)} giây.`;
    });
  const search = () =>
    run("Đang tìm theo ý nghĩa…", async () => {
      response.value = null;
      response.value = await api.search({
        mode: mode.value,
        query: query.value.trim(),
        asset_id: sourceId.value,
        top_k: topK.value,
        min_score: minScore.value,
      });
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
      notice.value = "Đã xóa. Tạo lại chỉ mục cho phần thư viện vừa thay đổi.";
    });
  const add = (action: () => Promise<unknown>) =>
    run("Đang lưu tài nguyên…", async () => {
      await action();
      response.value = null;
      await refresh();
      notice.value = "Đã lưu. Tạo lại chỉ mục để tìm dữ liệu mới.";
    });
  return {
    workspace,
    mode,
    query,
    sourceId,
    topK,
    minScore,
    busy,
    error,
    notice,
    response,
    kind,
    assets,
    collection,
    model,
    indexed,
    load,
    seed,
    buildIndex,
    search,
    changeMode,
    remove,
    add,
  };
}
