import { computed, onUnmounted, ref } from "vue";
import { ApiError } from "../services/api";
import { mergeEvents } from "../services/conversation-events";
import {
  supportApi,
  type InboxView,
  type SupportCommand,
} from "../services/support";
import type { SupportDetail, Ticket } from "../types";

export function useSupport() {
  const view = ref<InboxView>("waiting");
  const tickets = ref<Ticket[]>([]);
  const counts = ref({ waiting: 0, mine: 0, closed: 0 });
  const nextCursor = ref<string | null>(null);
  const selectedId = ref<string | null>(null);
  const detail = ref<SupportDetail | null>(null);
  const error = ref("");
  const connection = ref("");
  const loading = ref(false);
  const busy = ref(false);
  const pending = ref<SupportCommand | null>(null);
  let disposed = false,
    selection = 0,
    listing = 0,
    polling = false,
    pages = 1;
  const report = (cause: unknown) =>
    cause instanceof Error ? cause.message : "Chưa kết nối được khu hỗ trợ.";
  async function refreshList(append = false) {
    const version = ++listing,
      currentView = view.value;
    const rows: Ticket[] = append ? [...tickets.value] : [];
    let cursor = append ? nextCursor.value : null;
    if (append && !cursor) return;
    for (let page = 0; page < (append ? 1 : pages); page++) {
      const result = await supportApi.list(currentView, cursor ?? undefined);
      if (disposed || version !== listing) return;
      rows.push(...result.items);
      counts.value = result.counts;
      cursor = result.next_cursor;
      if (!cursor) break;
    }
    if (append) pages++;
    tickets.value = [...new Map(rows.map((row) => [row.id, row])).values()];
    nextCursor.value = cursor;
  }
  async function switchView(next: InboxView) {
    view.value = next;
    pages = 1;
    tickets.value = [];
    nextCursor.value = null;
    try {
      await refreshList();
    } catch (cause) {
      error.value = report(cause);
    }
  }
  async function select(id: string) {
    const version = ++selection;
    selectedId.value = id;
    detail.value = null;
    loading.value = true;
    error.value = "";
    try {
      const result = await supportApi.detail(id);
      if (!disposed && version === selection) detail.value = result;
    } catch (cause) {
      if (!disposed && version === selection) error.value = report(cause);
    } finally {
      if (!disposed && version === selection) loading.value = false;
    }
  }
  function clearSelection() {
    ++selection;
    selectedId.value = null;
    detail.value = null;
    loading.value = false;
  }
  async function poll() {
    if (disposed || polling) return;
    polling = true;
    const id = selectedId.value,
      version = selection;
    try {
      if (id && detail.value) {
        let more = true;
        while (more && !disposed && version === selection && detail.value) {
          const result = await supportApi.events(id, detail.value.cursor ?? 0);
          if (disposed || version !== selection || !detail.value) break;
          detail.value = mergeEvents(detail.value, result);
          more = Boolean(result.has_more);
        }
      }
      await refreshList();
      if (!disposed) connection.value = "";
    } catch (cause) {
      if (!disposed) connection.value = report(cause);
    } finally {
      polling = false;
    }
  }
  async function execute(command: SupportCommand) {
    if (busy.value) return false;
    pending.value = command;
    busy.value = true;
    error.value = "";
    try {
      const result = await supportApi.execute(command);
      if (disposed) return true;
      pending.value = null;
      if (
        detail.value?.selected_ticket.id === command.ticketId &&
        result.revision >= detail.value.selected_ticket.revision
      )
        detail.value.selected_ticket = result;
      await poll();
      return true;
    } catch (cause) {
      if (disposed) return false;
      error.value = report(cause);
      // Lỗi nghiệp vụ xác định là chưa ghi; lỗi mạng/500 giữ nguyên command để replay.
      if (
        cause instanceof ApiError &&
        [
          "revision_conflict",
          "ticket_taken",
          "ticket_not_assigned",
          "not_assignee",
          "ticket_inactive",
          "validation_error",
          "not_found",
        ].includes(cause.code)
      ) {
        pending.value = null;
        await poll();
      }
      return false;
    } finally {
      if (!disposed) busy.value = false;
    }
  }
  async function act(
    action: SupportCommand["action"],
    content?: string,
    mode?: "bot" | "resolved",
  ) {
    if (!detail.value || pending.value) return false;
    const ticket = detail.value.selected_ticket;
    return execute({
      ticketId: ticket.id,
      action,
      payload: {
        request_id: crypto.randomUUID(),
        expected_revision: ticket.revision,
        ...(content ? { content } : {}),
        ...(mode ? { mode } : {}),
      },
    });
  }
  const timer = window.setInterval(() => void poll(), 3000);
  onUnmounted(() => {
    disposed = true;
    selection++;
    listing++;
    window.clearInterval(timer);
  });
  return {
    view,
    tickets,
    counts,
    nextCursor,
    selectedId,
    detail,
    error,
    connection,
    loading,
    busy,
    pending,
    hasPending: computed(() => Boolean(pending.value)),
    select,
    clearSelection,
    switchView,
    refreshList,
    poll,
    act,
    retry: () =>
      pending.value ? execute(pending.value) : Promise.resolve(false),
  };
}
