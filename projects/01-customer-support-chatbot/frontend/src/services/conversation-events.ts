import type { ConversationDetail, SupportDetail } from "../types";

// Cursor chỉ tăng; response đến muộn không được lùi trạng thái hoặc ghi đè tin mới.
export function mergeEvents<T extends ConversationDetail>(
  current: T,
  incoming: T,
): T {
  if (
    (incoming.revision ?? 0) < (current.revision ?? 0) ||
    (incoming.cursor ?? 0) < (current.cursor ?? 0)
  )
    return current;
  const messages = new Map(
    current.messages
      .filter((row) => (row.sequence ?? 0) > 0)
      .map((row) => [row.id, row]),
  );
  for (const row of incoming.messages) messages.set(row.id, row);
  const updates = new Map(
    (incoming.turn_updates ?? []).map((row) => [row.turn_id, row]),
  );
  const next = [...messages.values()]
    .map((row) => ({ ...row, ...(updates.get(row.turn_id) ?? {}) }))
    .sort((a, b) => (a.sequence ?? 0) - (b.sequence ?? 0));
  const metadata =
    (incoming.revision ?? 0) >= (current.revision ?? 0) ? incoming : current;
  const result = {
    ...metadata,
    messages: next,
    cursor: Math.max(current.cursor ?? 0, incoming.cursor ?? 0),
  };
  if ("selected_ticket" in current && "selected_ticket" in incoming) {
    const a = current as SupportDetail;
    const b = incoming as SupportDetail;
    (result as unknown as SupportDetail).selected_ticket =
      b.selected_ticket.revision >= a.selected_ticket.revision
        ? b.selected_ticket
        : a.selected_ticket;
  }
  return result as T;
}
