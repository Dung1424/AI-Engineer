import type {
  Feedback,
  Mode,
  RecommendationResponse,
  Workspace,
} from "../types";
export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public status = 0,
  ) {
    super(message);
  }
}
export async function request<T>(path: string, payload?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch("/api" + path, {
      method: payload === undefined ? "GET" : "POST",
      credentials: "same-origin",
      headers:
        payload === undefined ? {} : { "Content-Type": "application/json" },
      body: payload === undefined ? undefined : JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(
      "Chưa kết nối được backend. Kiểm tra server API của phiên đang chạy.",
      "network_error",
    );
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(
      data?.error?.message ?? "Chưa hoàn tất yêu cầu.",
      data?.error?.code ?? "http_error",
      response.status,
    );
  }
  return response.json();
}
export const api = {
  workspace: () => request<Workspace>("/workspace"),
  feedback: (payload: Feedback) =>
    request<{ revision: number; duplicate: boolean }>("/feedback", payload),
  recommendations: (
    revision: number,
    mode: Mode,
    category: string | null,
    exclude_seen: boolean,
    top_k: number,
  ) =>
    request<RecommendationResponse>("/recommendations", {
      revision,
      mode,
      category,
      exclude_seen,
      top_k,
    }),
};
