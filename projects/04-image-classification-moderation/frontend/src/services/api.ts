import type { Analysis, ImageDetail, ReviewDraft, Workspace } from "../types";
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
    response = await fetch("/api/v1" + path, {
      method,
      credentials: "same-origin",
      headers:
        payload === undefined || multipart
          ? {}
          : { "Content-Type": "application/json" },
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
  workspace: () => request<Workspace>("/workspace"),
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
  remove: (id: string, revision: number) =>
    request<void>(`/images/${id}?revision=${revision}`, "DELETE"),
  snapshot: (id: string, analysisId: number) =>
    request<Analysis>(`/images/${id}/analyses/${analysisId}`),
};
export const previewUrl = (id: string) => `/api/v1/images/${id}/preview`;
