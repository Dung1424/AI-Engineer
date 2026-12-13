import type {
  Conversation,
  ConversationDetail,
  ConversationPage,
  SendResult,
  StoreInfo,
  User,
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
let csrfGeneration = 0;
let csrfToken: string | null = null;
let csrfRequest: Promise<void> | null = null;

export function clearCsrf() {
  ++csrfGeneration;
  csrfToken = null;
  csrfRequest = null;
}
export async function bootstrapCsrf() {
  if (!csrfRequest) {
    const generation = csrfGeneration;
    const pending = request<{ csrf_token: string }>("/auth/csrf")
      .then((data) => {
        if (generation === csrfGeneration) csrfToken = data.csrf_token;
      })
      .finally(() => {
        if (csrfRequest === pending) csrfRequest = null;
      });
    csrfRequest = pending;
  }
  await csrfRequest;
}
export async function request<T>(
  path: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  if (method !== "GET" && !csrfToken) await bootstrapCsrf();
  const requestGeneration = csrfGeneration;
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      credentials: "same-origin",
      headers: {
        ...(payload === undefined
          ? {}
          : { "Content-Type": "application/json" }),
        ...(method !== "GET" && csrfToken ? { "X-CSRF-Token": csrfToken } : {}),
      },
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
    if (
      requestGeneration === csrfGeneration &&
      !path.startsWith("/auth/") &&
      (response.status === 401 || data?.error?.code === "csrf_invalid")
    ) {
      clearCsrf();
      window.dispatchEvent(new Event("support-session-expired"));
    }
    throw new ApiError(
      data?.error?.message ?? "Yêu cầu chưa thực hiện được. Vui lòng thử lại.",
      data?.error?.code ?? "http_error",
      data?.error?.request_id,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export const api = {
  store: () => request<StoreInfo>("/store"),
  conversations: (offset = 0) =>
    request<ConversationPage>(`/conversations?limit=20&offset=${offset}`),
  create: () => request<Conversation>("/conversations", "POST", {}),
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
  orderAction: (id: string, orderCode: string, requestId: string) =>
    request<SendResult>(`/conversations/${id}/actions`, "POST", {
      order_code: orderCode,
      request_id: requestId,
    }),
  events: (id: string, after: number) =>
    request<ConversationDetail>(`/conversations/${id}/events?after=${after}`),
  handoff: (
    id: string,
    reason: string,
    request_id: string,
    expected_revision?: number,
  ) =>
    request(`/conversations/${id}/handoff`, "POST", {
      reason,
      request_id,
      expected_revision,
    }),
  resume: (id: string, request_id: string, expected_revision?: number) =>
    request<Conversation>(`/conversations/${id}/resume`, "POST", {
      request_id,
      expected_revision,
    }),
  feedback: (id: string, messageId: string, rating: -1 | 1 | null) =>
    request(`/conversations/${id}/messages/${messageId}/feedback`, "PATCH", {
      rating,
    }),
};

export const authApi = {
  me: () => request<User>("/auth/me"),
  register: (email: string, password: string) =>
    request<User>("/auth/register", "POST", { email, password }),
  login: async (email: string, password: string) => {
    const data = await request<{ user: User; csrf_token: string }>(
      "/auth/login",
      "POST",
      { email, password },
    );
    ++csrfGeneration;
    csrfRequest = null;
    csrfToken = data.csrf_token;
    return data.user;
  },
  logout: () => request<void>("/auth/logout", "POST", {}),
};
