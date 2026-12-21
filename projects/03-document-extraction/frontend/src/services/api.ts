import type {
  DocumentDetail,
  FieldEdit,
  LineItemEdit,
  UploadKind,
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

async function request<T>(
  path: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  let response: Response;
  try {
    const form = payload instanceof FormData;
    const headers: Record<string, string> = {};
    if (payload !== undefined && !form) {
      headers["Content-Type"] = "application/json";
    }
    response = await fetch("/api/v1" + path, {
      method,
      headers,
      body:
        payload === undefined
          ? undefined
          : form
            ? payload
            : JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(
      "Chưa kết nối được backend. Kiểm tra server cổng 8012.",
      "network_error",
    );
  }
  if (!response.ok) {
    const result = await response.json().catch(() => null);
    throw new ApiError(
      result?.error?.message ?? "Yêu cầu chưa thực hiện được.",
      result?.error?.code ?? "http_error",
      response.status,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const api = {
  workspace: () => request<Workspace>("/workspace"),
  document: (id: string) => request<DocumentDetail>(`/documents/${id}`),
  sample: (id: string) => request<DocumentDetail>(`/samples/${id}`, "POST", {}),
  upload: (file: File, kind: UploadKind) => {
    const data = new FormData();
    data.append("file", file);
    data.append("kind", kind);
    return request<DocumentDetail>("/documents/upload", "POST", data);
  },
  review: (
    id: string,
    revision: number,
    fields: FieldEdit[],
    lineItems?: LineItemEdit[],
  ) =>
    request<DocumentDetail>(`/documents/${id}/review`, "PUT", {
      revision,
      fields,
      ...(lineItems !== undefined ? { line_items: lineItems } : {}),
    }),
  approve: (id: string, revision: number) =>
    request<DocumentDetail>(`/documents/${id}/approve`, "POST", { revision }),
  reject: (id: string, revision: number, reason: string) =>
    request<DocumentDetail>(`/documents/${id}/reject`, "POST", {
      revision,
      reason,
    }),
  remove: (id: string, revision: number) =>
    request<void>(`/documents/${id}?revision=${revision}`, "DELETE"),
};
