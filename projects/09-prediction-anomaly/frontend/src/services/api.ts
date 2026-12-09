import type {
  Dataset,
  DatasetDetail,
  Features,
  Prediction,
  Review,
  RowsPage,
  RunDetail,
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
      "Chưa kết nối được backend. Kiểm tra server API rồi tải lại.",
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
    request<{ dataset: Dataset; duplicate: boolean }>(
      `/samples/${id}`,
      "POST",
      {},
    ),
  upload: (title: string, file: File) => {
    const form = new FormData();
    form.append("title", title);
    form.append("file", file);
    return request<{ dataset: Dataset; duplicate: boolean }>(
      "/datasets/upload",
      "POST",
      form,
    );
  },
  train: (id: string, key: string, tail: number) =>
    request<{ run_id: string; duplicate: boolean }>(
      `/datasets/${id}/runs`,
      "POST",
      { request_id: key, tail_percent: tail },
    ),
  run: (id: string) => request<RunDetail>(`/runs/${id}`),
  rows: (id: string, split: string, mode: string, page = 1) =>
    request<RowsPage>(
      `/runs/${id}/rows?split=${split}&mode=${mode}&page=${page}`,
    ),
  predict: (id: string, key: string, features: Features) =>
    request<{ prediction: Prediction; duplicate: boolean }>(
      `/runs/${id}/predictions`,
      "POST",
      { request_id: key, features },
    ),
  review: (
    runId: string,
    record: number,
    revision: number,
    status: string,
    note: string,
  ) =>
    request<Review>(`/runs/${runId}/rows/${record}/review`, "PUT", {
      revision,
      status,
      note,
    }),
  remove: (id: string) => request<void>(`/datasets/${id}`, "DELETE"),
};
export const modelLabels: Record<string, string> = {
  baseline_mean: "Baseline trung bình",
  random_forest: "Random Forest",
};
export const splitLabels: Record<string, string> = {
  train: "Train",
  validation: "Validation",
  test: "Test",
  all: "Tất cả",
};
export const formatNumber = (value: number | null | undefined, digits = 2) =>
  value == null
    ? "—"
    : value.toLocaleString("vi-VN", { maximumFractionDigits: digits });
export const formatTime = (value: string) =>
  new Date(value).toLocaleString("vi-VN", {
    hour: "2-digit",
    day: "2-digit",
    month: "2-digit",
  });
export const exportUrl = (id: string, format: string) =>
  `/api/runs/${id}/export?format=${format}`;
