import type {
  CreateTicketInput,
  DecisionInput,
  Provider,
  RunDetail,
  StartInput,
  Status,
  Ticket,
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
  if (!response.ok) {
    throw new ApiError(
      value.error?.message ?? "Yêu cầu chưa hoàn tất.",
      value.error?.code ?? "api_error",
      response.status,
    );
  }
  return value as T;
}

const post = (body?: unknown): RequestInit => ({
  method: "POST",
  ...(body ? { body: JSON.stringify(body) } : {}),
});

export const api = {
  workspace: () => request<Workspace>("/workspace"),
  reset: () => request<Workspace>("/workspace/reset", post()),
  createTicket: (body: CreateTicketInput) =>
    request<{ ticket: Ticket }>("/tickets", post(body)),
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
  running: "Agent đang xử lý",
  awaiting_review: "Chờ bạn duyệt",
  completed: "Đã phân công",
  rejected: "Đã từ chối",
  stopped: "Đã dừng an toàn",
  limited: "Chạm giới hạn bước",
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

export const categoryName = (id: string) =>
  ({
    auto: "AI tự phân loại",
    technical: "Kỹ thuật",
    billing: "Thanh toán",
    support: "Hỗ trợ CSKH",
  })[id] ?? id;

export const orderStatusName = (status: string) =>
  ({
    none: "Chưa xử lý",
    refunded: "Đã hoàn tiền",
    voucher_issued: "Đã tặng Voucher",
    escalated: "Đang xử lý kỹ thuật",
    replied: "Đã phản hồi",
  })[status] ?? status;

export const paymentStatusName = (status: string) =>
  ({
    double_charged: "Bị trừ tiền 2 lần!",
    paid: "Đã thanh toán",
  })[status] ?? status;

export const deliveryStatusName = (status: string) =>
  ({
    damaged: "Hàng bị lỗi / rách",
    delivered: "Đã giao bình thường",
    active: "Gói đang kích hoạt",
  })[status] ?? status;

export const formatVnd = (amount?: number | null) =>
  amount ? `${amount.toLocaleString("vi-VN")}đ` : "0đ";

export const priorityName = (value: string) =>
  value === "high" ? "Cao (Khẩn)" : "Thông thường";

export const time = (value: string) =>
  new Date(value).toLocaleString("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
  });

export const isActive = (status?: Status) =>
  status === "queued" || status === "running";

export const exportUrl = (id: string, format: "json" | "markdown" = "json") =>
  `/api/runs/${id}/export?format=${format}`;
