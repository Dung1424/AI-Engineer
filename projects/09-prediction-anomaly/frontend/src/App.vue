<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import UploadDialog from "./components/UploadDialog.vue";
import EvaluationPanel from "./components/EvaluationPanel.vue";
import TimeSeriesChart from "./components/TimeSeriesChart.vue";
import ScoreTable from "./components/ScoreTable.vue";
import PredictionPanel from "./components/PredictionPanel.vue";
import { useLab } from "./composables/useLab";
import {
  exportUrl,
  featureLabels,
  formatNumber,
  formatTime,
  modelLabels,
} from "./services/api";

const {
  workspace,
  current,
  run,
  report,
  rows,
  busy,
  error,
  notice,
  tab,
  tail,
  split,
  mode,
  predictionForm,
  prediction,
  predictionDirty,
  opsBrief,
  batchResult,
  reviewRow,
  reviewText,
  reviewStatus,
  reviewDirty,
  pendingTrain,
  pendingPrediction,
  activeRun,
  ready,
  locked,
  load,
  selectDataset,
  selectRun,
  sample,
  upload,
  dataPage,
  startTraining,
  retryTraining,
  reloadRun,
  loadRows,
  useRow,
  makePrediction,
  retryPrediction,
  openPrediction,
  generateBrief,
  runBatchPredict,
  beginReview,
  cancelReview,
  saveReview,
  resetPrediction,
  remove,
} = useLab();

const uploadOpen = ref(false);
const reviewDialog = ref<HTMLDialogElement>();
const dataSubTab = ref<"rows" | "runs">("rows");
const fields = computed(() => workspace.value?.features ?? []);

const statusLabels: Record<string, string> = {
  queued: "Đang chờ",
  running: "Đang huấn luyện",
  ready: "Sẵn sàng",
  failed: "Lỗi",
  interrupted: "Đã dừng",
};

const sampleHints: Record<string, { short: string; desc: string }> = {
  "support-load": {
    short: "1. Vận hành ổn định",
    desc: "Dữ liệu bình thường, dự đoán sát",
  },
  "shifted-load": {
    short: "2. Dữ liệu thay đổi (Drift)",
    desc: "Tải tăng vọt cuối kỳ, cần học lại",
  },
  "flash-sale-incidents": {
    short: "3. Cao điểm Flash Sale",
    desc: "Nhiều đợt sự cố kép cần cảnh báo",
  },
};

const mainTabs = [
  { id: "training" as const, label: "Tổng quan", icon: "chart" },
  { id: "scores" as const, label: "Cảnh báo cần xem", icon: "search" },
  { id: "predict" as const, label: "Dự đoán & Quét lô", icon: "spark" },
  { id: "data" as const, label: "Dữ liệu & Lịch sử", icon: "file" },
];

function focusContent() {
  if (window.matchMedia("(max-width:760px)").matches) {
    document
      .querySelector("#lab-content")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

async function chooseDataset(id: string) {
  if (await selectDataset(id)) {
    tab.value = "training";
    focusContent();
  }
}

async function chooseSample(id: string) {
  if (await sample(id)) {
    tab.value = "training";
    focusContent();
  }
}

function openUpload() {
  if (predictionDirty.value || reviewDirty.value) {
    error.value = "Lưu hoặc bỏ phần đang sửa trước khi thêm CSV.";
    return;
  }
  error.value = "";
  uploadOpen.value = true;
}

function showLibrary() {
  document
    .querySelector("#data-library")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}

watch(reviewRow, (value) => {
  if (value && !reviewDialog.value?.open) reviewDialog.value?.showModal();
  else if (!value) reviewDialog.value?.close();
});

onMounted(async () => {
  await load();
  tab.value = "training";
});
</script>

<template>
  <header class="topbar">
    <a class="brand" href="/">
      <span class="brand-mark"><AppIcon name="chart" :size="20" /></span>
      <span>
        Mây<span class="brand-light">Signals</span>
        <small>Dự báo tải &amp; Cảnh báo sự cố</small>
      </span>
    </a>

    <div class="topbar-actions">
      <button class="button compact mobile-library" @click="showLibrary">
        <AppIcon name="file" :size="15" />Dữ liệu
      </button>

      <details class="engine-status-menu">
        <summary class="engine-status-trigger">
          <i class="engine-dot" :class="{ ready: workspace?.ai?.ready }" />
          <span>{{
            workspace?.ai?.ready
              ? "ML trên máy · Cloudflare AI sẵn sàng"
              : "ML trên máy · Chạy offline"
          }}</span>
          <AppIcon name="down" :size="13" />
        </summary>
        <div class="engine-status-popover">
          <p class="mini-label">TRẠNG THÁI HỆ THỐNG</p>
          <div class="engine-status-item">
            <b>Dự đoán &amp; Bất thường (100% trên máy)</b>
            <small>
              Đua 4 mô hình tự động · Khoảng an toàn 90% · Theo dõi trôi dữ liệu
              PSI (scikit-learn {{ workspace?.engine?.sklearn_version ?? "1.6" }})
            </small>
          </div>
          <div class="engine-status-item">
            <b>AI giải thích kết quả (Tùy chọn)</b>
            <small v-if="workspace?.ai?.ready">
              Cloudflare AI · <code>{{ workspace.ai.model }}</code>
            </small>
            <small v-else>Đang dùng bộ quy tắc tóm tắt nhanh offline</small>
          </div>
        </div>
      </details>

      <a class="api-link" href="/api/docs" target="_blank" rel="noopener">
        API<AppIcon name="external" :size="13" />
      </a>
    </div>
  </header>

  <div class="workspace">
    <aside id="data-library" class="library">
      <div class="library-heading">
        <h2>
          Dữ liệu <span>{{ workspace?.datasets.length ?? 0 }}</span>
        </h2>
        <button
          class="icon-button"
          aria-label="Tải lại"
          :disabled="locked"
          @click="load"
        >
          <AppIcon name="refresh" :size="16" />
        </button>
      </div>

      <button
        class="button upload-button"
        :disabled="locked"
        @click="openUpload"
      >
        <AppIcon name="plus" :size="15" />Tải file CSV mới
      </button>

      <div class="dataset-list">
        <button
          v-for="dataset in workspace?.datasets ?? []"
          :key="dataset.id"
          class="dataset-row"
          :class="{ active: current?.dataset.id === dataset.id }"
          :disabled="locked"
          @click="chooseDataset(dataset.id)"
        >
          <span class="dataset-icon"><AppIcon name="layers" :size="17" /></span>
          <span>
            <strong>{{ dataset.title }}</strong>
            <small>{{ dataset.row_count }} giờ dữ liệu</small>
          </span>
        </button>

        <div v-if="!workspace?.datasets.length" class="library-empty">
          <p>Chưa có dữ liệu</p>
          <span>Chọn 1 tình huống mẫu bên dưới để dùng thử ngay.</span>
        </div>
      </div>

      <section class="sample-box">
        <h3>Thử nhanh với dữ liệu mẫu</h3>
        <button
          v-for="item in workspace?.samples ?? []"
          :key="item.id"
          class="sample-item"
          :disabled="locked"
          @click="chooseSample(item.id)"
        >
          <span>
            <b>{{ sampleHints[item.id]?.short ?? item.title }}</b>
            <small>{{ sampleHints[item.id]?.desc ?? "720 giờ mô phỏng" }}</small>
          </span>
          <AppIcon name="right" :size="14" />
        </button>
      </section>
    </aside>

    <main id="lab-content">
      <div v-if="error && !uploadOpen" class="alert error" role="alert">
        <AppIcon name="info" :size="16" />
        <span>{{ error }}</span>
        <button v-if="run" :disabled="locked" @click="reloadRun">Thử lại</button>
      </div>
      <div v-if="notice" class="notice" role="status">
        <AppIcon name="check" :size="15" />{{ notice }}
      </div>
      <div v-if="busy" class="busy-line" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <div v-if="pendingTrain" class="alert warning">
        <span>Chưa rõ máy chủ đã nhận lệnh học chưa.</span>
        <button :disabled="!!busy" @click="retryTraining">Xác nhận lại</button>
      </div>
      <div v-if="pendingPrediction" class="alert warning">
        <span>Chưa nhận được kết quả dự đoán.</span>
        <button :disabled="!!busy" @click="retryPrediction">Thử lại</button>
      </div>

      <template v-if="current">
        <!-- HEADER GỌN GÀNG CHO BỘ DỮ LIỆU ĐANG MỞ -->
        <section class="dataset-bar">
          <div class="dataset-bar-info">
            <h1>{{ current.dataset.title }}</h1>
            <p>
              {{ current.dataset.row_count }} giờ ·
              {{ formatTime(current.dataset.start_at) }} →
              {{ formatTime(current.dataset.end_at) }}
              <template v-if="run && ready">
                · Phiên bản <code>{{ run.id.slice(0, 6) }}</code> (độ nhạy
                {{ run.tail_percent }}%)
              </template>
            </p>
          </div>
          <div class="dataset-bar-actions">
            <template v-if="ready && run">
              <a
                class="button compact"
                :href="exportUrl(run.id, 'markdown')"
                download
              >
                <AppIcon name="download" :size="14" />Báo cáo (.md)
              </a>
              <a
                class="button compact"
                :href="exportUrl(run.id, 'csv')"
                download
              >
                CSV
              </a>
            </template>
            <button
              class="icon-button danger"
              aria-label="Xóa dữ liệu"
              title="Xóa dữ liệu này"
              :disabled="
                locked || !!activeRun || predictionDirty || reviewDirty
              "
              @click="remove"
            >
              <AppIcon name="trash" :size="16" />
            </button>
          </div>
        </section>

        <div v-if="activeRun" class="job-banner" role="status">
          <span class="spinner" />
          <div>
            <strong>{{ statusLabels[activeRun.status] }}…</strong>
            <p>Đang cho 4 mô hình học từ dữ liệu trên máy (chỉ mất vài giây).</p>
          </div>
        </div>

        <!-- 4 TAB CHÍNH GỌN GÀNG -->
        <nav class="document-tabs" aria-label="Điều hướng chính">
          <button
            v-for="item in mainTabs"
            :key="item.id"
            :class="{
              active:
                tab === item.id ||
                (item.id === 'data' && tab === 'history'),
            }"
            @click="tab = item.id"
          >
            <AppIcon :name="item.icon" :size="15" />{{ item.label }}
          </button>
        </nav>

        <!-- TAB 1: TỔNG QUAN & HUẤN LUYỆN -->
        <template v-if="tab === 'training'">
          <section class="train-toolbar">
            <div class="train-toolbar-left">
              <label class="inline-select">
                <span>Độ nhạy cảnh báo</span>
                <select
                  v-model.number="tail"
                  :disabled="locked || !!activeRun"
                >
                  <option :value="1">Rất chặt (1% · ít báo nhầm)</option>
                  <option :value="3">Chặt (3%)</option>
                  <option :value="5">Cân bằng (5% · khuyên dùng)</option>
                  <option :value="8">Nhạy (8%)</option>
                  <option :value="10">Nhạy cao (10% · ít bỏ sót)</option>
                  <option :value="15">Rất nhạy (15%)</option>
                </select>
              </label>

              <label
                v-if="current.runs.length > 1"
                class="inline-select"
              >
                <span>Phiên bản</span>
                <select
                  :value="run?.id ?? ''"
                  :disabled="locked"
                  @change="
                    selectRun(($event.target as HTMLSelectElement).value)
                  "
                >
                  <option
                    v-for="item in current.runs"
                    :key="item.id"
                    :value="item.id"
                  >
                    {{
                      item.report
                        ? modelLabels[item.report.selected_model]
                        : statusLabels[item.status]
                    }}
                    · nhạy {{ item.tail_percent }}% ({{ item.id.slice(0, 6) }})
                  </option>
                </select>
              </label>
            </div>

            <button
              class="button primary"
              :disabled="locked || !!activeRun || current.runs.length >= 5"
              @click="startTraining"
            >
              <AppIcon name="play" :size="15" />
              {{
                activeRun
                  ? "Đang huấn luyện…"
                  : ready
                    ? "Huấn luyện phiên bản mới"
                    : "Huấn luyện ngay"
              }}
            </button>
          </section>

          <p v-if="run?.error" class="alert warning">{{ run.error }}</p>

          <template v-if="ready && report">
            <EvaluationPanel
              :report="report"
              :brief="opsBrief"
              :ai="workspace?.ai"
              :disabled="locked"
              @brief="generateBrief"
            />
            <div class="quick-next-bar">
              <button class="button" @click="tab = 'scores'">
                Xem danh sách cảnh báo<AppIcon name="right" :size="15" />
              </button>
              <button class="button primary" @click="tab = 'predict'">
                Quét file CSV / Dự đoán mới<AppIcon name="spark" :size="15" />
              </button>
            </div>
          </template>

          <section v-else class="card empty-panel">
            <AppIcon name="chart" :size="36" />
            <h3>
              {{
                run && ["queued", "running"].includes(run.status)
                  ? "Máy đang học từ dữ liệu của bạn…"
                  : "Sẵn sàng huấn luyện mô hình dự báo"
              }}
            </h3>
            <p>
              Bấm <b>Huấn luyện ngay</b> ở phía trên để hệ thống tự chọn cách
              đoán chính xác nhất, tính khoảng an toàn 90% và kiểm tra các giờ
              bất thường.
            </p>
          </section>
        </template>

        <!-- TAB 2: CẢNH BÁO CẦN XEM -->
        <template v-else-if="tab === 'scores'">
          <section v-if="ready && rows" class="card scores-panel">
            <div class="card-header">
              <div>
                <h3>Biểu đồ &amp; danh sách các giờ cần kiểm tra</h3>
                <p class="card-sub">
                  Bấm "Đối chiếu" để xác nhận sự cố thật hoặc báo nhầm; bấm "Nạp đầu vào" để mô phỏng thử.
                </p>
              </div>
            </div>
            <TimeSeriesChart v-if="mode === 'all'" :rows="rows.rows" />
            <ScoreTable
              :data="rows"
              :split="split"
              :mode="mode"
              :disabled="locked"
              @filter="loadRows"
              @page="loadRows(split, mode, $event)"
              @use="useRow"
              @review="beginReview"
            />
          </section>
          <section v-else class="card empty-panel">
            <AppIcon name="search" :size="34" />
            <h3>Chưa có kết quả cảnh báo</h3>
            <p>Quay lại tab <b>Tổng quan</b> và bấm Huấn luyện trước.</p>
          </section>
        </template>

        <!-- TAB 3: DỰ ĐOÁN & QUÉT LÔ -->
        <template v-else-if="tab === 'predict'">
          <PredictionPanel
            v-if="ready"
            v-model:features="predictionForm"
            :fields="fields"
            :prediction="prediction"
            :history="run?.predictions ?? []"
            :batch-result="batchResult"
            :dirty="predictionDirty"
            :disabled="locked"
            @predict="makePrediction"
            @reset="resetPrediction"
            @open="openPrediction"
            @batch="runBatchPredict"
          />
          <section v-else class="card empty-panel">
            <AppIcon name="spark" :size="34" />
            <h3>Cần huấn luyện mô hình trước khi dự đoán</h3>
            <p>Quay lại tab <b>Tổng quan</b> và bấm Huấn luyện trước.</p>
          </section>
        </template>

        <!-- TAB 4: DỮ LIỆU GỐC & LỊCH SỬ PHIÊN BẢN -->
        <section v-else class="card data-panel">
          <div class="card-header">
            <div>
              <h3>Dữ liệu đầu vào &amp; Lịch sử huấn luyện</h3>
              <p class="card-sub">
                {{ current.dataset.row_count }} giờ · {{ current.runs.length }} / 5 phiên bản đã lưu
              </p>
            </div>
            <div class="segmented" role="group">
              <button
                type="button"
                :class="{ active: dataSubTab === 'rows' }"
                @click="dataSubTab = 'rows'"
              >
                Bảng dữ liệu gốc
              </button>
              <button
                type="button"
                :class="{ active: dataSubTab === 'runs' }"
                @click="dataSubTab = 'runs'"
              >
                Phiên bản ({{ current.runs.length }})
              </button>
            </div>
          </div>

          <template v-if="dataSubTab === 'rows'">
            <div class="table-scroll" tabindex="0">
              <table>
                <thead>
                  <tr>
                    <th>Thời điểm</th>
                    <th v-for="field in fields" :key="field.name">
                      {{ featureLabels[field.name] ?? field.label }}
                    </th>
                    <th>Yêu cầu giờ sau</th>
                    <th>Sự cố</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="row in current.dataset.rows ?? []" :key="row.record">
                    <th>{{ formatTime(row.observed_at) }}</th>
                    <td v-for="field in fields" :key="field.name">
                      {{ formatNumber(row.features[field.name], 3) }}
                    </td>
                    <td><b>{{ row.actual }}</b></td>
                    <td>
                      {{
                        row.incident == null
                          ? "—"
                          : row.incident === 1
                            ? "Có sự cố"
                            : "Bình thường"
                      }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="pagination">
              <span>{{ current.dataset.row_count }} giờ · 25 dòng/trang</span>
              <div>
                <button
                  class="button compact"
                  :disabled="locked || current.page <= 1"
                  @click="dataPage(current.page - 1)"
                >
                  Trước
                </button>
                <b>{{ current.page }} / {{ Math.ceil(current.dataset.row_count / 25) }}</b>
                <button
                  class="button compact"
                  :disabled="
                    locked || current.page * 25 >= current.dataset.row_count
                  "
                  @click="dataPage(current.page + 1)"
                >
                  Sau
                </button>
              </div>
            </div>
          </template>

          <template v-else>
            <div v-if="!current.runs.length" class="empty-note">
              Chưa có phiên bản huấn luyện nào.
            </div>
            <div class="mini-history-list">
              <button
                v-for="item in current.runs"
                :key="item.id"
                class="history-row"
                :class="{ active: run?.id === item.id }"
                :disabled="locked"
                @click="
                  selectRun(item.id);
                  tab = 'training';
                "
              >
                <div>
                  <strong>
                    {{
                      item.report
                        ? modelLabels[item.report.selected_model]
                        : statusLabels[item.status]
                    }}
                    · Độ nhạy {{ item.tail_percent }}%
                  </strong>
                  <p>
                    {{ new Date(item.created_at).toLocaleString("vi-VN") }} ·
                    {{
                      item.duration_ms
                        ? (item.duration_ms / 1000).toFixed(1) + " giây"
                        : statusLabels[item.status]
                    }}
                  </p>
                </div>
                <span class="run-status" :class="item.status">
                  {{ statusLabels[item.status] }}
                </span>
              </button>
            </div>
          </template>
        </section>
      </template>

      <!-- MÀN HÌNH CHÀO GỌN ĐẸP KHI CHƯA CHỌN DỮ LIỆU -->
      <section v-else class="card welcome-panel">
        <span class="welcome-badge">MÂY SIGNALS · REPO 09</span>
        <h2>Dự báo lượng yêu cầu &amp; phát hiện sớm sự cố hệ thống</h2>
        <p>
          Chọn 1 tình huống mẫu để xem máy tự dự đoán tải giờ tới, chỉ ra giờ
          bất thường kèm nguyên nhân và cảnh báo khi dữ liệu thay đổi.
        </p>
        <div class="welcome-actions">
          <button
            class="button primary"
            :disabled="locked"
            @click="chooseSample('support-load')"
          >
            <AppIcon name="play" :size="15" />Dùng thử mẫu ổn định
          </button>
          <button class="button" :disabled="locked" @click="openUpload">
            <AppIcon name="upload" :size="15" />Tải file CSV của bạn
          </button>
        </div>
      </section>
    </main>
  </div>

  <UploadDialog
    :open="uploadOpen"
    :busy="!!busy"
    :error="error"
    :upload="upload"
    @close="
      uploadOpen = false;
      error = '';
    "
  />

  <dialog
    ref="reviewDialog"
    class="review-dialog"
    aria-labelledby="review-title"
    @cancel.prevent="cancelReview"
  >
    <header class="card-header">
      <div>
        <h2 id="review-title">Đối chiếu giờ cảnh báo #{{ reviewRow?.record }}</h2>
        <p class="card-sub">
          {{ reviewRow ? formatTime(reviewRow.observed_at) : "" }}
        </p>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng"
        :disabled="locked"
        @click="cancelReview"
      >
        <AppIcon name="close" />
      </button>
    </header>

    <template v-if="reviewRow">
      <p v-if="error" class="alert error" role="alert">{{ error }}</p>
      <div class="review-source">
        <span v-for="(value, name) in reviewRow.features" :key="name">
          <small>{{ featureLabels[name] ?? name }}</small>
          <b>{{ formatNumber(value, 3) }}</b>
        </span>
      </div>
      <form @submit.prevent="saveReview">
        <label>
          Kết luận kiểm tra
          <select v-model="reviewStatus" :disabled="locked">
            <option value="confirmed">Xác nhận có sự cố thật</option>
            <option value="false_alarm">Cảnh báo nhầm</option>
            <option value="needs_context">Cần xem thêm log</option>
          </select>
        </label>
        <label>
          Ghi chú ngắn
          <textarea
            v-model="reviewText"
            rows="3"
            minlength="5"
            maxlength="600"
            required
            :disabled="locked"
            placeholder="Ví dụ: Đúng lúc có đợt xả traffic làm tăng độ trễ..."
          />
        </label>
        <footer class="dialog-footer">
          <button
            type="button"
            class="button"
            :disabled="locked"
            @click="cancelReview"
          >
            Đóng
          </button>
          <button
            class="button primary"
            :disabled="locked || reviewText.trim().length < 5"
          >
            Lưu kết luận<AppIcon name="check" :size="15" />
          </button>
        </footer>
      </form>
    </template>
  </dialog>
</template>
