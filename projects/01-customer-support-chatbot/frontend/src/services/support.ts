import { request } from "./api";
import type { SupportDetail, Ticket, TicketPage } from "../types";
export type InboxView = "waiting" | "mine" | "closed";
export interface SupportCommand {
  ticketId: string;
  action: "claim" | "messages" | "resolve";
  payload: {
    request_id: string;
    expected_revision: number;
    content?: string;
    mode?: "bot" | "resolved";
  };
}
export const supportApi = {
  list: (view: InboxView, cursor?: string) =>
    request<TicketPage>(
      `/staff/tickets?view=${view}${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`,
    ),
  detail: (id: string) => request<SupportDetail>(`/staff/tickets/${id}`),
  events: (id: string, after: number) =>
    request<SupportDetail>(`/staff/tickets/${id}/events?after=${after}`),
  execute: (command: SupportCommand) =>
    request<Ticket>(
      `/staff/tickets/${command.ticketId}/${command.action}`,
      "POST",
      command.payload,
    ),
};
