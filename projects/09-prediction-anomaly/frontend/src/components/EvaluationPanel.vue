<script setup lang="ts">
import { computed, ref } from "vue";
import type { Report } from "../types";
import { formatNumber, formatTime, modelLabels } from "../services/api";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{ report: Report }>();
const phase = ref<"validation" | "test">("test");
const selected = computed(
  () => props.report.test[props.report.selected_model]!,
);
const alerts = computed(() => props.report.alert_evaluation.test!);
const orderedSplit = computed(() =>
  ["train", "validation", "test"].map((name) => ({
    name,
    ...props.report.split[name]!,
  })),
);
const importance = computed(() =>
  [...props.report.feature_importance].sort((a, b) => b.value - a.value),
);
</script>
<template>
  <div class="evaluation-panel">
    <div class="evaluation-heading">
      <div>
        <p class="eyebrow">MODEL ĐƯỢC CHỌN BẰNG VALIDATION</p>
        <h2>{{ modelLabels[report.selected_model] }}</h2>
        <p>
          Fit trên train · seed {{ report.seed }} · scikit-learn
          {{ report.sklearn_version }}
        </p>
      </div>
      <span class="source-pill">Chọn theo MAE validation</span>
    </div>
    <div class="stats-grid">
      <article class="stat-card featured">
        <span>MAE trên test</span
        ><strong>{{ formatNumber(selected.mae) }}</strong
        ><small>Sai lệch tuyệt đối trung bình · yêu cầu/giờ</small>
      </article>
      <article class="stat-card">
        <span>Baseline MAE test</span
        ><strong>{{ formatNumber(report.test.baseline_mean!.mae) }}</strong
        ><small>Mốc so sánh dùng trung bình train</small>
      </article>
      <article class="stat-card">
        <span>{{
          (report.test_improvement_percent ?? 0) >= 0
            ? "MAE giảm so baseline"
            : "MAE tăng so baseline"
        }}</span><strong
          :class="{ negative: (report.test_improvement_percent ?? 0) < 0 }"
          >{{ formatNumber(Math.abs(report.test_improvement_percent ?? 0), 1)
          }}<em>%</em></strong
        ><small>Đối chiếu test, không dùng để chọn model</small>
      </article>
      <article class="stat-card">
        <span>Cảnh báo trên test</span
        ><strong
          >{{ alerts.alert_count }}<em>/ {{ alerts.total_rows }}</em></strong
        ><small>Chấm chỉ số vận hành, độc lập sai số dự đoán</small>
      </article>
    </div>
    <section class="card">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">GIỮ THỨ TỰ THỜI GIAN</p>
          <h2>Ba phần dữ liệu, hai khoảng bỏ cách</h2>
        </div>
        <AppIcon name="layers" :size="22" />
      </div>
      <div class="split-grid">
        <article
          v-for="item in orderedSplit"
          :key="item.name"
          :class="item.name"
        >
          <span>{{ item.name }}</span><strong
            >{{ item.count }} <small>giờ</small></strong
          >
          <p>#{{ item.first_record }}–{{ item.last_record }}</p>
          <small
            >{{ formatTime(item.start_at) }} →
            {{ formatTime(item.end_at) }}</small
          >
        </article>
      </div>
      <p class="hint">
        Bỏ bản ghi {{ report.purged_records.join(", ") }} giữa các phần vì
        target là giờ kế tiếp. Không fit hoặc đánh giá trên hai dòng này. Test
        chưa tham gia chọn model.
      </p>
    </section>
    <section class="card">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">SO MODEL VỚI MỘT MỐC ĐƠN GIẢN</p>
          <h2>Kết quả dự đoán</h2>
        </div>
        <div class="segmented" role="group" aria-label="Tập đánh giá">
          <button
            :class="{ active: phase === 'validation' }"
            :aria-pressed="phase === 'validation'"
            @click="phase = 'validation'"
          >
            Validation</button
          ><button
            :class="{ active: phase === 'test' }"
            :aria-pressed="phase === 'test'"
            @click="phase = 'test'"
          >
            Test
          </button>
        </div>
      </div>
      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Ứng viên</th>
              <th>MAE ↓</th>
              <th>RMSE ↓</th>
              <th>R²</th>
              <th>Số điểm</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(metric, name) in report[phase]"
              :key="name"
              :class="{ selected: name === report.selected_model }"
            >
              <th>
                {{ modelLabels[name]
                }}<small
                  v-if="name === report.selected_model"
                  class="selected-label"
                  >Được chọn bằng validation</small
                >
              </th>
              <td>{{ formatNumber(metric.mae) }}</td>
              <td>{{ formatNumber(metric.rmse) }}</td>
              <td>{{ formatNumber(metric.r2, 3) }}</td>
              <td>{{ metric.count }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="hint">
        MAE cùng đơn vị với target; RMSE nhạy hơn với lỗi lớn. R² có thể âm; dấu
        “—” khi target không có phương sai. MAE quá khứ không phải biên sai số
        cho từng dự đoán mới.
      </p>
    </section>
    <section class="card">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">ISOLATION FOREST · TẬP TEST</p>
          <h2>Cảnh báo có bắt đúng sự cố?</h2>
        </div>
        <span class="source-pill">{{ alerts.labeled_rows }} dòng có nhãn</span>
      </div>
      <div class="confusion-grid">
        <article>
          <span>Đúng cảnh báo</span><strong>{{ alerts.tp }}</strong
          ><small>TP · cảnh báo và incident = 1</small>
        </article>
        <article>
          <span>Cảnh báo nhầm</span><strong>{{ alerts.fp }}</strong
          ><small>FP · cảnh báo nhưng incident = 0</small>
        </article>
        <article class="warning">
          <span>Bỏ sót sự cố</span><strong>{{ alerts.fn }}</strong
          ><small>FN · không cảnh báo, incident = 1</small>
        </article>
        <article>
          <span>Đúng không cảnh báo</span><strong>{{ alerts.tn }}</strong
          ><small>TN · không cảnh báo, incident = 0</small>
        </article>
      </div>
      <div class="metric-footer">
        <span
          >Precision
          <b>{{
            alerts.precision == null
              ? "—"
              : formatNumber(alerts.precision * 100, 1) + "%"
          }}</b></span
        ><span
          >Recall
          <b>{{
            alerts.recall == null
              ? "—"
              : formatNumber(alerts.recall * 100, 1) + "%"
          }}</b></span
        ><span>Nhãn chỉ dùng đối chiếu, không fit model.</span>
      </div>
      <p class="hint">
        Ngưỡng {{ formatNumber(report.threshold, 5) }} lấy từ đuôi
        {{ report.tail_percent }}% điểm train. raw_score lớn hơn ngưỡng mới cảnh
        báo. Phần trăm đuôi và điểm số không phải xác suất sự cố; nhãn trống
        không được tính như incident = 0.
      </p>
    </section>
    <section class="card importance-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">CHẨN ĐOÁN ỨNG VIÊN RANDOM FOREST</p>
          <h2>Đặc trưng model thường sử dụng</h2>
        </div>
        <AppIcon name="chart" :size="22" />
      </div>
      <div v-for="item in importance" :key="item.name" class="importance-row">
        <code>{{ item.name }}</code><span
          ><i :style="{ width: `${item.value * 100}%` }" /></span
        ><b>{{ formatNumber(item.value * 100, 1) }}%</b>
      </div>
      <p class="hint">
        Độ quan trọng theo giảm impurity trên train của ứng viên Random Forest;
        không phải nguyên nhân nghiệp vụ, cũng không giải thích quyết định
        IsolationForest.
      </p>
    </section>
    <div class="result-warnings">
      <p v-for="warning in report.warnings" :key="warning">
        <AppIcon name="info" :size="15" />{{ warning }}
      </p>
    </div>
  </div>
</template>
