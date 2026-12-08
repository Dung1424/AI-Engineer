import { computed, onUnmounted, ref } from "vue";
import { api } from "../services/api";
import type {
  Conversation,
  ConversationDetail,
  Message,
  Provider,
  StoreInfo,
  SystemInfo,
} from "../types";

export function useChat() {
  const conversations = ref<Conversation[]>([]);
  const total = ref(0);
  const active = ref<ConversationDetail | null>(null);
  const activeId = ref<string | null>(null);
  const system = ref<SystemInfo | null>(null);
  const store = ref<StoreInfo | null>(null);
  const error = ref("");
  const loading = ref(false);
  const starting = ref(false);
  const pendingIds = ref<string[]>([]);
  const sending = computed(
    () => activeId.value !== null && pendingIds.value.includes(activeId.value),
  );
  let selectionVersion = 0;
  let listVersion = 0;

  function reportError(cause: unknown) {
    error.value =
      cause instanceof Error
        ? cause.message
        : "Có lỗi xảy ra. Vui lòng thử lại.";
  }
  async function refreshList(append = false) {
    const version = ++listVersion;
    const result = await api.conversations(
      append ? conversations.value.length : 0,
    );
    if (version !== listVersion) return;
    conversations.value = append
      ? [...conversations.value, ...result.items]
      : result.items;
    total.value = result.total;
  }
  async function select(id: string, keepVisible = false) {
    const version = ++selectionVersion;
    activeId.value = id;
    if (!keepVisible || active.value?.id !== id) active.value = null;
    loading.value = true;
    try {
      const result = await api.conversation(id);
      if (version === selectionVersion) {
        active.value = result;
        window.localStorage.setItem("may-support-active", id);
      }
    } catch (cause) {
      if (version === selectionVersion) reportError(cause);
    } finally {
      if (version === selectionVersion) loading.value = false;
    }
  }
  async function initialize() {
    const results = await Promise.allSettled([
      api.system(),
      api.store(),
      refreshList(),
    ]);
    const [systemResult, storeResult] = results;
    if (systemResult.status === "fulfilled") system.value = systemResult.value;
    if (storeResult.status === "fulfilled") store.value = storeResult.value;
    for (const result of results)
      if (result.status === "rejected") reportError(result.reason);
    const remembered = window.localStorage.getItem("may-support-active");
    if (remembered && conversations.value.some((row) => row.id === remembered))
      await select(remembered);
  }
  async function create(provider: Provider) {
    starting.value = true;
    error.value = "";
    try {
      const conversation = await api.create(provider);
      await refreshList();
      await select(conversation.id);
      return conversation.id;
    } catch (cause) {
      reportError(cause);
    } finally {
      starting.value = false;
    }
  }
  async function send(
    content: string,
    provider: Provider,
    retryMessage?: Message,
  ) {
    const trimmed = content.trim();
    if (!trimmed || trimmed.length > 2000) return false;
    error.value = "";
    const id = activeId.value ?? (await create(provider));
    if (!id || pendingIds.value.includes(id)) return false;
    const requestId = retryMessage?.request_id ?? crypto.randomUUID();
    pendingIds.value = [...pendingIds.value, id];
    if (active.value?.id === id) {
      if (retryMessage) retryMessage.turn_status = "running";
      else
        active.value.messages.push({
          id: requestId,
          turn_id: requestId,
          request_id: requestId,
          role: "user",
          content: trimmed,
          rating: null,
          created_at: new Date().toISOString(),
          turn_status: "running",
          error_code: null,
          error_message: null,
          sources: [],
          tool_calls: 0,
          model_rounds: 0,
        });
    }
    try {
      await api.send(id, trimmed, requestId);
    } catch (cause) {
      reportError(cause);
    } finally {
      pendingIds.value = pendingIds.value.filter((value) => value !== id);
      if (activeId.value === id) await select(id, true);
      try {
        await refreshList();
      } catch (cause) {
        reportError(cause);
      }
    }
    return true;
  }
  async function remove(id: string) {
    try {
      await api.remove(id);
      if (activeId.value === id) {
        ++selectionVersion;
        activeId.value = null;
        active.value = null;
        window.localStorage.removeItem("may-support-active");
      }
      await refreshList();
    } catch (cause) {
      reportError(cause);
    }
  }
  async function rename(id: string, title: string) {
    if (!title.trim()) return;
    try {
      await api.rename(id, title.trim());
      if (active.value?.id === id) active.value.title = title.trim();
      await refreshList();
    } catch (cause) {
      reportError(cause);
    }
  }
  async function handoff() {
    const id = activeId.value;
    if (!id) return;
    try {
      await api.handoff(
        id,
        "Khách hàng yêu cầu nhân viên hỗ trợ từ giao diện chat.",
      );
      if (activeId.value === id) await select(id, true);
      await refreshList();
    } catch (cause) {
      reportError(cause);
    }
  }
  async function resume() {
    const id = activeId.value;
    if (!id) return;
    try {
      await api.resume(id);
      if (activeId.value === id) await select(id, true);
      await refreshList();
    } catch (cause) {
      reportError(cause);
    }
  }
  async function rate(message: Message, rating: -1 | 1) {
    const id = activeId.value;
    if (!id) return;
    const value = message.rating === rating ? null : rating;
    try {
      await api.feedback(id, message.id, value);
      message.rating = value;
    } catch (cause) {
      reportError(cause);
    }
  }
  const polling = window.setInterval(() => {
    if (
      activeId.value &&
      active.value?.messages.some((row) => row.turn_status === "running") &&
      !sending.value
    ) {
      void select(activeId.value, true);
    }
  }, 3000);
  onUnmounted(() => window.clearInterval(polling));
  return {
    conversations,
    total,
    active,
    activeId,
    system,
    store,
    error,
    loading,
    starting,
    sending,
    pendingIds,
    initialize,
    refreshList,
    select,
    create,
    send,
    remove,
    rename,
    handoff,
    resume,
    rate,
  };
}
