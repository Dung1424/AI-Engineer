<script setup lang="ts">
import { computed, ref, watch } from "vue";

export type DeployLabMode =
  | "docker-size"
  | "ci-gate"
  | "scaling-cost"
  | "slo-rollback"
  | "gpu-vram";

const props = defineProps<{
  path: string;
}>();

const LAB_OPTIONS: { id: DeployLabMode; label: string }[] = [
  { id: "docker-size", label: "Docker & Image Size" },
  { id: "ci-gate", label: "CI/CD Release Gate" },
  { id: "scaling-cost", label: "Workers & Chi phí" },
  { id: "slo-rollback", label: "SLO & Rollback" },
  { id: "gpu-vram", label: "GPU VRAM & vLLM" },
];

function inferMode(path: string): DeployLabMode | null {
  if (!path.startsWith("07-deployment-and-mlops/")) return null;
  if (path === "07-deployment-and-mlops/README.md") return "docker-size";
  if (path.includes("01-packaging-and-docker/")) return "docker-size";
  if (path.includes("02-ci-cd-and-testing/")) return "ci-gate";
  if (path.includes("03-serving-and-scaling/")) return "scaling-cost";
  if (path.includes("04-observability-and-portfolio/")) return "slo-rollback";
  if (path.includes("05-gpu-inference-and-vllm/")) return "gpu-vram";
  if (path.includes("06-llmops-and-guardrails/")) return "scaling-cost";
  if (path.includes("07-async-queues-and-production/")) return "slo-rollback";
  if (path.includes("08-ai-system-design-and-capstone/")) return "gpu-vram";
  return null;
}

const inferred = computed(() => inferMode(props.path));
const activeMode = ref<DeployLabMode>(inferred.value ?? "docker-size");

watch(
  () => props.path,
  () => {
    const next = inferMode(props.path);
    if (next) activeMode.value = next;
  },
);

/* ===== 1. Dockerfile & Image Size Optimizer ===== */
const useMultiStage = ref(true);
const useDockerIgnore = ref(true);
const useOnnxRuntime = ref(true);
const useNonRoot = ref(true);

const dockerStats = computed(() => {
  let mb = 150; // python:3.11-slim base
  if (!useMultiStage.value) mb += 620; // gcc + build-essential + pip cache
  if (!useDockerIgnore.value) mb += 480; // .git + outputs + test videos
  mb += useOnnxRuntime.value ? 140 : 2550; // onnxruntime vs full torch+cuda
  const coldStartS = Number((1.2 + mb / 280).toFixed(1));
  return {
    mb,
    coldStartS,
    security: useNonRoot.value ? "Non-root (An toàn)" : "Root (Rủi ro cao!)",
  };
});

/* ===== 2. CI/CD Release Gate ===== */
const ciLint = ref(true);
const ciUnit = ref(true);
const evalRecall = ref(0.91);
const evalAbstain = ref(0.86);

const gateResult = computed(() => {
  const fails: string[] = [];
  if (!ciLint.value) fails.push("Lint / Typecheck thất bại");
  if (!ciUnit.value) fails.push("Unit / Contract Test thất bại");
  if (evalRecall.value < 0.85) fails.push(`Recall@3 (${evalRecall.value.toFixed(2)}) < ngưỡng 0.85`);
  if (evalAbstain.value < 0.8) fails.push(`Abstention (${evalAbstain.value.toFixed(2)}) < ngưỡng 0.80`);
  return { passed: fails.length === 0, fails };
});

/* ===== 3. Workers, RAM & Token Cost Calculator ===== */
const workers = ref(2);
const ramPerWorkerMb = ref(650);
const dailyRequests = ref(5000);
const avgInputTok = ref(1200);
const avgOutputTok = ref(250);
const modelTier = ref<"fast" | "frontier">("fast");

const scalingStats = computed(() => {
  const totalRamGb = ((workers.value * ramPerWorkerMb.value) / 1024).toFixed(2);
  const priceIn = modelTier.value === "fast" ? 0.15 : 3.0;
  const priceOut = modelTier.value === "fast" ? 0.6 : 15.0;
  const monthlyReqs = dailyRequests.value * 30;
  const monthlyUsd =
    ((monthlyReqs * avgInputTok.value) / 1_000_000) * priceIn +
    ((monthlyReqs * avgOutputTok.value) / 1_000_000) * priceOut;
  return {
    totalRamGb,
    monthlyUsd: monthlyUsd.toFixed(2),
    ramWarning: Number(totalRamGb) > 3.5,
  };
});

/* ===== 4. SLO, Drift & Rollback Simulator ===== */
const p95Ms = ref(720);
const errorRatePct = ref(0.4);
const psiDrift = ref(0.08);

const opsVerdict = computed(() => {
  if (errorRatePct.value >= 2.0 || p95Ms.value >= 2500) {
    return {
      level: "CRITICAL — ROLLBACK NGAY",
      bad: true,
      detail: "Tỷ lệ lỗi 5xx hoặc độ trễ p95 vượt ngưỡng SLO nghiêm trọng → cắt traffic quay về revision cũ!",
    };
  }
  if (psiDrift.value >= 0.25) {
    return {
      level: "CẢNH BÁO DRIFT CAO (PSI ≥ 0.25)",
      bad: true,
      detail: "Phân phối đầu vào đã trôi mạnh so với lúc train → cần lấy mẫu gán nhãn kiểm chứng & lên kế hoạch retrain.",
    };
  }
  return {
    level: "ỔN ĐỊNH TRONG NGƯỠNG SLO",
    bad: false,
    detail: "Độ trễ, tỷ lệ lỗi và độ trôi dữ liệu (PSI) đều nằm trong vùng an toàn.",
  };
});

/* ===== 5. GPU VRAM, Quantization & vLLM Simulator ===== */
const modelSizeB = ref<7 | 14 | 32 | 70>(14);
const quantMode = ref<"fp16" | "fp8" | "q4">("q4");
const gpuVramGb = ref<16 | 24 | 40 | 80>(24);
const concurrentUsers = ref(8);

const vramStats = computed(() => {
  const bpp = quantMode.value === "fp16" ? 2.0 : quantMode.value === "fp8" ? 1.0 : 0.6;
  const weightsGb = Number((modelSizeB.value * bpp).toFixed(1));
  const kvCacheGb = Number((0.025 * modelSizeB.value * concurrentUsers.value).toFixed(1));
  const overheadGb = Number((1.4 + 0.08 * weightsGb).toFixed(1));
  const totalGb = Number((weightsGb + kvCacheGb + overheadGb).toFixed(1));
  const fits = totalGb <= gpuVramGb.value;
  return {
    weightsGb,
    kvCacheGb,
    totalGb,
    fits,
    verdict: fits
      ? `VỪA GPU ${gpuVramGb.value} GB (dư ${(gpuVramGb.value - totalGb).toFixed(1)} GB cho KV Cache)`
      : `TRÀN VRAM (+${(totalGb - gpuVramGb.value).toFixed(1)} GB) → Sẽ nổ CUDA OOM!`,
  };
});
</script>

<template>
  <section v-if="inferred" class="math-lab ml-lab deploy-lab" aria-label="Phòng thí nghiệm Triển khai và MLOps tương tác">
    <div class="math-lab-head">
      <div>
        <span class="eyebrow">PHÒNG THÍ NGHIỆM TRIỂN KHAI & MLOPS TƯƠNG TÁC</span>
        <h3>Tối ưu Docker Image, Cổng CI/CD, Tính RAM/Chi phí Token và Cảnh báo SLO</h3>
      </div>
      <div class="math-lab-tabs" role="tablist">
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

    <!-- 1. Docker & Image Size -->
    <div v-if="activeMode === 'docker-size'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label class="lab-check">
          <input v-model="useMultiStage" type="checkbox" />
          <span>Dùng <strong>Multi-stage Build</strong> (loại bỏ gcc & pip cache ~620 MB)</span>
        </label>
        <label class="lab-check">
          <input v-model="useDockerIgnore" type="checkbox" />
          <span>Cấu hình <strong><code>.dockerignore</code></strong> (loại .git, outputs, mẫu thử ~480 MB)</span>
        </label>
        <label class="lab-check">
          <input v-model="useOnnxRuntime" type="checkbox" />
          <span>Chạy suy luận bằng <strong>ONNX Runtime</strong> thay vì gói PyTorch full (~2.4 GB)</span>
        </label>
        <label class="lab-check">
          <input v-model="useNonRoot" type="checkbox" />
          <span>Chạy bằng tài khoản <strong>non-root (<code>USER appuser</code>)</strong></span>
        </label>
      </div>
      <div class="math-lab-visual">
        <div class="math-lab-metrics">
          <div>
            <small>Dung lượng Image ước tính</small>
            <strong>{{ dockerStats.mb.toLocaleString() }} MB</strong>
          </div>
          <div>
            <small>Cold Start ước tính</small>
            <strong>~{{ dockerStats.coldStartS }}s</strong>
          </div>
          <div>
            <small>Quyền Container</small>
            <strong>{{ dockerStats.security }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          Image càng gọn thì kéo container và khởi động (cold start) trên Cloud Run / Kubernetes càng nhanh, giảm rõ rệt thời gian chờ khi scale!
        </p>
      </div>
    </div>

    <!-- 2. CI/CD Release Gate -->
    <div v-else-if="activeMode === 'ci-gate'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label class="lab-check">
          <input v-model="ciLint" type="checkbox" />
          <span>Tầng 1: <code>ruff</code> + <code>vue-tsc</code> (Lint & Typecheck)</span>
        </label>
        <label class="lab-check">
          <input v-model="ciUnit" type="checkbox" />
          <span>Tầng 2: Unit & Contract Tests (Mock LLM, SQLite rollback)</span>
        </label>
        <label>
          <span>Tầng 3: <code>Recall@3</code> trên bộ Gold = <strong>{{ evalRecall.toFixed(2) }}</strong> (ngưỡng ≥ 0.85)</span>
          <input v-model.number="evalRecall" type="range" min="0.60" max="1.00" step="0.01" />
        </label>
        <label>
          <span>Tầng 3: <code>Abstention</code> = <strong>{{ evalAbstain.toFixed(2) }}</strong> (ngưỡng ≥ 0.80)</span>
          <input v-model.number="evalAbstain" type="range" min="0.50" max="1.00" step="0.01" />
        </label>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div
          class="dl-layer-row"
          :class="{ trainable: gateResult.passed }"
          :style="!gateResult.passed ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span>
            {{
              gateResult.passed
                ? "Tất cả cổng chất lượng đều ĐẠT → cho phép build image & deploy canary!"
                : "Các cổng bị chặn: " + gateResult.fails.join(" · ")
            }}
          </span>
          <strong>{{ gateResult.passed ? "CHO PHÁT HÀNH" : "CHẶN DEPLOY" }}</strong>
        </div>
      </div>
    </div>

    <!-- 3. Workers, RAM & Monthly LLM Cost -->
    <div v-else-if="activeMode === 'scaling-cost'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: modelTier === 'fast' }" @click="modelTier = 'fast'">
            Fast LLM (Flash / Mini)
          </button>
          <button :class="{ active: modelTier === 'frontier' }" @click="modelTier = 'frontier'">
            Frontier LLM (Sonnet / Pro)
          </button>
        </div>
        <label>
          <span>Số Uvicorn Workers = <strong>{{ workers }}</strong> (mỗi worker nạp 1 bản model ~{{ ramPerWorkerMb }} MB)</span>
          <input v-model.number="workers" type="range" min="1" max="8" step="1" />
        </label>
        <label>
          <span>Lượt gọi AI / ngày = <strong>{{ dailyRequests.toLocaleString() }}</strong> (TB 1,200 in / 250 out token)</span>
          <input v-model.number="dailyRequests" type="range" min="500" max="50000" step="500" />
        </label>
      </div>
      <div class="math-lab-visual">
        <div class="math-lab-metrics">
          <div>
            <small>Tổng RAM tiến trình</small>
            <strong>{{ scalingStats.totalRamGb }} GB</strong>
          </div>
          <div>
            <small>Chi phí LLM / tháng</small>
            <strong>~{{ scalingStats.monthlyUsd }} USD</strong>
          </div>
        </div>
        <p class="math-lab-note">
          {{
            scalingStats.ramWarning
              ? "Cảnh báo OOM: Tăng số worker sẽ nhân bản trọng số model trong RAM theo số worker — coi chừng tràn RAM trên container 4 GB!"
              : "So sánh Fast LLM vs Frontier LLM để thấy chỉ cần điều tuyến 80% câu dễ sang Fast LLM đã tiết kiệm hàng trăm USD mỗi tháng!"
          }}
        </p>
      </div>
    </div>

    <!-- 4. SLO, Drift & Rollback -->
    <div v-else-if="activeMode === 'slo-rollback'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label>
          <span>Độ trễ <code>p95</code> = <strong>{{ p95Ms }} ms</strong> (ngưỡng báo động ≥ 2500ms)</span>
          <input v-model.number="p95Ms" type="range" min="200" max="3500" step="50" />
        </label>
        <label>
          <span>Tỷ lệ lỗi <code>5xx</code> = <strong>{{ errorRatePct.toFixed(1) }}%</strong> (ngưỡng rollback ≥ 2.0%)</span>
          <input v-model.number="errorRatePct" type="range" min="0" max="5" step="0.2" />
        </label>
        <label>
          <span>Độ trôi dữ liệu <code>PSI</code> = <strong>{{ psiDrift.toFixed(2) }}</strong> (ngưỡng drift nặng ≥ 0.25)</span>
          <input v-model.number="psiDrift" type="range" min="0" max="0.45" step="0.01" />
        </label>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div
          class="dl-layer-row"
          :class="{ trainable: !opsVerdict.bad }"
          :style="opsVerdict.bad ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span>{{ opsVerdict.detail }}</span>
          <strong>{{ opsVerdict.level }}</strong>
        </div>
      </div>
    </div>

    <!-- 5. GPU VRAM, Quantization & vLLM -->
    <div v-else class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button
            v-for="sz in ([7, 14, 32, 70] as const)"
            :key="sz"
            :class="{ active: modelSizeB === sz }"
            @click="modelSizeB = sz"
          >
            {{ sz }}B
          </button>
        </div>
        <div class="lab-preset-row">
          <button :class="{ active: quantMode === 'fp16' }" @click="quantMode = 'fp16'">
            FP16 (2B)
          </button>
          <button :class="{ active: quantMode === 'fp8' }" @click="quantMode = 'fp8'">
            FP8 / INT8 (1B)
          </button>
          <button :class="{ active: quantMode === 'q4' }" @click="quantMode = 'q4'">
            Q4 / AWQ (0.6B)
          </button>
        </div>
        <div class="lab-preset-row">
          <button
            v-for="g in ([16, 24, 40, 80] as const)"
            :key="g"
            :class="{ active: gpuVramGb === g }"
            @click="gpuVramGb = g"
          >
            GPU {{ g }} GB
          </button>
        </div>
        <label>
          <span>Số người dùng đồng thời (vLLM KV Cache) = <strong>{{ concurrentUsers }}</strong></span>
          <input v-model.number="concurrentUsers" type="range" min="1" max="32" step="1" />
        </label>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div class="math-lab-metrics">
          <div>
            <small>Trọng số (Weights)</small>
            <strong>{{ vramStats.weightsGb }} GB</strong>
          </div>
          <div>
            <small>KV Cache ({{ concurrentUsers }} user)</small>
            <strong>{{ vramStats.kvCacheGb }} GB</strong>
          </div>
          <div>
            <small>Tổng VRAM cần</small>
            <strong>{{ vramStats.totalGb }} GB</strong>
          </div>
        </div>
        <div
          class="dl-layer-row"
          :class="{ trainable: vramStats.fits }"
          :style="!vramStats.fits ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span>{{ vramStats.verdict }}</span>
          <strong>{{ vramStats.fits ? "CHẠY MƯỢT" : "OOM" }}</strong>
        </div>
      </div>
    </div>
  </section>
</template>
