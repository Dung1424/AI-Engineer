<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type {
  BatchPredictionResult,
  FeatureInfo,
  Features,
  Prediction,
} from "../types";
import {
  driftLabels,
  featureLabels,
  formatNumber,
  formatTime,
  modelLabels,
  severityLabels,
} from "../services/api";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  fields: FeatureInfo[];
  features: Features;
  prediction: Prediction | null;
  history: Prediction[];
  batchResult?: BatchPredictionResult | null;
  dirty: boolean;
  disabled: boolean;
}>();
const emit = defineEmits<{
  "update:features": [features: Features];
  predict: [];
  reset: [];
  open: [item: Prediction];
  batch: [file: File];
}>();

const viewMode = ref<"batch" | "single">("batch");
const batchAlertsOnly = ref(false);
const batchInput = ref<HTMLInputElement>();

// Tự chuyển sang chế độ Thử 1 giờ nếu người dùng nạp đầu vào từ bảng điểm
watch(
  () => props.dirty,
  (isDirty) => {
    if (isDirty) viewMode.value = "single";
  },
);

const filteredBatchRows = computed(() => {
  const list = props.batchResult?.rows ?? [];
  return batchAlertsOnly.value ? list.filter((r) => r.is_alert) : list;
});

function update(name: string, event: Event) {
  const value = (event.target as HTMLInputElement).value;
  emit("update:features", {
    ...props.features,
    [name]: value === "" ? NaN : Number(value),
  });
}

function onBatchFile(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0];
  if (file) {
    emit("batch", file);
    if (batchInput.value) batchInput.value.value = "";
  }
}
</script>

<template>
  <div class="predict-mode-bar">
    <div class="segmented" role="group" aria-label="Chế độ dự đoán">
      <button
        type="button"
        :class="{ active: viewMode === 'batch' }"
        @click="viewMode = 'batch'"
      >
        <AppIcon name="upload" :size="14" />Quét cả file CSV (hàng loạt)
      </button>
      <button
        type="button"
        :class="{ active: viewMode === 'single' }"
        @click="viewMode = 'single'"
      >
        <AppIcon name="spark" :size="14" />Thử nhanh 1 thời điểm
      </button>
    </div>
  </div>

  <!-- CHẾ ĐỘ 1: QUÉT LÔ CSV + KIỂM TRA TRÔI DỮ LIỆU -->
  <section v-if="viewMode === 'batch'" class="card batch-panel">
    <div class="card-header">
      <div>
        <h3>Quét file dữ liệu vận hành mới</h3>
        <p class="card-sub">
          Tải 1 file CSV (1–500 giờ) để dự báo lượng yêu cầu, lọc giờ bất thường và kiểm tra sớm dữ liệu có bị lệch không.
        </p>
      </div>
    </div>

    <label class="batch-dropzone" :class="{ disabled }">
      <AppIcon name="upload" :size="24" />
      <div>
        <strong>Chọn file CSV để quét ngay</strong>
        <span>
          Có sẵn 2 file thử trong <code>test-data/</code>:
          <code>batch-normal-24h.csv</code> và
          <code>batch-incident-drift-24h.csv</code>
        </span>
      </div>
      <input
        ref="batchInput"
        type="file"
        accept=".csv,text/csv"
        :disabled="disabled"
        style="display: none"
        @change="onBatchFile"
      />
    </label>

    <template v-if="batchResult">
      <div class="kpi-grid" style="margin-top: 20px">
        <article class="kpi-card featured">
          <span class="kpi-title">Số giờ đã quét</span>
          <strong class="kpi-value">{{ batchResult.summary.total_rows }}</strong>
          <small>
            TB {{ formatNumber(batchResult.summary.avg_predicted, 0) }} · Đỉnh
            {{ formatNumber(batchResult.summary.max_predicted, 0) }} cuộc/giờ
          </small>
        </article>
        <article class="kpi-card">
          <span class="kpi-title">Giờ bất thường</span>
          <strong
            class="kpi-value"
            :class="{ danger: batchResult.summary.critical_count > 0 }"
          >
            {{ batchResult.summary.alert_count }}
          </strong>
          <small>
            {{ batchResult.summary.critical_count }} mức nghiêm trọng
          </small>
        </article>
        <article class="kpi-card">
          <span class="kpi-title">Độ ổn định dữ liệu</span>
          <strong
            class="kpi-value"
            :class="{
              danger: batchResult.drift.overall_status === 'drift',
              warn: batchResult.drift.overall_status === 'moderate',
              good: batchResult.drift.overall_status === 'stable',
            }"
          >
            {{ driftLabels[batchResult.drift.overall_status] }}
          </strong>
          <small>Chỉ số PSI: {{ formatNumber(batchResult.drift.max_psi, 2) }}</small>
        </article>
        <article class="kpi-card">
          <span class="kpi-title">Khoảng an toàn 90%</span>
          <strong class="kpi-value">
            ±{{ formatNumber(batchResult.interval_half_width, 0) }}
          </strong>
          <small>
            Mô hình {{ modelLabels[batchResult.selected_model] ?? batchResult.selected_model }}
          </small>
        </article>
      </div>

      <div
        class="verdict-bar"
        :class="
          batchResult.drift.overall_status === 'drift'
            ? 'retrain_needed'
            : batchResult.drift.overall_status === 'moderate'
              ? 'tune_threshold'
              : 'ready_to_deploy'
        "
      >
        <strong>{{ batchResult.drift.summary }}</strong>
        <label class="batch-filter-toggle">
          <input v-model="batchAlertsOnly" type="checkbox" />
          Chỉ xem giờ cảnh báo ({{ batchResult.summary.alert_count }})
        </label>
      </div>

      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Thời điểm</th>
              <th>Dự đoán (90%)</th>
              <th>Trạng thái</th>
              <th>Nguyên nhân chính</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in filteredBatchRows" :key="row.record">
              <th>
                <b>{{ formatTime(row.observed_at) }}</b>
                <small>Dòng #{{ row.record }}</small>
              </th>
              <td>
                <strong>{{ formatNumber(row.predicted, 0) }} cuộc</strong>
                <small>
                  [{{ formatNumber(row.lower_bound, 0) }}–{{
                    formatNumber(row.upper_bound, 0)
                  }}]
                </small>
              </td>
              <td>
                <span
                  class="alert-pill"
                  :class="{
                    warning: row.is_alert && row.severity !== 'critical',
                    critical: row.severity === 'critical',
                  }"
                >
                  {{
                    row.is_alert
                      ? severityLabels[row.severity]
                      : "Bình thường"
                  }}
                </span>
              </td>
              <td>
                <div v-if="row.top_reasons.length" class="reason-chips">
                  <span
                    v-for="r in row.top_reasons"
                    :key="r.feature"
                    class="reason-chip"
                  >
                    {{ featureLabels[r.feature] ?? r.feature }}
                    {{ r.zscore > 0 ? "↑" : "↓" }}{{ Math.abs(r.zscore) }}σ
                  </span>
                </div>
                <span v-else class="muted-dash">Ổn định</span>
              </td>
            </tr>
            <tr v-if="!filteredBatchRows.length">
              <td colspan="4" class="empty-note">
                Tất cả các giờ trong file này đều bình thường.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>

  <!-- CHẾ ĐỘ 2: THỬ NHANH 1 THỜI ĐIỂM -->
  <template v-else>
    <section class="card prediction-panel">
      <div class="card-header">
        <div>
          <h3>Nhập thông số hiện tại để dự đoán giờ tới</h3>
          <p class="card-sub">
            Thử thay đổi lượng người dùng, tỷ lệ lỗi hoặc độ trễ để xem mô hình phản ứng ra sao.
          </p>
        </div>
      </div>

      <form @submit.prevent="$emit('predict')">
        <div class="feature-fields">
          <label v-for="field in fields" :key="field.name">
            {{ field.label }}
            <input
              type="number"
              :value="features[field.name]"
              :min="field.min"
              :max="field.max"
              :step="field.step"
              :disabled="disabled"
              required
              @input="update(field.name, $event)"
            />
            <small>{{ field.unit }}</small>
          </label>
        </div>
        <div class="form-footer">
          <button
            class="button"
            type="button"
            :disabled="disabled"
            @click="$emit('reset')"
          >
            Đặt lại mặc định
          </button>
          <button class="button primary" :disabled="disabled">
            <AppIcon name="play" :size="15" />Dự đoán ngay
          </button>
        </div>
      </form>
    </section>

    <p v-if="dirty && prediction" class="alert warning">
      Bạn vừa sửa thông số — bấm "Dự đoán ngay" để cập nhật kết quả bên dưới.
    </p>

    <section v-if="prediction" class="card inference-result">
      <div class="card-header">
        <div>
          <h3>Kết quả dự đoán cho giờ kế tiếp</h3>
          <p class="card-sub">
            Mô hình {{ modelLabels[prediction.result.selected_model] ?? prediction.result.selected_model }}
          </p>
        </div>
      </div>

      <div class="inference-values">
        <article>
          <span>Lượng yêu cầu dự đoán</span>
          <strong>{{ formatNumber(prediction.result.predicted, 0) }}</strong>
          <small
            v-if="
              prediction.result.lower_bound != null &&
              prediction.result.upper_bound != null
            "
          >
            Khoảng an toàn 90%: {{ formatNumber(prediction.result.lower_bound, 0) }} –
            {{ formatNumber(prediction.result.upper_bound, 0) }} cuộc
          </small>
        </article>
        <article>
          <span>Mức trung bình thường ngày</span>
          <strong>{{ formatNumber(prediction.result.baseline, 0) }}</strong>
          <small>cuộc gọi / giờ</small>
        </article>
        <article
          class="anomaly-value"
          :class="{
            warning: prediction.result.is_alert,
            critical: prediction.result.severity === 'critical',
          }"
        >
          <span>Tình trạng hệ thống</span>
          <strong>{{
            prediction.result.is_alert
              ? severityLabels[prediction.result.severity ?? "warning"]
              : "Bình thường"
          }}</strong>
          <small>
            {{
              prediction.result.is_alert
                ? "Có tín hiệu khác thường cần kiểm tra"
                : "Các chỉ số trong ngưỡng quen thuộc"
            }}
          </small>
        </article>
      </div>

      <div v-if="prediction.result.top_reasons?.length" class="reason-chips" style="margin-top: 12px">
        <span class="card-sub" style="margin-right: 4px">Nguyên nhân lệch mạnh:</span>
        <span
          v-for="r in prediction.result.top_reasons"
          :key="r.feature"
          class="reason-chip"
        >
          {{ featureLabels[r.feature] ?? r.feature }}
          {{ r.zscore > 0 ? "↑" : "↓" }}{{ Math.abs(r.zscore) }}σ
        </span>
      </div>

      <details class="tech-drawer compact-drawer">
        <summary>
          <span>So sánh từng thông số với dữ liệu lúc học</span>
          <AppIcon name="down" :size="15" />
        </summary>
        <div class="table-scroll" style="margin-top: 10px">
          <table>
            <thead>
              <tr>
                <th>Chỉ số</th>
                <th>Bạn nhập</th>
                <th>Trung bình lúc học</th>
                <th>Vùng đã học</th>
                <th>Đánh giá</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in prediction.result.deviations" :key="item.name">
                <th>{{ featureLabels[item.name] ?? item.name }}</th>
                <td><b>{{ formatNumber(item.value, 3) }}</b></td>
                <td>{{ formatNumber(item.median, 3) }}</td>
                <td>{{ formatNumber(item.min, 2) }}–{{ formatNumber(item.max, 2) }}</td>
                <td>
                  <span :class="{ 'outside-label': item.outside_training }">
                    {{ item.outside_training ? "Ngoài vùng đã học" : "Bình thường" }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </details>
    </section>

    <section v-if="history.length" class="card compact-card">
      <div class="card-header">
        <h3>Các lần dự đoán gần đây ({{ history.length }})</h3>
      </div>
      <div class="mini-history-list">
        <button
          v-for="item in history"
          :key="item.id"
          class="history-row"
          :disabled="disabled"
          @click="$emit('open', item)"
        >
          <div>
            <strong>
              {{ formatNumber(item.result.predicted, 0) }} cuộc ·
              {{ item.result.is_alert ? "Có cảnh báo" : "Bình thường" }}
            </strong>
            <p>
              {{ new Date(item.created_at).toLocaleString("vi-VN") }} ·
              {{ item.features.active_users }} người dùng
            </p>
          </div>
          <AppIcon name="right" :size="15" />
        </button>
      </div>
    </section>
  </template>
</template>
