/** Đặc tả kỹ thuật thực tế của cả 12 repo: Model AI, Bộ điều phối và Giao thức Call. */

export interface ProjectRuntimeSpec {
  models: string;
  orchestrator: string;
  callPattern: string;
  hudTag: string;
}

export const PROJECT_RUNTIME_SPECS: Record<string, ProjectRuntimeSpec> = {
  "01-customer-support-chatbot": {
    models: "Cloudflare Intent LLM (0–1 call/lượt · không tự viết câu)",
    orchestrator: "ChatOrchestrator + Reply Validator + SQLite",
    callPattern: "HTTP REST → Tra thẳng mã đơn (0 AI) hoặc 1 lần gọi phân loại ý định",
    hudTag: "ORCH: ChatOrchestrator · AI: 0–1 Intent Call · DB: SQLite",
  },
  "02-document-rag": {
    models: "BGE-M3 (Embed) + BGE-Reranker + Qwen 3.8 27B",
    orchestrator: "RetrievalService (BM25 + RRF) + AnswerService (RBAC)",
    callPattern: "HTTP → Cloudflare Embed/Rerank/Gen kèm ID bằng chứng [1][2]",
    hudTag: "MODEL: BGE-M3 + Qwen 3.8 27B · ORCH: Hybrid RRF + RBAC",
  },
  "03-document-extraction": {
    models: "PaddleOCR (local) + Cloudflare Workers AI (Hybrid)",
    orchestrator: "ParsingService (subprocess) + ValidationEngine",
    callPattern: "Subprocess đọc trang → HTTP LLM (L1..Ln) → Code kiểm VAT/MST",
    hudTag: "MODEL: PaddleOCR + Cloudflare LLM · ORCH: Subprocess Worker",
  },
  "04-image-classification-moderation": {
    models: "dHash 64-bit + OpenCV QR + Llama 4 Scout Vision",
    orchestrator: "AnalysisService + Safety-Aware Gating + PolicyEngine",
    callPattern: "Sync HTTP 202 (<100ms) → Worker lọc nhanh (<30ms) → Vision AI (~3s)",
    hudTag: "MODEL: dHash + OpenCV QR + Llama 4 Scout Vision",
  },
  "05-semantic-search": {
    models: "MiniLM (384d) + Multi-Region OpenCLIP (512d) + HSV/dHash + Llama 4 Scout VLM",
    orchestrator: "Offline Multi-Signal Indexer + Online 3-Stage Visual Pipeline (Lens Crop · Multisearch · VLM Re-rank)",
    callPattern: "Stage 1–2 local (~18–150ms) · tùy chọn Stage 3 VLM Re-rank (~3s)",
    hudTag: "MODEL: Multi-Region CLIP + HSV/dHash + VLM Re-rank 3 tầng",
  },
  "06-recommendation-system": {
    models: "TF-IDF + Item-Item CF + Calibrated Hybrid + MMR (0 LLM)",
    orchestrator: "HybridRanker + Negative Affinity Filter",
    callPattern: "Nhân ma trận NumPy trong RAM (<5ms · không gọi API ngoài)",
    hudTag: "MODEL: TF-IDF + Item-CF + MMR · <5ms (0 LLM Token)",
  },
  "07-call-processing": {
    models: "Cloudflare Whisper Large v3 Turbo + Llama 3.1",
    orchestrator: "Async Call Worker Thread + Quote Grounding",
    callPattern: "Worker nền → HTTP Cloudflare ASR → LLM chấm QA JSON (+1 retry)",
    hudTag: "MODEL: Whisper v3 Turbo + Llama 3.1 · Async Worker",
  },
  "08-csv-reporting": {
    models: "Go big.Rat (tính số) + Cloudflare Llama 3.1 8B Fast",
    orchestrator: "Go Analytics Engine + SQLite Batch Cache",
    callPattern: "Go khóa bảng Fact chính xác → HTTP LLM (NL-to-Query / Brief)",
    hudTag: "ENGINE: Go big.Rat + Llama 3.1 8B Fast · Fact-Locked",
  },
  "09-prediction-anomaly": {
    models: "scikit-learn (4 Model + IsoForest) + Llama Ops (tùy chọn)",
    orchestrator: "JobManager Subprocess + SHA-256 Artifact Loader",
    callPattern: "CPU Subprocess huấn luyện/quét lô 1–500h + PSI Drift trực tiếp",
    hudTag: "MODEL: 4x scikit-learn + IsoForest + PSI Drift",
  },
  "10-task-agent": {
    models: "Cloudflare Llama 3.1 8B Fast (8 Tools có Allowlist)",
    orchestrator: "LangGraph StateGraph + SqliteSaver Checkpoint (HITL)",
    callPattern: "State-Gated Tool Loop → Dừng Checkpoint duyệt tay → Ghi SQLite",
    hudTag: "ORCH: LangGraph HITL · MODEL: Llama 3.1 8B · 8 Tools",
  },
  "11-voice-agent": {
    models: "Silero VAD ONNX + Whisper v3 Turbo + Llama 3.3 70B + Google TTS",
    orchestrator: "LiveKit WebRTC Room + VoiceAgentBrain (Zero-Regex)",
    callPattern: "WebRTC 16kHz/24kHz PCM · Ngắt lời server · Prefetch TTS từng vế",
    hudTag: "LIVEKIT WebRTC · Silero VAD + Whisper v3 + Llama 3.3 70B",
  },
  "12-video-analytics": {
    models: "YOLO11s/m + YOLO11s-Pose + YuNet/HSEmotion ONNX + Llama 3.3 70B",
    orchestrator: "VideoAnalysisPipeline + ByteTrack + RuleEngine",
    callPattern: "Apple MPS / ONNX Frame Stride → 5 luật ROI/Speed/Fall → H.264",
    hudTag: "MODEL: YOLO11s/m + Pose + Face ONNX · ByteTrack MPS",
  },
  "13-code-reviewer": {
    models: "Model Routing: Qwen2.5-Coder 32B (soi code Zero-Nitpick) + Llama 3.3 70B (Tổng quan) + 16 Luật & OSV.dev CVE (0 AI)",
    orchestrator: "CodeReviewerService (Smart Scope >1000 files · 4-Tier Pipeline · CLI/MCP)",
    callPattern: "Smart Scope → AST O(N) + Static/OSV CVE → 4-Batch Qwen2.5-Coder → Verifier",
    hudTag: "ROUTING: Qwen2.5-Coder 32B · Llama 3.3 70B · OSV.dev CVE · Verifier",
  },
  "14-multi-agent-research": {
    models: "Model Routing 2 tầng: Lead Llama 3.3 70B + Worker Llama 3.1 8B (Nén ngữ cảnh) + Citation Verifier (0 AI)",
    orchestrator: "DeepResearchOrchestrator (Effort Scaling 2–5 SA · Cổng duyệt HITL · Gap Follow-up · SSE)",
    callPattern: "Effort Scaling → Duyệt HITL → SA-1..SA-k Song song (8B Compress) → Synthesizer (70B) ↔ Citation (T-FIX)",
    hudTag: "ANTHROPIC ORCHESTRATOR–WORKER · HITL PLAN · 70B/8B ROUTING · COMPRESSION",
  },
  "15-browser-agent": {
    models: "Multimodal Vision (Gemini Flash / Cloudflare & Groq Llama 4 Scout / Ollama Qwen2.5-VL) + Smart Heuristic + Safety Gate (0 AI)",
    orchestrator: "BrowserAgentRunner + PlaywrightBrowserDriver (Chrome/Cốc Cốc có sẵn · Set-of-Mark [1..N] PNG · HITL)",
    callPattern: "URL Firewall → Observe [1..N] PNG → Vision Plan → HITL Pause (Khoanh đỏ) → Execute → Step Replay",
    hudTag: "PLAYWRIGHT CHROME/CỐC CỐC · VISION SET-OF-MARK [1..N] · HITL GATE · SSE",
  },
};

export interface StepCallTrace {
  mode: "ai" | "orchestrator" | "deterministic";
  modeLabel: string;
  caller: string;
  target: string;
  ioSummary: string;
}

/** Suy ra thông tin Call thực tế của đúng bước đang chọn (phân biệt bước gọi AI vs bước Code/DB). */
export function inferStepCallTrace(
  projectId: string,
  actor: string,
  title: string,
  input?: string,
  output?: string,
  action?: string,
): StepCallTrace {
  const spec = PROJECT_RUNTIME_SPECS[projectId];
  const combined = `${actor} ${title} ${action ?? ""}`.toLowerCase();

  const isAiStep =
    /cloudflare|llm|llama|qwen|whisper|embed|rerank|vision|yolo|clip|minilm|encoder|ocr|silero|vad|tts|nlu|planner|model|ai|ml engine|advisor|narrator|extractor|faceanalytics|iforest|scoring|ranker/.test(
      combined,
    );
  const isStorageOrUi =
    !isAiStep &&
    /repository|store|sqlite|vue|ui|canvas|export|auth|validation|validator|policy|audit|pii|ffmpeg|videoio/.test(
      combined,
    );

  const mode: StepCallTrace["mode"] = isAiStep
    ? "ai"
    : isStorageOrUi
      ? "deterministic"
      : "orchestrator";

  const modeLabel =
    mode === "ai"
      ? "GỌI MODEL AI"
      : mode === "deterministic"
        ? "CODE XÁC ĐỊNH · 0 AI CALL"
        : "BỘ ĐIỀU PHỐI (ORCHESTRATOR)";

  const target =
    mode === "ai"
      ? spec?.models ?? "Model AI"
      : mode === "deterministic"
        ? "Logic kiểm định / SQLite / Giao diện (không tốn token AI)"
        : spec?.orchestrator ?? actor;

  const clean = (s?: string) => (s ?? "").replace(/\s+/g, " ").trim();
  const inText = clean(input);
  const outText = clean(output);
  const ioSummary =
    inText && outText
      ? `${inText.slice(0, 72)}${inText.length > 72 ? "…" : ""} → ${outText.slice(0, 78)}${outText.length > 78 ? "…" : ""}`
      : clean(action) || spec?.callPattern || "";

  return {
    mode,
    modeLabel,
    caller: actor,
    target,
    ioSummary,
  };
}
