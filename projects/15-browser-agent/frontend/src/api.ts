import type {
  BrowserChoice,
  EvalResult,
  HealthResponse,
  ProviderChoice,
  RunRecord,
  RunSummary,
  StarterTask,
} from "./types";

export const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://127.0.0.1:8025";

export function resolveMediaUrl(path: string): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE}${path.startsWith("/") ? "" : "/"}${path}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!resp.ok) {
    const text = await resp.text();
    throw new Error(text || `HTTP ${resp.status}`);
  }
  return (await resp.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/health");
}

export async function fetchStarterTasks(): Promise<StarterTask[]> {
  const data = await requestJson<{ tasks: StarterTask[] }>("/api/tasks");
  return data.tasks;
}

export async function fetchRuns(): Promise<RunSummary[]> {
  const data = await requestJson<{ runs: RunSummary[] }>("/api/runs");
  return data.runs;
}

export function fetchRun(runId: string): Promise<RunRecord> {
  return requestJson<RunRecord>(`/api/runs/${encodeURIComponent(runId)}`);
}

export interface CreateRunPayload {
  goal: string;
  start_url: string;
  browser: BrowserChoice;
  headed: boolean;
  keep_open: boolean;
  use_persistent_profile: boolean;
  max_steps: number;
  require_hitl: boolean;
  use_ai: boolean;
  use_vision: boolean;
  provider: ProviderChoice;
}

export function createRun(payload: CreateRunPayload): Promise<RunRecord> {
  return requestJson<RunRecord>("/api/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function submitApproval(
  runId: string,
  approved: boolean,
  note = "",
): Promise<{ ok: boolean; message: string }> {
  return requestJson(`/api/runs/${encodeURIComponent(runId)}/approve`, {
    method: "POST",
    body: JSON.stringify({ approved, note }),
  });
}

export function cancelRun(runId: string): Promise<{ ok: boolean; message: string }> {
  return requestJson(`/api/runs/${encodeURIComponent(runId)}/cancel`, {
    method: "POST",
  });
}

export function closeBrowserWindow(runId: string): Promise<{ ok: boolean; message: string }> {
  return requestJson(`/api/runs/${encodeURIComponent(runId)}/close-browser`, {
    method: "POST",
  });
}

export interface RemoteInteractPayload {
  action: "click" | "type" | "key" | "scroll";
  x?: number;
  y?: number;
  text?: string;
  key?: string;
  delta_y?: number;
}

export function sendRemoteInteract(
  runId: string,
  payload: RemoteInteractPayload,
): Promise<{ ok: boolean; message: string }> {
  return requestJson(`/api/runs/${encodeURIComponent(runId)}/interact`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function clearAllRuns(): Promise<{ ok: boolean; deleted_runs: number; deleted_pngs: number }> {
  return requestJson("/api/runs", { method: "DELETE" });
}

export function resetPersistentProfile(): Promise<{ ok: boolean; message: string }> {
  return requestJson("/api/profile/reset", { method: "POST" });
}

export function exportScriptUrl(runId: string): string {
  return `${API_BASE}/api/runs/${encodeURIComponent(runId)}/export-script`;
}

export function deleteRun(runId: string): Promise<{ ok: boolean }> {
  return requestJson(`/api/runs/${encodeURIComponent(runId)}`, {
    method: "DELETE",
  });
}

export function runGoldenEval(): Promise<EvalResult> {
  return requestJson<EvalResult>("/api/eval", { method: "POST" });
}

export function openRunStream(
  runId: string,
  onPilot: () => void,
  onDone: () => void,
): EventSource {
  const es = new EventSource(`${API_BASE}/api/runs/${encodeURIComponent(runId)}/stream`);
  es.addEventListener("snapshot", () => onPilot());
  es.addEventListener("pilot", () => onPilot());
  es.addEventListener("done", () => {
    es.close();
    onDone();
  });
  es.onerror = () => {
    es.close();
    onDone();
  };
  return es;
}
