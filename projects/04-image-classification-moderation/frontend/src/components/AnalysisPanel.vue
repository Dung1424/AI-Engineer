<script setup lang="ts">
import type { Analysis } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{ analysis: Analysis }>();
</script>
<template>
  <div class="analysis-panel">
    <div class="analysis-intro">
      <span class="section-label">ẢNH CÓ THỂ CHỨA GÌ?</span
      ><span class="engine-badge"
        ><AppIcon name="spark" :size="12" />{{
          analysis.classification.status === "ready"
            ? "Model đã chạy"
            : "Chưa có kết quả model"
        }}</span
      >
    </div>
    <div v-if="analysis.classification.predictions.length" class="predictions">
      <div
        v-for="(prediction, index) in analysis.classification.predictions"
        :key="prediction.class_id"
        class="prediction"
        :class="{ first: index === 0 }"
      >
        <div>
          <span class="prediction-index">{{
            String(index + 1).padStart(2, "0")
          }}</span><span class="prediction-label"
            ><strong>{{ prediction.display_label }}</strong
            ><small>{{ prediction.label }}</small></span
          ><span class="prediction-score"
            >{{ (prediction.score * 100).toFixed(1) }}<small>%</small></span
          >
        </div>
        <div class="score-track">
          <span :style="{ width: prediction.score * 100 + '%' }"></span>
        </div>
      </div>
    </div>
    <p v-else class="model-message">{{ analysis.classification.message }}</p>
    <p class="score-caption">
      Điểm xếp hạng giữa 1.000 lớp ImageNet, không phải xác suất nhãn chắc chắn
      đúng hoặc ảnh an toàn.
    </p>
    <div class="quality-heading">
      <h3>Chất lượng hình ảnh</h3>
      <span>Đo trên ảnh chuẩn hóa</span>
    </div>
    <div class="quality-metrics">
      <div>
        <small>Độ sáng trung bình</small
        ><strong
          >{{ analysis.quality.brightness.toFixed(0) }}<span>/255</span></strong
        >
        <div class="brightness-scale">
          <i
            :style="{ left: (analysis.quality.brightness / 255) * 100 + '%' }"
          ></i>
        </div>
      </div>
      <div>
        <small>Chi tiết biên</small
        ><strong>{{ analysis.quality.sharpness.toFixed(1) }}</strong>
        <p>Ít chi tiết có thể do nền phẳng hoặc ảnh mờ.</p>
      </div>
    </div>
    <div class="signals-heading">
      <h3>Những điều cần lưu ý</h3>
      <span>{{ analysis.signals.length }} TÍN HIỆU</span>
    </div>
    <div
      v-for="signal in analysis.signals"
      :key="signal.code"
      class="signal-item"
      :class="signal.level"
    >
      <AppIcon :name="signal.level === 'info' ? 'info' : 'shield'" :size="16" />
      <div>
        <strong>{{ signal.label }}</strong>
        <p>{{ signal.message }}</p>
      </div>
    </div>
    <div
      v-if="
        analysis.safety.status === 'ready' &&
        analysis.safety.nsfw_score !== null
      "
      class="safety-score"
    >
      <span>Điểm NSFW từ model hai lớp</span
      ><strong>{{ (analysis.safety.nsfw_score * 100).toFixed(1) }}%</strong>
    </div>
    <details class="model-details">
      <summary>Thông tin lần phân tích</summary>
      <dl>
        <dt>Model phân loại</dt>
        <dd>{{ analysis.classification.model }}</dd>
        <dt>Thời gian xử lý</dt>
        <dd>{{ (analysis.duration_ms / 1000).toFixed(2) }} giây</dd>
        <dt>Phiên bản quy tắc</dt>
        <dd>{{ analysis.policy.version }}</dd>
        <dt>Nội dung nhạy cảm</dt>
        <dd>
          {{
            analysis.safety.status === "ready"
              ? "Đã chạy model NSFW"
              : "Chưa được model đánh giá"
          }}
        </dd>
      </dl>
    </details>
  </div>
</template>
