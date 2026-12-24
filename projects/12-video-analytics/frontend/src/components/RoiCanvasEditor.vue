<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import type { ObjectClassOption, RuleType, VideoAsset } from "../types";

const props = defineProps<{
  video: VideoAsset;
  classes: ObjectClassOption[];
}>();

const emit = defineEmits<{
  (
    e: "save-rule",
    payload: {
      name: string;
      rule_type: RuleType;
      points: [number, number][];
      target_classes: string[];
      min_dwell_sec: number;
      cooldown_sec: number;
      real_width_m?: number;
      real_length_m?: number;
      speed_limit_kmh?: number;
      color: string;
    },
  ): void;
  (e: "delete-rule", ruleId: string): void;
}>();

const canvasRef = ref<HTMLCanvasElement | null>(null);
const ruleType = ref<RuleType>("polygon_intrusion");
const ruleName = ref("Vùng cấm mới");
const selectedClasses = ref<string[]>(["person"]);
const minDwellSec = ref<number>(1.5);
const cooldownSec = ref<number>(4.0);
const realWidthM = ref<number>(20.0);
const realLengthM = ref<number>(40.0);
const speedLimitKmh = ref<number>(80.0);
const ruleColor = ref<string>("#ef4444");
const draftPoints = ref<[number, number][]>([]);
let bgImage: HTMLImageElement | null = null;

const activeProfile = computed(() => props.video.analytics_profile ?? "mixed");

const supportsSpeedZone = computed(
  () => activeProfile.value === "traffic" || activeProfile.value === "mixed",
);

const supportsFallZone = computed(
  () => activeProfile.value === "fall_safety" || activeProfile.value === "people",
);

const supportsFaceZone = computed(() => activeProfile.value === "face_analytics");

const profileClasses = computed(() => {
  if (activeProfile.value === "traffic") {
    return props.classes.filter((c) =>
      ["car", "truck", "bus", "motorcycle", "bicycle"].includes(c.id),
    );
  }
  if (activeProfile.value === "fall_safety" || activeProfile.value === "face_analytics") {
    return props.classes.filter((c) => c.id === "person");
  }
  if (activeProfile.value === "people") {
    return props.classes.filter((c) => ["person", "backpack"].includes(c.id));
  }
  return props.classes;
});

function syncDefaultsForProfile() {
  if (activeProfile.value === "traffic") {
    selectedClasses.value = ["car", "truck", "bus", "motorcycle"];
    if (ruleType.value === "fall_zone" || ruleType.value === "face_zone") {
      switchRuleType("tripwire_line");
    } else if (ruleType.value === "polygon_intrusion") {
      ruleName.value = "Làn cấm dừng / đỗ";
    }
  } else if (activeProfile.value === "fall_safety") {
    selectedClasses.value = ["person"];
    switchRuleType("fall_zone");
  } else if (activeProfile.value === "face_analytics") {
    selectedClasses.value = ["person"];
    switchRuleType("face_zone");
  } else if (activeProfile.value === "people") {
    selectedClasses.value = ["person"];
    if (ruleType.value === "speed_zone" || ruleType.value === "face_zone") {
      switchRuleType("polygon_intrusion");
    }
  } else {
    selectedClasses.value = ["person", "car"];
  }
}

// Giữ đúng tỉ lệ khung hình thật của video (hỗ trợ cả video ngang 16:9 và video dọc 9:16)
const canvasSize = computed(() => {
  const vw = Math.max(1, props.video.width || 960);
  const vh = Math.max(1, props.video.height || 540);
  const maxW = 960;
  const maxH = 720;
  const scale = Math.min(maxW / vw, maxH / vh);
  return {
    width: Math.max(240, Math.round(vw * scale)),
    height: Math.max(240, Math.round(vh * scale)),
  };
});

function drawTripwireDirection(
  ctx: CanvasRenderingContext2D,
  p1: [number, number],
  p2: [number, number],
) {
  const dx = p2[0] - p1[0];
  const dy = p2[1] - p1[1];
  const len = Math.hypot(dx, dy);
  if (len < 12) return;
  const nx = -dy / len;
  const ny = dx / len;
  const mx = (p1[0] + p2[0]) / 2;
  const my = (p1[1] + p2[1]) / 2;
  const arrowLen = 34;
  const tx = mx + nx * arrowLen;
  const ty = my + ny * arrowLen;

  ctx.save();
  ctx.strokeStyle = "#4ade80";
  ctx.fillStyle = "#4ade80";
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(mx, my);
  ctx.lineTo(tx, ty);
  ctx.stroke();

  // Mũi tên chỉ hướng IN
  const angle = Math.atan2(ny, nx);
  ctx.beginPath();
  ctx.moveTo(tx, ty);
  ctx.lineTo(tx - 9 * Math.cos(angle - Math.PI / 6), ty - 9 * Math.sin(angle - Math.PI / 6));
  ctx.lineTo(tx - 9 * Math.cos(angle + Math.PI / 6), ty - 9 * Math.sin(angle + Math.PI / 6));
  ctx.closePath();
  ctx.fill();

  ctx.font = "700 12px system-ui, sans-serif";
  ctx.fillStyle = "#052e16";
  ctx.fillRect(tx - 12, ty - 9, 24, 16);
  ctx.fillStyle = "#bbf7d0";
  ctx.fillText("IN", tx - 7, ty + 3);

  const ox = mx - nx * 24;
  const oy = my - ny * 24;
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(ox - 16, oy - 9, 32, 16);
  ctx.fillStyle = "#cbd5e1";
  ctx.fillText("OUT", ox - 12, oy + 3);
  ctx.restore();
}

const canSave = computed(() => {
  if (!ruleName.value.trim() || selectedClasses.value.length === 0) return false;
  if (ruleType.value === "tripwire_line") return draftPoints.value.length === 2;
  if (ruleType.value === "speed_zone") return draftPoints.value.length === 4;
  return draftPoints.value.length >= 3;
});

function toggleClass(clsId: string) {
  if (selectedClasses.value.includes(clsId)) {
    if (selectedClasses.value.length > 1) {
      selectedClasses.value = selectedClasses.value.filter((c) => c !== clsId);
    }
  } else {
    selectedClasses.value = [...selectedClasses.value, clsId];
  }
}

function switchRuleType(next: RuleType) {
  ruleType.value = next;
  draftPoints.value = [];
  if (next === "tripwire_line") {
    ruleName.value = "Vạch đếm mới";
    ruleColor.value = "#38bdf8";
    minDwellSec.value = 0;
  } else if (next === "speed_zone") {
    ruleName.value = "Vùng đo tốc độ mặt đường";
    ruleColor.value = "#f59e0b";
    minDwellSec.value = 0;
    selectedClasses.value = ["car", "truck", "bus", "motorcycle"];
  } else if (next === "fall_zone") {
    ruleName.value = "Khu vực giám sát té ngã & bất động";
    ruleColor.value = "#f43f5e";
    minDwellSec.value = 1.5;
    cooldownSec.value = 6.0;
    selectedClasses.value = ["person"];
  } else if (next === "face_zone") {
    ruleName.value = "Vùng đo cảm xúc & độ tuổi khách";
    ruleColor.value = "#a855f7";
    minDwellSec.value = 1.5;
    cooldownSec.value = 6.0;
    selectedClasses.value = ["person"];
  } else {
    ruleName.value = "Vùng cấm mới";
    ruleColor.value = "#ef4444";
    minDwellSec.value = 1.5;
  }
  redraw();
}

function redraw() {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  if (bgImage && bgImage.complete && bgImage.naturalWidth > 0) {
    ctx.drawImage(bgImage, 0, 0, w, h);
  } else {
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(0, 0, w, h);
  }

  // Vẽ các luật hiện có
  for (const rule of props.video.rules) {
    const pts = rule.points.map(([nx, ny]) => [nx * w, ny * h] as [number, number]);
    ctx.save();
    ctx.strokeStyle = rule.color;
    ctx.fillStyle = rule.color;
    ctx.lineWidth = 2.5;
    if (
      (rule.rule_type === "polygon_intrusion" ||
        rule.rule_type === "speed_zone" ||
        rule.rule_type === "fall_zone" ||
        rule.rule_type === "face_zone") &&
      pts.length >= 3
    ) {
      ctx.beginPath();
      ctx.moveTo(pts[0]![0], pts[0]![1]);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i]![0], pts[i]![1]);
      ctx.closePath();
      ctx.globalAlpha = 0.22;
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.stroke();
      if (rule.rule_type === "speed_zone") {
        pts.forEach(([px, py], idx) => {
          ctx.fillStyle = "#0f172a";
          ctx.beginPath();
          ctx.arc(px, py, 9, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = "#fde68a";
          ctx.font = "700 11px system-ui, sans-serif";
          ctx.fillText(String(idx + 1), px - 3, py + 4);
        });
      }
    } else if (rule.rule_type === "tripwire_line" && pts.length === 2) {
      ctx.beginPath();
      ctx.moveTo(pts[0]![0], pts[0]![1]);
      ctx.lineTo(pts[1]![0], pts[1]![1]);
      ctx.stroke();
      drawTripwireDirection(ctx, pts[0]!, pts[1]!);
    }
    if (pts.length > 0) {
      ctx.font = "600 13px system-ui, sans-serif";
      ctx.fillStyle = "#f8fafc";
      ctx.fillText(rule.name, Math.max(8, pts[0]![0] + 6), Math.max(18, pts[0]![1] - 6));
    }
    ctx.restore();
  }

  // Vẽ nét nháp đang click
  if (draftPoints.value.length > 0) {
    const dpts = draftPoints.value.map(([nx, ny]) => [nx * w, ny * h] as [number, number]);
    ctx.save();
    ctx.strokeStyle = ruleColor.value;
    ctx.fillStyle = ruleColor.value;
    ctx.lineWidth = 3;
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(dpts[0]![0], dpts[0]![1]);
    for (let i = 1; i < dpts.length; i++) ctx.lineTo(dpts[i]![0], dpts[i]![1]);
    if (
      (ruleType.value === "polygon_intrusion" ||
        ruleType.value === "speed_zone" ||
        ruleType.value === "fall_zone" ||
        ruleType.value === "face_zone") &&
      dpts.length >= 3
    ) {
      ctx.closePath();
      ctx.globalAlpha = 0.28;
      ctx.fill();
      ctx.globalAlpha = 1;
    }
    ctx.stroke();
    ctx.setLineDash([]);
    if (ruleType.value === "tripwire_line" && dpts.length === 2) {
      drawTripwireDirection(ctx, dpts[0]!, dpts[1]!);
    }
    dpts.forEach(([x, y], idx) => {
      ctx.beginPath();
      ctx.arc(x, y, ruleType.value === "speed_zone" ? 9 : 5, 0, Math.PI * 2);
      ctx.fillStyle = ruleType.value === "speed_zone" ? "#0f172a" : "#ffffff";
      ctx.fill();
      ctx.stroke();
      if (ruleType.value === "speed_zone") {
        ctx.fillStyle = "#fde68a";
        ctx.font = "700 11px system-ui, sans-serif";
        ctx.fillText(String(idx + 1), x - 3, y + 4);
      }
    });
    ctx.restore();
  }
}

function handleCanvasClick(ev: MouseEvent) {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const nx = Math.max(0, Math.min(1, Number(((ev.clientX - rect.left) / rect.width).toFixed(4))));
  const ny = Math.max(0, Math.min(1, Number(((ev.clientY - rect.top) / rect.height).toFixed(4))));
  if (ruleType.value === "tripwire_line" && draftPoints.value.length >= 2) {
    draftPoints.value = [[nx, ny]];
  } else if (ruleType.value === "speed_zone" && draftPoints.value.length >= 4) {
    draftPoints.value = [[nx, ny]];
  } else {
    draftPoints.value = [...draftPoints.value, [nx, ny]];
  }
  redraw();
}

function submitRule() {
  if (!canSave.value) return;
  emit("save-rule", {
    name: ruleName.value.trim(),
    rule_type: ruleType.value,
    points: draftPoints.value,
    target_classes: selectedClasses.value,
    min_dwell_sec:
      ruleType.value === "polygon_intrusion" ||
      ruleType.value === "fall_zone" ||
      ruleType.value === "face_zone"
        ? minDwellSec.value
        : 0,
    cooldown_sec: cooldownSec.value,
    real_width_m: realWidthM.value,
    real_length_m: realLengthM.value,
    speed_limit_kmh: speedLimitKmh.value,
    color: ruleColor.value,
  });
  draftPoints.value = [];
  redraw();
}

function loadPoster() {
  if (typeof Image === "undefined") return;
  const img = new Image();
  img.crossOrigin = "anonymous";
  img.onload = () => {
    bgImage = img;
    redraw();
  };
  img.src = props.video.poster_url;
}

onMounted(() => {
  syncDefaultsForProfile();
  loadPoster();
  redraw();
});

watch(
  () => [props.video.id, props.video.analytics_profile, props.video.rules.length, ruleColor.value],
  ([newId, newProf], [oldId, oldProf]) => {
    if (newId !== oldId || newProf !== oldProf) {
      syncDefaultsForProfile();
    }
    loadPoster();
    redraw();
  },
);
</script>

<template>
  <div class="roi-editor">
    <div class="roi-toolbar">
      <div class="roi-mode-btns">
        <button
          type="button"
          class="btn-tab"
          :class="{ active: ruleType === 'polygon_intrusion' }"
          @click="switchRuleType('polygon_intrusion')"
        >
          {{ activeProfile === "traffic" ? "Vẽ Làn cấm dừng (≥3 điểm)" : "Vẽ Vùng cấm (≥3 điểm)" }}
        </button>
        <button
          type="button"
          class="btn-tab"
          :class="{ active: ruleType === 'tripwire_line' }"
          @click="switchRuleType('tripwire_line')"
        >
          {{ activeProfile === "traffic" ? "Vẽ Vạch đếm làn xe (2 điểm)" : "Vẽ Vạch đếm Ra/Vào (2 điểm)" }}
        </button>
        <button
          v-if="supportsFaceZone"
          type="button"
          class="btn-tab"
          :class="{ active: ruleType === 'face_zone' }"
          @click="switchRuleType('face_zone')"
        >
          Vẽ Vùng đo cảm xúc &amp; tuổi (≥3 điểm)
        </button>
        <button
          v-if="supportsFallZone"
          type="button"
          class="btn-tab"
          :class="{ active: ruleType === 'fall_zone' }"
          @click="switchRuleType('fall_zone')"
        >
          Vẽ Vùng giám sát té ngã (≥3 điểm)
        </button>
        <button
          v-if="supportsSpeedZone"
          type="button"
          class="btn-tab"
          :class="{ active: ruleType === 'speed_zone' }"
          @click="switchRuleType('speed_zone')"
        >
          Vẽ Vùng đo tốc độ (4 góc)
        </button>
      </div>
      <div class="roi-actions">
        <button
          type="button"
          class="btn-ghost-sm"
          :disabled="!draftPoints.length"
          @click="
            draftPoints = [];
            redraw();
          "
        >
          Xóa nét nháp ({{ draftPoints.length }})
        </button>
        <button type="button" class="btn-primary-sm" :disabled="!canSave" @click="submitRule">
          Lưu luật mới
        </button>
      </div>
    </div>

    <div class="roi-form-row">
      <label>
        Tên luật
        <input v-model="ruleName" type="text" placeholder="Ví dụ: Quầy thu ngân" />
      </label>
      <label v-if="ruleType === 'polygon_intrusion' || ruleType === 'fall_zone' || ruleType === 'face_zone'">
        {{
          ruleType === "fall_zone"
            ? "Thời gian bất động sau ngã (giây)"
            : ruleType === "face_zone"
              ? "Ngưỡng cảnh báo cảm xúc tiêu cực (giây)"
              : "Ngưỡng lưu trú (giây)"
        }}
        <input v-model.number="minDwellSec" type="number" min="0" max="30" step="0.2" />
      </label>
      <template v-if="ruleType === 'speed_zone'">
        <label>
          Rộng mặt đường (m · cạnh 1→2)
          <input v-model.number="realWidthM" type="number" min="1" max="200" step="1" />
        </label>
        <label>
          Dài đoạn đường (m · cạnh 2→3)
          <input v-model.number="realLengthM" type="number" min="1" max="500" step="1" />
        </label>
        <label>
          Giới hạn tốc độ (km/h)
          <input v-model.number="speedLimitKmh" type="number" min="5" max="250" step="5" />
        </label>
      </template>
      <label>
        Cooldown (giây)
        <input v-model.number="cooldownSec" type="number" min="0.5" max="60" step="0.5" />
      </label>
      <label>
        Màu
        <input v-model="ruleColor" type="color" />
      </label>
    </div>

    <div class="class-chip-row">
      <span class="chip-caption">
        Đối tượng áp dụng ({{
          activeProfile === "traffic"
            ? "Chế độ Giao thông"
            : activeProfile === "people"
              ? "Chế độ Con người"
              : "Chế độ Hỗn hợp"
        }}):
      </span>
      <button
        v-for="cls in profileClasses"
        :key="cls.id"
        type="button"
        class="class-chip"
        :class="{ active: selectedClasses.includes(cls.id) }"
        @click="toggleClass(cls.id)"
      >
        {{ cls.label }}
      </button>
    </div>

    <div class="canvas-frame">
      <canvas
        ref="canvasRef"
        :width="canvasSize.width"
        :height="canvasSize.height"
        class="roi-canvas"
        @click="handleCanvasClick"
      />
      <p class="canvas-hint">
        Bấm trực tiếp lên khung hình video ({{ video.width }}×{{ video.height }}) để đặt từng đỉnh
        {{
          ruleType === "tripwire_line"
            ? "(đúng 2 điểm · mũi tên xanh chỉ chiều IN, đảo thứ tự 2 điểm để đổi chiều IN/OUT)"
            : ruleType === "speed_zone"
              ? "(đúng 4 góc theo chiều kim đồng hồ: 1 Trên-Trái → 2 Trên-Phải → 3 Dưới-Phải → 4 Dưới-Trái dọc mặt đường)"
              : "(tối thiểu 3 điểm tạo vùng kín)"
        }}.
      </p>
    </div>

    <div class="rules-list">
      <div v-for="rule in video.rules" :key="rule.id" class="rule-pill">
        <span class="rule-dot" :style="{ background: rule.color }" />
        <div class="rule-meta">
          <strong>{{ rule.name }}</strong>
          <small>
            {{
              rule.rule_type === "tripwire_line"
                ? "Vạch đếm In/Out"
                : rule.rule_type === "speed_zone"
                  ? `Đo tốc độ (${rule.real_width_m ?? 12}m × ${rule.real_length_m ?? 25}m · Giới hạn ${rule.speed_limit_kmh ?? 60} km/h)`
                  : rule.rule_type === "fall_zone"
                    ? `Giám sát té ngã / bất động ≥ ${rule.min_dwell_sec}s`
                    : rule.rule_type === "face_zone"
                      ? `Đo cảm xúc & tuổi · Cảnh báo tiêu cực ≥ ${rule.min_dwell_sec}s`
                      : `Vùng cấm · Dwell ≥ ${rule.min_dwell_sec}s`
            }}
            · {{ rule.target_classes.join(", ") }}
          </small>
        </div>
        <button type="button" class="btn-del-rule" @click="emit('delete-rule', rule.id)">
          Xóa
        </button>
      </div>
    </div>
  </div>
</template>
