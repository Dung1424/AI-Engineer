import { computed, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  CatalogItemInput,
  Feedback,
  ItemState,
  Mode,
  Policy,
  RecommendationResponse,
  Tab,
  Workspace,
} from "../types";

export function useRecommendations() {
  const workspace = ref<Workspace | null>(null);
  const response = ref<RecommendationResponse | null>(null);
  const mode = ref<Mode>("hybrid");
  const category = ref<string | null>(null);
  const excludeSeen = ref(true);
  const topK = ref(6);
  const diversityLambda = ref<number | null>(null);
  const tab = ref<Tab>("recommendations");
  const busy = ref("");
  const error = ref("");
  const notice = ref("");
  const pending = ref<Feedback | null>(null);
  const locked = computed(() => !!busy.value || !!pending.value);
  const catalog = computed(() => workspace.value?.catalog ?? []);
  const profile = computed(() => workspace.value?.profile);
  const policy = computed(() => workspace.value?.policy);
  const analytics = computed(() => workspace.value?.analytics ?? null);
  const isAdmin = computed(() => workspace.value?.user?.role === "admin");
  const preferredCategories = computed(
    () => profile.value?.preferred_categories ?? [],
  );
  const categories = computed(() => [
    ...new Map(
      catalog.value.map((item) => [item.category, item.category_label]),
    ).entries(),
  ]);
  const byId = computed(
    () => new Map(catalog.value.map((item) => [item.id, item])),
  );

  function resetSession() {
    workspace.value = null;
    response.value = null;
    pending.value = null;
    error.value = "";
    notice.value = "";
    tab.value = "recommendations";
  }

  function stateFor(id: string): ItemState {
    return (
      profile.value?.states.find((state) => state.item_id === id) ?? {
        item_id: id,
        views: 0,
        liked: false,
        hidden: false,
      }
    );
  }

  async function fetchRecommendations() {
    if (!workspace.value?.model.ready) {
      response.value = null;
      return;
    }
    try {
      response.value = await api.recommendations(
        workspace.value.profile.revision,
        mode.value,
        category.value,
        excludeSeen.value,
        topK.value,
        diversityLambda.value,
      );
    } catch (caught) {
      response.value = null;
      throw caught;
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
        caught instanceof Error ? caught.message : "Chưa hoàn tất thao tác.";
      return false;
    } finally {
      busy.value = "";
    }
  }

  const load = () =>
    run("Đang tải hồ sơ…", async () => {
      response.value = null;
      workspace.value = await api.workspace();
      await fetchRecommendations();
    });

  const refresh = () => run("Đang tính lại gợi ý…", fetchRecommendations);

  async function submit(command: Feedback) {
    pending.value = command;
    try {
      await api.feedback(command);
      pending.value = null;
    } catch (caught) {
      response.value = null;
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pending.value = null;
      throw caught;
    }
    workspace.value = await api.workspace();
    await fetchRecommendations();
    notice.value = "Đã cập nhật hồ sơ và tính lại gợi ý.";
  }

  const feedback = (input: Omit<Feedback, "request_id" | "revision">) => {
    if (locked.value || !profile.value) return Promise.resolve(false);
    const command: Feedback = {
      ...input,
      revision: profile.value.revision,
      request_id: crypto.randomUUID().replaceAll("-", ""),
    };
    return run("Đang cập nhật sở thích…", () => submit(command));
  };

  const retry = () => {
    if (!pending.value) return Promise.resolve(false);
    const command = { ...pending.value };
    return run("Đang xác nhận lại thao tác…", () => submit(command));
  };

  async function changeMode(next: Mode) {
    if (locked.value || mode.value === next) return;
    mode.value = next;
    await refresh();
  }

  const updatePolicy = (next: Omit<Policy, "updated_at" | "updated_by">) =>
    run("Đang cập nhật Policy xếp hạng…", async () => {
      await api.updatePolicy(next);
      workspace.value = await api.workspace();
      await fetchRecommendations();
      notice.value = "Đã lưu Policy mới và tính lại bảng gợi ý.";
    });

  const retrain = (includeLive = true) =>
    run("Đang huấn luyện lại model & hot-swap…", async () => {
      const res = await api.retrain(includeLive);
      workspace.value = await api.workspace();
      await fetchRecommendations();
      notice.value = `Đã cập nhật model mới (${res.model.total_items ?? catalog.value.length} tài nguyên, ${res.model.live_events_included ?? 0} tương tác thực) trong ${res.duration_ms} ms.`;
    });

  const createCatalogItem = (item: CatalogItemInput) =>
    run("Đang thêm tài nguyên & cập nhật model…", async () => {
      await api.createCatalogItem(item);
      workspace.value = await api.workspace();
      await fetchRecommendations();
      notice.value =
        "Đã thêm bài mới (Cold-item) và hot-swap model — sẵn sàng gợi ý ngay!";
    });

  const deleteCatalogItem = (itemId: string) =>
    run("Đang xóa tài nguyên & cập nhật model…", async () => {
      await api.deleteCatalogItem(itemId);
      workspace.value = await api.workspace();
      await fetchRecommendations();
      notice.value = "Đã xóa tài nguyên tùy chỉnh và cập nhật model.";
    });

  return {
    workspace,
    response,
    mode,
    category,
    excludeSeen,
    topK,
    diversityLambda,
    tab,
    busy,
    error,
    notice,
    pending,
    locked,
    catalog,
    profile,
    policy,
    analytics,
    isAdmin,
    preferredCategories,
    categories,
    byId,
    resetSession,
    stateFor,
    load,
    refresh,
    feedback,
    retry,
    changeMode,
    updatePolicy,
    retrain,
    createCatalogItem,
    deleteCatalogItem,
  };
}
