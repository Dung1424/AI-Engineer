import type {
  Conversation,
  ConversationDetail,
  ConversationPage,
  Provider,
  SendResult,
  StoreInfo,
  SystemInfo,
} from "../types";

export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public requestId?: string,
  ) {
    super(message);
  }
}
async function request<T>(
  path: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      credentials: "same-origin",
      headers:
        payload === undefined ? {} : { "Content-Type": "application/json" },
      body: payload === undefined ? undefined : JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(
      "Chưa kết nối được backend. Kiểm tra server tại cổng 8010 rồi thử lại.",
      "network_error",
    );
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(
      data?.error?.message ?? "Yêu cầu chưa thực hiện được. Vui lòng thử lại.",
      data?.error?.code ?? "http_error",
      data?.error?.request_id,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export const api = {
  system: () => request<SystemInfo>("/system"),
  store: () => request<StoreInfo>("/store"),
  conversations: (offset = 0) =>
    request<ConversationPage>(`/conversations?limit=20&offset=${offset}`),
  create: (provider: Provider) =>
    request<Conversation>("/conversations", "POST", { provider }),
  conversation: (id: string) =>
    request<ConversationDetail>(`/conversations/${id}`),
  rename: (id: string, title: string) =>
    request<Conversation>(`/conversations/${id}`, "PATCH", { title }),
  remove: (id: string) => request<void>(`/conversations/${id}`, "DELETE"),
  send: (id: string, content: string, requestId: string) =>
    request<SendResult>(`/conversations/${id}/messages`, "POST", {
      content,
      request_id: requestId,
    }),
  handoff: (id: string, reason: string) =>
    request(`/conversations/${id}/handoff`, "POST", { reason }),
  resume: (id: string) =>
    request<Conversation>(`/conversations/${id}/resume`, "POST", {}),
  feedback: (id: string, messageId: string, rating: -1 | 1 | null) =>
    request(`/conversations/${id}/messages/${messageId}/feedback`, "PATCH", {
      rating,
    }),
};
