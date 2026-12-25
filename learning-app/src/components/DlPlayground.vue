<script setup lang="ts">
import { computed, ref, watch } from "vue";

export type DlLabMode =
  | "neuron-act"
  | "tensor-shape"
  | "autograd-step"
  | "train-debug"
  | "conv-kernel"
  | "transfer-freeze";

const props = defineProps<{
  path: string;
}>();

const LAB_OPTIONS: { id: DlLabMode; label: string }[] = [
  { id: "neuron-act", label: "Neuron & Activation" },
  { id: "tensor-shape", label: "Shape & Tham số" },
  { id: "autograd-step", label: "Autograd & 1 Step" },
  { id: "train-debug", label: "Đường học & Checkpoint" },
  { id: "conv-kernel", label: "Phép trượt Conv2D" },
  { id: "transfer-freeze", label: "Transfer & Freeze" },
];

function inferMode(path: string): DlLabMode | null {
  if (!path.startsWith("04-deep-learning/")) return null;
  if (path === "04-deep-learning/README.md") return "conv-kernel";
  if (path.includes("01-neurons-and-networks/")) return "neuron-act";
  if (path.includes("02-tensors-and-pytorch/")) return "tensor-shape";
  if (path.includes("03-autograd-and-training/")) return "autograd-step";
  if (path.includes("04-validation-and-debugging/")) return "train-debug";
  if (path.includes("05-images-and-cnn/")) return "conv-kernel";
  if (
    path.includes("06-transfer-learning/") ||
    path.includes("07-image-project/") ||
    path.includes("08-serving-and-next-steps/")
  ) {
    return "transfer-freeze";
  }
  return null;
}

const inferred = computed(() => inferMode(props.path));
const activeMode = ref<DlLabMode>(inferred.value ?? "neuron-act");
const showAllTabs = computed(
  () => props.path === "04-deep-learning/README.md" || props.path.endsWith("/README.md"),
);

watch(
  () => props.path,
  () => {
    const next = inferMode(props.path);
    if (next) activeMode.value = next;
  },
);

/* ===== 1. Neuron & Activation ===== */
const nx1 = ref(1.0);
const nx2 = ref(2.0);
const nw1 = ref(2.0);
const nw2 = ref(-1.0);
const nb = ref(1.0);
const actFn = ref<"relu" | "sigmoid" | "tanh">("relu");

function evalAct(fn: "relu" | "sigmoid" | "tanh", z: number): number {
  if (fn === "relu") return Math.max(0, z);
  if (fn === "sigmoid") return 1 / (1 + Math.exp(-z));
  return Math.tanh(z);
}

function evalActGrad(fn: "relu" | "sigmoid" | "tanh", z: number): number {
  if (fn === "relu") return z > 0 ? 1 : 0;
  if (fn === "sigmoid") {
    const s = 1 / (1 + Math.exp(-z));
    return s * (1 - s);
  }
  const t = Math.tanh(z);
  return 1 - t * t;
}

const neuronZ = computed(() => nw1.value * nx1.value + nw2.value * nx2.value + nb.value);
const neuronA = computed(() => evalAct(actFn.value, neuronZ.value));
const neuronGrad = computed(() => evalActGrad(actFn.value, neuronZ.value));

const actCurvePoints = computed(() => {
  const pts: string[] = [];
  for (let i = 0; i <= 60; i++) {
    const z = -5 + (i * 10) / 60;
    const y = evalAct(actFn.value, z);
    const sx = 24 + ((z + 5) / 10) * 212;
    const clampedY = Math.max(-1.2, Math.min(5, y));
    const sy = actFn.value === "relu"
      ? 148 - (clampedY / 5) * 124
      : 100 - clampedY * 62;
    pts.push(`${sx.toFixed(1)},${sy.toFixed(1)}`);
  }
  return pts.join(" ");
});

const actDot = computed(() => {
  const zClamped = Math.max(-5, Math.min(5, neuronZ.value));
  const y = evalAct(actFn.value, zClamped);
  const sx = 24 + ((zClamped + 5) / 10) * 212;
  const sy = actFn.value === "relu"
    ? 148 - (Math.min(5, y) / 5) * 124
    : 100 - y * 62;
  return { sx, sy };
});

/* ===== 2. Tensor Shape & Parameter Counter ===== */
const batchN = ref(16);
const imgC = ref(1);
const imgSize = ref(8);
const hiddenDim = ref(32);
const numClasses = ref(10);

const flatFeatures = computed(() => imgC.value * imgSize.value * imgSize.value);
const layer1Params = computed(() => flatFeatures.value * hiddenDim.value + hiddenDim.value);
const layer2Params = computed(() => hiddenDim.value * numClasses.value + numClasses.value);
const totalParams = computed(() => layer1Params.value + layer2Params.value);
const activationFloats = computed(
  () => batchN.value * (flatFeatures.value + hiddenDim.value + numClasses.value),
);

/* ===== 3. Autograd & 1 Training Step ===== */
const agX = 1.0;
const agY = 3.0;
const agW = ref(1.0);
const agB = ref(0.0);
const agLr = ref(0.15);
const agForgetZeroGrad = ref(false);
const agAccGradW = ref(0.0);
const agAccGradB = ref(0.0);
const agHistory = ref<{ step: number; w: number; b: number; loss: number }[]>([
  { step: 0, w: 1.0, b: 0.0, loss: 4.0 },
]);

const agYhat = computed(() => agW.value * agX + agB.value);
const agLoss = computed(() => (agYhat.value - agY) ** 2);
const agGradWNow = computed(() => 2 * (agYhat.value - agY) * agX);
const agGradBNow = computed(() => 2 * (agYhat.value - agY));

function runAutogradStep() {
  const gw = agGradWNow.value;
  const gb = agGradBNow.value;
  if (agForgetZeroGrad.value) {
    agAccGradW.value += gw;
    agAccGradB.value += gb;
  } else {
    agAccGradW.value = gw;
    agAccGradB.value = gb;
  }
  const nextW = agW.value - agLr.value * agAccGradW.value;
  const nextB = agB.value - agLr.value * agAccGradB.value;
  agW.value = Number(Math.max(-20, Math.min(20, nextW)).toFixed(4));
  agB.value = Number(Math.max(-20, Math.min(20, nextB)).toFixed(4));
  const nextLoss = (agW.value * agX + agB.value - agY) ** 2;
  agHistory.value = [
    ...agHistory.value.slice(-11),
    {
      step: agHistory.value[agHistory.value.length - 1].step + 1,
      w: agW.value,
      b: agB.value,
      loss: Number(nextLoss.toFixed(4)),
    },
  ];
}

function resetAutograd() {
  agW.value = 1.0;
  agB.value = 0.0;
  agAccGradW.value = 0.0;
  agAccGradB.value = 0.0;
  agHistory.value = [{ step: 0, w: 1.0, b: 0.0, loss: 4.0 }];
}

/* ===== 4. Learning Curves & Checkpoint ===== */
const lrPreset = ref<"good" | "too_small" | "too_high">("good");
const dropoutRate = ref(0.2);
const selectedEpoch = ref(6);

const curveData = computed(() => {
  const epochs = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
  return epochs.map((ep) => {
    let tr = 1.8;
    let va = 1.9;
    if (lrPreset.value === "too_small") {
      tr = 2.25 - ep * 0.055;
      va = 2.28 - ep * 0.05;
    } else if (lrPreset.value === "too_high") {
      tr = ep <= 3 ? 2.1 + ep * 0.45 : 3.6 + (ep % 2 === 0 ? 0.65 : -0.4);
      va = tr + 0.35;
    } else {
      const reg = dropoutRate.value;
      tr = 2.1 * Math.exp(-0.34 * ep) + 0.06 + reg * 0.22;
      const overfitStart = 5 + reg * 7;
      const overfitPenalty = ep > overfitStart ? (ep - overfitStart) * (0.095 - reg * 0.09) : 0;
      va = 2.15 * Math.exp(-0.3 * ep) + 0.14 + reg * 0.08 + Math.max(0, overfitPenalty);
    }
    return {
      ep,
      tr: Number(Math.min(4.5, tr).toFixed(3)),
      va: Number(Math.min(4.5, va).toFixed(3)),
    };
  });
});

const bestCheckpoint = computed(() =>
  curveData.value.reduce((best, cur) => (cur.va < best.va ? cur : best), curveData.value[0]),
);

const trainPolyline = computed(() =>
  curveData.value
    .map((d, i) => `${(24 + (i * 212) / 11).toFixed(1)},${(145 - (d.tr / 4.5) * 120).toFixed(1)}`)
    .join(" "),
);
const valPolyline = computed(() =>
  curveData.value
    .map((d, i) => `${(24 + (i * 212) / 11).toFixed(1)},${(145 - (d.va / 4.5) * 120).toFixed(1)}`)
    .join(" "),
);
const bestDotPos = computed(() => {
  const idx = bestCheckpoint.value.ep - 1;
  return {
    x: 24 + (idx * 212) / 11,
    y: 145 - (bestCheckpoint.value.va / 4.5) * 120,
  };
});

/* ===== 5. Interactive Conv2D Kernel Slider ===== */
const baseGrid = [
  [1, 2, 3, 1],
  [4, 5, 6, 2],
  [2, 3, 5, 6],
  [1, 1, 2, 4],
];

type KernelPreset = "diag" | "v_edge" | "h_edge" | "avg";
const kernelPreset = ref<KernelPreset>("diag");
const convPad = ref(0);
const convStride = ref(1);
const selectedOutRow = ref(0);
const selectedOutCol = ref(0);

const kernelMatrix = computed<number[][]>(() => {
  if (kernelPreset.value === "diag") return [[1, 0], [0, -1]];
  if (kernelPreset.value === "v_edge") return [[-1, 1], [-1, 1]];
  if (kernelPreset.value === "h_edge") return [[1, 1], [-1, -1]];
  return [[0.25, 0.25], [0.25, 0.25]];
});

const paddedGrid = computed<number[][]>(() => {
  const p = convPad.value;
  if (p === 0) return baseGrid;
  const size = 4 + 2 * p;
  const g: number[][] = Array.from({ length: size }, () => Array(size).fill(0));
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      g[r + p][c + p] = baseGrid[r][c];
    }
  }
  return g;
});

const convOutSize = computed(() => Math.floor((4 + 2 * convPad.value - 2) / convStride.value) + 1);

watch([convPad, convStride], () => {
  if (selectedOutRow.value >= convOutSize.value) selectedOutRow.value = 0;
  if (selectedOutCol.value >= convOutSize.value) selectedOutCol.value = 0;
});

const convOutput = computed<number[][]>(() => {
  const n = convOutSize.value;
  const g = paddedGrid.value;
  const k = kernelMatrix.value;
  const s = convStride.value;
  const out: number[][] = [];
  for (let r = 0; r < n; r++) {
    const row: number[] = [];
    for (let c = 0; c < n; c++) {
      const sr = r * s;
      const sc = c * s;
      const val =
        g[sr][sc] * k[0][0] +
        g[sr][sc + 1] * k[0][1] +
        g[sr + 1][sc] * k[1][0] +
        g[sr + 1][sc + 1] * k[1][1];
      row.push(Number(val.toFixed(2)));
    }
    out.push(row);
  }
  return out;
});

const activePatchCalc = computed(() => {
  const sr = selectedOutRow.value * convStride.value;
  const sc = selectedOutCol.value * convStride.value;
  const g = paddedGrid.value;
  const k = kernelMatrix.value;
  const terms = [
    `${g[sr][sc]}×(${k[0][0]})`,
    `${g[sr][sc + 1]}×(${k[0][1]})`,
    `${g[sr + 1][sc]}×(${k[1][0]})`,
    `${g[sr + 1][sc + 1]}×(${k[1][1]})`,
  ];
  const val = convOutput.value[selectedOutRow.value]?.[selectedOutCol.value] ?? 0;
  return `${terms.join(" + ")} = ${val}`;
});

function isInActivePatch(r: number, c: number): boolean {
  const sr = selectedOutRow.value * convStride.value;
  const sc = selectedOutCol.value * convStride.value;
  return r >= sr && r <= sr + 1 && c >= sc && c <= sc + 1;
}

/* ===== 6. Transfer Learning & Freeze ===== */
const transferStrategy = ref<"head_only" | "finetune_top" | "from_scratch">("head_only");
const forgetBnEval = ref(false);

const RESNET_LAYERS = [
  { id: "stem", name: "Conv1 + BN Stem", params: 9536, stage: "backbone" },
  { id: "l1", name: "Layer 1 (cạnh & màu cơ bản)", params: 147968, stage: "backbone" },
  { id: "l2", name: "Layer 2 (hoa văn & góc)", params: 525568, stage: "backbone" },
  { id: "l3", name: "Layer 3 (bộ phận vật thể)", params: 2099712, stage: "backbone" },
  { id: "l4", name: "Layer 4 (đặc trưng ngữ nghĩa cao)", params: 8393728, stage: "top" },
  { id: "fc", name: "FC Head Linear(512 → 10)", params: 5130, stage: "head" },
];

const transferSummary = computed(() => {
  let trainable = 0;
  let frozen = 0;
  const layers = RESNET_LAYERS.map((layer) => {
    const isTrainable =
      transferStrategy.value === "from_scratch" ||
      layer.stage === "head" ||
      (transferStrategy.value === "finetune_top" && layer.stage === "top");
    if (isTrainable) trainable += layer.params;
    else frozen += layer.params;
    return { ...layer, isTrainable };
  });
  const total = trainable + frozen;
  return {
    layers,
    trainable,
    frozen,
    total,
    pct: ((trainable / total) * 100).toFixed(2),
    lrHint:
      transferStrategy.value === "head_only"
        ? "1e-3 (chỉ cập nhật Head 5,130 tham số)"
        : transferStrategy.value === "finetune_top"
          ? "1e-4 cho Layer 4 · 1e-3 cho Head (nhỏ để giữ tri thức cũ)"
          : "1e-3 + Cosine LR (cần nhiều ảnh để tránh overfit)",
  };
});
</script>

<template>
  <section v-if="inferred" class="math-lab ml-lab dl-lab" aria-label="Phòng thí nghiệm Deep Learning tương tác">
    <div class="math-lab-head">
      <div>
        <span class="eyebrow">PHÒNG THÍ NGHIỆM DEEP LEARNING TƯƠNG TÁC</span>
        <h3>Chạm vào neuron, tensor, gradient và phép trượt Conv2D</h3>
      </div>
      <div v-if="showAllTabs" class="math-lab-tabs" role="tablist">
        <button
          v-for="opt in LAB_OPTIONS"
          :key="opt.id"
          role="tab"
          :aria-selected="activeMode === opt.id"
          :class="{ active: activeMode === opt.id }"
          @click="activeMode = opt.id"
        >
          {{ opt.label }}
        </button>
      </div>
      <div v-else class="math-lab-tabs" role="tablist">
        <button
          v-for="opt in LAB_OPTIONS"
          :key="opt.id"
          role="tab"
          :aria-selected="activeMode === opt.id"
          :class="{ active: activeMode === opt.id }"
          @click="activeMode = opt.id"
        >
          {{ opt.label }}
        </button>
      </div>
    </div>

    <!-- 1. Neuron & Activation -->
    <div v-if="activeMode === 'neuron-act'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: actFn === 'relu' }" @click="actFn = 'relu'">ReLU</button>
          <button :class="{ active: actFn === 'sigmoid' }" @click="actFn = 'sigmoid'">Sigmoid</button>
          <button :class="{ active: actFn === 'tanh' }" @click="actFn = 'tanh'">Tanh</button>
        </div>
        <label>
          <span>Đầu vào x₁ = <strong>{{ nx1.toFixed(1) }}</strong> · Trọng số w₁ = <strong>{{ nw1.toFixed(1) }}</strong></span>
          <input v-model.number="nw1" type="range" min="-3" max="3" step="0.5" />
        </label>
        <label>
          <span>Đầu vào x₂ = <strong>{{ nx2.toFixed(1) }}</strong> · Trọng số w₂ = <strong>{{ nw2.toFixed(1) }}</strong></span>
          <input v-model.number="nw2" type="range" min="-3" max="3" step="0.5" />
        </label>
        <label>
          <span>Bias b = <strong>{{ nb.toFixed(1) }}</strong></span>
          <input v-model.number="nb" type="range" min="-4" max="4" step="0.5" />
        </label>
        <div class="math-lab-metrics">
          <div>
            <small>Tổng tuyến tính z</small>
            <strong>{{ neuronZ.toFixed(2) }}</strong>
          </div>
          <div>
            <small>Đầu ra {{ actFn }}(z)</small>
            <strong>{{ neuronA.toFixed(3) }}</strong>
          </div>
          <div>
            <small>Đạo hàm cục bộ</small>
            <strong>{{ neuronGrad.toFixed(3) }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          {{
            actFn === "relu" && neuronZ <= 0
              ? "Chú ý: z ≤ 0 khiến ReLU(z) = 0 và đạo hàm = 0 (Dead ReLU — gradient dừng truyền qua neuron này)."
              : actFn !== "relu" && Math.abs(neuronZ) >= 3.5
                ? "Chú ý: |z| lớn rơi vào vùng bão hòa nên đạo hàm tiệm cận 0 (Vanishing Gradient)."
                : `Công thức: z = (${nw1})×(${nx1}) + (${nw2})×(${nx2}) + (${nb}) = ${neuronZ.toFixed(2)} → kích hoạt phi tuyến.`
          }}
        </p>
      </div>
      <div class="math-lab-visual">
        <svg viewBox="0 0 260 175" role="img" aria-label="Đồ thị hàm kích hoạt">
          <line x1="24" y1="148" x2="236" y2="148" stroke="#cbd5e1" stroke-width="1" />
          <line x1="130" y1="18" x2="130" y2="155" stroke="#cbd5e1" stroke-width="1" stroke-dasharray="3 3" />
          <polyline :points="actCurvePoints" fill="none" stroke="#2563eb" stroke-width="2.5" />
          <circle :cx="actDot.sx" :cy="actDot.sy" r="6" fill="#dc2626" />
          <text x="134" y="28" font-size="10" fill="#64748b">z = 0</text>
          <text x="26" y="166" font-size="10" fill="#64748b">z = -5</text>
          <text x="208" y="166" font-size="10" fill="#64748b">z = +5</text>
        </svg>
      </div>
    </div>

    <!-- 2. Tensor Shape & Parameters -->
    <div v-else-if="activeMode === 'tensor-shape'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label>
          <span>Batch size N = <strong>{{ batchN }}</strong> (thử đổi N và nhìn số tham số!)</span>
          <input v-model.number="batchN" type="range" min="1" max="64" step="1" />
        </label>
        <label>
          <span>Số kênh ảnh C = <strong>{{ imgC }}</strong> (1 = xám, 3 = RGB)</span>
          <input v-model.number="imgC" type="range" min="1" max="3" step="2" />
        </label>
        <label>
          <span>Cạnh ảnh H = W = <strong>{{ imgSize }}</strong> px</span>
          <input v-model.number="imgSize" type="range" min="4" max="32" step="4" />
        </label>
        <label>
          <span>Lớp ẩn Hidden = <strong>{{ hiddenDim }}</strong> · Số lớp K = <strong>{{ numClasses }}</strong></span>
          <input v-model.number="hiddenDim" type="range" min="8" max="128" step="8" />
        </label>
        <p class="math-lab-note">
          Đổi Batch size <strong>N</strong> chỉ làm tăng bộ nhớ activation (tỷ lệ thuận với N), còn <strong>tổng số tham số mạng KHÔNG ĐỔI</strong>.
        </p>
      </div>
      <div class="math-lab-visual dl-shape-flow">
        <div class="dl-shape-card">
          <small>1. Input Batch (NCHW)</small>
          <code>[{{ batchN }}, {{ imgC }}, {{ imgSize }}, {{ imgSize }}]</code>
        </div>
        <div class="dl-shape-arrow">↓ Flatten(start_dim=1)</div>
        <div class="dl-shape-card">
          <small>2. Vector đặc trưng</small>
          <code>[{{ batchN }}, {{ flatFeatures }}]</code>
        </div>
        <div class="dl-shape-arrow">↓ Linear({{ flatFeatures }} → {{ hiddenDim }}) + ReLU</div>
        <div class="dl-shape-card">
          <small>3. Lớp ẩn · {{ layer1Params.toLocaleString() }} tham số</small>
          <code>[{{ batchN }}, {{ hiddenDim }}]</code>
        </div>
        <div class="dl-shape-arrow">↓ Linear({{ hiddenDim }} → {{ numClasses }})</div>
        <div class="dl-shape-card accent">
          <small>4. Logits · {{ layer2Params.toLocaleString() }} tham số</small>
          <code>[{{ batchN }}, {{ numClasses }}]</code>
        </div>
        <div class="math-lab-metrics">
          <div>
            <small>Tổng tham số học</small>
            <strong>{{ totalParams.toLocaleString() }}</strong>
          </div>
          <div>
            <small>Activation (floats/batch)</small>
            <strong>{{ activationFloats.toLocaleString() }}</strong>
          </div>
        </div>
      </div>
    </div>

    <!-- 3. Autograd & 1 Training Step -->
    <div v-else-if="activeMode === 'autograd-step'" class="math-lab-grid">
      <div class="math-lab-controls">
        <p class="math-lab-note">
          Bài toán 1 mẫu: <code>x = 1, y = 3, L = (w·x + b − y)²</code>. Khởi đầu <code>w=1, b=0</code> (Loss = 4.0).
        </p>
        <label>
          <span>Learning rate η = <strong>{{ agLr.toFixed(2) }}</strong></span>
          <input v-model.number="agLr" type="range" min="0.05" max="0.65" step="0.05" />
        </label>
        <label class="lab-check">
          <input v-model="agForgetZeroGrad" type="checkbox" />
          <span>Mô phỏng lỗi <strong>quên <code>optimizer.zero_grad()</code></strong> (cộng dồn gradient)</span>
        </label>
        <div class="lab-preset-row">
          <button class="active" @click="runAutogradStep">Chạy 1 Step (backward + step)</button>
          <button @click="resetAutograd">Đặt lại</button>
        </div>
        <div class="math-lab-metrics">
          <div>
            <small>w hiện tại</small>
            <strong>{{ agW.toFixed(3) }}</strong>
          </div>
          <div>
            <small>b hiện tại</small>
            <strong>{{ agB.toFixed(3) }}</strong>
          </div>
          <div>
            <small>Loss hiện tại</small>
            <strong>{{ agLoss.toFixed(4) }}</strong>
          </div>
        </div>
      </div>
      <div class="math-lab-visual">
        <div class="dl-step-log">
          <div class="dl-step-head">
            <span>Bước</span><span>w</span><span>b</span><span>Loss</span>
          </div>
          <div v-for="row in agHistory.slice(-6)" :key="row.step" class="dl-step-row">
            <span>#{{ row.step }}</span>
            <span>{{ row.w.toFixed(2) }}</span>
            <span>{{ row.b.toFixed(2) }}</span>
            <strong :class="{ warn: row.loss > 6 }">{{ row.loss.toFixed(3) }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          Gradient hiện tại: <code>∂L/∂w = {{ agGradWNow.toFixed(2) }}</code>, <code>∂L/∂b = {{ agGradBNow.toFixed(2) }}</code>.
          {{ agForgetZeroGrad ? "Gradient đang bị cộng dồn vì thiếu zero_grad() nên dễ vượt lố!" : "Mỗi bước xóa gradient cũ rồi cập nhật theo hướng giảm Loss." }}
        </p>
      </div>
    </div>

    <!-- 4. Learning Curve & Checkpoint -->
    <div v-else-if="activeMode === 'train-debug'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: lrPreset === 'good' }" @click="lrPreset = 'good'">LR chuẩn (1e-3)</button>
          <button :class="{ active: lrPreset === 'too_small' }" @click="lrPreset = 'too_small'">LR quá nhỏ</button>
          <button :class="{ active: lrPreset === 'too_high' }" @click="lrPreset = 'too_high'">LR quá lớn</button>
        </div>
        <label>
          <span>Dropout = <strong>{{ dropoutRate.toFixed(2) }}</strong> (chỉ tác dụng khi <code>model.train()</code>)</span>
          <input v-model.number="dropoutRate" type="range" min="0" max="0.5" step="0.05" :disabled="lrPreset !== 'good'" />
        </label>
        <label>
          <span>Soi Epoch #<strong>{{ selectedEpoch }}</strong></span>
          <input v-model.number="selectedEpoch" type="range" min="1" max="12" step="1" />
        </label>
        <div class="math-lab-metrics">
          <div>
            <small>Train Loss (Ep {{ selectedEpoch }})</small>
            <strong>{{ curveData[selectedEpoch - 1].tr }}</strong>
          </div>
          <div>
            <small>Val Loss (Ep {{ selectedEpoch }})</small>
            <strong>{{ curveData[selectedEpoch - 1].va }}</strong>
          </div>
          <div>
            <small>Best Val Checkpoint</small>
            <strong>Ep {{ bestCheckpoint.ep }} ({{ bestCheckpoint.va }})</strong>
          </div>
        </div>
      </div>
      <div class="math-lab-visual">
        <svg viewBox="0 0 260 175" role="img" aria-label="Đường cong Train và Validation Loss">
          <line x1="24" y1="145" x2="236" y2="145" stroke="#cbd5e1" stroke-width="1" />
          <line x1="24" y1="20" x2="24" y2="145" stroke="#cbd5e1" stroke-width="1" />
          <polyline :points="trainPolyline" fill="none" stroke="#2563eb" stroke-width="2.2" />
          <polyline :points="valPolyline" fill="none" stroke="#f59e0b" stroke-width="2.4" />
          <circle :cx="bestDotPos.x" :cy="bestDotPos.y" r="5.5" fill="#16a34a" />
          <text x="32" y="24" font-size="10" fill="#2563eb">— Train Loss</text>
          <text x="108" y="24" font-size="10" fill="#d97706">— Val Loss</text>
          <text x="172" y="24" font-size="10" fill="#16a34a">● Best Val</text>
          <text x="24" y="162" font-size="10" fill="#64748b">Ep 1</text>
          <text x="210" y="162" font-size="10" fill="#64748b">Ep 12</text>
        </svg>
        <p class="math-lab-note">
          Khôi phục checkpoint tại <strong>Epoch {{ bestCheckpoint.ep }}</strong> (Val Loss thấp nhất) thay vì lấy mù quáng Epoch cuối cùng.
        </p>
      </div>
    </div>

    <!-- 5. Conv2D Kernel Slider -->
    <div v-else-if="activeMode === 'conv-kernel'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: kernelPreset === 'diag' }" @click="kernelPreset = 'diag'">Chéo [[1,0],[0,-1]]</button>
          <button :class="{ active: kernelPreset === 'v_edge' }" @click="kernelPreset = 'v_edge'">Cạnh dọc</button>
          <button :class="{ active: kernelPreset === 'h_edge' }" @click="kernelPreset = 'h_edge'">Cạnh ngang</button>
          <button :class="{ active: kernelPreset === 'avg' }" @click="kernelPreset = 'avg'">Làm mờ (Avg)</button>
        </div>
        <div class="lab-preset-row">
          <button :class="{ active: convPad === 0 }" @click="convPad = 0">Padding = 0</button>
          <button :class="{ active: convPad === 1 }" @click="convPad = 1">Padding = 1</button>
          <button :class="{ active: convStride === 1 }" @click="convStride = 1">Stride = 1</button>
          <button :class="{ active: convStride === 2 }" @click="convStride = 2">Stride = 2</button>
        </div>
        <div class="math-lab-metrics">
          <div>
            <small>Input (H×W)</small>
            <strong>4×4 (pad {{ convPad }})</strong>
          </div>
          <div>
            <small>Kernel (K×K)</small>
            <strong>2×2</strong>
          </div>
          <div>
            <small>Output Shape</small>
            <strong>{{ convOutSize }}×{{ convOutSize }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          Ô đang chọn <code>[{{ selectedOutRow }}, {{ selectedOutCol }}]</code>: <strong>{{ activePatchCalc }}</strong>.<br />
          Bấm vào từng ô ở lưới kết quả bên phải để soi vùng ảnh đầu vào tương ứng!
        </p>
      </div>
      <div class="math-lab-visual dl-conv-wrap">
        <div>
          <small class="dl-grid-title">Ảnh đầu vào ({{ paddedGrid.length }}×{{ paddedGrid.length }})</small>
          <div
            class="dl-pixel-grid"
            :style="{ gridTemplateColumns: `repeat(${paddedGrid.length}, 1fr)` }"
          >
            <template v-for="(row, r) in paddedGrid" :key="'r' + r">
              <div
                v-for="(val, c) in row"
                :key="'c' + r + '-' + c"
                class="dl-cell"
                :class="{
                  highlight: isInActivePatch(r, c),
                  pad: convPad > 0 && (r === 0 || c === 0 || r === paddedGrid.length - 1 || c === paddedGrid.length - 1),
                }"
              >
                {{ val }}
              </div>
            </template>
          </div>
        </div>
        <div>
          <small class="dl-grid-title">Feature Map đầu ra ({{ convOutSize }}×{{ convOutSize }})</small>
          <div
            class="dl-pixel-grid"
            :style="{ gridTemplateColumns: `repeat(${convOutSize}, 1fr)` }"
          >
            <template v-for="(row, r) in convOutput" :key="'or' + r">
              <button
                v-for="(val, c) in row"
                :key="'oc' + r + '-' + c"
                class="dl-cell out"
                :class="{ selected: r === selectedOutRow && c === selectedOutCol }"
                @click="selectedOutRow = r; selectedOutCol = c"
              >
                {{ val }}
              </button>
            </template>
          </div>
        </div>
      </div>
    </div>

    <!-- 6. Transfer Learning & Freeze -->
    <div v-else class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: transferStrategy === 'head_only' }" @click="transferStrategy = 'head_only'">
            Đóng băng Backbone
          </button>
          <button :class="{ active: transferStrategy === 'finetune_top' }" @click="transferStrategy = 'finetune_top'">
            Fine-tune Layer 4 + Head
          </button>
          <button :class="{ active: transferStrategy === 'from_scratch' }" @click="transferStrategy = 'from_scratch'">
            Train toàn bộ
          </button>
        </div>
        <label class="lab-check">
          <input v-model="forgetBnEval" type="checkbox" />
          <span>Quên đặt <code>backbone.eval()</code> khi đóng băng BatchNorm</span>
        </label>
        <div class="math-lab-metrics">
          <div>
            <small>Tham số học (Trainable)</small>
            <strong>{{ transferSummary.trainable.toLocaleString() }} ({{ transferSummary.pct }}%)</strong>
          </div>
          <div>
            <small>Tham số đóng băng</small>
            <strong>{{ transferSummary.frozen.toLocaleString() }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          <strong>Gợi ý LR:</strong> {{ transferSummary.lrHint }}.
          {{
            forgetBnEval && transferStrategy === "head_only"
              ? " Cảnh báo: tắt requires_grad CHƯA ngăn BatchNorm cập nhật running_mean/running_var nếu vẫn để train() mode!"
              : ""
          }}
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div
          v-for="layer in transferSummary.layers"
          :key="layer.id"
          class="dl-layer-row"
          :class="{ trainable: layer.isTrainable, frozen: !layer.isTrainable }"
        >
          <span>{{ layer.name }}</span>
          <strong>
            {{ layer.isTrainable ? "HỌC" : "ĐÓNG BĂNG" }} · {{ layer.params.toLocaleString() }}
          </strong>
        </div>
      </div>
    </div>
  </section>
</template>
