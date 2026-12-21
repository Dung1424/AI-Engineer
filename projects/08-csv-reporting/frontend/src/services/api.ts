import type {
  AnalysisDetail,
  Analysis,
  DatasetDetail,
  EnrichResponse,
  Evidence,
  NLQueryResponse,
  Note,
  Query,
  UploadResponse,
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
      "Chưa kết nối được API. Kiểm tra server Go rồi tải lại.",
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
  return response.status === 204 ? (undefined as T) : response.json();
}
export const api = {
  workspace: () => request<Workspace>("/workspace"),
  dataset: (id: string, page = 1) =>
    request<DatasetDetail>(`/datasets/${id}?page=${page}`),
  sample: (id: string) =>
    request<UploadResponse>(`/samples/${id}`, "POST", {}),
  upload: (title: string, delimiter: string, files: File | File[]) => {
    const form = new FormData();
    if (title.trim()) form.append("title", title.trim());
    form.append("delimiter", delimiter || "auto");
    if (Array.isArray(files)) {
      for (const file of files) {
        form.append("files", file);
      }
    } else {
      form.append("file", files);
    }
    return request<UploadResponse>("/datasets/upload", "POST", form);
  },
  analyze: (id: string, query: Query) =>
    request<{ analysis: Analysis; duplicate: boolean }>(
      `/datasets/${id}/analyses`,
      "POST",
      query,
    ),
  ask: (id: string, question: string) =>
    request<{
      plan: NLQueryResponse;
      analysis: Analysis;
      duplicate: boolean;
    }>(`/datasets/${id}/ask`, "POST", { question }),
  enrich: (id: string, column: string, categories?: string[]) =>
    request<EnrichResponse>(`/datasets/${id}/enrich`, "POST", {
      column,
      categories: categories ?? [],
    }),
  analysis: (id: string) => request<AnalysisDetail>(`/analyses/${id}`),
  evidence: (id: string, scope: string, groupId: string, page = 1) =>
    request<Evidence>(
      `/analyses/${id}/evidence?scope=${scope}&group_id=${encodeURIComponent(groupId)}&page=${page}`,
    ),
  note: (id: string, requestId: string, provider: string) =>
    request<{ note: Note; duplicate: boolean }>(
      `/analyses/${id}/notes`,
      "POST",
      { request_id: requestId, provider },
    ),
  review: (note: Note, status: string, text: string) =>
    request<Note>(`/notes/${note.id}/review`, "PUT", {
      revision: note.revision,
      status,
      note: text,
    }),
  remove: (id: string) => request<void>(`/datasets/${id}`, "DELETE"),
};
export const exportUrl = (id: string, format: string) =>
  `/api/analyses/${id}/export?format=${format}`;
export const metricLabels: Record<string, string> = {
  count: "Đếm dòng",
  sum: "Tính tổng",
  mean: "Trung bình",
  min: "Nhỏ nhất",
  max: "Lớn nhất",
};
// Định dạng bằng chuỗi để không làm tròn số lớn qua JavaScript Number.
export function displayNumber(value: string) {
  const [whole, fraction] = value.split(".");
  return (
    (whole ?? "0").replace(/\B(?=(\d{3})+(?!\d))/g, ".") +
    (fraction ? "," + fraction : "")
  );
}
