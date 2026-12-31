import type {
  FeedbackVerdict,
  Kind,
  RegionBox,
  SearchInput,
  SearchResponse,
  VisualSearchOptions,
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
  upload: (
    title: string,
    file: File,
    tags: string[] = [],
    category = "",
    autoEnrich = false,
  ) => {
    const data = new FormData();
    data.append("title", title);
    if (tags.length) data.append("tags", tags.join(","));
    if (category) data.append("category", category);
    if (autoEnrich) data.append("auto_enrich", "true");
    data.append("file", file);
    return request<{ auto_indexed?: boolean }>("/images/upload", "POST", data);
  },
  uploadBatch: (
    files: File[],
    tags: string[] = [],
    category = "",
    autoEnrich = false,
  ) => {
    const data = new FormData();
    for (const f of files) data.append("files", f);
    if (tags.length) data.append("tags", tags.join(","));
    if (category) data.append("category", category);
    if (autoEnrich) data.append("auto_enrich", "true");
    return request<{
      added: number;
      duplicates: number;
      errors: { title: string; message: string }[];
      duration_ms: number;
    }>("/images/upload-batch", "POST", data);
  },
  index: (kind: Kind, revision: number) =>
    request<{ vectors: number; duration_ms: number }>(
      `/index/${kind}`,
      "POST",
      { revision },
    ),
  search: (payload: SearchInput) =>
    request<SearchResponse>("/search", "POST", payload),
  detectRegions: (file: File) => {
    const data = new FormData();
    data.append("file", file);
    return request<{
      regions: RegionBox[];
      palette: string[];
      color_names: string[];
      dhash: string;
      duration_ms: number;
    }>("/visual/detect-regions", "POST", data);
  },
  searchByImage: (
    file: File,
    topK = 6,
    minScore: number | null = null,
    tags: string[] = [],
    options: VisualSearchOptions = {},
  ) => {
    const data = new FormData();
    data.append("file", file);
    data.append("top_k", String(options.topK ?? topK));
    const effectiveMin =
      options.minScore !== undefined ? options.minScore : minScore;
    if (effectiveMin !== null) data.append("min_score", String(effectiveMin));
    const effectiveTags = options.tags ?? tags;
    if (effectiveTags.length) data.append("tags", effectiveTags.join(","));
    if (options.category) data.append("category", options.category);
    if (options.color) data.append("color", options.color);
    if (options.refineText?.trim()) {
      data.append("refine_text", options.refineText.trim());
      data.append("text_weight", String(options.textWeight ?? 0.35));
    }
    if (options.cropBox) {
      data.append("crop_x", String(options.cropBox[0]));
      data.append("crop_y", String(options.cropBox[1]));
      data.append("crop_w", String(options.cropBox[2]));
      data.append("crop_h", String(options.cropBox[3]));
    }
    if (options.useRerank) data.append("use_rerank", "true");
    return request<SearchResponse>("/search/by-image", "POST", data);
  },
  searchByImageUrl: (url: string, options: VisualSearchOptions = {}) =>
    request<SearchResponse>("/search/by-image-url", "POST", {
      url,
      top_k: options.topK ?? 6,
      min_score: options.minScore ?? null,
      tags: options.tags ?? [],
      category: options.category || null,
      color: options.color || null,
      refine_text: options.refineText?.trim() || "",
      text_weight: options.textWeight ?? 0.35,
      use_rerank: !!options.useRerank,
    }),
  recordFeedback: (
    querySignature: string,
    assetId: string,
    verdict: FeedbackVerdict,
  ) =>
    request<{ verdict: FeedbackVerdict }>("/feedback", "POST", {
      query_signature: querySignature,
      asset_id: assetId,
      verdict,
    }),
  remove: (id: string, revision: number) =>
    request<void>(`/assets/${id}`, "DELETE", { revision }),
};

export const imageUrl = (id: string) => `/api/assets/${id}/image`;
