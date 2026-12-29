import type {
  GoldenEvalResult,
  HealthInfo,
  RunRecord,
  RunSummary,
  StarterPrompt,
  SubagentSpec,
} from "./types";

export const API_BASE =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://127.0.0.1:8024";

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Lỗi HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export function fetchHealth() {
  return jsonFetch<HealthInfo>("/api/health");
}

export async function fetchStarterPrompts(): Promise<StarterPrompt[]> {
  const data = await jsonFetch<{ prompts: StarterPrompt[] }>("/api/prompts");
  return data.prompts;
}

export async function fetchRuns(): Promise<RunSummary[]> {
  const data = await jsonFetch<{ runs: RunSummary[] }>("/api/runs");
  return data.runs;
}

export function fetchRun(runId: string) {
  return jsonFetch<RunRecord>(`/api/runs/${encodeURIComponent(runId)}`);
}

export interface StartRunPayload {
  query: string;
  require_plan_approval: boolean;
  max_subagents: number;
  use_ai: boolean;
  use_web_search: boolean;
  simulate_citation_demo: boolean;
  internal_docs: Array<{ name: string; content: string }>;
}

export function startRun(payload: StartRunPayload) {
  return jsonFetch<{ run_id: string; record: RunRecord }>("/api/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface ApprovePlanPayload {
  research_goal: string;
  subagents: SubagentSpec[];
}

export function approvePlan(runId: string, payload: ApprovePlanPayload) {
  return jsonFetch<{ run_id: string; record: RunRecord }>(
    `/api/runs/${encodeURIComponent(runId)}/approve-plan`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function cancelRun(runId: string) {
  return jsonFetch<{ ok: boolean; cancelled?: boolean; status?: string }>(
    `/api/runs/${encodeURIComponent(runId)}/cancel`,
    { method: "POST" },
  );
}

export function deleteRun(runId: string) {
  return jsonFetch<{ ok: boolean }>(`/api/runs/${encodeURIComponent(runId)}`, {
    method: "DELETE",
  });
}

export function runGoldenEval() {
  return jsonFetch<GoldenEvalResult>("/api/eval", { method: "POST" });
}

export function streamRunUrl(runId: string) {
  return `${API_BASE}/api/runs/${encodeURIComponent(runId)}/stream`;
}
