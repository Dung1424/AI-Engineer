import { computed, onUnmounted, ref } from "vue";
import { api, ApiError } from "../services/api";
import { mergeEvents } from "../services/conversation-events";
import type {
  Conversation,
  ConversationDetail,
  Message,
  StoreInfo,
} from "../types";

export function useChat(accountId = "test") {
  const storageKey = `may-support-active:${accountId}`;
  const conversations = ref<Conversation[]>([]);
  const total = ref(0);
  const active = ref<ConversationDetail | null>(null);
  const activeId = ref<string | null>(null);
  const store = ref<StoreInfo | null>(null);
  const error = ref("");
  const loading = ref(false);
  const starting = ref(false);
  const pendingIds = ref<string[]>([]);
  const sending = computed(
    () => activeId.value !== null && pendingIds.value.includes(activeId.value),
  );
  const connection = ref("");
  const failedSend = ref<{
    id: string;
    content: string;
    requestId: string;
    action?: { order_code: string } | null;
  } | null>(null);
  const supportRetry = ref<{
    id: string;
    kind: "handoff" | "resume";
    requestId: string;
    revision?: number;
  } | null>(null);
  const supportBusy = ref(false);
  const pendingKeys = new Map<string, string>();
  let pollingEvents = false;
  let disposed = false;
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
    if (disposed || version !== listVersion) return;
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
      if (!disposed && version === selectionVersion) {
        active.value = result;
        window.localStorage.setItem(storageKey, id);
      }
    } catch (cause) {
      if (version === selectionVersion) reportError(cause);
    } finally {
      if (version === selectionVersion) loading.value = false;
    }
  }
  async function initialize() {
    const results = await Promise.allSettled([api.store(), refreshList()]);
    const [storeResult] = results;
    if (storeResult.status === "fulfilled") store.value = storeResult.value;
    for (const result of results)
      if (result.status === "rejected") reportError(result.reason);
    const remembered = window.localStorage.getItem(storageKey);
    if (remembered && conversations.value.some((row) => row.id === remembered))
      await select(remembered);
  }
  async function create() {
    if (starting.value) return;
    starting.value = true;
    error.value = "";
    try {
      const conversation = await api.create();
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
    retryMessage?: Message,
    action?: { order_code: string },
  ) {
    const trimmed = content.trim();
    if (!trimmed || trimmed.length > 2000 || starting.value) return false;
    error.value = "";
    const id = activeId.value ?? (await create());
    if (!id || pendingIds.value.includes(id)) return false;
    const retry = failedSend.value?.id === id ? failedSend.value : null;
    if (retry && retry.content !== trimmed) return false;
    const requestId =
      retryMessage?.request_id ?? retry?.requestId ?? crypto.randomUUID();
    const operation = retryMessage?.action ?? retry?.action ?? action;
    pendingKeys.set(id, requestId);
    let succeeded = false;
    let recorded = false;
    pendingIds.value = [...pendingIds.value, id];
    if (active.value?.id === id) {
      if (retryMessage) retryMessage.turn_status = "running";
      else if (!retry)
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
          action: operation,
        });
    }
    try {
      if (operation) await api.orderAction(id, operation.order_code, requestId);
      else await api.send(id, trimmed, requestId);
      succeeded = true;
      if (failedSend.value?.requestId === requestId) failedSend.value = null;
    } catch (cause) {
      if (!(
        cause instanceof ApiError &&
        ["stale_attempt", "turn_cancelled"].includes(cause.code)
      )) {
        reportError(cause);
        if (
          cause instanceof ApiError &&
          !["network_error", "internal_error", "database_busy"].includes(
            cause.code,
          )
        ) {
          // Lỗi xác định hoặc lượt bot đã lưu có retry ngay trên tin nhắn.
        } else
          failedSend.value = {
            id,
            content: trimmed,
            requestId,
            action: operation,
          };
      }
    } finally {
      if (pendingKeys.get(id) === requestId) {
        pendingKeys.delete(id);
        pendingIds.value = pendingIds.value.filter((value) => value !== id);
      }
      if (activeId.value === id) {
        await select(id, true);
        recorded = Boolean(
          active.value?.messages.some(
            (row) => row.request_id === requestId && row.sequence,
          ),
        );
      }
      try {
        await refreshList();
      } catch (cause) {
        reportError(cause);
      }
    }
    // Lỗi nghiệp vụ trước khi lưu tin phải giữ bản nháp; tin đã lưu có retry trong lịch sử.
    return failedSend.value?.requestId !== requestId && (succeeded || recorded);
  }
  async function remove(id: string) {
    try {
      await api.remove(id);
      if (activeId.value === id) {
        ++selectionVersion;
        activeId.value = null;
        active.value = null;
        window.localStorage.removeItem(storageKey);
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
  async function supportAction(kind: "handoff" | "resume") {
    const id = activeId.value;
    if (!id || supportBusy.value) return;
    const operation = supportRetry.value ?? {
      id,
      kind,
      requestId: crypto.randomUUID(),
      revision: active.value?.revision,
    };
    if (operation.id !== id || operation.kind !== kind) return;
    supportBusy.value = true;
    supportRetry.value = operation;
    try {
      if (kind === "handoff")
        await api.handoff(
          id,
          "Khách hàng yêu cầu nhân viên hỗ trợ từ giao diện chat.",
          operation.requestId,
          operation.revision,
        );
      else await api.resume(id, operation.requestId, operation.revision);
      supportRetry.value = null;
      pendingKeys.delete(id);
      pendingIds.value = pendingIds.value.filter((value) => value !== id);
      if (activeId.value === id) await select(id, true);
      await refreshList();
    } catch (cause) {
      reportError(cause);
      if (
        cause instanceof ApiError &&
        ["revision_conflict", "staff_active", "not_found"].includes(cause.code)
      ) {
        supportRetry.value = null;
        if (activeId.value === id) await select(id, true);
      }
    } finally {
      supportBusy.value = false;
    }
  }
  const handoff = () => supportAction("handoff");
  const resume = () => supportAction("resume");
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
  async function poll() {
    if (
      pollingEvents ||
      disposed ||
      !activeId.value ||
      !active.value ||
      sending.value
    )
      return;
    pollingEvents = true;
    const id = activeId.value,
      version = selectionVersion;
    try {
      let more = true;
      while (
        more &&
        !disposed &&
        version === selectionVersion &&
        active.value
      ) {
        const result = await api.events(id, active.value.cursor ?? 0);
        if (disposed || version !== selectionVersion || !active.value) break;
        active.value = mergeEvents(active.value, result);
        more = Boolean(result.has_more);
      }
      if (!disposed) connection.value = "";
    } catch (cause) {
      if (!disposed)
        connection.value =
          cause instanceof Error ? cause.message : "Đang mất kết nối hỗ trợ.";
    } finally {
      pollingEvents = false;
    }
  }
  const polling = window.setInterval(() => void poll(), 3000);
  onUnmounted(() => {
    disposed = true;
    ++selectionVersion;
    ++listVersion;
    window.clearInterval(polling);
  });
  return {
    connection,
    failedSend,
    supportBusy,
    supportRetry,
    poll,
    retrySend: () =>
      failedSend.value
        ? send(failedSend.value.content)
        : Promise.resolve(false),
    conversations,
    total,
    active,
    activeId,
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
    lookupOrder: (code: string) =>
      send(`Tra trạng thái đơn ${code}`, undefined, { order_code: code }),
    remove,
    rename,
    handoff,
    resume,
    rate,
  };
}
