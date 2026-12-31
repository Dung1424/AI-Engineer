<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";

interface LiveFaceItem {
  track_id: number;
  bbox: [number, number, number, number];
  confidence: number;
  age: number;
  age_group: string;
  samples_count: number;
  gender: string;
  gender_vi: string;
  emotion: string;
  emotion_vi: string;
  emotion_conf: number;
  sentiment: "positive" | "neutral" | "negative";
  emotion_probs: Record<string, number>;
}

interface LiveSummary {
  faces_count: number;
  avg_age: number;
  sentiment_breakdown: { positive: number; neutral: number; negative: number };
  gender_breakdown: { male: number; female: number };
}

const EMOTION_ROWS: { key: string; label: string; tone: "pos" | "neu" | "neg" }[] = [
  { key: "happiness", label: "Vui vẻ", tone: "pos" },
  { key: "neutral", label: "Trung tính", tone: "neu" },
  { key: "surprise", label: "Ngạc nhiên", tone: "pos" },
  { key: "sadness", label: "Buồn", tone: "neg" },
  { key: "anger", label: "Tức giận", tone: "neg" },
  { key: "fear", label: "Lo lắng", tone: "neg" },
  { key: "disgust", label: "Khó chịu", tone: "neg" },
  { key: "contempt", label: "Khó chịu (nhẹ)", tone: "neg" },
];

const videoRef = ref<HTMLVideoElement | null>(null);
const overlayRef = ref<HTMLCanvasElement | null>(null);

const isRunning = ref(false);
const connecting = ref(false);
const mirror = ref(true);
const confidence = ref(0.5);
const errorText = ref("");
const statusText = ref("Sẵn sàng bật Webcam MacBook / USB để đo cảm xúc & tuổi trực tiếp.");

const devices = ref<MediaDeviceInfo[]>([]);
const selectedDeviceId = ref("");

const faces = ref<LiveFaceItem[]>([]);
const summary = ref<LiveSummary>({
  faces_count: 0,
  avg_age: 0,
  sentiment_breakdown: { positive: 0, neutral: 0, negative: 0 },
  gender_breakdown: { male: 0, female: 0 },
});
const inferenceMs = ref(0);
const measuredFps = ref(0);

let mediaStream: MediaStream | null = null;
let socket: WebSocket | null = null;
let captureCanvas: HTMLCanvasElement | null = null;
let loopTimer: ReturnType<typeof setTimeout> | null = null;
let inFlight = false;
let lastResultAt = 0;

const primaryFace = computed<LiveFaceItem | null>(() => faces.value[0] ?? null);

function sentimentColor(sentiment: string): string {
  if (sentiment === "positive") return "#22c55e";
  if (sentiment === "negative") return "#f97316";
  return "#38bdf8";
}

function sentimentLabel(sentiment: string): string {
  if (sentiment === "positive") return "Tích cực";
  if (sentiment === "negative") return "Tiêu cực";
  return "Trung tính";
}

async function refreshDevices() {
  if (!navigator.mediaDevices?.enumerateDevices) return;
  try {
    const list = await navigator.mediaDevices.enumerateDevices();
    devices.value = list.filter((d) => d.kind === "videoinput");
    if (!selectedDeviceId.value && devices.value.length > 0) {
      selectedDeviceId.value = devices.value[0].deviceId;
    }
  } catch {
    // Bỏ qua nếu trình duyệt chưa cấp quyền camera
  }
}

function buildWsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/api/live/face-ws`;
}

function clearOverlay() {
  const canvas = overlayRef.value;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
}

function drawOverlay() {
  const video = videoRef.value;
  const canvas = overlayRef.value;
  if (!video || !canvas) return;

  const rect = video.getBoundingClientRect();
  const cw = Math.max(1, Math.round(rect.width));
  const ch = Math.max(1, Math.round(rect.height));
  if (canvas.width !== cw || canvas.height !== ch) {
    canvas.width = cw;
    canvas.height = ch;
  }

  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.clearRect(0, 0, cw, ch);

  if (!isRunning.value || faces.value.length === 0) return;

  // Khớp chính xác vùng video bên trong khung object-fit: contain
  const vw = video.videoWidth || 640;
  const vh = video.videoHeight || 360;
  const scale = Math.min(cw / vw, ch / vh);
  const drawW = vw * scale;
  const drawH = vh * scale;
  const offsetX = (cw - drawW) / 2;
  const offsetY = (ch - drawH) / 2;

  for (const f of faces.value) {
    const [nx1, ny1, nx2, ny2] = f.bbox;
    // Khi bật lật gương (mirror), tọa độ ngang x hiển thị đảo ngược 1 - x để khớp khuôn mặt trên màn hình
    const rx1 = mirror.value ? 1 - nx2 : nx1;
    const rx2 = mirror.value ? 1 - nx1 : nx2;

    const x = offsetX + rx1 * drawW;
    const y = offsetY + ny1 * drawH;
    const bw = Math.max(24, (rx2 - rx1) * drawW);
    const bh = Math.max(24, (ny2 - ny1) * drawH);
    const color = sentimentColor(f.sentiment);

    // Khung bo góc nổi bật quanh khuôn mặt
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    const r = 10;
    ctx.roundRect(x, y, bw, bh, r);
    ctx.stroke();

    // Nhãn tiếng Việt đọc xuôi trái -> phải (không bao giờ bị ngược chữ khi lật gương)
    const ageTxt = f.age > 0 ? `~${Math.round(f.age)} tuổi` : "…";
    const pct = Math.round(f.emotion_conf * 100);
    const label = `#${f.track_id} · ${f.gender_vi} · ${ageTxt} · ${f.emotion_vi} ${pct}%`;

    ctx.font = "600 13px system-ui, -apple-system, sans-serif";
    const metrics = ctx.measureText(label);
    const padX = 9;
    const pillH = 26;
    const pillW = metrics.width + padX * 2;
    const pillX = Math.max(6, Math.min(cw - pillW - 6, x));
    const pillY = y >= pillH + 8 ? y - pillH - 6 : y + bh + 6;

    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(pillX, pillY, pillW, pillH, 6);
    ctx.fill();

    ctx.fillStyle = f.sentiment === "negative" ? "#ffffff" : "#0b1120";
    ctx.fillText(label, pillX + padX, pillY + 17);
    ctx.restore();
  }
}

function scheduleNextFrame(delayMs = 130) {
  if (!isRunning.value) return;
  if (loopTimer) clearTimeout(loopTimer);
  loopTimer = setTimeout(() => {
    captureAndSendFrame();
  }, delayMs);
}

function captureAndSendFrame() {
  if (!isRunning.value || !socket || socket.readyState !== WebSocket.OPEN) return;
  if (inFlight) {
    scheduleNextFrame(60);
    return;
  }
  const video = videoRef.value;
  if (!video || video.readyState < 2 || video.videoWidth === 0) {
    scheduleNextFrame(120);
    return;
  }

  const targetW = Math.min(640, video.videoWidth);
  const targetH = Math.max(120, Math.round((video.videoHeight * targetW) / video.videoWidth));
  if (!captureCanvas) {
    captureCanvas = document.createElement("canvas");
  }
  if (captureCanvas.width !== targetW || captureCanvas.height !== targetH) {
    captureCanvas.width = targetW;
    captureCanvas.height = targetH;
  }

  const ctx = captureCanvas.getContext("2d");
  if (!ctx) return;
  ctx.drawImage(video, 0, 0, targetW, targetH);

  inFlight = true;
  captureCanvas.toBlob(
    (blob) => {
      if (!blob || !isRunning.value || !socket || socket.readyState !== WebSocket.OPEN) {
        inFlight = false;
        return;
      }
      socket.send(blob);
    },
    "image/jpeg",
    0.78,
  );
}

async function startWebcam() {
  if (isRunning.value || connecting.value) return;
  errorText.value = "";
  connecting.value = true;
  statusText.value = "Đang xin quyền truy cập Webcam và kết nối động cơ ONNX…";

  if (!navigator.mediaDevices?.getUserMedia) {
    connecting.value = false;
    errorText.value = "Trình duyệt hiện tại không hỗ trợ truy cập Webcam (getUserMedia).";
    return;
  }

  try {
    const constraints: MediaStreamConstraints = {
      audio: false,
      video: selectedDeviceId.value
        ? { deviceId: { ideal: selectedDeviceId.value }, width: { ideal: 1280 }, height: { ideal: 720 } }
        : { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
    };
    mediaStream = await new Promise<MediaStream>((resolve, reject) => {
      const timer = window.setTimeout(
        () => reject(new Error("Hết thời gian chờ quyền truy cập Webcam (8s).")),
        8000,
      );
      navigator.mediaDevices.getUserMedia(constraints).then(
        (s) => {
          window.clearTimeout(timer);
          resolve(s);
        },
        (e) => {
          window.clearTimeout(timer);
          reject(e);
        },
      );
    });
    await refreshDevices();

    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream;
      await videoRef.value.play();
    }

    const ws = new WebSocket(buildWsUrl());
    socket = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ type: "config", confidence: confidence.value }));
    };

    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(String(ev.data));
        if (msg.type === "ready") {
          connecting.value = false;
          isRunning.value = true;
          statusText.value = "Đang đo trực tiếp 100% cục bộ trong RAM (không lưu ảnh/video).";
          inFlight = false;
          scheduleNextFrame(50);
          return;
        }
        if (msg.type === "reset_ok") {
          faces.value = [];
          clearOverlay();
          return;
        }
        if (msg.type === "error") {
          inFlight = false;
          errorText.value = msg.message || "Lỗi suy luận khuôn mặt trực tiếp.";
          return;
        }
        if (msg.type === "result") {
          inFlight = false;
          const now = performance.now();
          if (lastResultAt > 0) {
            const dt = now - lastResultAt;
            if (dt > 0) {
              const instFps = 1000 / dt;
              measuredFps.value =
                measuredFps.value > 0
                  ? Number((0.7 * measuredFps.value + 0.3 * instFps).toFixed(1))
                  : Number(instFps.toFixed(1));
            }
          }
          lastResultAt = now;
          inferenceMs.value = Number(msg.inference_ms ?? 0);
          faces.value = Array.isArray(msg.faces) ? msg.faces : [];
          if (msg.summary) {
            summary.value = msg.summary;
          }
          drawOverlay();
          // Giữ nhịp nhẹ ~6-8 FPS, không dồn hàng đợi
          const wait = Math.max(40, 145 - inferenceMs.value);
          scheduleNextFrame(wait);
        }
      } catch {
        inFlight = false;
      }
    };

    ws.onerror = () => {
      connecting.value = false;
      errorText.value = "Không kết nối được WebSocket /api/live/face-ws. Kiểm tra máy chủ FastAPI (cổng 8022).";
      stopWebcam();
    };

    ws.onclose = () => {
      if (isRunning.value) {
        stopWebcam();
      }
    };
  } catch (err) {
    connecting.value = false;
    const msg = err instanceof Error ? err.message : String(err);
    if (msg.toLowerCase().includes("denied") || msg.toLowerCase().includes("permission")) {
      errorText.value =
        "Trình duyệt đã bị chặn quyền Webcam. Hãy cấp quyền Camera trên thanh địa chỉ rồi bấm Bật Webcam lại.";
    } else {
      errorText.value = `Không mở được Webcam: ${msg}`;
    }
    stopWebcam();
  }
}

function stopWebcam() {
  isRunning.value = false;
  connecting.value = false;
  inFlight = false;
  lastResultAt = 0;
  measuredFps.value = 0;
  if (loopTimer) {
    clearTimeout(loopTimer);
    loopTimer = null;
  }
  if (socket) {
    try {
      socket.close();
    } catch {
      // ignore
    }
    socket = null;
  }
  if (mediaStream) {
    for (const track of mediaStream.getTracks()) {
      track.stop();
    }
    mediaStream = null;
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null;
  }
  faces.value = [];
  summary.value = {
    faces_count: 0,
    avg_age: 0,
    sentiment_breakdown: { positive: 0, neutral: 0, negative: 0 },
    gender_breakdown: { male: 0, female: 0 },
  };
  clearOverlay();
  statusText.value = "Đã tắt Webcam và giải phóng toàn bộ bộ nhớ khung hình.";
}

function resetSmoothing() {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ type: "reset" }));
  }
}

watch(confidence, (val) => {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ type: "config", confidence: val }));
  }
});

watch(mirror, () => {
  drawOverlay();
});

watch(selectedDeviceId, async (nextId, prevId) => {
  if (isRunning.value && nextId && prevId && nextId !== prevId) {
    stopWebcam();
    await startWebcam();
  }
});

onMounted(() => {
  void refreshDevices();
});

onBeforeUnmount(() => {
  stopWebcam();
});
</script>

<template>
  <div class="webcam-wrap">
    <div class="webcam-toolbar">
      <div class="webcam-title-group">
        <h3>Webcam trực tiếp · Đo Cảm xúc &amp; Tuổi (ONNX cục bộ)</h3>
        <span class="privacy-badge">100% RAM cục bộ · Không lưu ảnh</span>
      </div>

      <div class="webcam-actions">
        <select
          v-if="devices.length > 1"
          v-model="selectedDeviceId"
          class="webcam-select"
          aria-label="Chọn thiết bị Camera"
        >
          <option v-for="(dev, idx) in devices" :key="dev.deviceId" :value="dev.deviceId">
            {{ dev.label || `Camera #${idx + 1}` }}
          </option>
        </select>

        <label class="toggle-check">
          <input v-model="mirror" type="checkbox" />
          <span>Lật gương</span>
        </label>

        <button
          v-if="isRunning"
          type="button"
          class="btn-ghost"
          @click="resetSmoothing"
        >
          Đo lại tuổi
        </button>

        <button
          v-if="!isRunning"
          type="button"
          class="btn-primary"
          :disabled="connecting"
          @click="startWebcam"
        >
          {{ connecting ? "Đang bật Webcam…" : "Bật Webcam trực tiếp" }}
        </button>
        <button
          v-else
          type="button"
          class="btn-danger"
          @click="stopWebcam"
        >
          Tắt Webcam
        </button>
      </div>
    </div>

    <div v-if="errorText" class="alert error">{{ errorText }}</div>

    <div class="webcam-stage">
      <video
        ref="videoRef"
        autoplay
        playsinline
        muted
        class="webcam-video"
        :class="{ mirrored: mirror }"
      />
      <canvas ref="overlayRef" class="webcam-overlay" />

      <div v-if="!isRunning" class="webcam-placeholder">
        <div class="webcam-placeholder-inner">
          <strong>Đo trực tiếp cảm xúc, độ tuổi &amp; giới tính bằng Camera máy tính</strong>
          <p>
            Hỗ trợ nhiều người đứng cùng lúc trước camera. Thử cười, nhướn mày ngạc nhiên hoặc cau mày
            để xem khung màu và 8 thanh cảm xúc phản hồi theo thời gian thực.
          </p>
          <button type="button" class="btn-primary" :disabled="connecting" @click="startWebcam">
            {{ connecting ? "Đang khởi động…" : "Bật Webcam ngay" }}
          </button>
        </div>
      </div>

      <div v-if="isRunning" class="webcam-live-pill">
        <span class="live-dot" />
        LIVE · {{ inferenceMs.toFixed(0) }}ms · {{ measuredFps.toFixed(1) }} FPS · {{ summary.faces_count }} khuôn mặt
      </div>
    </div>

    <p class="webcam-status-note">{{ statusText }}</p>

    <!-- Thẻ KPI nhanh trực tiếp -->
    <div class="kpi-grid webcam-kpis">
      <div class="kpi-card tone-face">
        <span>Khuôn mặt trong khung</span>
        <strong>{{ summary.faces_count }}</strong>
      </div>
      <div class="kpi-card tone-in">
        <span>Tuổi ước lượng TB</span>
        <strong>
          {{ summary.avg_age > 0 ? `~${Math.round(summary.avg_age)}` : "—" }}
          <small v-if="summary.avg_age > 0" class="kpi-unit">tuổi</small>
        </strong>
      </div>
      <div class="kpi-card tone-out">
        <span>Cảm xúc chính</span>
        <strong>{{ primaryFace ? primaryFace.emotion_vi : "—" }}</strong>
      </div>
      <div class="kpi-card">
        <span>Giới tính (Nam / Nữ)</span>
        <strong>{{ summary.gender_breakdown.male }} / {{ summary.gender_breakdown.female }}</strong>
      </div>
    </div>

    <!-- Chi tiết từng khuôn mặt & biểu đồ 8 cảm xúc real-time -->
    <div v-if="faces.length > 0" class="live-faces-grid">
      <div v-for="face in faces" :key="face.track_id" class="card-block live-face-card">
        <div class="live-face-head">
          <div class="live-face-identity">
            <span class="face-id-badge" :class="`sent-${face.sentiment}`">#{{ face.track_id }}</span>
            <div>
              <strong>
                {{ face.gender_vi }} · ~{{ Math.round(face.age) }} tuổi
                <small class="muted-age">({{ face.age_group }})</small>
              </strong>
              <div class="live-face-sub">
                Cảm xúc hiện tại: <strong>{{ face.emotion_vi }}</strong> ({{ Math.round(face.emotion_conf * 100) }}%) ·
                {{ sentimentLabel(face.sentiment) }} · làm mượt {{ face.samples_count }}/24 mẫu
              </div>
            </div>
          </div>
        </div>

        <div class="emo-bars">
          <div v-for="row in EMOTION_ROWS" :key="row.key" class="emo-bar-row">
            <span class="emo-bar-label">{{ row.label }}</span>
            <div class="emo-bar-track">
              <div
                class="emo-bar-fill"
                :class="`tone-${row.tone}`"
                :style="{ width: `${Math.round((face.emotion_probs[row.key] ?? 0) * 100)}%` }"
              />
            </div>
            <span class="emo-bar-pct">
              {{ Math.round((face.emotion_probs[row.key] ?? 0) * 100) }}%
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
