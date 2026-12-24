import type {
  LiveKitTokenResponse,
  ProviderStatus,
  VoiceCallDetail,
  VoiceId,
  VoiceMode,
  WorkspaceData,
} from "../types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message =
      (body && body.error && body.error.message) ||
      `Yêu cầu thất bại (HTTP ${response.status}).`;
    throw new Error(message);
  }
  return body as T;
}

export const api = {
  provider: () => request<ProviderStatus>("/provider"),
  workspace: () => request<WorkspaceData>("/workspace"),
  resetWorkspace: () => request<WorkspaceData>("/workspace/reset", { method: "POST" }),
  startCall: (payload: { caller_name: string; mode: VoiceMode; voice: VoiceId }) =>
    request<{ call: VoiceCallDetail; workspace: WorkspaceData }>("/calls", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getCall: (callId: string) => request<VoiceCallDetail>(`/calls/${callId}`),
  livekitToken: (callId: string) =>
    request<LiveKitTokenResponse>(`/calls/${callId}/livekit-token`, {
      method: "POST",
    }),
  endCall: (callId: string) =>
    request<{ call: VoiceCallDetail; workspace: WorkspaceData }>(`/calls/${callId}/end`, {
      method: "POST",
    }),
  exportMarkdownUrl: (callId: string) => `/api/calls/${callId}/export?format=markdown`,
  wsUrl: (callId: string) => {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${window.location.host}/ws/calls/${callId}`;
  },
};
