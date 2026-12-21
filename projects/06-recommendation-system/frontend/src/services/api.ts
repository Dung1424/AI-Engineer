import type {
  CatalogItemInput,
  Feedback,
  Mode,
  OnlineAnalytics,
  Policy,
  RecommendationResponse,
  SimilarItem,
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

export async function request<T>(
  path: string,
  payload?: unknown,
  method?: "GET" | "POST" | "PUT" | "DELETE",
): Promise<T> {
  const resolvedMethod = method ?? (payload === undefined ? "GET" : "POST");
  let response: Response;
  try {
    const headers: Record<string, string> = {};
    if (payload !== undefined) headers["Content-Type"] = "application/json";
    response = await fetch("/api" + path, {
      method: resolvedMethod,
      credentials: "same-origin",
      headers,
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
    diversity_lambda?: number | null,
  ) =>
    request<RecommendationResponse>("/recommendations", {
      revision,
      mode,
      category,
      exclude_seen,
      top_k,
      ...(diversity_lambda != null ? { diversity_lambda } : {}),
    }),
  similar: (itemId: string, topK = 4) =>
    request<{ source_id: string; items: SimilarItem[] }>(
      `/items/${encodeURIComponent(itemId)}/similar?top_k=${topK}`,
    ),
  analytics: () => request<OnlineAnalytics>("/admin/analytics"),
  updatePolicy: (policy: Omit<Policy, "updated_at" | "updated_by">) =>
    request<{ policy: Policy }>("/admin/policy", policy, "PUT"),
  retrain: (include_live_interactions = true) =>
    request<{ model: Workspace["model"]; duration_ms: number }>(
      "/admin/retrain",
      { include_live_interactions },
    ),
  createCatalogItem: (item: CatalogItemInput) =>
    request<{ item: unknown; model: Workspace["model"] }>(
      "/admin/catalog",
      item,
      "POST",
    ),
  deleteCatalogItem: (itemId: string) =>
    request<{ deleted: string; model: Workspace["model"] }>(
      `/admin/catalog/${encodeURIComponent(itemId)}`,
      undefined,
      "DELETE",
    ),
};
