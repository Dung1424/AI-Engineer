import type {
  AuthUser,
  CallDetail,
  CallRecord,
  JobInput,
  Snapshot,
  UserRole,
  Workspace,
} from "../types";

export interface UploadResult {
  call: CallRecord;
  duplicate: boolean;
  auto_started?: boolean;
  reason?: string;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public status = 0,
  ) {
    super(message);
  }
}

let csrfToken = "";

export function setCsrfToken(token: string) {
  csrfToken = token || "";
}

export function getCsrfToken(): string {
  return csrfToken;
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
    if (!["GET", "HEAD", "OPTIONS"].includes(method) && csrfToken) {
      headers["X-CSRF-Token"] = csrfToken;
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
  authMe: async () => {
    const res = await request<{ user: AuthUser | null; csrf_token: string }>(
      "/auth/me",
    );
    setCsrfToken(res.csrf_token);
    return res;
  },
  register: async (email: string, name: string, password: string) => {
    const res = await request<{ user: AuthUser; csrf_token: string }>(
      "/auth/register",
      "POST",
      { email, name, password },
    );
    setCsrfToken(res.csrf_token);
    return res;
  },
  login: async (email: string, password: string) => {
    const res = await request<{ user: AuthUser; csrf_token: string }>(
      "/auth/login",
      "POST",
      { email, password },
    );
    setCsrfToken(res.csrf_token);
    return res;
  },
  logout: async () => {
    const res = await request<{ user: null; csrf_token: string }>(
      "/auth/logout",
      "POST",
      {},
    );
    setCsrfToken(res.csrf_token);
    return res;
  },
  listUsers: () => request<{ items: AuthUser[] }>("/admin/users"),
  createUser: (payload: {
    email: string;
    name: string;
    password: string;
    role: UserRole;
  }) => request<{ user: AuthUser }>("/admin/users", "POST", payload),

  workspace: () => request<Workspace>("/workspace"),
  detail: (id: string) => request<CallDetail>(`/calls/${id}`),
  sample: (id: string) =>
    request<UploadResult>(
      `/samples/${id}`,
      "POST",
      {},
    ),
  upload: (
    title: string,
    file: File,
    agentName = "",
    language: "vi" | "en" | "auto" = "vi",
  ) => {
    const data = new FormData();
    data.append("title", title);
    data.append("language", language);
    if (agentName.trim()) {
      data.append("agent_name", agentName.trim());
    }
    data.append("file", file);
    return request<UploadResult>(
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
    segments: { id: number; text: string; speaker?: string }[],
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
    finalQaScore?: number | null,
  ) =>
    request<CallDetail>(`/calls/${id}/reports/${reportId}/review`, "PUT", {
      revision,
      status,
      note,
      ...(finalQaScore !== undefined && finalQaScore !== null
        ? { final_qa_score: finalQaScore }
        : {}),
    }),
  remove: (id: string, revision: number) =>
    request<void>(`/calls/${id}`, "DELETE", { revision }),
};

export const audioUrl = (id: string) => `/api/calls/${id}/audio`;

export const exportUrl = (
  id: string,
  reportId: string,
  format: "json" | "markdown" = "json",
  maskPii = false,
) =>
  `/api/calls/${id}/reports/${reportId}/export?format=${format}&mask_pii=${maskPii ? "true" : "false"}`;

export const csvExportUrl = (maskPii = false) =>
  `/api/calls/export/csv?mask_pii=${maskPii ? "true" : "false"}`;

export const formatTime = (seconds: number) =>
  `${Math.floor(seconds / 60)
    .toString()
    .padStart(2, "0")}:${Math.floor(seconds % 60)
    .toString()
    .padStart(2, "0")}`;

export function redactPiiText(text: string): string {
  if (!text) return text;
  return text
    .replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g, "[EMAIL ĐÃ CHE]")
    .replace(/(?<!\d)\d{12,16}(?!\d)/g, "[SỐ ĐỊNH DANH ĐÃ CHE]")
    .replace(/(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){8,9}(?!\d)/g, "[SĐT ĐÃ CHE]");
}
