<script setup lang="ts">
import type { RowsPage, ScoreRow } from "../types";
import { formatNumber, formatTime, splitLabels } from "../services/api";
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
    <label
      >Tập dữ liệu<select
        :value="split"
        :disabled="disabled"
        @change="
          $emit('filter', ($event.target as HTMLSelectElement).value, mode)
        "
      >
        <option value="test">Test · chưa dùng chọn model</option>
        <option value="validation">Validation · dùng chọn model</option>
        <option value="train">Train · model đã học</option>
        <option value="all">Tất cả phần được chấm</option>
      </select></label
    ><label
      >Phạm vi điểm<select
        :value="mode"
        :disabled="disabled"
        @change="
          $emit('filter', split, ($event.target as HTMLSelectElement).value)
        "
      >
        <option value="all">Tất cả</option>
        <option value="alerts">Có cảnh báo</option>
        <option value="false_positives">Cảnh báo nhầm theo nhãn</option>
        <option value="false_negatives">Bỏ sót theo nhãn</option>
      </select></label
    >
  </div>
  <div class="table-scroll" tabindex="0" aria-label="Bảng dự đoán và cảnh báo">
    <table>
      <thead>
        <tr>
          <th>Nguồn / thời điểm</th>
          <th>Thực tế</th>
          <th>Dự đoán</th>
          <th>Sai số</th>
          <th>Điểm bất thường</th>
          <th>Đối chiếu</th>
          <th>Thao tác</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in data.rows" :key="row.record">
          <th>
            <b>#{{ row.record }}</b
            ><small>{{ formatTime(row.observed_at) }}</small
            ><span class="split-pill">{{ splitLabels[row.split] }}</span>
          </th>
          <td>{{ row.actual }}</td>
          <td>{{ formatNumber(row.predicted, 1) }}</td>
          <td>{{ formatNumber(row.absolute_error, 1) }}</td>
          <td>
            <span class="alert-pill" :class="{ warning: row.is_alert }">{{
              row.is_alert ? "Cần kiểm tra" : "Chưa cảnh báo"
            }}</span><small
              >{{ formatNumber(row.raw_score, 5) }} · margin
              {{ formatNumber(row.margin, 5) }}</small
            >
          </td>
          <td>
            <span>{{
              row.incident == null
                ? "Chưa có nhãn"
                : row.incident === 1
                  ? "incident = 1"
                  : "incident = 0"
            }}</span><small v-if="row.review">{{
              row.review.status === "confirmed"
                ? "Đã xác nhận"
                : row.review.status === "false_alarm"
                  ? "Người dùng: cảnh báo nhầm"
                  : "Cần thêm ngữ cảnh"
            }}</small
            ><small v-else>{{
              row.incident === 1 && !row.is_alert
                ? "Bỏ sót theo nhãn"
                : row.incident === 0 && row.is_alert
                  ? "Cảnh báo nhầm theo nhãn"
                  : "Chưa có ghi chú"
            }}</small>
          </td>
          <td>
            <button
              class="text-button"
              :disabled="disabled"
              @click="$emit('use', row)"
            >
              Nạp đầu vào<AppIcon name="right" :size="12" /></button
            ><button
              v-if="row.is_alert"
              class="text-button"
              :disabled="disabled"
              @click="$emit('review', row)"
            >
              Đối chiếu<AppIcon name="edit" :size="12" />
            </button>
          </td>
        </tr>
        <tr v-if="!data.rows.length">
          <td colspan="7" class="empty-note">
            Không có điểm trong phạm vi này. Không có cảnh báo không chứng minh
            hệ thống không có sự cố.
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <div class="pagination">
    <span
      >{{ data.total }} điểm · trang {{ data.page }} /
      {{ Math.max(1, Math.ceil(data.total / 25)) }}</span
    >
    <div>
      <button
        class="button compact"
        :disabled="disabled || data.page <= 1"
        @click="$emit('page', data.page - 1)"
      >
        Trước</button
      ><button
        class="button compact"
        :disabled="disabled || data.page * 25 >= data.total"
        @click="$emit('page', data.page + 1)"
      >
        Sau
      </button>
    </div>
  </div>
</template>
