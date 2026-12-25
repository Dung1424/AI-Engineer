<script setup lang="ts">
import { computed, ref, watch } from "vue";

export type MathLabMode =
  | "linear-log"
  | "vector-cosine"
  | "matrix-batch"
  | "bayes-rare"
  | "derivative-chain"
  | "gd-softmax";

const props = defineProps<{
  path: string;
}>();

const LAB_OPTIONS: { id: MathLabMode; label: string; tag: string }[] = [
  { id: "linear-log", label: "Hàm số & Log", tag: "Phần 01" },
  { id: "vector-cosine", label: "Vector & Cosine", tag: "Phần 02" },
  { id: "matrix-batch", label: "Nhân Ma trận", tag: "Phần 02" },
  { id: "bayes-rare", label: "Bẫy Bayes", tag: "Phần 03–04" },
  { id: "derivative-chain", label: "Đạo hàm & Chain Rule", tag: "Phần 05" },
  { id: "gd-softmax", label: "Gradient & Softmax", tag: "Phần 06" },
];

function inferMode(path: string): MathLabMode | null {
  if (!path.startsWith("02-math-for-ai/")) return null;
  if (path === "02-math-for-ai/README.md") return "vector-cosine";
  if (path.includes("01-algebra-and-functions/")) {
    if (
      path.endsWith("README.md") ||
      path.includes("04-functions") ||
      path.includes("05-powers") ||
      path.includes("03-solving")
    ) {
      return "linear-log";
    }
    return null;
  }
  if (path.includes("02-linear-algebra/")) {
    if (
      path.includes("05-matrices") ||
      path.includes("06-systems") ||
      path.includes("07-linear-transformations")
    ) {
      return "matrix-batch";
    }
    return "vector-cosine";
  }
  if (path.includes("03-statistics/") || path.includes("04-probability/")) {
    if (
      path.endsWith("README.md") ||
      path.includes("02-conditional") ||
      path.includes("03-bayes") ||
      path.includes("05-standardization") ||
      path.includes("02-variance") ||
      path.includes("05-random-variables")
    ) {
      return "bayes-rare";
    }
    return null;
  }
  if (path.includes("05-calculus/")) return "derivative-chain";
  if (path.includes("06-optimization-and-ml/")) return "gd-softmax";
  return null;
}

const inferred = computed(() => inferMode(props.path));
const activeMode = ref<MathLabMode>(inferred.value ?? "vector-cosine");
const showAllTabs = computed(
  () => props.path === "02-math-for-ai/README.md" || props.path.endsWith("/README.md"),
);

watch(
  () => props.path,
  () => {
    const next = inferMode(props.path);
    if (next) activeMode.value = next;
  },
);

/* ===== 1. Linear & Log Loss ===== */
const linW = ref(2.0);
const linB = ref(1.0);
const linX = ref(2.5);
const logP = ref(0.8);

const linY = computed(() => Number((linW.value * linX.value + linB.value).toFixed(2)));
const negLogP = computed(() => Number((-Math.log(Math.max(0.01, logP.value))).toFixed(3)));

const logCurvePath = computed(() => {
  const pts: string[] = [];
  for (let i = 1; i <= 98; i++) {
    const p = i / 100;
    const loss = Math.min(4.6, -Math.log(p));
    const sx = 28 + p * 230;
    const sy = 148 - (loss / 4.6) * 124;
    pts.push(`${i === 1 ? "M" : "L"}${sx.toFixed(1)},${sy.toFixed(1)}`);
  }
  return pts.join(" ");
});

const logDotPos = computed(() => {
  const p = Math.max(0.01, Math.min(0.99, logP.value));
  const loss = Math.min(4.6, -Math.log(p));
  return {
    x: 28 + p * 230,
    y: 148 - (loss / 4.6) * 124,
  };
});

/* ===== 2. Vector, Dot Product & Cosine ===== */
const ax = ref(3);
const ay = ref(1);
const bx = ref(2);
const by = ref(2);

const dotVal = computed(() => Number((ax.value * bx.value + ay.value * by.value).toFixed(2)));
const normA = computed(() => Math.hypot(ax.value, ay.value));
const normB = computed(() => Math.hypot(bx.value, by.value));
const cosineVal = computed(() => {
  const denom = normA.value * normB.value;
  if (denom < 1e-6) return 0;
  return Math.max(-1, Math.min(1, dotVal.value / denom));
});
const angleDeg = computed(() =>
  Number(((Math.acos(cosineVal.value) * 180) / Math.PI).toFixed(1)),
);

function setVectorPreset(x1: number, y1: number, x2: number, y2: number) {
  ax.value = x1;
  ay.value = y1;
  bx.value = x2;
  by.value = y2;
}

const vecToSvg = (vx: number, vy: number) => ({
  x: 140 + vx * 24,
  y: 110 - vy * 20,
});

/* ===== 3. Matrix Multiplication Interactive ===== */
const matX = [
  [1, 0, 2],
  [3, 1, 0],
  [2, 2, 1],
];
const matW = [
  [2, 1],
  [1, 3],
  [0, 2],
];
const matRow = ref(0);
const matCol = ref(0);

const matC = computed(() =>
  matX.map((row) =>
    [0, 1].map((j) => row.reduce((sum, val, k) => sum + val * matW[k][j], 0)),
  ),
);

const matTerms = computed(() =>
  matX[matRow.value].map((xv, k) => ({
    xv,
    wv: matW[k][matCol.value],
    prod: xv * matW[k][matCol.value],
  })),
);

/* ===== 4. Bayes Rare-Event Paradox ===== */
const bayesPriorPct = ref(1.0);
const bayesRecallPct = ref(90);
const bayesFprPct = ref(10);

const bayesStats = computed(() => {
  const total = 1000;
  const positives = Math.max(1, Math.round((total * bayesPriorPct.value) / 100));
  const negatives = total - positives;
  const tp = Math.round((positives * bayesRecallPct.value) / 100);
  const fn = positives - tp;
  const fp = Math.round((negatives * bayesFprPct.value) / 100);
  const tn = negatives - fp;
  const alerts = tp + fp;
  const posterior = alerts > 0 ? (tp / alerts) * 100 : 0;
  return { total, positives, negatives, tp, fn, fp, tn, alerts, posterior };
});

const bayesGridDots = computed(() => {
  // 100 ô đại diện trực quan cho 1.000 mẫu (mỗi ô = 10 mẫu)
  const s = bayesStats.value;
  const tpCells = s.tp > 0 ? Math.max(1, Math.round(s.tp / 10)) : 0;
  const fpCells = Math.min(100 - tpCells, Math.round(s.fp / 10));
  const fnCells = Math.min(100 - tpCells - fpCells, Math.round(s.fn / 10));
  const cells: ("tp" | "fp" | "fn" | "tn")[] = [];
  for (let i = 0; i < tpCells; i++) cells.push("tp");
  for (let i = 0; i < fpCells; i++) cells.push("fp");
  for (let i = 0; i < fnCells; i++) cells.push("fn");
  while (cells.length < 100) cells.push("tn");
  return cells;
});

/* ===== 5. Derivative & Chain Rule ===== */
const derivX = ref(1.0);
// f(x) = (2x - 1)^2  -> h = 2x - 1, f = h^2, dh/dx = 2, df/dh = 2h, df/dx = 4(2x - 1)
const chainH = computed(() => Number((2 * derivX.value - 1).toFixed(2)));
const chainF = computed(() => Number((chainH.value * chainH.value).toFixed(2)));
const chainDfDh = computed(() => Number((2 * chainH.value).toFixed(2)));
const chainDfDx = computed(() => Number((2 * chainDfDh.value).toFixed(2)));

const derivCurvePath = computed(() => {
  const pts: string[] = [];
  for (let i = 0; i <= 60; i++) {
    const x = -1.2 + (i / 60) * 3.4; // -1.2 .. 2.2
    const h = 2 * x - 1;
    const y = Math.min(12, h * h);
    const sx = 24 + ((x + 1.2) / 3.4) * 240;
    const sy = 152 - (y / 12) * 130;
    pts.push(`${i === 0 ? "M" : "L"}${sx.toFixed(1)},${sy.toFixed(1)}`);
  }
  return pts.join(" ");
});

const derivTangent = computed(() => {
  const x = derivX.value;
  const y = chainF.value;
  const slope = chainDfDx.value;
  const toX = (v: number) => 24 + ((v + 1.2) / 3.4) * 240;
  const toY = (v: number) => 152 - (Math.max(-1, Math.min(12, v)) / 12) * 130;
  const dx = 0.55;
  return {
    cx: toX(x),
    cy: toY(y),
    x1: toX(x - dx),
    y1: toY(y - slope * dx),
    x2: toX(x + dx),
    y2: toY(y + slope * dx),
  };
});

/* ===== 6. Gradient Descent & Softmax/Cross-Entropy ===== */
const gdSubTab = ref<"gd" | "softmax">("gd");
const gdLr = ref(0.15);
const gdHistory = ref<number[]>([0.0]);

const gdCurrentW = computed(() => gdHistory.value[gdHistory.value.length - 1] ?? 0);
const gdCurrentLoss = computed(() => Number(((gdCurrentW.value - 3) ** 2).toFixed(3)));
const gdCurrentGrad = computed(() => Number((2 * (gdCurrentW.value - 3)).toFixed(3)));

function gdStepOnce() {
  const w = gdCurrentW.value;
  const next = w - gdLr.value * 2 * (w - 3);
  const clamped = Math.max(-6, Math.min(12, Number(next.toFixed(4))));
  gdHistory.value = [...gdHistory.value.slice(-18), clamped];
}

function gdRunBatch() {
  for (let i = 0; i < 10; i++) gdStepOnce();
}

function gdReset() {
  gdHistory.value = [0.0];
}

const gdCurvePath = computed(() => {
  const pts: string[] = [];
  for (let i = 0; i <= 60; i++) {
    const w = -2 + (i / 60) * 10; // -2 .. 8
    const l = Math.min(26, (w - 3) ** 2);
    const sx = 24 + ((w + 2) / 10) * 240;
    const sy = 150 - (l / 26) * 128;
    pts.push(`${i === 0 ? "M" : "L"}${sx.toFixed(1)},${sy.toFixed(1)}`);
  }
  return pts.join(" ");
});

const gdToSvg = (w: number) => ({
  x: 24 + ((Math.max(-2, Math.min(8, w)) + 2) / 10) * 240,
  y: 150 - (Math.min(26, (w - 3) ** 2) / 26) * 128,
});

// Softmax & Cross-Entropy
const logitHappy = ref(2.2);
const logitNeutral = ref(0.6);
const logitAngry = ref(-0.5);
const softmaxTemp = ref(1.0);

const softmaxResults = computed(() => {
  const t = Math.max(0.2, softmaxTemp.value);
  const raw = [
    { label: "Vui vẻ (Nhãn đúng)", val: logitHappy.value, color: "#16a34a" },
    { label: "Trung tính", val: logitNeutral.value, color: "#3568e8" },
    { label: "Tức giận", val: logitAngry.value, color: "#ea580c" },
  ];
  const scaled = raw.map((r) => r.val / t);
  const maxS = Math.max(...scaled);
  const exps = scaled.map((s) => Math.exp(s - maxS));
  const sumExp = exps.reduce((a, b) => a + b, 0);
  const items = raw.map((r, i) => ({
    ...r,
    prob: exps[i] / sumExp,
  }));
  const ceLoss = -Math.log(Math.max(1e-6, items[0].prob));
  return { items, ceLoss: Number(ceLoss.toFixed(3)) };
});
</script>

<template>
  <section
    v-if="inferred"
    class="math-lab"
    aria-label="Phòng thí nghiệm Toán tương tác"
  >
    <header class="math-lab-head">
      <div>
        <span class="math-lab-eyebrow">MÔ PHỎNG TƯƠNG TÁC · KÉO ĐỂ HIỂU BẢN CHẤT</span>
        <h3 class="math-lab-title">
          {{
            LAB_OPTIONS.find((item) => item.id === activeMode)?.label ??
            "Phòng thí nghiệm Toán cho AI"
          }}
        </h3>
      </div>
      <div v-if="showAllTabs" class="math-lab-pills" role="tablist">
        <button
          v-for="opt in LAB_OPTIONS"
          :key="opt.id"
          type="button"
          class="math-lab-pill"
          :class="{ active: activeMode === opt.id }"
          @click="activeMode = opt.id"
        >
          {{ opt.label }}
        </button>
      </div>
    </header>

    <!-- 1. Linear & Log Loss -->
    <div v-if="activeMode === 'linear-log'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Thử đổi độ dốc <code>w</code>, mức nền <code>b</code> và xác suất dự đoán
          <code>p</code> để thấy vì sao hàm <code>-log(p)</code> phạt cực nặng khi AI đoán sai
          mà lại quá tự tin.
        </p>
        <label class="math-slider">
          <span>Độ dốc <strong>w = {{ linW.toFixed(1) }}</strong></span>
          <input v-model.number="linW" type="range" min="-2" max="4" step="0.5" />
        </label>
        <label class="math-slider">
          <span>Mức nền <strong>b = {{ linB.toFixed(1) }}</strong></span>
          <input v-model.number="linB" type="range" min="-2" max="5" step="0.5" />
        </label>
        <label class="math-slider">
          <span>Đầu vào <strong>x = {{ linX.toFixed(1) }}</strong> → Đầu ra <strong>y = {{ linY }}</strong></span>
          <input v-model.number="linX" type="range" min="0" max="5" step="0.5" />
        </label>
        <hr class="math-sep" />
        <label class="math-slider">
          <span>Xác suất đoán đúng <strong>p = {{ Math.round(logP * 100) }}%</strong> → Phạt <strong>-log(p) = {{ negLogP }}</strong></span>
          <input v-model.number="logP" type="range" min="0.02" max="0.99" step="0.01" />
        </label>
        <div class="math-callout">
          Khi <code>p = 90%</code>, điểm phạt chỉ <code>0.105</code>; nhưng khi <code>p = 5%</code>
          (đoán sai tự tin), điểm phạt vọt lên <code>2.996</code> — đây là lõi của Cross-Entropy
          trong phân loại ảnh &amp; LLM.
        </div>
      </div>

      <div class="math-lab-visual">
        <svg viewBox="0 0 280 170" class="math-svg" aria-label="Đồ thị hàm phạt -log(p)">
          <line x1="28" y1="148" x2="262" y2="148" stroke="#cbd5e1" stroke-width="1.5" />
          <line x1="28" y1="18" x2="28" y2="148" stroke="#cbd5e1" stroke-width="1.5" />
          <path :d="logCurvePath" fill="none" stroke="#3568e8" stroke-width="2.5" />
          <line
            :x1="logDotPos.x"
            y1="148"
            :x2="logDotPos.x"
            :y2="logDotPos.y"
            stroke="#94a3b8"
            stroke-dasharray="4 3"
          />
          <circle :cx="logDotPos.x" :cy="logDotPos.y" r="6" fill="#dc2626" />
          <text x="140" y="165" text-anchor="middle" font-size="11" fill="#64748b">
            Xác suất dự đoán đúng p (0 → 1)
          </text>
          <text x="36" y="28" font-size="11" fill="#3568e8" font-weight="600">
            Loss = -log(p) = {{ negLogP }}
          </text>
        </svg>
      </div>
    </div>

    <!-- 2. Vector, Dot Product & Cosine Similarity -->
    <div v-else-if="activeMode === 'vector-cosine'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="math-presets">
          <button type="button" @click="setVectorPreset(3, 1, 3, 1)">Cùng hướng</button>
          <button type="button" @click="setVectorPreset(2, 1, 4, 2)">Dài gấp đôi</button>
          <button type="button" @click="setVectorPreset(3, 0, 0, 3)">Vuông góc 90°</button>
          <button type="button" @click="setVectorPreset(3, 1, -3, -1)">Ngược chiều</button>
        </div>

        <label class="math-slider">
          <span>Vector xanh <strong>a = [{{ ax }}, {{ ay }}]</strong> (độ dài {{ normA.toFixed(2) }})</span>
          <div class="slider-pair">
            <input v-model.number="ax" type="range" min="-4" max="4" step="1" aria-label="a x" />
            <input v-model.number="ay" type="range" min="-4" max="4" step="1" aria-label="a y" />
          </div>
        </label>

        <label class="math-slider">
          <span>Vector cam <strong>b = [{{ bx }}, {{ by }}]</strong> (độ dài {{ normB.toFixed(2) }})</span>
          <div class="slider-pair">
            <input v-model.number="bx" type="range" min="-4" max="4" step="1" aria-label="b x" />
            <input v-model.number="by" type="range" min="-4" max="4" step="1" aria-label="b y" />
          </div>
        </label>

        <div class="math-metrics-row">
          <div class="math-metric">
            <span>Dot Product (a·b)</span>
            <strong>{{ dotVal }}</strong>
          </div>
          <div class="math-metric accent">
            <span>Cosine Similarity</span>
            <strong>{{ cosineVal.toFixed(3) }}</strong>
          </div>
          <div class="math-metric">
            <span>Góc giữa 2 vector</span>
            <strong>{{ angleDeg }}°</strong>
          </div>
        </div>
        <div class="math-callout">
          Bấm <strong>“Dài gấp đôi”</strong>: <code>Dot</code> tăng gấp đôi, nhưng
          <strong>Cosine vẫn bằng 1.000</strong>! Đó là lý do tìm kiếm ngữ nghĩa (Repo 02 RAG &amp;
          Repo 05 Search) dùng Cosine để so ý nghĩa mà không bị lệch do độ dài câu.
        </div>
      </div>

      <div class="math-lab-visual">
        <svg viewBox="0 0 280 220" class="math-svg" aria-label="Lưới tọa độ 2D cho vector a và b">
          <defs>
            <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#3568e8" />
            </marker>
            <marker id="arr-orange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#ea580c" />
            </marker>
          </defs>
          <!-- Lưới tọa độ -->
          <line x1="20" y1="110" x2="260" y2="110" stroke="#cbd5e1" stroke-width="1.4" />
          <line x1="140" y1="14" x2="140" y2="206" stroke="#cbd5e1" stroke-width="1.4" />
          <circle cx="140" cy="110" r="3" fill="#475569" />
          <!-- Vector a -->
          <line
            x1="140"
            y1="110"
            :x2="vecToSvg(ax, ay).x"
            :y2="vecToSvg(ax, ay).y"
            stroke="#3568e8"
            stroke-width="3"
            marker-end="url(#arr-blue)"
          />
          <!-- Vector b -->
          <line
            x1="140"
            y1="110"
            :x2="vecToSvg(bx, by).x"
            :y2="vecToSvg(bx, by).y"
            stroke="#ea580c"
            stroke-width="3"
            marker-end="url(#arr-orange)"
          />
          <text :x="vecToSvg(ax, ay).x + 6" :y="vecToSvg(ax, ay).y - 4" font-size="11" font-weight="700" fill="#3568e8">
            a[{{ ax }},{{ ay }}]
          </text>
          <text :x="vecToSvg(bx, by).x + 6" :y="vecToSvg(bx, by).y + 12" font-size="11" font-weight="700" fill="#ea580c">
            b[{{ bx }},{{ by }}]
          </text>
        </svg>
      </div>
    </div>

    <!-- 3. Matrix Multiplication Interactive -->
    <div v-else-if="activeMode === 'matrix-batch'" class="math-lab-matrix">
      <p class="math-lab-lead">
        Bấm vào <strong>bất kỳ ô nào của ma trận kết quả C</strong> để thấy chính xác
        <strong>hàng i của X</strong> nhân <strong>cột j của W</strong> như thế nào:
        <code>X (3×3) @ W (3×2) → C (3×2)</code>.
      </p>
      <div class="matrix-stage">
        <div class="matrix-box">
          <span class="matrix-caption">X · Batch 3 mẫu (3×3)</span>
          <div class="matrix-grid cols-3">
            <template v-for="(row, r) in matX" :key="'x' + r">
              <div
                v-for="(val, c) in row"
                :key="'x' + r + c"
                class="m-cell"
                :class="{ hlRow: r === matRow }"
              >
                {{ val }}
              </div>
            </template>
          </div>
        </div>
        <span class="matrix-op">@</span>
        <div class="matrix-box">
          <span class="matrix-caption">W · 2 bộ trọng số (3×2)</span>
          <div class="matrix-grid cols-2">
            <template v-for="(row, r) in matW" :key="'w' + r">
              <div
                v-for="(val, c) in row"
                :key="'w' + r + c"
                class="m-cell"
                :class="{ hlCol: c === matCol }"
              >
                {{ val }}
              </div>
            </template>
          </div>
        </div>
        <span class="matrix-op">=</span>
        <div class="matrix-box">
          <span class="matrix-caption">C · Bấm chọn 1 ô (3×2)</span>
          <div class="matrix-grid cols-2">
            <template v-for="(row, r) in matC" :key="'c' + r">
              <button
                v-for="(val, c) in row"
                :key="'c' + r + c"
                type="button"
                class="m-cell m-btn"
                :class="{ active: r === matRow && c === matCol }"
                @click="
                  matRow = r;
                  matCol = c;
                "
              >
                {{ val }}
              </button>
            </template>
          </div>
        </div>
      </div>
      <div class="math-callout">
        <strong>Ô C[{{ matRow }}, {{ matCol }}]</strong> = Hàng {{ matRow }} của X · Cột
        {{ matCol }} của W =
        <code>{{ matTerms.map((t) => `(${t.xv}×${t.wv})`).join(" + ") }}</code>
        = <code>{{ matTerms.map((t) => t.prod).join(" + ") }}</code> =
        <strong>{{ matC[matRow][matCol] }}</strong>
      </div>
    </div>

    <!-- 4. Bayes Rare-Event Paradox -->
    <div v-else-if="activeMode === 'bayes-rare'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Giả sử có <strong>1.000 mẫu</strong> (email spam, giao dịch gian lận, hoặc ca té ngã).
          Kéo <strong>Tỷ lệ sự kiện thật (Prior)</strong> xuống 1% để thấy vì sao model chính xác
          90% vẫn có tới 91% cảnh báo là báo nhầm!
        </p>
        <label class="math-slider">
          <span>Tỷ lệ thật ban đầu (Prior): <strong>{{ bayesPriorPct }}%</strong> ({{ bayesStats.positives }}/1000 mẫu)</span>
          <input v-model.number="bayesPriorPct" type="range" min="0.5" max="50" step="0.5" />
        </label>
        <label class="math-slider">
          <span>Độ nhạy bắt đúng (Recall): <strong>{{ bayesRecallPct }}%</strong></span>
          <input v-model.number="bayesRecallPct" type="range" min="50" max="99" step="1" />
        </label>
        <label class="math-slider">
          <span>Tỷ lệ báo nhầm trên mẫu thường (FPR): <strong>{{ bayesFprPct }}%</strong></span>
          <input v-model.number="bayesFprPct" type="range" min="1" max="30" step="1" />
        </label>

        <div class="math-metrics-row">
          <div class="math-metric">
            <span>Bắt đúng (TP)</span>
            <strong>{{ bayesStats.tp }}</strong>
          </div>
          <div class="math-metric warn">
            <span>Báo nhầm (FP)</span>
            <strong>{{ bayesStats.fp }}</strong>
          </div>
          <div class="math-metric accent">
            <span>Xác suất cảnh báo đúng</span>
            <strong>{{ bayesStats.posterior.toFixed(1) }}%</strong>
          </div>
        </div>
      </div>

      <div class="math-lab-visual">
        <div class="bayes-grid" aria-label="100 ô đại diện cho 1000 mẫu">
          <span
            v-for="(cell, idx) in bayesGridDots"
            :key="idx"
            class="bayes-dot"
            :class="`b-${cell}`"
          />
        </div>
        <div class="bayes-legend">
          <span><i class="b-tp" /> Báo đúng (TP: {{ bayesStats.tp }})</span>
          <span><i class="b-fp" /> Báo nhầm (FP: {{ bayesStats.fp }})</span>
          <span><i class="b-tn" /> Bình thường đúng (TN: {{ bayesStats.tn }})</span>
        </div>
      </div>
    </div>

    <!-- 5. Derivative & Chain Rule -->
    <div v-else-if="activeMode === 'derivative-chain'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Kéo vị trí <code>x</code> trên đường cong <code>f(x) = (2x − 1)²</code> để xem
          <strong>độ dốc tiếp tuyến</strong> đổi dấu ở đáy <code>x = 0.5</code> và chuỗi
          <strong>Chain Rule</strong> nhân độ nhạy qua 2 mắt xích.
        </p>
        <label class="math-slider">
          <span>Vị trí đang xét: <strong>x = {{ derivX.toFixed(2) }}</strong></span>
          <input v-model.number="derivX" type="range" min="-1" max="2" step="0.05" />
        </label>

        <div class="chain-flow">
          <div class="chain-node">
            <small>Đầu vào</small>
            <strong>x = {{ derivX.toFixed(2) }}</strong>
          </div>
          <span class="chain-arrow">×2 − 1 →</span>
          <div class="chain-node">
            <small>Trung gian</small>
            <strong>h = {{ chainH }}</strong>
          </div>
          <span class="chain-arrow">(·)² →</span>
          <div class="chain-node accent">
            <small>Đầu ra</small>
            <strong>f = {{ chainF }}</strong>
          </div>
        </div>

        <div class="math-callout">
          <strong>Chain Rule:</strong>
          <code>df/dx = (df/dh) × (dh/dx) = (2h) × 2 = ({{ chainDfDh }}) × 2 = </code>
          <strong>{{ chainDfDx }}</strong>.
          {{
            Math.abs(chainDfDx) < 0.05
              ? "Đang đứng đúng đáy cực tiểu (độ dốc = 0)!"
              : chainDfDx > 0
                ? "Độ dốc dương → muốn giảm f cần đi sang trái (giảm x)."
                : "Độ dốc âm → muốn giảm f cần đi sang phải (tăng x)."
          }}
        </div>
      </div>

      <div class="math-lab-visual">
        <svg viewBox="0 0 280 170" class="math-svg" aria-label="Đường cong và tiếp tuyến đạo hàm">
          <line x1="20" y1="152" x2="266" y2="152" stroke="#cbd5e1" stroke-width="1.4" />
          <path :d="derivCurvePath" fill="none" stroke="#3568e8" stroke-width="2.5" />
          <line
            :x1="derivTangent.x1"
            :y1="derivTangent.y1"
            :x2="derivTangent.x2"
            :y2="derivTangent.y2"
            stroke="#ea580c"
            stroke-width="2.4"
            stroke-dasharray="5 3"
          />
          <circle :cx="derivTangent.cx" :cy="derivTangent.cy" r="6" fill="#dc2626" />
          <text x="145" y="22" text-anchor="middle" font-size="11" font-weight="600" fill="#ea580c">
            Tiếp tuyến có độ dốc f'(x) = {{ chainDfDx }}
          </text>
        </svg>
      </div>
    </div>

    <!-- 6. Gradient Descent & Softmax/Cross-Entropy -->
    <div v-else-if="activeMode === 'gd-softmax'" class="math-lab-gd">
      <div class="math-subtabs">
        <button
          type="button"
          class="math-lab-pill"
          :class="{ active: gdSubTab === 'gd' }"
          @click="gdSubTab = 'gd'"
        >
          1. Thử Learning Rate (Gradient Descent)
        </button>
        <button
          type="button"
          class="math-lab-pill"
          :class="{ active: gdSubTab === 'softmax' }"
          @click="gdSubTab = 'softmax'"
        >
          2. Softmax &amp; Cross-Entropy (Phân loại / LLM)
        </button>
      </div>

      <div v-if="gdSubTab === 'gd'" class="math-lab-grid">
        <div class="math-lab-controls">
          <p class="math-lab-lead">
            Mục tiêu: tìm <code>w = 3</code> để giảm hàm mất mát <code>L(w) = (w − 3)²</code>.
            Thử đặt <code>η = 0.15</code> (mượt), <code>η = 1.0</code> (nhảy qua lại) và
            <code>η = 1.1</code> (văng khỏi đáy)!
          </p>
          <label class="math-slider">
            <span>Learning rate <strong>η = {{ gdLr.toFixed(2) }}</strong></span>
            <input v-model.number="gdLr" type="range" min="0.05" max="1.15" step="0.05" />
          </label>
          <div class="math-presets">
            <button type="button" class="primary" @click="gdStepOnce">+ 1 bước học</button>
            <button type="button" @click="gdRunBatch">Chạy 10 bước</button>
            <button type="button" @click="gdReset">Đặt lại w=0</button>
          </div>
          <div class="math-metrics-row">
            <div class="math-metric">
              <span>Bước thứ</span>
              <strong>{{ gdHistory.length - 1 }}</strong>
            </div>
            <div class="math-metric accent">
              <span>Tham số w</span>
              <strong>{{ gdCurrentW.toFixed(3) }}</strong>
            </div>
            <div class="math-metric">
              <span>Loss L(w)</span>
              <strong>{{ gdCurrentLoss }}</strong>
            </div>
          </div>
          <div class="math-callout">
            Công thức cập nhật: <code>w_mới = {{ gdCurrentW.toFixed(2) }} − {{ gdLr.toFixed(2) }} × ({{ gdCurrentGrad }})</code>
          </div>
        </div>

        <div class="math-lab-visual">
          <svg viewBox="0 0 280 170" class="math-svg" aria-label="Quả bóng Gradient Descent lăn trên parabol">
            <line x1="20" y1="150" x2="266" y2="150" stroke="#cbd5e1" stroke-width="1.4" />
            <path :d="gdCurvePath" fill="none" stroke="#3568e8" stroke-width="2.5" />
            <!-- Đường đi các bước -->
            <polyline
              v-if="gdHistory.length > 1"
              :points="gdHistory.map((w) => `${gdToSvg(w).x.toFixed(1)},${gdToSvg(w).y.toFixed(1)}`).join(' ')"
              fill="none"
              stroke="#ea580c"
              stroke-width="1.8"
              stroke-dasharray="4 2"
            />
            <circle
              v-for="(w, i) in gdHistory"
              :key="i"
              :cx="gdToSvg(w).x"
              :cy="gdToSvg(w).y"
              :r="i === gdHistory.length - 1 ? 6 : 3"
              :fill="i === gdHistory.length - 1 ? '#dc2626' : '#fb923c'"
            />
            <text x="144" y="165" text-anchor="middle" font-size="11" fill="#64748b">
              Đáy mục tiêu tại w = 3 (Loss = 0)
            </text>
          </svg>
        </div>
      </div>

      <div v-else class="math-lab-grid">
        <div class="math-lab-controls">
          <p class="math-lab-lead">
            Mạng Neural (phân loại 8 cảm xúc ở Repo 12 hoặc dự đoán token ở LLM) xuất ra điểm thô
            (<strong>logits</strong>). Hàm <strong>Softmax</strong> biến điểm thô thành xác suất
            tổng bằng 100%, còn <strong>Cross-Entropy</strong> đo phạt <code>-log(p_đúng)</code>.
          </p>
          <label class="math-slider">
            <span>Điểm Vui vẻ (Nhãn đúng): <strong>{{ logitHappy.toFixed(1) }}</strong></span>
            <input v-model.number="logitHappy" type="range" min="-2" max="5" step="0.2" />
          </label>
          <label class="math-slider">
            <span>Điểm Trung tính: <strong>{{ logitNeutral.toFixed(1) }}</strong></span>
            <input v-model.number="logitNeutral" type="range" min="-2" max="5" step="0.2" />
          </label>
          <label class="math-slider">
            <span>Điểm Tức giận: <strong>{{ logitAngry.toFixed(1) }}</strong></span>
            <input v-model.number="logitAngry" type="range" min="-2" max="5" step="0.2" />
          </label>
          <label class="math-slider">
            <span>Nhiệt độ LLM (Temperature): <strong>T = {{ softmaxTemp.toFixed(1) }}</strong></span>
            <input v-model.number="softmaxTemp" type="range" min="0.3" max="2.5" step="0.1" />
          </label>
        </div>

        <div class="math-lab-visual softmax-box">
          <div v-for="item in softmaxResults.items" :key="item.label" class="sm-row">
            <div class="sm-head">
              <span>{{ item.label }}</span>
              <strong>{{ (item.prob * 100).toFixed(1) }}%</strong>
            </div>
            <div class="sm-track">
              <div
                class="sm-fill"
                :style="{ width: `${(item.prob * 100).toFixed(1)}%`, background: item.color }"
              />
            </div>
          </div>
          <div class="math-callout">
            <strong>Cross-Entropy Loss = -log(p_Vui vẻ) = {{ softmaxResults.ceLoss }}</strong>.
            Kéo <code>Temperature</code> thấp xuống <code>0.3</code> để thấy LLM trở nên "tự tin
            chắc nịch" hơn; kéo cao lên <code>2.0</code> để thấy xác suất san phẳng (sáng tạo hơn).
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
