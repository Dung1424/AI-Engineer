<script setup lang="ts">
import { computed } from "vue";
import type { Analysis } from "../types";
import { laneLabels } from "../types";
import AppIcon from "./AppIcon.vue";

const props = withDefaults(
  defineProps<{
    analysis: Analysis;
    canModerate?: boolean;
    visionConfigured?: boolean;
    disabled?: boolean;
  }>(),
  { canModerate: false, visionConfigured: false, disabled: false },
);

const emit = defineEmits<{ escalateVision: [] }>();

const riskLabels: Record<string, string> = {
  low: "Rủi ro thấp",
  medium: "Cần xem kỹ",
  high: "Rủi ro cao",
};

const stepStatusLabels: Record<string, string> = {
  passed: "Qua",
  flagged: "Cờ",
  skipped: "Bỏ qua",
  fallback: "Fallback",
  error: "Lỗi",
};

const visionReady = computed(() => props.analysis.vision?.status === "ready");
const primaryGroup = computed(
  () =>
    (visionReady.value && props.analysis.vision?.business_category) ||
    "Chưa nhận diện AI",
);
const topSignals = computed(() =>
  props.analysis.signals.filter((s) => s.level !== "info"),
);
</script>
<template>
  <div class="analysis-panel">
    <!-- 1. Tóm tắt chính từ Cloudflare Vision AI -->
    <section
      class="summary-hero-card"
      :class="analysis.vision?.safety_risk || analysis.priority || 'normal'"
    >
      <div class="summary-hero-top">
        <span class="summary-category">{{ primaryGroup }}</span>
        <span
          v-if="visionReady"
          class="vision-pill"
          :class="analysis.vision?.safety_risk || 'low'"
          >{{
            riskLabels[analysis.vision?.safety_risk || "low"] || "Đã kiểm tra"
          }}</span
        >
        <span
          v-else-if="analysis.priority && analysis.priority !== 'normal'"
          class="vision-pill"
          :class="analysis.priority === 'critical' ? 'high' : 'medium'"
          >{{
            analysis.priority === "critical" ? "Rủi ro cao" : "Cần lưu ý"
          }}</span
        >
      </div>

      <p v-if="visionReady && analysis.vision?.summary_vi" class="vision-summary">
        {{ analysis.vision.summary_vi }}
      </p>
      <p v-else class="muted">
        {{
          analysis.vision?.message ||
          "Chưa chạy Vision AI; hãy kiểm tra trực tiếp bằng mắt hoặc bấm nút phân tích bên dưới."
        }}
      </p>

      <p
        v-if="visionReady && analysis.vision?.reasoning_vi"
        class="vision-reason"
      >
        {{ analysis.vision.reasoning_vi }}
      </p>

      <div
        v-if="analysis.vision && analysis.vision.flags.length"
        class="vision-flags"
      >
        <span v-for="flag in analysis.vision.flags" :key="flag">{{
          flag
        }}</span>
      </div>

      <button
        v-if="
          canModerate &&
          visionConfigured &&
          analysis.vision &&
          (analysis.vision.status === 'skipped' ||
            analysis.vision.status === 'fallback' ||
            analysis.vision.status === 'not_configured')
        "
        type="button"
        class="secondary-button escalate-btn"
        :disabled="disabled"
        @click="emit('escalateVision')"
      >
        <AppIcon name="spark" :size="13" />Phân tích sâu bằng Vision AI
      </button>
    </section>

    <!-- 2. Cảnh báo quan trọng cần hành động (QR, Trùng Blocklist, Tín hiệu rủi ro) -->
    <div v-if="analysis.qr && analysis.qr.found" class="qr-alert-card">
      <div class="qr-alert-head">
        <strong
          ><AppIcon name="shield" :size="14" />Phát hiện mã QR trong ảnh</strong
        >
        <span>{{ analysis.qr.payloads.length }} mã</span>
      </div>
      <ul>
        <li v-for="item in analysis.qr.payloads" :key="item">
          <code>{{ item }}</code>
        </li>
      </ul>
    </div>

    <div
      v-if="analysis.perceptual_matches && analysis.perceptual_matches.length"
      class="phash-matches"
    >
      <div
        v-for="match in analysis.perceptual_matches"
        :key="match.matched_image_id"
        class="phash-match-row"
        :class="{ blocklist: match.is_blocklist }"
      >
        <strong
          >{{
            match.is_blocklist
              ? "Trùng ảnh đã từ chối (Blocklist)"
              : "Gần giống ảnh đã có trong kho"
          }}: {{ match.matched_name }}</strong
        >
        <small>Độ lệch dHash: {{ match.hamming_distance }}/64 bit</small>
      </div>
    </div>

    <div v-if="topSignals.length" class="compact-signals">
      <div class="signals-heading">
        <h3>Điểm cần lưu ý</h3>
        <span>{{ topSignals.length }}</span>
      </div>
      <div
        v-for="signal in topSignals"
        :key="signal.code"
        class="signal-item"
        :class="signal.level"
      >
        <AppIcon name="shield" :size="15" />
        <div>
          <strong>{{ signal.label }}</strong>
          <p>{{ signal.message }}</p>
        </div>
      </div>
    </div>

    <!-- 3. Gom toàn bộ thông số kỹ thuật & luồng xử lý vào mục gập gọn -->
    <details class="model-details tech-details">
      <summary>Chi tiết kỹ thuật (chất lượng, dHash &amp; luồng xử lý)</summary>
      <div class="tech-details-body">
        <div
          v-if="analysis.pipeline_trace && analysis.pipeline_trace.length"
          class="pipeline-trace"
        >
          <div class="pipeline-trace-head">
            <span class="section-label">PIPELINE TRACE</span>
            <span
              v-if="analysis.routing_lane"
              class="lane-pill"
              :class="analysis.routing_lane"
              >{{ laneLabels[analysis.routing_lane] }}</span
            >
          </div>
          <ol class="pipeline-steps">
            <li
              v-for="step in analysis.pipeline_trace"
              :key="step.stage"
              class="pipeline-step"
              :class="step.status"
            >
              <div class="pipeline-step-row">
                <strong>{{ step.label }}</strong>
                <span class="pipeline-step-meta"
                  ><em class="step-tag" :class="step.status">{{
                    stepStatusLabels[step.status] || step.status
                  }}</em>
                  · {{ step.duration_ms }} ms</span
                >
              </div>
              <p v-if="step.detail">{{ step.detail }}</p>
            </li>
          </ol>
        </div>

        <dl>
          <dt>Độ sáng / Độ nét</dt>
          <dd>
            {{ analysis.quality.brightness.toFixed(0) }}/255 · biên
            {{ analysis.quality.sharpness.toFixed(1) }}
          </dd>
          <dt>Perceptual dHash</dt>
          <dd>
            <code>{{ analysis.perceptual_hash || "—" }}</code>
          </dd>
          <dt>Điểm rủi ro</dt>
          <dd>{{ analysis.risk_score ?? 0 }}/100</dd>
          <dt>Thời gian xử lý</dt>
          <dd>{{ (analysis.duration_ms / 1000).toFixed(2) }} giây</dd>
          <dt>Vision AI &amp; Policy</dt>
          <dd>
            {{ analysis.vision?.model || "offline" }} ·
            {{ analysis.policy.version }} ({{
              analysis.policy.vision_mode || "safety_gated"
            }})
          </dd>
        </dl>
      </div>
    </details>
  </div>
</template>
