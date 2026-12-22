<script setup lang="ts">
import type { RowsPage, ScoreRow } from "../types";
import {
  featureLabels,
  formatNumber,
  formatTime,
  severityLabels,
  splitLabels,
} from "../services/api";
import AppIcon from "./AppIcon.vue";

defineProps<{
  data: RowsPage;
  split: string;
  mode: string;
  disabled: boolean;
}>();
defineEmits<{
  filter: [split: string, mode: string];
  page: [page: number];
  use: [row: ScoreRow];
  review: [row: ScoreRow];
}>();
</script>

<template>
  <div class="score-controls">
    <label>
      Giai đoạn dữ liệu
      <select
        :value="split"
        :disabled="disabled"
        @change="
          $emit('filter', ($event.target as HTMLSelectElement).value, mode)
        "
      >
        <option value="test">Tập kiểm tra (gần nhất)</option>
        <option value="validation">Tập chọn mô hình</option>
        <option value="train">Tập đã học</option>
        <option value="all">Toàn bộ chuỗi</option>
      </select>
    </label>
    <label>
      Lọc trạng thái
      <select
        :value="mode"
        :disabled="disabled"
        @change="
          $emit('filter', split, ($event.target as HTMLSelectElement).value)
        "
      >
        <option value="all">Tất cả các giờ</option>
        <option value="alerts">Chỉ giờ có cảnh báo</option>
        <option value="false_positives">Cảnh báo nhầm</option>
        <option value="false_negatives">Sự cố bị bỏ sót</option>
      </select>
    </label>
  </div>

  <div class="table-scroll" tabindex="0" aria-label="Bảng dự đoán và cảnh báo">
    <table>
      <thead>
        <tr>
          <th>Thời điểm</th>
          <th>Thực tế</th>
          <th>Dự đoán (90%)</th>
          <th>Cảnh báo &amp; Nguyên nhân</th>
          <th>Đối chiếu thực tế</th>
          <th>Thao tác</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in data.rows" :key="row.record">
          <th>
            <b>{{ formatTime(row.observed_at) }}</b>
            <small>#{{ row.record }} · {{ splitLabels[row.split] }}</small>
          </th>
          <td>
            <strong>{{ row.actual }}</strong>
            <small>lệch {{ formatNumber(row.absolute_error, 1) }}</small>
          </td>
          <td>
            <strong>{{ formatNumber(row.predicted, 0) }}</strong>
            <small v-if="row.lower_bound != null && row.upper_bound != null">
              [{{ formatNumber(row.lower_bound, 0) }}–{{
                formatNumber(row.upper_bound, 0)
              }}]
            </small>
            <small v-if="row.residual_anomaly" class="outside-label">
              Lệch dự báo mạnh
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
                  ? severityLabels[row.severity ?? "warning"]
                  : "Bình thường"
              }}
            </span>
            <div v-if="row.top_reasons?.length" class="reason-chips">
              <span
                v-for="r in row.top_reasons"
                :key="r.feature"
                class="reason-chip"
              >
                {{ featureLabels[r.feature] ?? r.feature }}
                {{ r.zscore > 0 ? "↑" : "↓" }}{{ Math.abs(r.zscore) }}σ
              </span>
            </div>
          </td>
          <td>
            <span class="incident-tag" :class="{ hit: row.incident === 1 }">
              {{
                row.incident == null
                  ? "Chưa có nhãn"
                  : row.incident === 1
                    ? "Có sự cố thật"
                    : "Không sự cố"
              }}
            </span>
            <small v-if="row.review">
              {{
                row.review.status === "confirmed"
                  ? "✓ Đã xác nhận"
                  : row.review.status === "false_alarm"
                    ? "✕ Báo nhầm"
                    : "? Cần xem thêm"
              }}
            </small>
            <small v-else-if="row.incident === 1 && !row.is_alert" class="outside-label">
              Bị bỏ sót
            </small>
            <small v-else-if="row.incident === 0 && row.is_alert">
              Báo nhầm
            </small>
          </td>
          <td>
            <div class="row-actions">
              <button
                class="text-button"
                :disabled="disabled"
                @click="$emit('use', row)"
              >
                Nạp đầu vào
              </button>
              <button
                v-if="row.is_alert"
                class="text-button primary-link"
                :disabled="disabled"
                @click="$emit('review', row)"
              >
                Đối chiếu
              </button>
            </div>
          </td>
        </tr>
        <tr v-if="!data.rows.length">
          <td colspan="6" class="empty-note">
            Không có giờ nào khớp bộ lọc này.
          </td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="pagination">
    <span>
      {{ data.total }} giờ · trang {{ data.page }} /
      {{ Math.max(1, Math.ceil(data.total / 25)) }}
    </span>
    <div>
      <button
        class="button compact"
        :disabled="disabled || data.page <= 1"
        @click="$emit('page', data.page - 1)"
      >
        Trước
      </button>
      <button
        class="button compact"
        :disabled="disabled || data.page * 25 >= data.total"
        @click="$emit('page', data.page + 1)"
      >
        Sau
      </button>
    </div>
  </div>
</template>
