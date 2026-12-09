<script setup lang="ts">
import { computed } from "vue";
import type { ScoreRow } from "../types";
import { formatNumber, formatTime } from "../services/api";
const props = defineProps<{ rows: ScoreRow[] }>();
const ceiling = computed(
  () =>
    Math.max(
      1,
      ...props.rows.flatMap((r) => [r.actual, r.predicted, r.baseline]),
    ) * 1.1,
);
const times = computed(() =>
  props.rows.map((r) => new Date(r.observed_at).getTime()),
);
function x(index: number) {
  const start = times.value[0] ?? 0,
    end = times.value.at(-1) ?? start;
  return (
    42 +
    (((times.value[index] ?? start) - start) / Math.max(1, end - start)) * 580
  );
}
const y = (value: number) => 196 - (value / ceiling.value) * 160;
function points(key: "actual" | "predicted" | "baseline") {
  return props.rows.map((row, i) => `${x(i)},${y(row[key])}`).join(" ");
}
</script>
<template>
  <section v-if="rows.length" class="series-chart">
    <div class="chart-heading">
      <h3>Thực tế và dự đoán</h3>
      <span>{{ rows.length }} điểm đang xem · theo giờ</span>
    </div>
    <svg
      viewBox="0 0 650 230"
      role="img"
      aria-label="Biểu đồ thực tế, dự đoán model và baseline theo thời gian"
    >
      <g v-for="tick in [0, 0.5, 1]" :key="tick">
        <line
          x1="42"
          x2="622"
          :y1="y(ceiling * tick)"
          :y2="y(ceiling * tick)"
          stroke="#e7edf3"
          stroke-dasharray="3 4"
        />
        <text
          x="30"
          :y="y(ceiling * tick) + 3"
          text-anchor="end"
          fill="#8190a4"
          font-size="9"
        >
          {{ formatNumber(ceiling * tick, 0) }}
        </text>
      </g>
      <polyline
        :points="points('baseline')"
        fill="none"
        stroke="#a5afbf"
        stroke-width="1.5"
        stroke-dasharray="5 4"
      />
      <polyline
        :points="points('actual')"
        fill="none"
        stroke="#6497b6"
        stroke-width="2"
      />
      <polyline
        :points="points('predicted')"
        fill="none"
        stroke="#7962b5"
        stroke-width="2"
      />
      <g v-for="(row, index) in rows" :key="row.record">
        <circle
          :cx="x(index)"
          :cy="y(row.predicted)"
          r="2.8"
          :fill="row.is_alert ? '#ca8c4d' : '#7962b5'"
        >
          <title>
            #{{ row.record }} · thực tế {{ row.actual }} · dự đoán
            {{ formatNumber(row.predicted) }}
          </title>
        </circle>
      </g>
      <text x="42" y="220" fill="#8190a4" font-size="9">
        {{ formatTime(rows[0]!.observed_at) }}
      </text>
      <text x="622" y="220" text-anchor="end" fill="#8190a4" font-size="9">
        {{ formatTime(rows.at(-1)!.observed_at) }}
      </text>
    </svg>
    <div class="chart-legend">
      <span><i class="actual" />Thực tế</span
      ><span><i class="forecast" />Model đã chọn</span
      ><span><i class="baseline" />Baseline</span
      ><span><i class="alert-dot" />Điểm có cảnh báo vận hành</span>
    </div>
  </section>
</template>
