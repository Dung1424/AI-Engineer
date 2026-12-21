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
    const headers: Record<string, string> = {};
    if (payload !== undefined && !multipart) {
      headers["Content-Type"] = "application/json";
    }
    response = await fetch("/api" + path, {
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
      "Chưa kết nối được backend. Kiểm tra server API đang chạy.",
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
  seed: () =>
    request<{ added: number; auto_indexed?: Record<string, unknown> }>(
      "/seed",
      "POST",
      {},
    ),
  addText: (title: string, body: string, tags: string[] = []) =>
    request<{ auto_indexed?: boolean }>("/assets/text", "POST", {
      title,
      body,
      tags,
    }),
  upload: (title: string, file: File, tags: string[] = []) => {
    const data = new FormData();
    data.append("title", title);
    if (tags.length) data.append("tags", tags.join(","));
    data.append("file", file);
    return request<{ auto_indexed?: boolean }>("/images/upload", "POST", data);
  },
  index: (kind: Kind, revision: number) =>
    request<{ vectors: number; duration_ms: number }>(
      `/index/${kind}`,
      "POST",
      { revision },
    ),
  search: (payload: SearchInput) =>
    request<SearchResponse>("/search", "POST", payload),
  searchByImage: (
    file: File,
    topK = 6,
    minScore: number | null = null,
    tags: string[] = [],
  ) => {
    const data = new FormData();
    data.append("file", file);
    data.append("top_k", String(topK));
    if (minScore !== null) data.append("min_score", String(minScore));
    if (tags.length) data.append("tags", tags.join(","));
    return request<SearchResponse>("/search/by-image", "POST", data);
  },
  remove: (id: string, revision: number) =>
    request<void>(`/assets/${id}`, "DELETE", { revision }),
};

export const imageUrl = (id: string) => `/api/assets/${id}/image`;
