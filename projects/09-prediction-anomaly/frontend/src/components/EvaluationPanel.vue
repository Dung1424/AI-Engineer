<script setup lang="ts">
import { computed, ref } from "vue";
import type { AIStatus, OpsBrief, Report } from "../types";
import {
  driftLabels,
  featureLabels,
  formatNumber,
  formatTime,
  modelLabels,
} from "../services/api";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  report: Report;
  brief?: OpsBrief | null;
  ai?: AIStatus;
  disabled?: boolean;
}>();

defineEmits<{
  brief: [mode: "auto" | "cloudflare" | "deterministic"];
}>();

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

const autoVerdict = computed(() => {
  if (props.brief) {
    return {
      code: props.brief.verdict,
      label: props.brief.verdict_label,
      summary: props.brief.summary,
    };
  }
  const driftStatus = props.report.drift?.overall_status ?? "stable";
  const imp = props.report.test_improvement_percent ?? 0;
  const recall = alerts.value.recall ?? 1;
  if (driftStatus === "drift" || imp < 0) {
    return {
      code: "retrain_needed",
      label: "Nên huấn luyện lại với dữ liệu mới",
      summary:
        props.report.drift?.summary ??
        "Dữ liệu giai đoạn gần đây đã thay đổi nhiều so với lúc máy học, dự đoán đang bị lệch lớn.",
    };
  }
  if (recall < 0.7 || driftStatus === "moderate") {
    return {
      code: "tune_threshold",
      label: "Dùng được · nên cân nhắc tăng độ nhạy cảnh báo",
      summary: `Dự đoán khá sát (lệch trung bình ${formatNumber(selected.value.mae, 1)} cuộc/giờ), nhưng còn bỏ sót ${alerts.value.fn} sự cố ở mức độ nhạy ${props.report.tail_percent}%.`,
    };
  }
  return {
    code: "ready_to_deploy",
    label: "Ổn định · sẵn sàng đưa vào theo dõi",
    summary: `Dự đoán sát thực tế (lệch trung bình ${formatNumber(selected.value.mae, 1)} cuộc/giờ, tốt hơn cách đoán trung bình ${formatNumber(imp, 0)}%) và dữ liệu không bị trôi.`,
  };
});

const totalIncidents = computed(() => alerts.value.tp + alerts.value.fn);
</script>

<template>
  <div class="evaluation-panel">
    <!-- 1. KẾT LUẬN NHANH (LUÔN THẤY ĐẦU TIÊN, ĐỌC HIỂU NGAY TRONG 5 GIÂY) -->
    <section class="verdict-hero" :class="autoVerdict.code">
      <div class="verdict-hero-main">
        <span class="verdict-badge" :class="autoVerdict.code">
          {{ autoVerdict.label }}
        </span>
        <p class="verdict-lead">{{ autoVerdict.summary }}</p>
      </div>
      <div class="verdict-hero-actions">
        <button
          type="button"
          class="button compact primary"
          :disabled="disabled || !ai?.ready"
          @click="$emit('brief', 'cloudflare')"
        >
          <AppIcon name="spark" :size="14" />AI giải thích chi tiết
        </button>
        <button
          type="button"
          class="button compact"
          :disabled="disabled"
          @click="$emit('brief', 'deterministic')"
        >
          Tóm tắt nhanh
        </button>
      </div>

      <div v-if="brief" class="brief-drawer">
        <div class="brief-columns">
          <div>
            <p class="mini-label">Điểm đáng chú ý</p>
            <ul>
              <li v-for="(item, idx) in brief.findings" :key="idx">
                {{ item }}
              </li>
            </ul>
          </div>
          <div>
            <p class="mini-label">Việc nên làm tiếp</p>
            <ul>
              <li v-for="(act, idx) in brief.actions" :key="idx">{{ act }}</li>
            </ul>
          </div>
        </div>
        <p class="brief-meta">
          Nguồn phân tích:
          {{
            brief.provider === "cloudflare"
              ? `Cloudflare AI (${brief.model})`
              : "Bộ quy tắc tự động trên máy (offline)"
          }}
        </p>
      </div>
    </section>

    <!-- 2. 4 THẺ CHỈ SỐ DỄ HIỂU BẰNG TIẾNG VIỆT ĐỜI THƯỜNG -->
    <div class="kpi-grid">
      <article class="kpi-card featured">
        <span class="kpi-title">Độ lệch dự đoán TB</span>
        <strong class="kpi-value">
          ±{{ formatNumber(selected.mae, 1) }}<em>cuộc/giờ</em>
        </strong>
        <small>
          Khoảng an toàn 90%: ±{{ formatNumber(report.interval_half_width ?? 0, 0) }} cuộc
        </small>
      </article>

      <article class="kpi-card">
        <span class="kpi-title">Độ ổn định dữ liệu</span>
        <strong
          class="kpi-value"
          :class="{
            danger: report.drift?.overall_status === 'drift',
            warn: report.drift?.overall_status === 'moderate',
            good: report.drift?.overall_status === 'stable',
          }"
        >
          {{ driftLabels[report.drift?.overall_status ?? "stable"] }}
        </strong>
        <small>
          Chỉ số thay đổi PSI: {{ formatNumber(report.drift?.max_psi ?? 0, 2) }}
          {{ (report.drift?.max_psi ?? 0) >= 0.25 ? "· cần học lại" : "· bình thường" }}
        </small>
      </article>

      <article class="kpi-card">
        <span class="kpi-title">Bắt đúng sự cố</span>
        <strong class="kpi-value">
          {{ alerts.tp }}<em>/ {{ totalIncidents }} sự cố</em>
        </strong>
        <small>
          {{ alerts.fp }} báo nhầm · {{ alerts.fn }} bị bỏ sót
        </small>
      </article>

      <article class="kpi-card">
        <span class="kpi-title">Cách đoán tốt nhất</span>
        <strong class="kpi-value kpi-model">
          {{ modelLabels[report.selected_model] ?? report.selected_model }}
        </strong>
        <small>
          {{
            (report.test_improvement_percent ?? 0) >= 0
              ? `Tốt hơn đoán trung bình ${formatNumber(report.test_improvement_percent ?? 0, 0)}%`
              : `Kém hơn đoán trung bình ${formatNumber(Math.abs(report.test_improvement_percent ?? 0), 0)}%`
          }}
        </small>
      </article>
    </div>

    <!-- 3. HAI KHỐI CHÍNH GỌN GÀNG SONG SONG: HIỆU QUẢ CẢNH BÁO + THAY ĐỔI DỮ LIỆU -->
    <div class="overview-two-col">
      <section class="card compact-card">
        <div class="card-header">
          <div>
            <h3>Hiệu quả phát hiện sự cố</h3>
            <p class="card-sub">
              Kiểm chứng trên {{ alerts.labeled_rows }} giờ gần nhất (độ nhạy {{ report.tail_percent }}%)
            </p>
          </div>
        </div>
        <div class="confusion-grid">
          <article class="cm-good">
            <span>Bắt đúng</span>
            <strong>{{ alerts.tp }}</strong>
            <small>Có sự cố &amp; đã báo</small>
          </article>
          <article>
            <span>Báo nhầm</span>
            <strong>{{ alerts.fp }}</strong>
            <small>Không lỗi nhưng báo</small>
          </article>
          <article class="cm-warn">
            <span>Bỏ sót</span>
            <strong>{{ alerts.fn }}</strong>
            <small>Có sự cố chưa báo</small>
          </article>
          <article>
            <span>Bình thường</span>
            <strong>{{ alerts.tn }}</strong>
            <small>Không lỗi, không báo</small>
          </article>
        </div>
        <div class="pill-metrics">
          <span>
            Độ chuẩn xác:
            <b>{{
              alerts.precision == null
                ? "—"
                : formatNumber(alerts.precision * 100, 0) + "%"
            }}</b>
          </span>
          <span>
            Tỷ lệ bắt được:
            <b>{{
              alerts.recall == null
                ? "—"
                : formatNumber(alerts.recall * 100, 0) + "%"
            }}</b>
          </span>
          <span>
            Điểm cân bằng F1:
            <b>{{
              alerts.f1 == null ? "—" : formatNumber(alerts.f1 * 100, 0) + "%"
            }}</b>
          </span>
        </div>
      </section>

      <section v-if="report.drift" class="card compact-card">
        <div class="card-header">
          <div>
            <h3>Dữ liệu gần đây có khác lúc học?</h3>
            <p class="card-sub">So sánh giá trị trung vị của 5 chỉ số hệ thống</p>
          </div>
          <span class="drift-pill" :class="report.drift.overall_status">
            {{ driftLabels[report.drift.overall_status] }}
          </span>
        </div>
        <div class="drift-list">
          <div
            v-for="item in report.drift.features"
            :key="item.name"
            class="drift-row"
          >
            <div class="drift-row-name">
              <b>{{ featureLabels[item.name] ?? item.name }}</b>
              <small>
                Lúc học {{ formatNumber(item.train_median, 2) }} → Gần đây
                {{ formatNumber(item.current_median, 2) }}
              </small>
            </div>
            <div class="drift-row-right">
              <span class="drift-psi">PSI {{ formatNumber(item.psi, 2) }}</span>
              <span class="drift-pill" :class="item.status">
                {{ driftLabels[item.status] ?? item.status }}
              </span>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- 4. NGĂN KÉO CHI TIẾT KỸ THUẬT (GỌN GÀNG, CHỈ MỞ KHI MUỐN SOI SÂU ML) -->
    <details class="tech-drawer">
      <summary>
        <span>
          <AppIcon name="layers" :size="16" />
          Xem chi tiết kỹ thuật (So sánh 4 mô hình · Bảng chọn độ nhạy · Chia tập dữ liệu)
        </span>
        <AppIcon name="down" :size="16" />
      </summary>

      <div class="tech-drawer-body">
        <section class="card compact-card">
          <div class="card-header">
            <div>
              <h3>So sánh 4 mô hình dự đoán</h3>
              <p class="card-sub">Số MAE càng nhỏ thì đoán càng sát thực tế</p>
            </div>
            <div class="segmented" role="group" aria-label="Tập đánh giá">
              <button
                :class="{ active: phase === 'test' }"
                :aria-pressed="phase === 'test'"
                @click="phase = 'test'"
              >
                Tập kiểm tra (Test)
              </button>
              <button
                :class="{ active: phase === 'validation' }"
                :aria-pressed="phase === 'validation'"
                @click="phase = 'validation'"
              >
                Tập chọn (Validation)
              </button>
            </div>
          </div>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Mô hình</th>
                  <th>Lệch TB (MAE ↓)</th>
                  <th>RMSE ↓</th>
                  <th>R²</th>
                  <th>Số giờ</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(metric, name) in report[phase]"
                  :key="name"
                  :class="{ selected: name === report.selected_model }"
                >
                  <th>
                    {{ modelLabels[name] ?? name }}
                    <span
                      v-if="name === report.selected_model"
                      class="mini-badge"
                    >
                      Đang dùng
                    </span>
                  </th>
                  <td><b>{{ formatNumber(metric.mae) }}</b></td>
                  <td>{{ formatNumber(metric.rmse) }}</td>
                  <td>{{ formatNumber(metric.r2, 3) }}</td>
                  <td>{{ metric.count }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section v-if="report.threshold_curve?.length" class="card compact-card">
          <div class="card-header">
            <div>
              <h3>Thử các mức độ nhạy cảnh báo (1% → 15%)</h3>
              <p class="card-sub">
                Giúp chọn điểm cân bằng giữa bắt nhiều sự cố và tránh báo nhầm
              </p>
            </div>
          </div>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Độ nhạy</th>
                  <th>Số cảnh báo</th>
                  <th>Độ chuẩn xác</th>
                  <th>Bắt được</th>
                  <th>F1</th>
                  <th>Báo nhầm</th>
                  <th>Bỏ sót</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="pt in report.threshold_curve"
                  :key="pt.tail_percent"
                  :class="{ selected: pt.tail_percent === report.tail_percent }"
                >
                  <th>
                    {{ pt.tail_percent }}%
                    <span
                      v-if="pt.tail_percent === report.tail_percent"
                      class="mini-badge"
                    >
                      Hiện tại
                    </span>
                  </th>
                  <td>{{ pt.alert_count }}</td>
                  <td>
                    {{
                      pt.precision == null
                        ? "—"
                        : formatNumber(pt.precision * 100, 0) + "%"
                    }}
                  </td>
                  <td>
                    {{
                      pt.recall == null
                        ? "—"
                        : formatNumber(pt.recall * 100, 0) + "%"
                    }}
                  </td>
                  <td>
                    {{
                      pt.f1 == null ? "—" : formatNumber(pt.f1 * 100, 0) + "%"
                    }}
                  </td>
                  <td>{{ pt.fp }}</td>
                  <td>{{ pt.fn }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <div class="overview-two-col">
          <section class="card compact-card">
            <div class="card-header">
              <div>
                <h3>Chia dữ liệu theo thời gian</h3>
                <p class="card-sub">
                  Bỏ cách 2 dòng ranh giới (#{{ report.purged_records.join(", #") }}) để không nhìn trộm tương lai
                </p>
              </div>
            </div>
            <div class="split-grid">
              <article
                v-for="item in orderedSplit"
                :key="item.name"
                :class="item.name"
              >
                <span>{{
                  item.name === "train"
                    ? "Tập học"
                    : item.name === "validation"
                      ? "Tập chọn"
                      : "Tập kiểm tra"
                }}</span>
                <strong>{{ item.count }} <small>giờ</small></strong>
                <small>{{ formatTime(item.start_at) }} → {{ formatTime(item.end_at) }}</small>
              </article>
            </div>
          </section>

          <section class="card compact-card importance-panel">
            <div class="card-header">
              <div>
                <h3>Chỉ số ảnh hưởng mạnh nhất</h3>
                <p class="card-sub">Mức độ đóng góp vào dự báo tải giờ kế tiếp</p>
              </div>
            </div>
            <div v-for="item in importance" :key="item.name" class="importance-row">
              <span>{{ featureLabels[item.name] ?? item.name }}</span>
              <div class="bar-track">
                <i :style="{ width: `${item.value * 100}%` }" />
              </div>
              <b>{{ formatNumber(item.value * 100, 1) }}%</b>
            </div>
          </section>
        </div>
      </div>
    </details>
  </div>
</template>
