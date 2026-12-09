import { computed, ref } from "vue";
import { api, ApiError } from "../services/api";
import type {
  Feedback,
  ItemState,
  Mode,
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
  const tab = ref<Tab>("recommendations");
  const busy = ref("");
  const error = ref("");
  const notice = ref("");
  const pending = ref<Feedback | null>(null);
  const locked = computed(() => !!busy.value || !!pending.value);
  const catalog = computed(() => workspace.value?.catalog ?? []);
  const profile = computed(() => workspace.value?.profile);
  const categories = computed(() => [
    ...new Map(
      catalog.value.map((item) => [item.category, item.category_label]),
    ).entries(),
  ]);
  const byId = computed(
    () => new Map(catalog.value.map((item) => [item.id, item])),
  );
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
    response.value = null;
    if (!workspace.value?.model.ready) return;
    response.value = await api.recommendations(
      workspace.value.profile.revision,
      mode.value,
      category.value,
      excludeSeen.value,
      topK.value,
    );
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
    response.value = null;
    pending.value = command;
    try {
      await api.feedback(command);
      pending.value = null;
    } catch (caught) {
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pending.value = null;
      throw caught;
    }
    // Tách lỗi ghi khỏi lỗi đọc lại: đã ghi thành công thì không gửi lại với mã mới.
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
  return {
    workspace,
    response,
    mode,
    category,
    excludeSeen,
    topK,
    tab,
    busy,
    error,
    notice,
    pending,
    locked,
    catalog,
    profile,
    categories,
    byId,
    stateFor,
    load,
    refresh,
    feedback,
    retry,
    changeMode,
  };
}
