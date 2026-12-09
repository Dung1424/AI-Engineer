<script setup lang="ts">
import type { FeatureInfo, Features, Prediction } from "../types";
import { formatNumber, modelLabels } from "../services/api";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  fields: FeatureInfo[];
  features: Features;
  prediction: Prediction | null;
  history: Prediction[];
  dirty: boolean;
  disabled: boolean;
}>();
const emit = defineEmits<{
  "update:features": [features: Features];
  predict: [];
  reset: [];
  open: [item: Prediction];
}>();
function update(name: string, event: Event) {
  const value = (event.target as HTMLInputElement).value;
  emit("update:features", {
    ...props.features,
    [name]: value === "" ? NaN : Number(value),
  });
}
</script>
<template>
  <section class="card prediction-panel">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">SUY LUẬN TỪ MODEL ĐÃ LƯU</p>
        <h2>Thử một thời điểm mới</h2>
      </div>
      <AppIcon name="spark" :size="23" />
    </div>
    <p class="hint">
      Chỉ gửi các thông tin biết tại thời điểm quan sát. Không gửi
      next_hour_tickets hoặc incident; kết quả mới chưa có nhãn thực tế để tính
      sai số.
    </p>
    <form @submit.prevent="$emit('predict')">
      <div class="feature-fields">
        <label v-for="field in fields" :key="field.name"
          >{{ field.label
          }}<input
            type="number"
            :value="features[field.name]"
            :min="field.min"
            :max="field.max"
            :step="field.step"
            :disabled="disabled"
            required
            @input="update(field.name, $event)"
          /><small
            >{{ field.unit }} · <code>{{ field.name }}</code></small
          ></label
        >
      </div>
      <div class="form-footer">
        <button
          class="button"
          type="button"
          :disabled="disabled"
          @click="$emit('reset')"
        >
          Đặt lại đầu vào</button
        ><button class="button primary" :disabled="disabled">
          <AppIcon name="play" :size="16" />Dự đoán và kiểm tra
        </button>
      </div>
    </form>
  </section>
  <p v-if="dirty && prediction" class="alert warning">
    Đầu vào đã thay đổi. Kết quả bên dưới vẫn thuộc đầu vào đã lưu, chưa áp dụng
    thay đổi mới.
  </p>
  <section v-if="prediction" class="card inference-result">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">KẾT QUẢ ĐƯỢC GẮN MODEL VÀ ĐẦU VÀO</p>
        <h2>Ước tính cho giờ kế tiếp</h2>
      </div>
      <span class="source-pill">{{
        modelLabels[prediction.result.selected_model]
      }}</span>
    </div>
    <div class="inference-values">
      <article>
        <span>Lượng yêu cầu ước tính</span
        ><strong>{{ formatNumber(prediction.result.predicted, 1) }}</strong
        ><small>yêu cầu hỗ trợ / giờ</small>
      </article>
      <article>
        <span>Mốc baseline</span
        ><strong>{{ formatNumber(prediction.result.baseline, 1) }}</strong
        ><small>trung bình train</small>
      </article>
      <article
        class="anomaly-value"
        :class="{ warning: prediction.result.is_alert }"
      >
        <span>Chỉ số vận hành</span
        ><strong>{{
          prediction.result.is_alert ? "Cần kiểm tra" : "Chưa cảnh báo"
        }}</strong
        ><small
          >score {{ formatNumber(prediction.result.raw_score, 5) }} / ngưỡng
          {{ formatNumber(prediction.result.threshold, 5) }}</small
        >
      </article>
    </div>
    <p class="hint">
      MAE test tham khảo của model:
      {{ formatNumber(prediction.result.reference_test_mae) }}. Đây là lỗi trung
      bình quá khứ, không phải khoảng tin cậy hoặc sai số thực tế của yêu cầu
      mới.
    </p>
    <details class="source-details">
      <summary>Đầu vào và fingerprint đã dùng</summary>
      <p>
        Run <code>{{ prediction.run_id }}</code>
      </p>
      <p>
        SHA-256 <code>{{ prediction.result.artifact_hash }}</code>
      </p>
      <div class="input-snapshot">
        <span v-for="(value, key) in prediction.features" :key="key"
          ><code>{{ key }}</code
          ><b>{{ formatNumber(value, 4) }}</b></span
        >
      </div>
    </details>
    <div class="deviation-heading">
      <h3>Đầu vào khác train ở đâu?</h3>
      <p>{{ prediction.result.interpretation }}</p>
    </div>
    <div class="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Đặc trưng</th>
            <th>Đầu vào</th>
            <th>Median train</th>
            <th>Min–max train</th>
            <th>Phạm vi</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in prediction.result.deviations" :key="item.name">
            <th>
              <code>{{ item.name }}</code>
            </th>
            <td>{{ formatNumber(item.value, 4) }}</td>
            <td>{{ formatNumber(item.median, 4) }}</td>
            <td>
              {{ formatNumber(item.min, 3) }}–{{ formatNumber(item.max, 3) }}
            </td>
            <td>
              <span :class="{ 'outside-label': item.outside_training }">{{
                item.outside_training ? "Ngoài train" : "Trong min/max train"
              }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p
      v-for="warning in prediction.result.warnings"
      :key="warning"
      class="result-warning"
    >
      <AppIcon name="info" :size="14" />{{ warning }}
    </p>
  </section>
  <section v-if="history.length" class="card">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">KHÔNG GHI ĐÈ KẾT QUẢ CŨ</p>
        <h2>{{ history.length }} dự đoán đã lưu</h2>
      </div>
    </div>
    <button
      v-for="item in history"
      :key="item.id"
      class="history-row"
      :disabled="disabled"
      @click="$emit('open', item)"
    >
      <span class="history-symbol"><AppIcon name="clock" :size="18" /></span>
      <div>
        <strong
          >{{ formatNumber(item.result.predicted, 1) }} yêu cầu ·
          {{ item.result.is_alert ? "Có cảnh báo" : "Chưa cảnh báo" }}</strong
        >
        <p>
          {{ new Date(item.created_at).toLocaleString("vi-VN") }} · giờ
          {{ item.features.hour }} · {{ item.features.active_users }} người dùng
        </p>
      </div>
      <AppIcon name="right" :size="15" />
    </button>
  </section>
</template>
