import type {
  AuthState,
  AnswerResult,
  AskParameters,
  DocumentDetail,
  LibraryDocument,
  QuestionDetail,
  QuestionPage,
  RetrievalBackend,
  SystemInfo,
  Workspace,
} from "../types";
export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public requestId?: string,
  ) {
    super(message);
  }
}
let csrfToken = "";
async function request<T>(
  path: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  const multipart = payload instanceof FormData;
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      credentials: "same-origin",
      headers: {
        ...(payload === undefined || multipart
          ? {}
          : { "Content-Type": "application/json" }),
        ...(method === "GET" ? {} : { "X-CSRF-Token": csrfToken }),
      },
      body:
        payload === undefined
          ? undefined
          : multipart
            ? payload
            : JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(
      "Chưa kết nối được máy chủ. Kiểm tra các server của repo 2 rồi thử lại.",
      "network_error",
    );
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (response.status === 401 && !path.startsWith("/auth/"))
      window.dispatchEvent(new Event("rag-session-expired"));
    throw new ApiError(
      data?.error?.message ?? "Yêu cầu chưa thực hiện được.",
      data?.error?.code ?? "http_error",
      data?.error?.request_id,
    );
  }
  if (response.status === 204) return undefined as T;
  const value = await response.json();
  if (path.startsWith("/auth/") && typeof value.csrf_token === "string")
    csrfToken = value.csrf_token;
  return value;
}
export const api = {
  me: () => request<AuthState>("/auth/me"),
  login: (email: string, password: string) =>
    request<AuthState>("/auth/login", "POST", { email, password }),
  register: (email: string, password: string, name: string) =>
    request<AuthState>("/auth/register", "POST", { email, password, name }),
  logout: () => request<AuthState>("/auth/logout", "POST", {}),
  replace: (id: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ document: DocumentDetail; duplicate: boolean }>(
      `/documents/${id}/versions`,
      "POST",
      form,
    );
  },
  system: () => request<SystemInfo>("/system"),
  workspace: () => request<Workspace>("/workspace"),
  documents: () => request<{ items: LibraryDocument[] }>("/documents"),
  document: (id: string) => request<DocumentDetail>(`/documents/${id}`),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ document: DocumentDetail; duplicate: boolean }>(
      "/documents/upload",
      "POST",
      form,
    );
  },
  removeDocument: (id: string) => request<void>(`/documents/${id}`, "DELETE"),
  buildIndex: (backend?: RetrievalBackend) =>
    request<{ index: Workspace["index"]; duration_ms: number }>(
      "/indexes",
      "POST",
      backend ? { backend } : {},
    ),
  ask: (parameters: AskParameters) =>
    request<AnswerResult>("/questions", "POST", parameters),
  questions: (offset = 0) =>
    request<QuestionPage>(`/questions?limit=20&offset=${offset}`),
  question: (id: string) => request<QuestionDetail>(`/questions/${id}`),
  removeQuestion: (id: string) => request<void>(`/questions/${id}`, "DELETE"),
};
