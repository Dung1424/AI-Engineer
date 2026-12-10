import { shallowRef } from "vue";
export type Language =
  | "python"
  | "javascript"
  | "typescript"
  | "sql"
  | "html"
  | "css"
  | "json"
  | "text";
export interface RunnerInfo {
  token: string;
  pythonReady: boolean;
  languages: string[];
  maxSeconds: number;
}
export interface RunRequest {
  request_id: string;
  path: string;
  code: string;
  language: string;
  mode: "run" | "check";
  snippet: boolean;
  stdin: string;
  arguments: string;
  timeout: number;
}
export interface RunResult {
  id: string;
  status:
    | "running"
    | "completed"
    | "error"
    | "cancelled"
    | "timeout"
    | "output_limit";
  output: string;
  exitCode: number | null;
  durationMs: number;
  mode: string;
  artifacts: { name: string; kind: "image" | "text"; content: string }[];
  message: string;
}
export const activeRun = shallowRef<{
  id: string;
  key: string;
  label: string;
} | null>(null);
export class RunnerApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}
let activeGeneration = 0;
export function trackRun(value: { id: string; key: string; label: string }) {
  activeRun.value = value;
  const token = ++activeGeneration;
  const check = async () => {
    try {
      const result = await getRun(value.id);
      if (token !== activeGeneration || activeRun.value?.id !== value.id)
        return;
      if (result.status !== "running") {
        activeRun.value = null;
        return;
      }
      setTimeout(check, 600);
    } catch {
      if (token === activeGeneration) activeRun.value = null;
    }
  };
  void check();
}
let infoPromise: Promise<RunnerInfo> | undefined;
async function request<T>(path: string, body?: unknown): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10_000);
  try {
    const info = body !== undefined ? await getRunnerInfo() : null;
    const response = await fetch("/_ai-path/runner" + path, {
      credentials: "same-origin",
      signal: controller.signal,
      ...(body !== undefined
        ? {
            method: "POST",
            body: JSON.stringify(body),
            headers: {
              "Content-Type": "application/json",
              "X-AI-Path-Token": info!.token,
            },
          }
        : {}),
    });
    let value;
    try {
      value = await response.json();
    } catch {
      throw new Error(
        "Chưa kết nối được bộ chạy code. Khởi động lại AI Path sau khi cập nhật.",
      );
    }
    if (!response.ok) {
      if (response.status === 403) infoPromise = undefined;
      throw new RunnerApiError(
        value.error ?? "Chưa thực hiện được yêu cầu chạy.",
        response.status,
      );
    }
    return value as T;
  } catch (error) {
    if (
      error instanceof TypeError ||
      (error instanceof DOMException && error.name === "AbortError")
    )
      throw new Error(
        "Chưa nhận được phản hồi từ bộ chạy. Bạn có thể xác nhận lại bằng cùng mã chạy.",
      );
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
export function getRunnerInfo() {
  return (infoPromise ??= request<RunnerInfo>("/info").catch((error) => {
    infoPromise = undefined;
    throw error;
  }));
}
export const runCode = (body: RunRequest) => request<RunResult>("/runs", body);
export const getRun = (id: string) => request<RunResult>("/runs/" + id);
export const cancelRun = (id: string) =>
  request<RunResult>("/runs/" + id + "/cancel", {});
export function languageOf(value: string): Language {
  const aliases: Record<string, Language> = {
    py: "python",
    python: "python",
    js: "javascript",
    javascript: "javascript",
    ts: "typescript",
    typescript: "typescript",
    sql: "sql",
    html: "html",
    xml: "html",
    css: "css",
    json: "json",
  };
  return aliases[value.toLowerCase().replace(/^\./, "")] ?? "text";
}
