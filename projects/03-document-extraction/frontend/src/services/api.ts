import type {
  AuthState,
  DocumentDetail,
  FieldEdit,
  LineItemEdit,
  UploadKind,
  UserAccount,
  UserRole,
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

let csrfToken = "";

export function setCsrfToken(token: string) {
  csrfToken = token;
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
    if (method !== "GET" && csrfToken) {
      headers["X-CSRF-Token"] = csrfToken;
    }
    response = await fetch("/api/v1" + path, {
      method,
      credentials: "same-origin",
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
  authMe: async () => {
    const state = await request<AuthState>("/auth/me");
    setCsrfToken(state.csrf_token);
    return state;
  },
  register: async (email: string, name: string, password: string) => {
    const state = await request<AuthState>("/auth/register", "POST", {
      email,
      name,
      password,
    });
    setCsrfToken(state.csrf_token);
    return state;
  },
  login: async (email: string, password: string) => {
    const state = await request<AuthState>("/auth/login", "POST", {
      email,
      password,
    });
    setCsrfToken(state.csrf_token);
    return state;
  },
  logout: async () => {
    const state = await request<AuthState>("/auth/logout", "POST", {});
    setCsrfToken(state.csrf_token);
    return state;
  },
  listUsers: () => request<{ items: UserAccount[] }>("/admin/users"),
  createUser: (
    email: string,
    name: string,
    password: string,
    role: UserRole,
  ) =>
    request<{ user: UserAccount }>("/admin/users", "POST", {
      email,
      name,
      password,
      role,
    }),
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
