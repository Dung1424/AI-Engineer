<script setup lang="ts">
import { computed, ref, watch } from "vue";

export type MlLabMode =
  | "split-leakage"
  | "regression-reg"
  | "threshold-cm"
  | "bias-variance"
  | "cv-folds"
  | "kmeans-anomaly";

const props = defineProps<{
  path: string;
}>();

const LAB_OPTIONS: { id: MlLabMode; label: string }[] = [
  { id: "split-leakage", label: "Split & Leakage" },
  { id: "regression-reg", label: "Hồi quy & Residual" },
  { id: "threshold-cm", label: "Ngưỡng & 4 ô CM" },
  { id: "bias-variance", label: "Underfit / Overfit" },
  { id: "cv-folds", label: "K-Fold CV" },
  { id: "kmeans-anomaly", label: "K-Means & Bất thường" },
];

function inferMode(path: string): MlLabMode | null {
  if (!path.startsWith("03-machine-learning/")) return null;
  if (path === "03-machine-learning/README.md") return "threshold-cm";
  if (path.includes("01-foundations/") || path.includes("02-data-and-splitting/")) {
    return "split-leakage";
  }
  if (path.includes("03-regression/")) return "regression-reg";
  if (path.includes("04-classification/")) return "threshold-cm";
  if (path.includes("05-model-families/")) return "bias-variance";
  if (path.includes("06-validation-and-tuning/")) {
    return path.includes("01-underfit") ? "bias-variance" : "cv-folds";
  }
  if (path.includes("07-unsupervised-learning/")) return "kmeans-anomaly";
  if (path.includes("08-project-and-api/")) return "threshold-cm";
  return null;
}

const inferred = computed(() => inferMode(props.path));
const activeMode = ref<MlLabMode>(inferred.value ?? "threshold-cm");
const showAllTabs = computed(
  () => props.path === "03-machine-learning/README.md" || props.path.endsWith("/README.md"),
);

watch(
  () => props.path,
  () => {
    const next = inferMode(props.path);
    if (next) activeMode.value = next;
  },
);

/* ===== 1. Train/Val/Test & Leakage ===== */
const splitTrainPct = ref(60);
const splitValPct = ref(20);
const leakageMode = ref<"clean" | "leak_scaler" | "leak_future">("clean");

const splitTestPct = computed(() => Math.max(10, 100 - splitTrainPct.value - splitValPct.value));
const splitCounts = computed(() => {
  const total = 1000;
  const tr = Math.round((total * splitTrainPct.value) / 100);
  const va = Math.round((total * splitValPct.value) / 100);
  const te = total - tr - va;
  return { tr, va, te };
});

/* ===== 2. Linear Regression, Residual & Ridge ===== */
const regW = ref(1.8);
const regB = ref(1.0);
const regOutlier = ref(false);
const regAlpha = ref(0.0);

const regPoints = computed(() => {
  const base = [
    { x: 1, y: 3.1 },
    { x: 2, y: 5.0 },
    { x: 3, y: 7.4 },
    { x: 4, y: 9.0 },
    { x: 5, y: 11.2 },
    { x: 6, y: 13.0 },
  ];
  if (regOutlier.value) base.push({ x: 5.5, y: 19.5 });
  return base;
});

const regStats = computed(() => {
  const pts = regPoints.value;
  const errs = pts.map((p) => regW.value * p.x + regB.value - p.y);
  const mae = errs.reduce((s, e) => s + Math.abs(e), 0) / pts.length;
  const mse = errs.reduce((s, e) => s + e * e, 0) / pts.length;
  const ridgeObj = mse + regAlpha.value * regW.value * regW.value;
  const meanY = pts.reduce((s, p) => s + p.y, 0) / pts.length;
  const ssTot = pts.reduce((s, p) => s + (p.y - meanY) ** 2, 0);
  const ssRes = errs.reduce((s, e) => s + e * e, 0);
  const r2 = ssTot > 0 ? 1 - ssRes / ssTot : 0;
  return { mae, mse, ridgeObj, r2 };
});

function fitBestOls() {
  const pts = regPoints.value;
  const mx = pts.reduce((s, p) => s + p.x, 0) / pts.length;
  const my = pts.reduce((s, p) => s + p.y, 0) / pts.length;
  const cov = pts.reduce((s, p) => s + (p.x - mx) * (p.y - my), 0);
  const varX = pts.reduce((s, p) => s + (p.x - mx) ** 2, 0) + regAlpha.value * pts.length;
  const w = varX > 0 ? cov / varX : 0;
  const b = my - w * mx;
  regW.value = Number(w.toFixed(2));
  regB.value = Number(b.toFixed(2));
}

const regToSvg = (x: number, y: number) => ({
  sx: 28 + (x / 7) * 234,
  sy: 156 - (Math.max(0, Math.min(21, y)) / 21) * 136,
});

/* ===== 3. Threshold & Confusion Matrix ===== */
const threshold = ref(0.5);
const sampleTickets = [
  { id: "TK-01", prob: 0.94, actual: 1 },
  { id: "TK-02", prob: 0.86, actual: 1 },
  { id: "TK-03", prob: 0.78, actual: 1 },
  { id: "TK-04", prob: 0.71, actual: 0 },
  { id: "TK-05", prob: 0.63, actual: 1 },
  { id: "TK-06", prob: 0.54, actual: 0 },
  { id: "TK-07", prob: 0.46, actual: 1 },
  { id: "TK-08", prob: 0.38, actual: 0 },
  { id: "TK-09", prob: 0.31, actual: 1 },
  { id: "TK-10", prob: 0.22, actual: 0 },
  { id: "TK-11", prob: 0.14, actual: 0 },
  { id: "TK-12", prob: 0.06, actual: 0 },
];

const cmStats = computed(() => {
  let tp = 0;
  let fp = 0;
  let fn = 0;
  let tn = 0;
  for (const item of sampleTickets) {
    const pred = item.prob >= threshold.value ? 1 : 0;
    if (pred === 1 && item.actual === 1) tp++;
    else if (pred === 1 && item.actual === 0) fp++;
    else if (pred === 0 && item.actual === 1) fn++;
    else tn++;
  }
  const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
  const recall = tp + fn > 0 ? tp / (tp + fn) : 0;
  const f1 = precision + recall > 0 ? (2 * precision * recall) / (precision + recall) : 0;
  return { tp, fp, fn, tn, precision, recall, f1 };
});

/* ===== 4. Underfit vs Overfit (Tree Depth) ===== */
const treeDepth = ref(4);
const depthCurve = [
  { d: 1, tr: 0.34, val: 0.36 },
  { d: 2, tr: 0.24, val: 0.27 },
  { d: 3, tr: 0.16, val: 0.19 },
  { d: 4, tr: 0.11, val: 0.15 },
  { d: 5, tr: 0.08, val: 0.14 },
  { d: 6, tr: 0.05, val: 0.16 },
  { d: 7, tr: 0.03, val: 0.21 },
  { d: 8, tr: 0.015, val: 0.27 },
  { d: 9, tr: 0.005, val: 0.33 },
  { d: 10, tr: 0.0, val: 0.39 },
];

const activeDepthRow = computed(
  () => depthCurve.find((item) => item.d === treeDepth.value) ?? depthCurve[3],
);

const depthStatus = computed(() => {
  if (treeDepth.value <= 2) {
    return {
      label: "Underfitting (Học chưa tới)",
      tone: "warn",
      tip: "Cây quá nông nên cả lỗi Train lẫn Validation đều cao — cần tăng độ sâu hoặc thêm đặc trưng.",
    };
  }
  if (treeDepth.value <= 5) {
    return {
      label: "Điểm cân bằng tốt (Sweet Spot)",
      tone: "good",
      tip: "Lỗi Validation đạt đáy (~0.14–0.15) và khoảng cách Train–Val nhỏ — tổng quát hóa tốt nhất!",
    };
  }
  return {
    label: "Overfitting (Học vẹt dữ liệu train!)",
    tone: "bad",
    tip: "Lỗi Train gần 0% nhưng lỗi Validation tăng vọt vì cây thuộc lòng cả nhiễu của tập Train.",
  };
});

const bvToSvg = (d: number, err: number) => ({
  x: 28 + ((d - 1) / 9) * 232,
  y: 150 - (err / 0.45) * 124,
});

/* ===== 5. K-Fold Cross-Validation ===== */
const kFolds = ref(5);
const activeFold = ref(0);
const foldScores = [0.84, 0.87, 0.82, 0.86, 0.85];

const visibleFoldScores = computed(() => foldScores.slice(0, kFolds.value));
const cvMean = computed(
  () => visibleFoldScores.value.reduce((a, b) => a + b, 0) / visibleFoldScores.value.length,
);
const cvStd = computed(() => {
  const m = cvMean.value;
  const v =
    visibleFoldScores.value.reduce((s, x) => s + (x - m) ** 2, 0) /
    visibleFoldScores.value.length;
  return Math.sqrt(v);
});

watch(kFolds, (next) => {
  if (activeFold.value >= next) activeFold.value = 0;
});

/* ===== 6. K-Means & Anomaly ===== */
const unsupPoints = [
  { x: 1.5, y: 2.0 },
  { x: 2.0, y: 1.6 },
  { x: 2.2, y: 2.7 },
  { x: 1.3, y: 2.8 },
  { x: 2.6, y: 2.1 },
  { x: 6.2, y: 6.4 },
  { x: 6.8, y: 5.9 },
  { x: 7.2, y: 6.8 },
  { x: 6.4, y: 7.3 },
  { x: 7.5, y: 6.2 },
  { x: 8.8, y: 1.4, outlier: true }, // điểm bất thường xa 2 cụm
];

const centroids = ref([
  { x: 4.5, y: 1.5 },
  { x: 4.5, y: 7.5 },
]);
const kmeansStep = ref(0);

const pointClusters = computed(() =>
  unsupPoints.map((p) => {
    const d0 = Math.hypot(p.x - centroids.value[0].x, p.y - centroids.value[0].y);
    const d1 = Math.hypot(p.x - centroids.value[1].x, p.y - centroids.value[1].y);
    return { ...p, cluster: d0 <= d1 ? 0 : 1, minDist: Math.min(d0, d1) };
  }),
);

function stepKmeans() {
  const pts = pointClusters.value;
  const next = [0, 1].map((c) => {
    const members = pts.filter((p) => p.cluster === c);
    if (!members.length) return centroids.value[c];
    return {
      x: Number((members.reduce((s, p) => s + p.x, 0) / members.length).toFixed(2)),
      y: Number((members.reduce((s, p) => s + p.y, 0) / members.length).toFixed(2)),
    };
  });
  centroids.value = next;
  kmeansStep.value++;
}

function resetKmeans() {
  centroids.value = [
    { x: 4.5, y: 1.5 },
    { x: 4.5, y: 7.5 },
  ];
  kmeansStep.value = 0;
}

const kmToSvg = (x: number, y: number) => ({
  sx: 24 + (x / 10) * 236,
  sy: 158 - (y / 9) * 138,
});
</script>

<template>
  <section
    v-if="inferred"
    class="math-lab"
    aria-label="Phòng thí nghiệm Machine Learning tương tác"
  >
    <header class="math-lab-head">
      <div>
        <span class="math-lab-eyebrow">MÔ PHỎNG MACHINE LEARNING · KÉO ĐỂ HIỂU QUY TRÌNH</span>
        <h3 class="math-lab-title">
          {{ LAB_OPTIONS.find((item) => item.id === activeMode)?.label ?? "Phòng thí nghiệm ML" }}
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

    <!-- 1. Split & Leakage -->
    <div v-if="activeMode === 'split-leakage'" class="math-lab-matrix">
      <div class="math-presets">
        <button
          type="button"
          :class="{ primary: leakageMode === 'clean' }"
          @click="leakageMode = 'clean'"
        >
          Chuẩn sạch (Không rò rỉ)
        </button>
        <button
          type="button"
          :class="{ primary: leakageMode === 'leak_scaler' }"
          @click="leakageMode = 'leak_scaler'"
        >
          Lỗi 1: Fit Scaler cả bảng
        </button>
        <button
          type="button"
          :class="{ primary: leakageMode === 'leak_future' }"
          @click="leakageMode = 'leak_future'"
        >
          Lỗi 2: Dùng cột tương lai
        </button>
      </div>

      <div class="split-bar" aria-label="Tỉ lệ chia Train Validation Test">
        <div class="sb-seg sb-tr" :style="{ width: `${splitTrainPct}%` }">
          Train {{ splitTrainPct }}% ({{ splitCounts.tr }})
        </div>
        <div class="sb-seg sb-va" :style="{ width: `${splitValPct}%` }">
          Val {{ splitValPct }}% ({{ splitCounts.va }})
        </div>
        <div class="sb-seg sb-te" :style="{ width: `${splitTestPct}%` }">
          Test {{ splitTestPct }}% ({{ splitCounts.te }})
        </div>
      </div>

      <div class="slider-pair">
        <label class="math-slider">
          <span>Tỉ lệ Train: <strong>{{ splitTrainPct }}%</strong></span>
          <input v-model.number="splitTrainPct" type="range" min="50" max="75" step="5" />
        </label>
        <label class="math-slider">
          <span>Tỉ lệ Validation: <strong>{{ splitValPct }}%</strong></span>
          <input v-model.number="splitValPct" type="range" min="10" max="25" step="5" />
        </label>
      </div>

      <div class="math-callout" :class="`tone-${leakageMode}`">
        <template v-if="leakageMode === 'clean'">
          <strong>Chuẩn sản phẩm:</strong> Chia Train / Validation / Test trước → chỉ
          <code>fit()</code> bộ điền khuyết &amp; chuẩn hóa trên Train → giữ nguyên Test như đề
          thi thật 1 lần duy nhất. Điểm Val (~84%) phản ánh sát thực tế Production (~83%).
        </template>
        <template v-else-if="leakageMode === 'leak_scaler'">
          <strong>Rò rỉ tiền xử lý (Preprocessing Leakage):</strong> Tính <code>mean/std</code>
          hoặc <code>imputer</code> trên cả 1.000 dòng trước khi chia làm thông tin tập Test lọt
          vào Train → điểm Test ảo cao hơn thực tế ngoài đời.
        </template>
        <template v-else>
          <strong>Rò rỉ mục tiêu (Target Leakage):</strong> Đưa cột chỉ có <em>sau khi sự việc xảy ra</em>
          (ví dụ <code>thời_gian_đóng_ticket</code> để đoán ticket có gấp không) → model đạt 99%
          lúc train nhưng <strong>chết hoàn toàn</strong> khi chạy thật vì lúc khách mới mở ticket
          làm gì có thời gian đóng!
        </template>
      </div>
    </div>

    <!-- 2. Linear Regression & Residual -->
    <div v-else-if="activeMode === 'regression-reg'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Kéo đường thẳng <code>y = wx + b</code> để nhìn các đoạn <strong>sai số (residual màu cam)</strong>
          co ngắn lại, hoặc bật <strong>Điểm ngoại lệ</strong> + tăng <strong>Ridge α</strong> để
          thấy Regularization ghìm độ dốc chống overfit!
        </p>
        <label class="math-slider">
          <span>Độ dốc <strong>w = {{ regW.toFixed(2) }}</strong></span>
          <input v-model.number="regW" type="range" min="0" max="3.5" step="0.05" />
        </label>
        <label class="math-slider">
          <span>Mức nền <strong>b = {{ regB.toFixed(2) }}</strong></span>
          <input v-model.number="regB" type="range" min="-2" max="5" step="0.1" />
        </label>
        <label class="math-slider">
          <span>Phạt Ridge <strong>α = {{ regAlpha.toFixed(1) }}</strong> (càng cao càng ghìm |w| nhỏ)</span>
          <input v-model.number="regAlpha" type="range" min="0" max="5" step="0.5" />
        </label>
        <div class="math-presets">
          <button type="button" class="primary" @click="fitBestOls">Tự tìm w, b tối ưu</button>
          <button type="button" @click="regOutlier = !regOutlier">
            {{ regOutlier ? "Bỏ điểm ngoại lệ" : "+ Thêm điểm ngoại lệ" }}
          </button>
        </div>
        <div class="math-metrics-row">
          <div class="math-metric">
            <span>MAE</span>
            <strong>{{ regStats.mae.toFixed(2) }}</strong>
          </div>
          <div class="math-metric accent">
            <span>MSE</span>
            <strong>{{ regStats.mse.toFixed(2) }}</strong>
          </div>
          <div class="math-metric">
            <span>R²</span>
            <strong>{{ regStats.r2.toFixed(3) }}</strong>
          </div>
        </div>
      </div>

      <div class="math-lab-visual">
        <svg viewBox="0 0 280 170" class="math-svg" aria-label="Đường hồi quy và các đoạn residual">
          <line x1="28" y1="156" x2="266" y2="156" stroke="#cbd5e1" stroke-width="1.4" />
          <line x1="28" y1="16" x2="28" y2="156" stroke="#cbd5e1" stroke-width="1.4" />
          <!-- Các đoạn residual -->
          <line
            v-for="(p, idx) in regPoints"
            :key="'r' + idx"
            :x1="regToSvg(p.x, p.y).sx"
            :y1="regToSvg(p.x, p.y).sy"
            :x2="regToSvg(p.x, p.y).sx"
            :y2="regToSvg(p.x, regW * p.x + regB).sy"
            stroke="#f97316"
            stroke-width="2"
            stroke-dasharray="3 2"
          />
          <!-- Đường hồi quy -->
          <line
            :x1="regToSvg(0.4, regW * 0.4 + regB).sx"
            :y1="regToSvg(0.4, regW * 0.4 + regB).sy"
            :x2="regToSvg(6.6, regW * 6.6 + regB).sx"
            :y2="regToSvg(6.6, regW * 6.6 + regB).sy"
            stroke="#3568e8"
            stroke-width="2.6"
          />
          <!-- Điểm dữ liệu -->
          <circle
            v-for="(p, idx) in regPoints"
            :key="'p' + idx"
            :cx="regToSvg(p.x, p.y).sx"
            :cy="regToSvg(p.x, p.y).sy"
            r="4.8"
            :fill="p.y > 18 ? '#dc2626' : '#1e3a8a'"
          />
        </svg>
      </div>
    </div>

    <!-- 3. Threshold & Confusion Matrix -->
    <div v-else-if="activeMode === 'threshold-cm'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Cùng <strong>1 model đã train xong</strong> (12 ticket với xác suất dự đoán cố định),
          chỉ cần kéo <strong>Ngưỡng quyết định (Threshold)</strong> là bạn đổi ngay đánh đổi giữa
          <strong>Precision (ít báo nhầm)</strong> và <strong>Recall (ít bỏ sót)</strong>!
        </p>
        <label class="math-slider">
          <span>Ngưỡng báo động: <strong>Threshold = {{ threshold.toFixed(2) }}</strong></span>
          <input v-model.number="threshold" type="range" min="0.1" max="0.9" step="0.05" />
        </label>
        <div class="math-metrics-row">
          <div class="math-metric accent">
            <span>Precision</span>
            <strong>{{ (cmStats.precision * 100).toFixed(0) }}%</strong>
          </div>
          <div class="math-metric">
            <span>Recall</span>
            <strong>{{ (cmStats.recall * 100).toFixed(0) }}%</strong>
          </div>
          <div class="math-metric">
            <span>F1-score</span>
            <strong>{{ (cmStats.f1 * 100).toFixed(0) }}%</strong>
          </div>
        </div>
        <div class="cm-grid">
          <div class="cm-cell cm-tp"><span>TP (Bắt đúng)</span><strong>{{ cmStats.tp }}</strong></div>
          <div class="cm-cell cm-fp"><span>FP (Báo nhầm)</span><strong>{{ cmStats.fp }}</strong></div>
          <div class="cm-cell cm-fn"><span>FN (Bỏ sót)</span><strong>{{ cmStats.fn }}</strong></div>
          <div class="cm-cell cm-tn"><span>TN (Bình thường)</span><strong>{{ cmStats.tn }}</strong></div>
        </div>
      </div>

      <div class="math-lab-visual">
        <div class="ticket-score-list">
          <div
            v-for="item in sampleTickets"
            :key="item.id"
            class="ts-row"
            :class="{ flagged: item.prob >= threshold }"
          >
            <span class="ts-id">{{ item.id }}</span>
            <span class="ts-true" :class="item.actual ? 'pos' : 'neg'">
              {{ item.actual ? "Thật: Gấp" : "Thật: Thường" }}
            </span>
            <div class="ts-bar-wrap">
              <div class="ts-bar-fill" :style="{ width: `${item.prob * 100}%` }" />
              <div class="ts-thresh" :style="{ left: `${threshold * 100}%` }" />
            </div>
            <strong class="ts-prob">{{ item.prob.toFixed(2) }}</strong>
          </div>
        </div>
      </div>
    </div>

    <!-- 4. Underfit vs Overfit -->
    <div v-else-if="activeMode === 'bias-variance'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Kéo độ phức tạp của cây quyết định (<code>max_depth</code> từ `1` → `10`) để nhìn
          đường cong chữ U kinh điển của lỗi Validation: <strong>Underfit → Cân bằng → Overfit</strong>!
        </p>
        <label class="math-slider">
          <span>Độ sâu cây: <strong>max_depth = {{ treeDepth }}</strong></span>
          <input v-model.number="treeDepth" type="range" min="1" max="10" step="1" />
        </label>
        <div class="math-metrics-row">
          <div class="math-metric">
            <span>Lỗi Train</span>
            <strong>{{ (activeDepthRow.tr * 100).toFixed(1) }}%</strong>
          </div>
          <div class="math-metric accent">
            <span>Lỗi Validation</span>
            <strong>{{ (activeDepthRow.val * 100).toFixed(1) }}%</strong>
          </div>
          <div class="math-metric">
            <span>Chênh Val − Train</span>
            <strong>+{{ ((activeDepthRow.val - activeDepthRow.tr) * 100).toFixed(1) }}%</strong>
          </div>
        </div>
        <div class="math-callout">
          <strong>{{ depthStatus.label }}:</strong> {{ depthStatus.tip }}
        </div>
      </div>

      <div class="math-lab-visual">
        <svg viewBox="0 0 280 170" class="math-svg" aria-label="Đồ thị lỗi Train và Validation theo độ sâu cây">
          <line x1="28" y1="150" x2="266" y2="150" stroke="#cbd5e1" stroke-width="1.4" />
          <line x1="28" y1="18" x2="28" y2="150" stroke="#cbd5e1" stroke-width="1.4" />
          <!-- Train curve -->
          <polyline
            :points="depthCurve.map((p) => `${bvToSvg(p.d, p.tr).x.toFixed(1)},${bvToSvg(p.d, p.tr).y.toFixed(1)}`).join(' ')"
            fill="none"
            stroke="#3568e8"
            stroke-width="2.4"
          />
          <!-- Val curve -->
          <polyline
            :points="depthCurve.map((p) => `${bvToSvg(p.d, p.val).x.toFixed(1)},${bvToSvg(p.d, p.val).y.toFixed(1)}`).join(' ')"
            fill="none"
            stroke="#ea580c"
            stroke-width="2.6"
          />
          <line
            :x1="bvToSvg(treeDepth, 0).x"
            y1="20"
            :x2="bvToSvg(treeDepth, 0).x"
            y2="150"
            stroke="#94a3b8"
            stroke-dasharray="4 3"
          />
          <circle :cx="bvToSvg(treeDepth, activeDepthRow.tr).x" :cy="bvToSvg(treeDepth, activeDepthRow.tr).y" r="5" fill="#3568e8" />
          <circle :cx="bvToSvg(treeDepth, activeDepthRow.val).x" :cy="bvToSvg(treeDepth, activeDepthRow.val).y" r="5.5" fill="#ea580c" />
          <text x="195" y="34" font-size="10.5" fill="#ea580c" font-weight="700">— Validation</text>
          <text x="195" y="48" font-size="10.5" fill="#3568e8" font-weight="700">— Train</text>
          <text x="145" y="165" text-anchor="middle" font-size="11" fill="#64748b">
            Độ sâu cây max_depth (1 → 10)
          </text>
        </svg>
      </div>
    </div>

    <!-- 5. K-Fold Cross-Validation -->
    <div v-else-if="activeMode === 'cv-folds'" class="math-lab-matrix">
      <div class="math-presets">
        <button
          v-for="k in [3, 4, 5]"
          :key="k"
          type="button"
          :class="{ primary: kFolds === k }"
          @click="kFolds = k"
        >
          {{ k }}-Fold CV
        </button>
      </div>
      <p class="math-lab-lead">
        Bấm vào từng vòng lặp bên dưới: mỗi lượt đổi 1 phần làm <strong>Validation</strong> (màu
        cam) trong khi <strong>{{ kFolds - 1 }} phần còn lại dùng để Train</strong> — còn tập
        <strong>Test luôn khóa kín bên ngoài</strong>!
      </p>
      <div class="cv-rows">
        <button
          v-for="rowIdx in kFolds"
          :key="rowIdx"
          type="button"
          class="cv-row"
          :class="{ active: activeFold === rowIdx - 1 }"
          @click="activeFold = rowIdx - 1"
        >
          <span class="cv-lbl">Lượt {{ rowIdx }}</span>
          <div class="cv-blocks">
            <span
              v-for="colIdx in kFolds"
              :key="colIdx"
              class="cv-blk"
              :class="colIdx === rowIdx ? 'val' : 'tr'"
            >
              {{ colIdx === rowIdx ? "Val" : "Train" }}
            </span>
            <span class="cv-blk te">Test (khóa)</span>
          </div>
          <strong class="cv-sc">F1 = {{ visibleFoldScores[rowIdx - 1].toFixed(2) }}</strong>
        </button>
      </div>
      <div class="math-callout">
        <strong>Kết quả {{ kFolds }}-Fold CV:</strong>
        Trung bình <strong>{{ cvMean.toFixed(3) }} ± {{ cvStd.toFixed(3) }}</strong>. Nhờ chạy xoay
        vòng {{ kFolds }} lượt, ta biết model ổn định thật sự chứ không phải ăn may 1 lần chia đẹp!
      </div>
    </div>

    <!-- 6. K-Means & Anomaly -->
    <div v-else-if="activeMode === 'kmeans-anomaly'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-lead">
          Bấm <strong>“+ 1 vòng K-Means”</strong> nhiều lần để thấy 2 tâm cụm (dấu X lớn) tự trôi về
          giữa 2 nhóm dữ liệu mà <strong>không cần nhãn `y`</strong> — đồng thời để ý điểm màu đỏ
          cô lập ở góc dưới phải (ứng viên <strong>Bất thường / Anomaly</strong>!).
        </p>
        <div class="math-presets">
          <button type="button" class="primary" @click="stepKmeans">+ 1 vòng K-Means</button>
          <button type="button" @click="resetKmeans">Đặt lại tâm ban đầu</button>
        </div>
        <div class="math-metrics-row">
          <div class="math-metric">
            <span>Vòng lặp</span>
            <strong>{{ kmeansStep }}</strong>
          </div>
          <div class="math-metric accent">
            <span>Tâm Cụm 1</span>
            <strong>({{ centroids[0].x }}, {{ centroids[0].y }})</strong>
          </div>
          <div class="math-metric warn">
            <span>Tâm Cụm 2</span>
            <strong>({{ centroids[1].x }}, {{ centroids[1].y }})</strong>
          </div>
        </div>
        <div class="math-callout">
          Chú ý: điểm đỏ đơn độc ở góc <code>(8.8, 1.4)</code> vẫn bị K-Means ép vào cụm gần nhất
          và <strong>kéo lệch tâm cụm</strong>! Đó là lý do bài 07.02 (DBSCAN) và 07.04 (Isolation
          Forest) tách riêng điểm nhiễu/bất thường.
        </div>
      </div>

      <div class="math-lab-visual">
        <svg viewBox="0 0 280 170" class="math-svg" aria-label="Phân cụm K-Means 2D và điểm bất thường">
          <line x1="24" y1="158" x2="264" y2="158" stroke="#cbd5e1" stroke-width="1.4" />
          <line x1="24" y1="14" x2="24" y2="158" stroke="#cbd5e1" stroke-width="1.4" />
          <circle
            v-for="(p, idx) in pointClusters"
            :key="idx"
            :cx="kmToSvg(p.x, p.y).sx"
            :cy="kmToSvg(p.x, p.y).sy"
            :r="p.outlier ? 6 : 4.8"
            :fill="p.outlier ? '#dc2626' : p.cluster === 0 ? '#3568e8' : '#ea580c'"
          />
          <g v-for="(c, idx) in centroids" :key="'c' + idx">
            <circle
              :cx="kmToSvg(c.x, c.y).sx"
              :cy="kmToSvg(c.x, c.y).sy"
              r="8"
              fill="none"
              :stroke="idx === 0 ? '#1d4ed8' : '#c2410c'"
              stroke-width="2.2"
            />
            <text
              :x="kmToSvg(c.x, c.y).sx"
              :y="kmToSvg(c.x, c.y).sy + 4"
              text-anchor="middle"
              font-size="11"
              font-weight="800"
              :fill="idx === 0 ? '#1d4ed8' : '#c2410c'"
            >
              ×
            </text>
          </g>
        </svg>
      </div>
    </div>
  </section>
</template>
