<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import type { LiveFlowItem } from "./LiveFlowCanvas.vue";
import { PROJECT_RUNTIME_SPECS } from "../data/project-runtime-specs";

const props = defineProps<{
  projectId: string;
  items: LiveFlowItem[];
  activeFlowIndex: number;
  activeStepIndex: number;
  playing: boolean;
}>();

const emit = defineEmits<{
  (e: "select-flow", flowIndex: number): void;
  (e: "select-step", payload: { flowIndex: number; stepIndex: number }): void;
  (e: "jump-to-flow", flowIndex: number): void;
}>();

interface SceneHotspot {
  id: string;
  label: string;
  flowPos: number;
  stepPos?: number;
  x: number;
  y: number;
  w: number;
  h: number;
  color: string;
}

const canvasRef = ref<HTMLCanvasElement | null>(null);
const hoveredId = ref<string | null>(null);

let rafId = 0;
let elapsed = 0;
let lastTs = 0;

const HOTSPOTS_BY_REPO: Record<string, SceneHotspot[]> = {
  "01-customer-support-chatbot": [
    { id: "llm", label: "Intent LLM & Orchestrator", flowPos: 0, stepPos: 2, x: 0.42, y: 0.34, w: 0.46, h: 0.52, color: "#a78bfa" },
    { id: "db", label: "SQLite Orders DB", flowPos: 1, stepPos: 2, x: 0.82, y: 0.34, w: 0.32, h: 0.44, color: "#38bdf8" },
    { id: "val", label: "Validator & Ticket", flowPos: 2, stepPos: 1, x: 0.54, y: 0.78, w: 0.58, h: 0.28, color: "#34d399" },
  ],
  "02-document-rag": [
    { id: "doc", label: "Đọc & Cắt Chunk", flowPos: 0, stepPos: 2, x: 0.17, y: 0.44, w: 0.28, h: 0.64, color: "#38bdf8" },
    { id: "vec", label: "BGE-M3 + Hybrid RRF", flowPos: 1, stepPos: 0, x: 0.5, y: 0.46, w: 0.34, h: 0.72, color: "#a78bfa" },
    { id: "gen", label: "Qwen 3.8 27B + RBAC", flowPos: 2, stepPos: 2, x: 0.83, y: 0.46, w: 0.3, h: 0.7, color: "#34d399" },
  ],
  "03-document-extraction": [
    { id: "ocr", label: "PaddleOCR + Worker", flowPos: 0, stepPos: 1, x: 0.28, y: 0.48, w: 0.44, h: 0.76, color: "#38bdf8" },
    { id: "llm", label: "Cloudflare LLM + Validator", flowPos: 1, stepPos: 1, x: 0.74, y: 0.48, w: 0.44, h: 0.76, color: "#a78bfa" },
  ],
  "04-image-classification-moderation": [
    { id: "gate", label: "dHash + OpenCV QR + Llama 4 Vision", flowPos: 0, stepPos: 2, x: 0.42, y: 0.48, w: 0.58, h: 0.76, color: "#a78bfa" },
    { id: "pol", label: "Policy & Blur Guard", flowPos: 1, stepPos: 0, x: 0.83, y: 0.48, w: 0.3, h: 0.74, color: "#f59e0b" },
  ],
  "05-semantic-search": [
    { id: "enc", label: "MiniLM 384d + OpenCLIP 512d", flowPos: 0, stepPos: 1, x: 0.24, y: 0.48, w: 0.4, h: 0.72, color: "#38bdf8" },
    { id: "rrf", label: "Radar RRF + Query LLM", flowPos: 1, stepPos: 1, x: 0.7, y: 0.48, w: 0.52, h: 0.76, color: "#a78bfa" },
  ],
  "06-recommendation-system": [
    { id: "rank", label: "TF-IDF + Item-CF + MMR (<5ms)", flowPos: 0, stepPos: 1, x: 0.5, y: 0.48, w: 0.88, h: 0.78, color: "#34d399" },
  ],
  "07-call-processing": [
    { id: "asr", label: "Whisper v3 Turbo ASR", flowPos: 0, stepPos: 1, x: 0.34, y: 0.48, w: 0.56, h: 0.74, color: "#38bdf8" },
    { id: "qa", label: "Llama 3.1 QA + PII", flowPos: 1, stepPos: 0, x: 0.78, y: 0.48, w: 0.38, h: 0.74, color: "#a78bfa" },
  ],
  "08-csv-reporting": [
    { id: "go", label: "Go big.Rat Exact Lock", flowPos: 0, stepPos: 3, x: 0.36, y: 0.48, w: 0.56, h: 0.74, color: "#38bdf8" },
    { id: "ai", label: "Llama 3.1 8B Brief", flowPos: 1, stepPos: 1, x: 0.78, y: 0.48, w: 0.38, h: 0.74, color: "#a78bfa" },
  ],
  "09-prediction-anomaly": [
    { id: "ml", label: "4× scikit-learn + IsoForest", flowPos: 0, stepPos: 3, x: 0.38, y: 0.48, w: 0.62, h: 0.76, color: "#38bdf8" },
    { id: "psi", label: "PSI Drift + Llama Ops", flowPos: 1, stepPos: 2, x: 0.82, y: 0.48, w: 0.32, h: 0.74, color: "#f43f5e" },
  ],
  "10-task-agent": [
    { id: "lg", label: "LangGraph + Llama 3.1 (8 Tools)", flowPos: 0, stepPos: 1, x: 0.34, y: 0.48, w: 0.56, h: 0.76, color: "#a78bfa" },
    { id: "hitl", label: "Checkpoint HITL + SQLite", flowPos: 1, stepPos: 0, x: 0.78, y: 0.48, w: 0.38, h: 0.76, color: "#34d399" },
  ],
  "11-voice-agent": [
    { id: "rtc", label: "LiveKit + Silero VAD + Whisper v3", flowPos: 0, stepPos: 1, x: 0.34, y: 0.48, w: 0.54, h: 0.76, color: "#38bdf8" },
    { id: "tts", label: "Llama 3.3 70B + Google TTS", flowPos: 1, stepPos: 2, x: 0.76, y: 0.48, w: 0.42, h: 0.76, color: "#a78bfa" },
  ],
  "12-video-analytics": [
    { id: "roi", label: "Canvas ROI + 5 Luật", flowPos: 0, stepPos: 1, x: 0.28, y: 0.48, w: 0.44, h: 0.74, color: "#f43f5e" },
    { id: "yolo", label: "YOLO11s/Pose + Face ONNX + ByteTrack", flowPos: 1, stepPos: 1, x: 0.72, y: 0.48, w: 0.48, h: 0.76, color: "#34d399" },
  ],
  "13-code-reviewer": [
    { id: "t12", label: "T1–T2: Smart Scope · AST + 16 Luật & OSV.dev CVE (0 AI)", flowPos: 0, stepPos: 1, x: 0.28, y: 0.48, w: 0.48, h: 0.76, color: "#38bdf8" },
    { id: "t34", label: "T3–T4: Qwen2.5-Coder 32B + Llama 3.3 + Verifier", flowPos: 1, stepPos: 1, x: 0.74, y: 0.48, w: 0.46, h: 0.76, color: "#a78bfa" },
  ],
  "14-multi-agent-research": [
    { id: "fanout", label: "Chặng 1–2: Effort Scaling + HITL Plan + Subagent 8B nén web", flowPos: 0, stepPos: 1, x: 0.3, y: 0.48, w: 0.52, h: 0.78, color: "#38bdf8" },
    { id: "critic", label: "Chặng 3–4: Gap Follow-up + Synthesizer 70B ↔ Citation (T-FIX)", flowPos: 1, stepPos: 1, x: 0.76, y: 0.48, w: 0.44, h: 0.78, color: "#f59e0b" },
  ],
  "15-browser-agent": [
    { id: "som", label: "Chặng 1: URL Firewall + Chrome/Cốc Cốc + Set-of-Mark [1..N]", flowPos: 0, stepPos: 1, x: 0.3, y: 0.48, w: 0.52, h: 0.78, color: "#38bdf8" },
    { id: "hitl", label: "Chặng 2: Multi-LLM Planner + Cổng HITL khoanh đỏ + Replay", flowPos: 1, stepPos: 1, x: 0.76, y: 0.48, w: 0.44, h: 0.78, color: "#f43f5e" },
  ],
};

const hotspots = computed<SceneHotspot[]>(() => {
  const base = HOTSPOTS_BY_REPO[props.projectId] ?? [];
  return base.map((h) => ({
    ...h,
    flowPos: Math.min(Math.max(0, props.items.length - 1), h.flowPos),
  }));
});

const activePos = computed(() =>
  Math.max(
    0,
    props.items.findIndex((it) => it.flowIndex === props.activeFlowIndex),
  ),
);

function mapPointer(ev: MouseEvent) {
  const canvas = canvasRef.value;
  if (!canvas) return null;
  const rect = canvas.getBoundingClientRect();
  return {
    nx: (ev.clientX - rect.left) / Math.max(1, rect.width),
    ny: (ev.clientY - rect.top) / Math.max(1, rect.height),
  };
}

function findHotspot(nx: number, ny: number): SceneHotspot | null {
  for (const h of hotspots.value) {
    if (Math.abs(nx - h.x) <= h.w / 2 && Math.abs(ny - h.y) <= h.h / 2) {
      return h;
    }
  }
  return null;
}

function onMouseMove(ev: MouseEvent) {
  const pt = mapPointer(ev);
  if (!pt) return;
  const hit = findHotspot(pt.nx, pt.ny);
  hoveredId.value = hit ? hit.id : null;
}

function onMouseLeave() {
  hoveredId.value = null;
}

function onClickCanvas(ev: MouseEvent) {
  const pt = mapPointer(ev);
  if (!pt) return;
  const hit = findHotspot(pt.nx, pt.ny);
  if (!hit) return;
  const targetItem = props.items[hit.flowPos];
  if (!targetItem) return;
  emit("select-flow", targetItem.flowIndex);
  if (typeof hit.stepPos === "number") {
    const safeStep = Math.min(
      Math.max(0, targetItem.flow.steps.length - 1),
      hit.stepPos,
    );
    emit("select-step", { flowIndex: targetItem.flowIndex, stepIndex: safeStep });
  }
}

function onDblClickCanvas(ev: MouseEvent) {
  const pt = mapPointer(ev);
  if (!pt) return;
  const hit = findHotspot(pt.nx, pt.ny);
  if (!hit) return;
  const targetItem = props.items[hit.flowPos];
  if (!targetItem) return;
  emit("jump-to-flow", targetItem.flowIndex);
}

// ===== TIỆN ÍCH VẼ CANVAS SẮC NÉT =====
function roundRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function drawGlowDot(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  r: number,
  color: string,
) {
  ctx.save();
  ctx.shadowColor = color;
  ctx.shadowBlur = 12;
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#ffffff";
  ctx.beginPath();
  ctx.arc(x, y, r * 0.44, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawTag(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  color: string,
  active = false,
) {
  ctx.save();
  ctx.font = "600 9.5px ui-monospace, SFMono-Regular, Menlo, monospace";
  const w = ctx.measureText(text).width + 13;
  const h = 18;
  roundRect(ctx, x - w / 2, y - h / 2, w, h, 6);
  ctx.fillStyle = active ? "rgba(13, 21, 40, 0.96)" : "rgba(8, 13, 26, 0.88)";
  ctx.fill();
  ctx.strokeStyle = active ? color : "rgba(148, 163, 184, 0.3)";
  ctx.lineWidth = active ? 1.3 : 1;
  ctx.stroke();
  ctx.fillStyle = active ? "#f8fafc" : "#cbd5e1";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, x, y + 0.5);
  ctx.restore();
}

/** Vẽ hộp Model AI / Orchestrator / DB có nhãn phân loại rõ ràng ngay trên Canvas */
function drawModuleCard(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  badge: string,
  title: string,
  sub: string,
  color: string,
  pulse = 0,
) {
  ctx.save();
  roundRect(ctx, x, y, w, h, 10);
  ctx.fillStyle = "rgba(12, 19, 36, 0.94)";
  ctx.fill();
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.3 + pulse * 0.7;
  if (pulse > 0.2) {
    ctx.shadowColor = color;
    ctx.shadowBlur = 10 * pulse;
  }
  ctx.stroke();
  ctx.shadowBlur = 0;

  // Chấm đèn hoạt động + badge phân loại (MODEL AI / ORCH / DB)
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x + 11, y + 13, 3, 0, Math.PI * 2);
  ctx.fill();
  ctx.font = "700 8.5px ui-monospace, SFMono-Regular, Menlo, monospace";
  ctx.fillText(badge, x + 19, y + 16);

  ctx.fillStyle = "#f8fafc";
  ctx.font = "700 10.5px sans-serif";
  ctx.fillText(title, x + 10, y + 32);

  if (sub) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "500 9px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText(sub, x + 10, y + 46);
  }
  ctx.restore();
}

/** Vẽ đường CALL có mũi tên, nhãn giao thức/hàm gọi & hạt sáng chạy đi (và về nếu bidirectional) */
function drawCallLink(
  ctx: CanvasRenderingContext2D,
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  label: string,
  color: string,
  t: number,
  bidirectional = false,
  curveOffset = 0,
) {
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2 + curveOffset;

  ctx.save();
  ctx.strokeStyle = color;
  ctx.globalAlpha = 0.5;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.quadraticCurveTo(mx, my, x2, y2);
  ctx.stroke();
  ctx.globalAlpha = 1;

  // Hạt Request chạy từ 1 -> 2
  const p = t % 1;
  const rx = (1 - p) * (1 - p) * x1 + 2 * (1 - p) * p * mx + p * p * x2;
  const ry = (1 - p) * (1 - p) * y1 + 2 * (1 - p) * p * my + p * p * y2;
  drawGlowDot(ctx, rx, ry, 3.6, color);

  // Hạt Response chạy ngược từ 2 -> 1
  if (bidirectional) {
    const q = (t + 0.5) % 1;
    const bx = (1 - q) * (1 - q) * x2 + 2 * (1 - q) * q * mx + q * q * x1;
    const by = (1 - q) * (1 - q) * y2 + 2 * (1 - q) * q * my + q * q * y1;
    drawGlowDot(ctx, bx, by, 3, "#34d399");
  }

  // Nhãn CALL nằm gọn ngay trên đường dây
  if (label) {
    const lx = 0.25 * x1 + 0.5 * mx + 0.25 * x2;
    const ly = 0.25 * y1 + 0.5 * my + 0.25 * y2;
    drawTag(ctx, label, lx, ly - 8, color, false);
  }
  ctx.restore();
}

// ===== 12 BỘ HÌNH THÁI CHUYỂN ĐỘNG KÈM MODEL + ORCHESTRATOR + LIVE CALL =====

function renderChatbot(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // 1. Bong bóng khách bên trái
  const msgY = 104 + Math.sin(t * 2) * 4;
  roundRect(ctx, 14, msgY, 118, 42, 11);
  ctx.fillStyle = "rgba(56, 189, 248, 0.13)";
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.4;
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#7dd3fc";
  ctx.font = "700 8.5px monospace";
  ctx.fillText("USER CHAT", 24, msgY + 14);
  ctx.fillStyle = "#f0f9ff";
  ctx.font = "600 10.5px sans-serif";
  ctx.fillText("Đơn ORD-901 đâu?", 24, msgY + 31);

  // 2. Bộ điều phối ChatOrchestrator quay ở giữa
  const cx = 232;
  const cy = 125;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(t * 1.1);
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.8;
  ctx.setLineDash([8, 6]);
  ctx.beginPath();
  ctx.arc(0, 0, 34, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.restore();

  ctx.beginPath();
  ctx.arc(cx, cy, 24, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(15, 23, 42, 0.95)";
  ctx.fill();
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.fillStyle = "#e0f2fe";
  ctx.font = "700 8.5px monospace";
  ctx.textAlign = "center";
  ctx.fillText("ORCH", cx, cy - 2);
  ctx.fillStyle = "#7dd3fc";
  ctx.font = "600 7.8px monospace";
  ctx.fillText("Router", cx, cy + 9);
  ctx.textAlign = "left";

  // 3. Hộp MODEL AI ở trên giữa (Cloudflare Intent LLM)
  const llmPulse = (Math.sin(t * 3) + 1) / 2;
  drawModuleCard(
    ctx,
    154,
    12,
    166,
    54,
    "MODEL AI · 0–1 CALL",
    "Cloudflare Intent LLM",
    "Phân loại ý định (JSON)",
    "#a78bfa",
    llmPulse,
  );

  // 4. SQLite DB bên phải
  const dbX = 352;
  const dbY = 48;
  roundRect(ctx, dbX, dbY, 152, 82, 10);
  ctx.fillStyle = "rgba(12, 19, 36, 0.94)";
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.3;
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#7dd3fc";
  ctx.font = "700 8.8px monospace";
  ctx.fillText("SQLITE ORDERS DB", dbX + 10, dbY + 16);
  const scanRow = Math.floor(t * 2.2) % 3;
  ["ORD-901 · Đang giao", "ORD-902 · Đã nhận", "ORD-903 · Chờ duyệt"].forEach((row, i) => {
    const ry = dbY + 26 + i * 17;
    if (i === scanRow) {
      ctx.fillStyle = "rgba(52, 211, 153, 0.22)";
      ctx.fillRect(dbX + 7, ry - 2, 138, 15);
    }
    ctx.fillStyle = i === scanRow ? "#6ee7b7" : "#94a3b8";
    ctx.font = "500 9.2px monospace";
    ctx.fillText(row, dbX + 11, ry + 8);
  });

  // 5. Reply Validator + Ticket phía dưới
  drawModuleCard(
    ctx,
    180,
    194,
    244,
    52,
    "CODE XÁC ĐỊNH · 0 AI CALL",
    "Reply Validator & Ticket #TK-42",
    "Khớp nguồn DB 100% · Chuyển nhân viên",
    "#34d399",
    0.4,
  );

  // 6. Các đường CALL sống động đi/về có nhãn giao thức!
  drawCallLink(ctx, 132, msgY + 21, cx - 34, cy, "POST /chat", "#38bdf8", t * 0.65, false, -6);
  drawCallLink(ctx, cx, cy - 34, 236, 66, "HTTP 1× LLM", "#a78bfa", t * 0.72, true, -20);
  drawCallLink(ctx, cx + 34, cy - 8, dbX, dbY + 42, "SQL query", "#38bdf8", t * 0.68, true, -14);
  drawCallLink(ctx, cx + 10, cy + 34, 260, 194, "0 AI · Validate", "#34d399", t * 0.58, false, 14);
}

function renderRag(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // 1. Tài liệu cắt thành Chunk (trái)
  for (let i = 0; i < 3; i++) {
    const y = 32 + i * 44 + Math.sin(t * 2.2 + i) * 3;
    roundRect(ctx, 14, y, 86, 30, 7);
    ctx.fillStyle = i === 1 ? "rgba(56, 189, 248, 0.2)" : "rgba(15, 23, 42, 0.9)";
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 1.2;
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#bae6fd";
    ctx.font = "600 9px monospace";
    ctx.fillText(`Chunk #0${i + 1}`, 26, y + 18);
  }
  drawModuleCard(ctx, 14, 174, 118, 52, "MODEL EMBED", "BGE-M3", "1024d Vector API", "#38bdf8", 0.5);

  // 2. Đám mây Vector + Hybrid RRF + RBAC ở giữa
  const cx = 258;
  const cy = 104;
  const radarR = 14 + ((t * 42) % 52);
  ctx.strokeStyle = `rgba(167, 139, 250, ${Math.max(0, 0.6 - radarR / 78)})`;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(cx, cy, radarR, 0, Math.PI * 2);
  ctx.stroke();

  const pts = [
    { a: 0.3, r: 36, ok: true },
    { a: 1.5, r: 46, secret: true },
    { a: 2.4, r: 32, ok: true },
    { a: 4.1, r: 38, ok: true },
    { a: 5.3, r: 46, secret: true },
  ];
  pts.forEach((p) => {
    const ang = p.a + t * 0.45;
    const px = cx + Math.cos(ang) * p.r;
    const py = cy + Math.sin(ang) * (p.r * 0.72);
    if (p.ok) {
      ctx.strokeStyle = "rgba(52, 211, 153, 0.42)";
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(px, py);
      ctx.stroke();
      drawGlowDot(ctx, px, py, 4.2, "#34d399");
    } else {
      drawGlowDot(ctx, px, py, 3.8, "#f43f5e");
    }
  });
  drawGlowDot(ctx, cx, cy, 6, "#a78bfa");
  drawTag(ctx, "Hybrid BM25+RRF · RBAC", cx, 162, "#a78bfa", true);
  drawTag(ctx, "bge-reranker-base", cx, 188, "#c4b5fd", false);

  // 3. Model sinh câu trả lời Qwen 3.8 27B bên phải
  drawModuleCard(
    ctx,
    358,
    38,
    148,
    60,
    "MODEL AI · GENERATOR",
    "Qwen 3.8 27B",
    "Cloudflare Workers AI",
    "#a78bfa",
    (Math.sin(t * 2.5) + 1) / 2,
  );
  drawModuleCard(
    ctx,
    358,
    144,
    148,
    56,
    "CODE KIỂM NGUỒN",
    "Citation Grounding",
    "Đính [1][2] · Chặn bịa",
    "#34d399",
    0.4,
  );

  // Đường gọi sống động
  drawCallLink(ctx, 100, 92, cx - 34, cy, "Embed HTTP", "#38bdf8", t * 0.65, true, -14);
  drawCallLink(ctx, cx + 38, cy - 10, 358, 68, "Top-4 Context", "#a78bfa", t * 0.7, true, -14);
  drawCallLink(ctx, 432, 98, 432, 144, "Verify ID", "#34d399", t * 0.7, false, 0);
}

function renderOcr(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Tờ hóa đơn có tia laser quét PaddleOCR
  const docX = 18;
  const docY = 22;
  const docW = 148;
  const docH = 162;
  roundRect(ctx, docX, docY, docW, docH, 10);
  ctx.fillStyle = "rgba(12, 19, 36, 0.94)";
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.4;
  ctx.fill();
  ctx.stroke();

  const boxes = [
    { y: docY + 18, label: "L1: HÓA ĐƠN VAT #88", c: "#38bdf8" },
    { y: docY + 52, label: "L2: Tạm tính 1.000k", c: "#a78bfa" },
    { y: docY + 86, label: "L3: VAT 10%    100k", c: "#a78bfa" },
    { y: docY + 120, label: "L4: Tổng     1.100k", c: "#34d399" },
  ];
  const scanY = docY + 14 + ((Math.sin(t * 2.1) + 1) / 2) * (docH - 28);
  boxes.forEach((b) => {
    const lit = Math.abs(scanY - (b.y + 10)) < 22;
    roundRect(ctx, docX + 10, b.y, docW - 20, 22, 5);
    ctx.fillStyle = lit ? "rgba(56, 189, 248, 0.24)" : "rgba(30, 41, 59, 0.65)";
    ctx.strokeStyle = lit ? b.c : "rgba(148, 163, 184, 0.22)";
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = lit ? "#ffffff" : "#94a3b8";
    ctx.font = "600 9px monospace";
    ctx.fillText(b.label, docX + 16, b.y + 14);
  });

  ctx.save();
  ctx.shadowColor = "#38bdf8";
  ctx.shadowBlur = 12;
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(docX + 5, scanY);
  ctx.lineTo(docX + docW - 5, scanY);
  ctx.stroke();
  ctx.restore();
  drawTag(ctx, "PaddleOCR Subprocess", docX + docW / 2, 202, "#38bdf8", true);

  // Model Hybrid LLM + Bộ kiểm toán code bên phải
  drawModuleCard(
    ctx,
    296,
    24,
    206,
    62,
    "MODEL AI · HYBRID",
    "Cloudflare Workers AI",
    "Trích JSON + evidence_line_ids",
    "#a78bfa",
    (Math.sin(t * 2.6) + 1) / 2,
  );
  drawModuleCard(
    ctx,
    296,
    138,
    206,
    64,
    "CODE XÁC ĐỊNH · 0 AI",
    "VN Math & MST Validator",
    "1.000k + 100k == 1.100k ✓",
    "#34d399",
    0.5,
  );

  drawCallLink(ctx, docX + docW, 74, 296, 56, "HTTP L1..Ln", "#a78bfa", t * 0.72, true, -16);
  drawCallLink(ctx, 398, 86, 398, 138, "Check VAT/MST", "#34d399", t * 0.68, false, 0);
}

function renderModeration(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Băng chuyền ảnh qua 2 tầng lọc thật
  const beltY = 122;
  ctx.strokeStyle = "rgba(148, 163, 184, 0.25)";
  ctx.lineWidth = 2;
  ctx.setLineDash([7, 5]);
  ctx.beginPath();
  ctx.moveTo(16, beltY);
  ctx.lineTo(356, beltY);
  ctx.stroke();
  ctx.setLineDash([]);

  for (let i = 0; i < 3; i++) {
    const prog = (t * 0.25 + i * 0.33) % 1;
    const x = 18 + prog * 330;
    const isRisk = i === 1;
    const y = beltY - 18 + (prog > 0.72 ? (isRisk ? 32 : -34) : 0);
    const c = prog < 0.72 ? "#38bdf8" : isRisk ? "#f59e0b" : "#34d399";
    roundRect(ctx, x, y, 40, 34, 7);
    ctx.fillStyle = "rgba(12, 19, 36, 0.94)";
    ctx.strokeStyle = c;
    ctx.lineWidth = 1.5;
    ctx.fill();
    ctx.stroke();
    for (let gx = 0; gx < 3; gx++) {
      for (let gy = 0; gy < 2; gy++) {
        ctx.fillStyle = (gx + gy + i) % 2 === 0 ? c : "rgba(148,163,184,0.2)";
        ctx.fillRect(x + 7 + gx * 9, y + 8 + gy * 10, 7, 7);
      }
    }
  }

  // Tầng 0+1: dHash + OpenCV QR (<30ms)
  drawModuleCard(ctx, 96, 16, 142, 52, "LOCAL <30ms · 0 AI", "dHash + OpenCV QR", "Safety-Aware Gating", "#38bdf8", 0.4);
  // Tầng 2: Llama 4 Scout Vision (~3s)
  drawModuleCard(
    ctx,
    252,
    16,
    158,
    52,
    "MODEL AI · VISION",
    "Llama 4 Scout Vision",
    "Cloudflare (~2.7–3.4s)",
    "#a78bfa",
    (Math.sin(t * 2.4) + 1) / 2,
  );
  drawCallLink(ctx, 168, 68, 168, 108, "Check 0ms", "#38bdf8", t * 0.8, false, 0);
  drawCallLink(ctx, 326, 68, 326, 108, "HTTP Vision", "#a78bfa", t * 0.62, true, 0);

  // Hai nhánh quyết định PolicyEngine bên phải
  drawModuleCard(ctx, 378, 84, 128, 50, "POLICY OK", "✓ Auto Approve", "Ảnh hợp lệ", "#34d399", 0.3);
  drawModuleCard(ctx, 378, 152, 128, 52, "BLUR GUARD", "⚠ Hàng đợi duyệt", "RBAC Moderator", "#f59e0b", 0.6);
}

function renderSemanticSearch(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Khối Warm Persistent Worker giữ 2 Model trong RAM bên trái
  drawModuleCard(
    ctx,
    14,
    24,
    166,
    62,
    "MODEL TEXT · 15.8ms",
    "MiniLM (384d)",
    "Warm Persistent Worker",
    "#38bdf8",
    0.5,
  );
  drawModuleCard(
    ctx,
    14,
    102,
    166,
    62,
    "MODEL IMAGE · 37.7ms",
    "OpenCLIP (512d)",
    "Ảnh ↔ Chữ chung vector",
    "#a78bfa",
    (Math.sin(t * 2.2) + 1) / 2,
  );
  drawModuleCard(ctx, 14, 178, 166, 52, "MODEL DỊCH CÂU", "Query Translator LLM", "Dịch VI → EN chuẩn CLIP", "#34d399", 0.35);

  // Radar Vũ trụ Vector RRF bên phải
  const cx = 368;
  const cy = 124;
  for (let w = 0; w < 3; w++) {
    const r = ((t * 42 + w * 34) % 102) + 12;
    ctx.strokeStyle = `rgba(167, 139, 250, ${Math.max(0, 0.55 - r / 120)})`;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();
  }
  const stars = [
    { label: "🖼 Mèo vàng", a: 0.4, r: 54, ok: true },
    { label: "📄 Cà phê", a: 2.2, r: 52, ok: true },
    { label: "🖼 Bàn phím", a: 3.9, r: 56, ok: true },
    { label: "📄 Hóa đơn", a: 5.2, r: 92, ok: false },
  ];
  stars.forEach((s) => {
    const ang = s.a + t * 0.32;
    const sx = cx + Math.cos(ang) * s.r * 1.15;
    const sy = cy + Math.sin(ang) * s.r * 0.8;
    if (s.ok) {
      ctx.strokeStyle = "rgba(52, 211, 153, 0.45)";
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(sx, sy);
      ctx.stroke();
      drawGlowDot(ctx, sx, sy, 4.5, "#34d399");
      ctx.fillStyle = "#d1fae5";
    } else {
      ctx.fillStyle = "#64748b";
      ctx.beginPath();
      ctx.arc(sx, sy, 3, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.font = "600 9.5px sans-serif";
    ctx.fillText(s.label, sx + 7, sy + 3);
  });
  drawGlowDot(ctx, cx, cy, 8, "#a78bfa");
  drawTag(ctx, "NumPy + BM25 RRF", cx, cy + 22, "#a78bfa", true);

  drawCallLink(ctx, 180, 56, cx - 22, cy - 12, "Warm IPC", "#38bdf8", t * 0.72, true, -14);
  drawCallLink(ctx, 180, 134, cx - 22, cy + 8, "Cosine 512d", "#a78bfa", t * 0.65, true, 12);
}

function renderRecsys(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Bên trái: Pipeline ML cổ điển <5ms (0 LLM)
  drawModuleCard(ctx, 14, 34, 156, 56, "ML TẦNG 1 · <2ms", "TF-IDF + Item-CF", "Nhân ma trận NumPy", "#38bdf8", 0.5);
  drawModuleCard(ctx, 14, 114, 156, 56, "ML TẦNG 2 · <3ms", "Hybrid + MMR", "Lọc Negative Affinity", "#34d399", 0.5);
  drawTag(ctx, "0 Token LLM · 100% Local", 92, 196, "#34d399", true);

  // Bên phải: Quỹ đạo User hút sở thích & đẩy mục đã Ẩn
  const cx = 356;
  const cy = 122;
  ctx.strokeStyle = "rgba(52, 211, 153, 0.22)";
  ctx.beginPath();
  ctx.arc(cx, cy, 66, 0, Math.PI * 2);
  ctx.stroke();

  const items = [
    { name: "PyTorch · 94%", a: 0.3, liked: true },
    { name: "Hybrid RAG · 89%", a: 2.3, liked: true },
    { name: "MLOps · 81%", a: 4.3, liked: true },
    { name: "✕ Game (Đã ẩn)", a: 1.3, liked: false },
  ];
  items.forEach((it) => {
    const ang = it.a + t * 0.42;
    const r = it.liked ? 62 : 96;
    const x = cx + Math.cos(ang) * r * 1.25;
    const y = cy + Math.sin(ang) * r * 0.72;
    ctx.strokeStyle = it.liked ? "rgba(52, 211, 153, 0.45)" : "rgba(244, 63, 94, 0.35)";
    ctx.setLineDash(it.liked ? [] : [4, 4]);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(x, y);
    ctx.stroke();
    ctx.setLineDash([]);
    drawTag(ctx, it.name, x, y, it.liked ? "#34d399" : "#f43f5e", it.liked);
  });
  drawGlowDot(ctx, cx, cy, 9, "#38bdf8");
  drawTag(ctx, "USER PROFILE", cx, cy + 20, "#38bdf8", true);

  drawCallLink(ctx, 170, 82, cx - 30, cy - 10, "<5ms RAM", "#34d399", t * 0.8, true, -14);
}

function renderCallQa(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Sóng âm thanh + Whisper v3 Turbo bên trái
  const bars = 22;
  const startX = 20;
  const baseY = 148;
  const cursorIdx = Math.floor((t * 6) % bars);
  for (let i = 0; i < bars; i++) {
    const amp = 12 + Math.abs(Math.sin(t * 3.4 + i * 0.55)) * 34;
    const x = startX + i * 9;
    const isAngry = i >= 10 && i <= 15;
    ctx.fillStyle = i === cursorIdx ? "#ffffff" : isAngry ? "#f43f5e" : "#38bdf8";
    roundRect(ctx, x, baseY - amp / 2, 5, amp, 2.5);
    ctx.fill();
  }

  drawModuleCard(
    ctx,
    18,
    18,
    196,
    56,
    "MODEL ASR · CLOUDFLARE",
    "Whisper Large v3 Turbo",
    "Phiên âm tiếng Việt + mốc giây",
    "#38bdf8",
    (Math.sin(t * 2.5) + 1) / 2,
  );
  drawModuleCard(
    ctx,
    302,
    18,
    202,
    56,
    "MODEL QA · CLOUDFLARE",
    "Llama 3.1 (JSON + Retry)",
    "Rubric 5 tiêu chí · Cảm xúc 3 chặng",
    "#a78bfa",
    (Math.cos(t * 2.5) + 1) / 2,
  );

  // Đồng hồ QA + Che PII bên phải dưới
  const gx = 404;
  const gy = 154;
  ctx.strokeStyle = "rgba(148, 163, 184, 0.2)";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.arc(gx, gy, 34, 0, Math.PI * 2);
  ctx.stroke();
  ctx.strokeStyle = "#a78bfa";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.arc(gx, gy, 34, -Math.PI / 2, -Math.PI / 2 + 0.88 * Math.PI * 2);
  ctx.stroke();
  ctx.fillStyle = "#f8fafc";
  ctx.font = "800 15px monospace";
  ctx.textAlign = "center";
  ctx.fillText("92", gx, gy + 4);
  ctx.fillStyle = "#c4b5fd";
  ctx.font = "600 8.5px monospace";
  ctx.fillText("QA", gx, gy + 17);
  ctx.textAlign = "left";
  drawTag(ctx, "PII Mask: 090***882", gx, 212, "#34d399", true);

  drawCallLink(ctx, 214, 46, 302, 46, "Transcript", "#a78bfa", t * 0.7, true, -10);
  drawCallLink(ctx, 114, 110, 114, 74, "Audio 16k", "#38bdf8", t * 0.8, false, 0);
  drawCallLink(ctx, 404, 74, 404, 116, "Quote Check", "#34d399", t * 0.65, false, 0);
}

function renderCsvGo(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Dòng CSV chảy vào Go big.Rat (trái) -> gọi Llama 3.1 8B Fast viết báo cáo (phải)
  ctx.font = "600 9px monospace";
  for (let i = 0; i < 4; i++) {
    const y = 114 + ((i * 26 + t * 24) % 104);
    const alpha = Math.sin(((y - 114) / 104) * Math.PI);
    ctx.fillStyle = `rgba(125, 211, 252, ${alpha.toFixed(2)})`;
    ctx.fillText(`#${101 + i}, Q4, 1.250.000đ`, 16, y);
  }

  drawModuleCard(ctx, 16, 18, 174, 58, "ENGINE TÍNH SỐ · 0 AI", "Go big.Rat Analytics", "Khóa 100% số · Không sai float", "#38bdf8", 0.5);
  drawModuleCard(
    ctx,
    314,
    18,
    190,
    58,
    "MODEL AI · CLOUDFLARE",
    "Llama 3.1 8B Fast",
    "NL-to-Query · Batch · Ops Brief",
    "#a78bfa",
    (Math.sin(t * 2.3) + 1) / 2,
  );

  // Biểu đồ cột doanh thu bên phải dưới
  const chartX = 336;
  const baseY = 204;
  [54, 82, 98, 72].forEach((h, i) => {
    const ah = h * (0.85 + Math.sin(t * 2 + i) * 0.15);
    ctx.fillStyle = ["#38bdf8", "#818cf8", "#34d399", "#a78bfa"][i]!;
    roundRect(ctx, chartX + i * 34, baseY - ah, 20, ah, 4);
    ctx.fill();
  });
  drawTag(ctx, "Fact-Locked .docx/.pdf", 406, 224, "#34d399", true);

  drawCallLink(ctx, 190, 48, 314, 48, "Locked Fact JSON", "#a78bfa", t * 0.68, true, -12);
  drawCallLink(ctx, 100, 114, 100, 76, "Parse CSV", "#38bdf8", t * 0.75, false, 0);
}

function renderTimeSeries(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // 2 thẻ Model trên cùng: 4× scikit-learn CPU + Optional Llama Ops Brief
  drawModuleCard(ctx, 16, 14, 214, 52, "LOCAL CPU · 0 TOKEN", "4× scikit-learn + IsoForest", "Đua 4 model · P10–P90 · PSI", "#38bdf8", 0.5);
  drawModuleCard(ctx, 308, 14, 196, 52, "OPTIONAL LLM OPS", "Cloudflare Ops Advisor", "Viết khuyến nghị + Fallback", "#a78bfa", 0.4);
  drawCallLink(ctx, 230, 40, 308, 40, "PSI > 0.25", "#f43f5e", t * 0.7, false, -8);

  // Oscilloscope bên dưới trái
  const padX = 20;
  const plotW = 310;
  const midY = 166;
  ctx.fillStyle = "rgba(56, 189, 248, 0.1)";
  ctx.beginPath();
  for (let i = 0; i <= 36; i++) {
    const x = padX + (i / 36) * plotW;
    const y = midY - 18 + Math.sin(i * 0.35 + t * 2) * 14;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  for (let i = 36; i >= 0; i--) {
    const x = padX + (i / 36) * plotW;
    const y = midY + 20 + Math.sin(i * 0.35 + t * 2) * 14;
    ctx.lineTo(x, y);
  }
  ctx.closePath();
  ctx.fill();

  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2;
  ctx.beginPath();
  let sx = 0;
  let sy = 0;
  for (let i = 0; i <= 40; i++) {
    const x = padX + (i / 40) * plotW;
    let y = midY + Math.sin(i * 0.35 + t * 2) * 15;
    if (i === 26) {
      y -= 54;
      sx = x;
      sy = y;
    }
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();
  drawGlowDot(ctx, sx, sy, 4.5, "#f43f5e");
  drawTag(ctx, "ANOMALY SPIKE", sx, sy - 16, "#f43f5e", true);

  // Đồng hồ PSI Drift bên phải dưới
  const gx = 426;
  const gy = 176;
  ctx.strokeStyle = "rgba(148, 163, 184, 0.25)";
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.arc(gx, gy, 36, Math.PI, 0);
  ctx.stroke();
  const ang = Math.PI + (0.28 + ((Math.sin(t * 1.4) + 1) / 2) * 0.62) * Math.PI;
  ctx.strokeStyle = "#f59e0b";
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(gx, gy);
  ctx.lineTo(gx + Math.cos(ang) * 30, gy + Math.sin(ang) * 30);
  ctx.stroke();
  drawGlowDot(ctx, gx, gy, 4, "#f59e0b");
  drawTag(ctx, "PSI DRIFT GAUGE", gx, 206, "#f59e0b", true);
}

function renderTaskAgent(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // LangGraph Orchestrator + Llama 3.1 8B Fast gọi 8 Tools -> Checkpoint HITL -> SQLite
  drawModuleCard(
    ctx,
    14,
    16,
    196,
    56,
    "MODEL AI · 8 TOOLS",
    "Cloudflare Llama 3.1 8B",
    "State-Gated Tool Filtering",
    "#a78bfa",
    (Math.sin(t * 2.5) + 1) / 2,
  );

  // Quỹ đạo 3 Tool vệ tinh dưới lõi LangGraph
  const cx = 112;
  const cy = 162;
  ctx.strokeStyle = "rgba(56, 189, 248, 0.28)";
  ctx.beginPath();
  ctx.arc(cx, cy, 48, 0, Math.PI * 2);
  ctx.stroke();
  ["lookup_order", "policy", "sla"].forEach((tool, idx) => {
    const a = t * 0.8 + (idx * Math.PI * 2) / 3;
    const tx = cx + Math.cos(a) * 58;
    const ty = cy + Math.sin(a) * 40;
    ctx.strokeStyle = "rgba(56, 189, 248, 0.35)";
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(tx, ty);
    ctx.stroke();
    drawTag(ctx, tool, tx, ty, "#38bdf8", false);
  });
  drawGlowDot(ctx, cx, cy, 9, "#38bdf8");
  drawTag(ctx, "LangGraph", cx, cy + 19, "#38bdf8", true);

  // Cổng Checkpoint HITL + Sổ cái SQLite bên phải
  const unlocked = Math.sin(t * 1.5) > 0;
  drawModuleCard(
    ctx,
    316,
    34,
    188,
    66,
    "CHECKPOINT · HITL",
    unlocked ? "✓ Quản lý đã duyệt" : "⏸ Tạm dừng chờ duyệt",
    "SqliteSaver · Sửa song song",
    unlocked ? "#34d399" : "#fbbf24",
    0.55,
  );
  drawModuleCard(
    ctx,
    316,
    146,
    188,
    62,
    "DB NGUYÊN TỬ · 0 AI",
    "SQLite Atomic Ledger",
    "Idempotency + Lock 409",
    "#34d399",
    0.35,
  );

  drawCallLink(ctx, 112, 72, 112, 114, "Tool Loop", "#a78bfa", t * 0.75, true, 0);
  drawCallLink(ctx, 210, 48, 316, 62, "Draft Refund", "#fbbf24", t * 0.65, false, -14);
  drawCallLink(ctx, 410, 100, 410, 146, "Resume & Commit", "#34d399", t * 0.65, false, 0);
}

function renderVoiceAgent(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  const bargeIn = Math.sin(t * 1.3) > 0.35;

  // 4 Module chạy nối tiếp qua LiveKit WebRTC
  drawModuleCard(ctx, 14, 16, 146, 54, "LOCAL ONNX · CPU", "Silero VAD 16kHz", bargeIn ? "⚡ Cắt tiếng AI!" : "Bắt giọng tức thì", bargeIn ? "#f43f5e" : "#38bdf8", bargeIn ? 0.9 : 0.4);
  drawModuleCard(ctx, 188, 16, 142, 54, "MODEL ASR", "Whisper v3 Turbo", "Cloudflare AI", "#38bdf8", 0.5);
  drawModuleCard(ctx, 358, 16, 148, 54, "MODEL NLU · 70B", "Llama 3.3 70B", "Zero-Regex + 5 Tools", "#a78bfa", (Math.sin(t * 2.6) + 1) / 2);

  drawCallLink(ctx, 160, 43, 188, 43, "PCM", "#38bdf8", t * 0.9, false, 0);
  drawCallLink(ctx, 330, 43, 358, 43, "Text", "#a78bfa", t * 0.85, false, 0);

  // Hai làn sóng WebRTC 2 chiều trực tiếp ở nửa dưới
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  for (let x = 20; x < W - 20; x += 4) {
    const env = Math.sin(((x - 20) / (W - 40)) * Math.PI);
    const amp = bargeIn ? 22 : 10;
    const y = 132 + Math.sin(x * 0.06 - t * 8) * amp * env;
    if (x === 20) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  ctx.strokeStyle = bargeIn ? "rgba(244, 63, 94, 0.5)" : "#34d399";
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  for (let x = 20; x < W - 20; x += 4) {
    const env = Math.sin(((x - 20) / (W - 40)) * Math.PI);
    const amp = bargeIn ? 2 : 20;
    const y = 194 + Math.sin(x * 0.055 + t * 7.5) * amp * env;
    if (x === 20) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  drawTag(ctx, "WebRTC In · 16kHz", 94, 102, "#38bdf8", true);
  drawTag(ctx, bargeIn ? "⚡ BARGE-IN CUT" : "Google Neural TTS · 24kHz", 392, 224, bargeIn ? "#f43f5e" : "#34d399", true);
  drawCallLink(ctx, 430, 70, 430, 168, "Prefetch TTS", "#34d399", t * 0.8, false, 18);
}

function renderVideoVision(ctx: CanvasRenderingContext2D, W: number, H: number, t: number) {
  // Hàng trên: 3 động cơ AI chạy thật (YOLO11s/Pose MPS + Face ONNX + Llama 3.3 Brief)
  drawModuleCard(ctx, 14, 12, 162, 50, "APPLE MPS / GPU", "YOLO11s/m + Pose", "ByteTrack · VelocityHybrid", "#34d399", 0.6);
  drawModuleCard(ctx, 192, 12, 152, 50, "ONNX CPU · ~8ms", "YuNet + HSEmotion", "Age / Gender / Emotion", "#38bdf8", 0.45);
  drawModuleCard(ctx, 360, 12, 146, 50, "OPTIONAL BRIEF", "Llama 3.3 70B", "Tóm tắt ca trực", "#a78bfa", 0.35);

  // Khung camera giám sát trực tiếp phía dưới
  const roiX = 20;
  const roiY = 82;
  const roiW = 148;
  const roiH = 88;
  const personX = 56 + Math.sin(t * 1.2) * 50;
  const personY = 104;
  const insideRoi = personX + 12 > roiX && personX < roiX + roiW;

  ctx.fillStyle = insideRoi ? "rgba(244, 63, 94, 0.18)" : "rgba(244, 63, 94, 0.08)";
  ctx.strokeStyle = "#f43f5e";
  ctx.lineWidth = insideRoi ? 1.9 : 1.2;
  ctx.setLineDash([5, 4]);
  ctx.fillRect(roiX, roiY, roiW, roiH);
  ctx.strokeRect(roiX, roiY, roiW, roiH);
  ctx.setLineDash([]);
  ctx.fillStyle = "#fda4af";
  ctx.font = "700 9px monospace";
  ctx.fillText(insideRoi ? "🚨 ROI INTRUSION" : "ROI POLYGON", roiX + 8, roiY + 13);

  ctx.strokeStyle = insideRoi ? "#f43f5e" : "#38bdf8";
  ctx.lineWidth = 1.8;
  ctx.strokeRect(personX, personY, 24, 42);
  ctx.fillStyle = insideRoi ? "#fda4af" : "#7dd3fc";
  ctx.font = "700 8.8px monospace";
  ctx.fillText("#07 Pose · 28y", personX - 4, personY - 4);

  // Làn đường + Tripwire + Xe có đuôi ByteTrack
  const roadY = 182;
  ctx.fillStyle = "rgba(30, 41, 59, 0.72)";
  ctx.fillRect(16, roadY, W - 32, 46);
  const lineX = 356;
  ctx.save();
  ctx.shadowColor = "#34d399";
  ctx.shadowBlur = 10;
  ctx.strokeStyle = "#34d399";
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(lineX, roadY - 10);
  ctx.lineTo(lineX, roadY + 52);
  ctx.stroke();
  ctx.restore();

  const carX = ((t * 115) % (W + 70)) - 60;
  const carY = roadY + 10;
  const grad = ctx.createLinearGradient(carX - 56, carY + 12, carX, carY + 12);
  grad.addColorStop(0, "rgba(52, 211, 153, 0)");
  grad.addColorStop(1, "rgba(52, 211, 153, 0.8)");
  ctx.strokeStyle = grad;
  ctx.lineWidth = 2.8;
  ctx.beginPath();
  ctx.moveTo(carX - 56, carY + 12);
  ctx.lineTo(carX, carY + 12);
  ctx.stroke();

  ctx.strokeStyle = "#34d399";
  ctx.lineWidth = 1.8;
  ctx.strokeRect(carX, carY, 48, 24);
  ctx.fillStyle = "rgba(52, 211, 153, 0.16)";
  ctx.fillRect(carX, carY, 48, 24);
  ctx.fillStyle = "#6ee7b7";
  ctx.font = "700 9px monospace";
  ctx.fillText("#12 · 68 km/h", carX, carY - 4);

  drawCallLink(ctx, 176, 37, 192, 37, "", "#38bdf8", t * 0.9, false, 0);
  drawCallLink(ctx, 344, 37, 360, 37, "", "#a78bfa", t * 0.7, false, 0);
  drawTag(ctx, "TRIPWIRE · H.264", lineX, roadY - 18, "#34d399", true);
}

// ===== 13. AI CODE REVIEWER, SECURITY AUDITOR & MCP SERVER =====
function renderCodeReviewer(ctx: CanvasRenderingContext2D, W: number, _H: number, t: number) {
  const pulse = 0.5 + 0.5 * Math.sin(t * 4);
  const scanLine = Math.floor(t * 2.2) % 4;
  drawModuleCard(
    ctx,
    16,
    14,
    228,
    134,
    "T1–T2 · 0 AI",
    "Diff Parser & Static Scanner",
    "",
    "#38bdf8",
    activePos.value === 0 ? 0.8 : 0.2,
  );

  const lines = [
    { ln: "+12", code: 'API_KEY = "sk-live-98a7..."', bad: true },
    { ln: "+15", code: 'cur.execute(f"SELECT...{id}")', bad: true },
    { ln: "+18", code: "for u in users: db.query(u)", bad: false },
    { ln: "+21", code: "return render_safe(items)", bad: false },
  ];
  lines.forEach((row, i) => {
    const ry = 54 + i * 21;
    const isScan = scanLine === i;
    roundRect(ctx, 24, ry, 212, 17, 4);
    ctx.fillStyle = row.bad
      ? "rgba(244, 63, 94, 0.2)"
      : isScan
        ? "rgba(56, 189, 248, 0.16)"
        : "rgba(15, 23, 42, 0.65)";
    ctx.fill();
    if (isScan) {
      ctx.strokeStyle = row.bad ? "#f43f5e" : "#38bdf8";
      ctx.lineWidth = 1.1;
      ctx.stroke();
    }
    ctx.fillStyle = row.bad ? "#fda4af" : "#6ee7b7";
    ctx.font = "700 8.5px ui-monospace, monospace";
    ctx.fillText(row.ln, 29, ry + 11.5);
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "500 8.3px ui-monospace, monospace";
    ctx.fillText(row.code, 53, ry + 11.5);
  });

  // AST Callers box dưới bên trái
  drawModuleCard(
    ctx,
    16,
    158,
    228,
    82,
    "AST GRAPH",
    "Blast Radius (Callers)",
    "lookup_order() ← checkout_api()",
    "#34d399",
    activePos.value === 0 ? 0.7 : 0.15,
  );
  drawGlowDot(ctx, 42, 222, 3.8 + pulse * 1.1, "#38bdf8");
  drawGlowDot(ctx, 130, 222, 3.8, "#34d399");
  drawGlowDot(ctx, 214, 222, 3.8, "#a78bfa");
  drawCallLink(ctx, 48, 222, 124, 222, "AST", "#38bdf8", t * 0.8, false, 0);
  drawCallLink(ctx, 136, 222, 208, 222, "callers", "#34d399", t * 0.8 + 0.3, false, 0);

  // Cột phải trên: T3 Model Routing (Qwen2.5-Coder 32B soi code + Llama 3.3 70B tổng quan)
  drawModuleCard(
    ctx,
    278,
    14,
    W - 294,
    92,
    "T3 · MODEL ROUTING",
    "Qwen2.5-Coder 32B",
    "IDOR · Race · Zero-Nitpick",
    "#a78bfa",
    activePos.value === 1 ? 0.85 : 0.2,
  );
  drawTag(ctx, "+ Llama 3.3 70B Overview", 392, 86, "#a78bfa", true);

  // Cột phải dưới: T4 Grounding Verifier & Merge Gate
  drawModuleCard(
    ctx,
    278,
    122,
    W - 294,
    118,
    "T4 · VERIFIER",
    "Grounding & Merge Gate",
    "Khớp số dòng Diff · Lọc lỗi ảo",
    "#f43f5e",
    activePos.value === 1 ? 0.85 : 0.2,
  );

  const isFakePhase = Math.floor(t * 0.9) % 2 === 0;
  roundRect(ctx, 290, 178, 202, 23, 6);
  ctx.fillStyle = isFakePhase ? "rgba(245, 158, 11, 0.16)" : "rgba(244, 63, 94, 0.2)";
  ctx.fill();
  ctx.strokeStyle = isFakePhase ? "#f59e0b" : "#f43f5e";
  ctx.lineWidth = 1.2;
  ctx.stroke();
  ctx.fillStyle = isFakePhase ? "#fcd34d" : "#fda4af";
  ctx.font = "700 8.8px ui-monospace, monospace";
  ctx.fillText(
    isFakePhase ? "✕ DROP line 999 (Hallucination)" : "✓ VERIFIED → BLOCK (CLI exit 1)",
    298,
    193,
  );
  drawTag(ctx, "WEB · CLI · MCP SERVER", 392, 222, "#34d399", true);

  // Luồng kết nối giữa các tầng
  drawCallLink(ctx, 244, 62, 278, 62, "Diff", "#38bdf8", t * 0.85, false, 0);
  drawCallLink(ctx, 244, 186, 278, 172, "0-AI", "#34d399", t * 0.75 + 0.2, false, 0);
  drawCallLink(ctx, 392, 106, 392, 122, "JSON", "#a78bfa", t * 0.95, false, 0);
}

// 14. Mây Research — Mini Anthropic Orchestrator–Worker (Effort Scaling + HITL -> SA-1..SA-k 8B Compress -> Synthesizer 70B <-> Citation 0 AI)
function renderMultiAgentCrew(ctx: CanvasRenderingContext2D, W: number, _H: number, t: number) {
  const revisePhase = Math.floor(t * 0.75) % 2 === 1;

  // Cột trái: Lead Orchestrator (70B) + Cổng duyệt HITL
  drawModuleCard(
    ctx,
    12,
    46,
    144,
    102,
    "LEAD · 70B",
    "Lead Orchestrator",
    "Effort Scaling · HITL",
    "#38bdf8",
    activePos.value === 0 ? 0.88 : 0.24,
  );
  drawTag(ctx, "DUYỆT KẾ HOẠCH (HITL)", 84, 172, "#f59e0b", true);

  // Cột giữa: 2–5 Subagent động chạy song song (Worker 8B) + Nén ngữ cảnh
  drawModuleCard(
    ctx,
    182,
    12,
    162,
    62,
    "SA-1 · 8B",
    "Subagent 1 (Cô lập)",
    "Web + Nén ngữ cảnh",
    "#818cf8",
    activePos.value === 0 ? 0.85 : 0.24,
  );
  drawModuleCard(
    ctx,
    182,
    82,
    162,
    62,
    "SA-2..k · 8B",
    "Subagent 2..5 //",
    "Deep Fetch (SSRF)",
    "#a78bfa",
    activePos.value === 0 ? 0.85 : 0.24,
  );
  drawModuleCard(
    ctx,
    182,
    152,
    162,
    56,
    "GAP · +1",
    "SA-FOLLOWUP",
    "Bù lỗ hổng nguồn",
    "#f59e0b",
    activePos.value === 1 ? 0.8 : 0.22,
  );
  drawTag(ctx, "CONTEXT COMPRESSION -80%", 263, 226, "#34d399", true);

  // Cột phải: Lead Synthesizer (70B) & Citation Verifier (0 AI)
  drawModuleCard(
    ctx,
    370,
    16,
    W - 384,
    84,
    "SYNTH · 70B",
    "Lead Synthesizer",
    "Tổng hợp bản nén [S#]",
    "#34d399",
    activePos.value === 1 ? 0.88 : 0.24,
  );
  drawModuleCard(
    ctx,
    370,
    120,
    W - 384,
    92,
    "CITE · 0 AI",
    "Citation Verifier",
    revisePhase ? "↺ REVISE → T-FIX V2" : "✓ APPROVE (100/100)",
    revisePhase ? "#f59e0b" : "#34d399",
    activePos.value === 1 ? 0.92 : 0.25,
  );

  // Dây nối động
  drawCallLink(ctx, 156, 82, 182, 42, "SA-1", "#38bdf8", t * 0.9, false, 0);
  drawCallLink(ctx, 156, 112, 182, 112, "SA-k", "#818cf8", t * 0.9 + 0.2, false, 0);
  drawCallLink(ctx, 344, 44, 370, 52, "Nén", "#34d399", t * 0.85, false, 0);
  drawCallLink(ctx, 344, 112, 370, 72, "Nén", "#a78bfa", t * 0.85 + 0.15, false, 0);
  drawCallLink(ctx, 430, 100, 430, 120, "V1", "#34d399", t * 0.9, false, 0);
  if (revisePhase) {
    drawCallLink(ctx, 464, 120, 464, 100, "T-FIX", "#f59e0b", t * 1.1, false, 0);
  }
}

function renderBrowserAgent(
  ctx: CanvasRenderingContext2D,
  W: number,
  _H: number,
  t: number,
) {
  const hitlPhase = Math.sin(t * 1.2) > 0.15;

  // Cột trái: Trình duyệt Chrome / Cốc Cốc thật + Set-of-Mark [1..N]
  drawModuleCard(
    ctx,
    12,
    18,
    162,
    132,
    "CHROME · CỐC CỐC",
    "Browser Sandbox",
    "Set-of-Mark [1..N] PNG",
    "#38bdf8",
    activePos.value === 0 ? 0.9 : 0.28,
  );
  // 3 nhãn số Set-of-Mark [1] [2] [3] mô phỏng ngay trong hộp trình duyệt
  drawTag(ctx, "[1] Lọc", 48, 122, "#facc15", true);
  drawTag(ctx, "[2] Giỏ", 96, 122, "#facc15", true);
  drawTag(ctx, "[9] Pay", 142, 122, hitlPhase ? "#f43f5e" : "#facc15", true);
  drawTag(ctx, "URL / SSRF FIREWALL", 93, 174, "#34d399", true);

  // Cột giữa: Multi-Provider Planner & CAPTCHA/Loop Guard
  drawModuleCard(
    ctx,
    194,
    20,
    144,
    82,
    "PLANNER · AI",
    "Action Planner",
    "Gemini/Groq/Heuristic",
    "#a78bfa",
    activePos.value === 1 ? 0.86 : 0.25,
  );
  drawModuleCard(
    ctx,
    194,
    118,
    144,
    74,
    "GUARD · 0 AI",
    "Safety Guard",
    "CAPTCHA · Loop Stop",
    "#f59e0b",
    activePos.value === 0 ? 0.78 : 0.26,
  );

  // Cột phải: Cổng duyệt HITL khoanh đỏ & Step Replay Studio
  drawModuleCard(
    ctx,
    358,
    20,
    W - 370,
    88,
    hitlPhase ? "PAUSE · HITL" : "APPROVED · OK",
    "Cổng duyệt HITL",
    hitlPhase ? "Khoanh đỏ chờ Duyệt" : "✓ Thực thi & Biên lai",
    hitlPhase ? "#f43f5e" : "#34d399",
    activePos.value === 1 ? 0.94 : 0.3,
  );
  drawModuleCard(
    ctx,
    358,
    124,
    W - 370,
    68,
    "SSE · SQLITE",
    "Studio Replay",
    "Live View · JSON/CSV",
    "#38bdf8",
    activePos.value === 1 ? 0.8 : 0.24,
  );

  drawCallLink(ctx, 174, 58, 194, 58, "DOM", "#38bdf8", t * 0.9, false, 0);
  drawCallLink(ctx, 338, 60, 358, 60, "Act", "#a78bfa", t * 0.95, false, 0);
  drawCallLink(ctx, 430, 108, 430, 124, "SSE", "#34d399", t * 0.85, false, 0);
  drawCallLink(ctx, 194, 154, 174, 134, "Stop", "#f59e0b", t * 0.8, false, 0);
}

function drawFrame(ts: number) {
  if (!lastTs) lastTs = ts;
  const dt = Math.min(0.05, (ts - lastTs) / 1000);
  lastTs = ts;
  if (props.playing) elapsed += dt;

  const canvas = canvasRef.value;
  if (canvas) {
    const ctx = canvas.getContext("2d");
    if (ctx) {
      const W = 520;
      const H = 278;
      ctx.clearRect(0, 0, W, H);

      ctx.fillStyle = "#080d1a";
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = "rgba(148, 163, 184, 0.11)";
      for (let gx = 16; gx < W; gx += 24) {
        for (let gy = 16; gy < H - 24; gy += 24) {
          ctx.fillRect(gx, gy, 1.3, 1.3);
        }
      }

      // Khung mờ vùng hotspot khi hover
      hotspots.value.forEach((h) => {
        const isHov = h.id === hoveredId.value;
        if (isHov) {
          const rx = (h.x - h.w / 2) * W;
          const ry = (h.y - h.h / 2) * (H - 22);
          const rw = h.w * W;
          const rh = h.h * (H - 22);
          roundRect(ctx, rx, ry, rw, rh, 12);
          ctx.fillStyle = "rgba(56, 189, 248, 0.06)";
          ctx.fill();
          ctx.strokeStyle = h.color;
          ctx.lineWidth = 1.4;
          ctx.setLineDash([5, 5]);
          ctx.stroke();
          ctx.setLineDash([]);
        }
      });

      const id = props.projectId;
      if (id === "01-customer-support-chatbot") renderChatbot(ctx, W, H, elapsed);
      else if (id === "02-document-rag") renderRag(ctx, W, H, elapsed);
      else if (id === "03-document-extraction") renderOcr(ctx, W, H, elapsed);
      else if (id === "04-image-classification-moderation") renderModeration(ctx, W, H, elapsed);
      else if (id === "05-semantic-search") renderSemanticSearch(ctx, W, H, elapsed);
      else if (id === "06-recommendation-system") renderRecsys(ctx, W, H, elapsed);
      else if (id === "07-call-processing") renderCallQa(ctx, W, H, elapsed);
      else if (id === "08-csv-reporting") renderCsvGo(ctx, W, H, elapsed);
      else if (id === "09-prediction-anomaly") renderTimeSeries(ctx, W, H, elapsed);
      else if (id === "10-task-agent") renderTaskAgent(ctx, W, H, elapsed);
      else if (id === "11-voice-agent") renderVoiceAgent(ctx, W, H, elapsed);
      else if (id === "13-code-reviewer") renderCodeReviewer(ctx, W, H, elapsed);
      else if (id === "14-multi-agent-research") renderMultiAgentCrew(ctx, W, H, elapsed);
      else if (id === "15-browser-agent") renderBrowserAgent(ctx, W, H, elapsed);
      else renderVideoVision(ctx, W, H, elapsed);

      // Thanh HUD đáy Canvas
      const hudText = PROJECT_RUNTIME_SPECS[id]?.hudTag;
      if (hudText) {
        ctx.fillStyle = "rgba(6, 10, 22, 0.9)";
        ctx.fillRect(0, H - 22, W, 22);
        ctx.strokeStyle = "rgba(56, 189, 248, 0.22)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(0, H - 22);
        ctx.lineTo(W, H - 22);
        ctx.stroke();
        ctx.fillStyle = "#7dd3fc";
        ctx.font = "600 9.6px ui-monospace, SFMono-Regular, Menlo, monospace";
        ctx.textAlign = "center";
        ctx.fillText(hudText, W / 2, H - 8);
        ctx.textAlign = "left";
      }
    }
  }

  rafId = requestAnimationFrame(drawFrame);
}

onMounted(() => {
  if (typeof requestAnimationFrame === "function") {
    rafId = requestAnimationFrame(drawFrame);
  }
});

onBeforeUnmount(() => {
  if (typeof cancelAnimationFrame === "function") {
    cancelAnimationFrame(rafId);
  }
});
</script>

<template>
  <div class="lfs-wrap">
    <canvas
      ref="canvasRef"
      width="520"
      height="278"
      class="lfs-canvas"
      :class="{ interactive: !!hoveredId }"
      @mousemove="onMouseMove"
      @mouseleave="onMouseLeave"
      @click="onClickCanvas"
      @dblclick="onDblClickCanvas"
    ></canvas>
  </div>
</template>

<style scoped>
.lfs-wrap {
  display: block;
}

.lfs-canvas {
  width: 100%;
  height: auto;
  display: block;
  border-radius: 13px;
  border: 1px solid #1e2c4a;
  background: #080d1a;
  transition: border-color 0.2s;
}

.lfs-canvas.interactive {
  cursor: pointer;
  border-color: #38bdf8;
}
</style>
