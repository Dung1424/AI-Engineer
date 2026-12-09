import type { Kind, SearchInput, SearchResponse, Workspace } from "../types";
export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
  ) {
    super(message);
  }
}
export async function request<T>(
  path: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  let response: Response;
  try {
    const multipart = payload instanceof FormData;
    response = await fetch("/api" + path, {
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
  seed: () => request<{ added: number }>("/seed", "POST", {}),
  addText: (title: string, body: string) =>
    request("/assets/text", "POST", { title, body }),
  upload: (title: string, file: File) => {
    const data = new FormData();
    data.append("title", title);
    data.append("file", file);
    return request("/images/upload", "POST", data);
  },
  index: (kind: Kind, revision: number) =>
    request<{ vectors: number; duration_ms: number }>(
      `/index/${kind}`,
      "POST",
      { revision },
    ),
  search: (payload: SearchInput) =>
    request<SearchResponse>("/search", "POST", payload),
  remove: (id: string, revision: number) =>
    request<void>(`/assets/${id}`, "DELETE", { revision }),
};
export const imageUrl = (id: string) => `/api/assets/${id}/image`;
