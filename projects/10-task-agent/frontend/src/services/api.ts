import type {
  DecisionInput,
  Provider,
  RunDetail,
  StartInput,
  Status,
  Workspace,
} from "../types";
export class ApiError extends Error {
  constructor(
    message: string,
    public code = "network_error",
    public status = 0,
  ) {
    super(message);
  }
}
export async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch("/api" + path, {
      credentials: "same-origin",
      ...init,
      headers: {
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...init.headers,
      },
    });
  } catch {
    throw new ApiError(
      "Chưa nhận được phản hồi từ API. Giữ nguyên yêu cầu để kiểm tra lại.",
    );
  }
  let value;
  try {
    value = await response.json();
  } catch {
    throw new ApiError(
      "API chưa trả JSON hợp lệ.",
      "invalid_response",
      response.status >= 500 ? response.status : 502,
    );
  }
  if (!response.ok)
    throw new ApiError(
      value.error?.message ?? "Yêu cầu chưa hoàn tất.",
      value.error?.code ?? "api_error",
      response.status,
    );
  return value as T;
}
const post = (body?: unknown): RequestInit => ({
  method: "POST",
  ...(body ? { body: JSON.stringify(body) } : {}),
});
export const api = {
  workspace: () => request<Workspace>("/workspace"),
  provider: () => request<Provider>("/provider"),
  run: (id: string) => request<RunDetail>(`/runs/${id}`),
  start: (body: StartInput) =>
    request<{ run_id: string; duplicate: boolean }>("/runs", post(body)),
  decide: (id: string, body: DecisionInput) =>
    request<{ run_id: string; duplicate: boolean }>(
      `/runs/${id}/decision`,
      post(body),
    ),
  retry: (id: string) =>
    request<{ run_id: string }>(`/runs/${id}/retry`, post()),
};
export const labels: Record<Status, string> = {
  queued: "Đang chờ",
  running: "Đang thực hiện",
  awaiting_review: "Chờ bạn duyệt",
  completed: "Đã phân công",
  rejected: "Đã từ chối",
  stopped: "Dừng, chưa cập nhật",
  limited: "Hết lượt chọn tool",
  blocked: "Đã chặn",
  failed: "Gặp lỗi",
  interrupted: "Đã tạm ngắt",
};
export const teamName = (id: string) =>
  ({
    engineering: "Kỹ thuật",
    billing: "Thanh toán",
    care: "Chăm sóc khách hàng",
  })[id] ?? "Chưa phân công";
export const priorityName = (value: string) =>
  value === "high" ? "Cao" : "Thông thường";
export const time = (value: string) =>
  new Date(value).toLocaleString("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
  });
export const isActive = (status?: Status) =>
  status === "queued" || status === "running";
