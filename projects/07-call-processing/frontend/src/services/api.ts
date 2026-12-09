import type {
  CallDetail,
  CallRecord,
  JobInput,
  Snapshot,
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
  return response.status === 204 ? (undefined as T) : response.json();
}
export const api = {
  workspace: () => request<Workspace>("/workspace"),
  detail: (id: string) => request<CallDetail>(`/calls/${id}`),
  sample: (id: string) =>
    request<{ call: CallRecord; duplicate: boolean }>(
      `/samples/${id}`,
      "POST",
      {},
    ),
  upload: (title: string, file: File) => {
    const data = new FormData();
    data.append("title", title);
    data.append("file", file);
    return request<{ call: CallRecord; duplicate: boolean }>(
      "/calls/upload",
      "POST",
      data,
    );
  },
  job: (id: string, payload: JobInput) =>
    request<{ job_id: string; duplicate: boolean }>(
      `/calls/${id}/jobs`,
      "POST",
      payload,
    ),
  edit: (
    id: string,
    revision: number,
    segments: { id: number; text: string }[],
  ) =>
    request<CallDetail>(`/calls/${id}/transcript`, "PUT", {
      revision,
      segments,
    }),
  snapshot: (id: string, version: number) =>
    request<Snapshot>(`/calls/${id}/transcripts/${version}`),
  report: (id: string, reportId: string) =>
    request<Snapshot>(`/calls/${id}/reports/${reportId}`),
  review: (
    id: string,
    reportId: string,
    revision: number,
    status: string,
    note: string,
  ) =>
    request<CallDetail>(`/calls/${id}/reports/${reportId}/review`, "PUT", {
      revision,
      status,
      note,
    }),
  remove: (id: string, revision: number) =>
    request<void>(`/calls/${id}`, "DELETE", { revision }),
};
export const audioUrl = (id: string) => `/api/calls/${id}/audio`;
export const exportUrl = (id: string, reportId: string) =>
  `/api/calls/${id}/reports/${reportId}/export`;
export const formatTime = (seconds: number) =>
  `${Math.floor(seconds / 60)
    .toString()
    .padStart(2, "0")}:${Math.floor(seconds % 60)
    .toString()
    .padStart(2, "0")}`;
