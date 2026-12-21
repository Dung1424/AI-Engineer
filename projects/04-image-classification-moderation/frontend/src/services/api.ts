import type {
  Analysis,
  ImageDetail,
  PolicyConfig,
  ReviewDraft,
  SortMode,
  Workspace,
} from "../types";

export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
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
    const multipart = payload instanceof FormData;
    const headers: Record<string, string> = {};
    if (payload !== undefined && !multipart) {
      headers["Content-Type"] = "application/json";
    }
    response = await fetch("/api/v1" + path, {
      method,
      credentials: "same-origin",
      headers,
      body:
        payload === undefined
          ? undefined
          : multipart
            ? payload
            : JSON.stringify(payload),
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
      data?.error?.message ?? "Chưa thực hiện được yêu cầu.",
      data?.error?.code ?? "http_error",
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const api = {
  workspace: (sort: SortMode = "priority") =>
    request<Workspace>(`/workspace?sort=${sort}`),
  getPolicy: () => request<PolicyConfig>("/policy"),
  updatePolicy: (policy: Omit<PolicyConfig, "version">) =>
    request<PolicyConfig>("/policy", "PUT", policy),
  image: (id: string) => request<ImageDetail>(`/images/${id}`),
  sample: (id: string) => request<ImageDetail>(`/samples/${id}`, "POST", {}),
  upload: (file: File) => {
    const data = new FormData();
    data.append("file", file);
    return request<ImageDetail>("/images/upload", "POST", data);
  },
  review: (id: string, revision: number, draft: ReviewDraft) =>
    request<ImageDetail>(`/images/${id}/review`, "PUT", { revision, ...draft }),
  reanalyze: (id: string, revision: number) =>
    request<ImageDetail>(`/images/${id}/reanalyze`, "POST", { revision }),
  escalateVision: (id: string, revision: number) =>
    request<ImageDetail>(`/images/${id}/escalate-vision`, "POST", { revision }),
  retryJob: (id: string) =>
    request<ImageDetail>(`/images/${id}/retry`, "POST", {}),
  remove: (id: string, revision: number) =>
    request<void>(`/images/${id}?revision=${revision}`, "DELETE"),
  snapshot: (id: string, analysisId: number) =>
    request<Analysis>(`/images/${id}/analyses/${analysisId}`),
};

export const previewUrl = (id: string) => `/api/v1/images/${id}/preview`;
