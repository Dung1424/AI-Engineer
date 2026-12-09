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
  beginReview,
  cancelReview,
  saveReview,
  resetPrediction,
  remove,
} = useLab();
const uploadOpen = ref(false),
  reviewDialog = ref<HTMLDialogElement>();
const fields = computed(() => workspace.value?.features ?? []);
const statusLabels: Record<string, string> = {
  queued: "Đang chờ",
  running: "Đang huấn luyện",
  ready: "Sẵn sàng",
  failed: "Chưa thành công",
  interrupted: "Bị gián đoạn",
};
const tabs = [
  { id: "data" as const, label: "Dữ liệu", icon: "file" },
  { id: "training" as const, label: "Huấn luyện & đánh giá", icon: "chart" },
  { id: "scores" as const, label: "Điểm cần kiểm tra", icon: "search" },
  { id: "predict" as const, label: "Dự đoán mới", icon: "spark" },
  { id: "history" as const, label: "Phiên bản", icon: "clock" },
];
function focusContent() {
  if (window.matchMedia("(max-width:700px)").matches)
    document
      .querySelector("#lab-content")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
}
async function chooseDataset(id: string) {
  if (await selectDataset(id)) focusContent();
}
async function chooseSample(id: string) {
  if (await sample(id)) focusContent();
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
onMounted(load);
</script>
<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="chart" :size="27" /></span
      ><span
        >Mây<span class="brand-light">Signals</span
        ><small>DỰ ĐOÁN · ĐO LƯỜNG · ĐỐI CHIẾU</small></span
      ></a
    >
    <div class="topbar-actions">
      <button class="button compact mobile-library" @click="showLibrary">
        <AppIcon name="file" :size="15" />Dữ liệu</button
      ><span class="local-badge"><i />Model huấn luyện trên máy</span
      ><a class="api-link" href="/api/docs" target="_blank" rel="noopener"
        >API<AppIcon name="external" :size="14"
      /></a>
    </div>
  </header>
  <div class="workspace">
    <aside id="data-library" class="library">
      <div class="library-heading">
        <div>
          <p class="eyebrow">PHÒNG THỰC HÀNH MODEL</p>
          <h2>
            Dữ liệu của bạn <span>{{ workspace?.datasets.length ?? 0 }}</span>
          </h2>
        </div>
        <button
          class="icon-button"
          aria-label="Tải lại dữ liệu"
          :disabled="locked"
          @click="load"
        >
          <AppIcon name="refresh" :size="17" />
        </button>
      </div>
      <button
        class="button upload-button"
        :disabled="locked"
        @click="openUpload"
      >
        <AppIcon name="plus" :size="17" />Thêm CSV theo giờ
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
          <span class="dataset-icon"><AppIcon name="layers" :size="20" /></span
          ><span
            ><strong>{{ dataset.title }}</strong
            ><small
              >{{ dataset.row_count }} giờ · {{ dataset.labeled_rows }} nhãn đối
              chiếu</small
            ></span
          >
        </button>
        <div v-if="!workspace?.datasets.length" class="library-empty">
          <AppIcon name="layers" :size="31" />
          <p>Chưa có chuỗi dữ liệu</p>
          <span>Chọn mẫu để bắt đầu từ train, test đến dùng model.</span>
        </div>
      </div>
      <section class="sample-box">
        <span class="sample-icon"><AppIcon name="play" :size="17" /></span>
        <h3>Hai tình huống để hiểu model</h3>
        <p>
          Một mẫu ổn định và một mẫu thay đổi ở giai đoạn sau. Toàn bộ là dữ
          liệu mô phỏng.
        </p>
        <button
          v-for="item in workspace?.samples ?? []"
          :key="item.id"
          :disabled="locked"
          @click="chooseSample(item.id)"
        >
          {{ item.title }}<AppIcon name="right" :size="15" />
        </button>
      </section>
      <div class="capabilities">
        <p class="eyebrow">HAI BÀI TOÁN ĐỘC LẬP</p>
        <div>
          <span class="capability-symbol"
            ><AppIcon name="chart" :size="15"
          /></span>
          <div>
            <b>Dự đoán lượng yêu cầu</b><small>Baseline + Random Forest</small>
          </div>
        </div>
        <div>
          <span class="capability-symbol warm"
            ><AppIcon name="search" :size="15"
          /></span>
          <div>
            <b>Tìm điểm khác thường</b
            ><small>Isolation Forest · ngưỡng train</small>
          </div>
        </div>
      </div>
      <p class="session-note">
        <AppIcon name="shield" :size="15" />Model và lịch sử lưu trong SQLite
        theo phiên trình duyệt. Nhận dạng bất thường chưa phải kết luận có sự
        cố.
      </p>
    </aside>
    <main id="lab-content">
      <div class="page-intro">
        <p class="eyebrow">
          <span class="repo-chip">09</span>ỨNG DỤNG AI · PREDICTION & ANOMALY
        </p>
        <h1>Không chỉ dự đoán.<br /><em>Biết model đúng đến đâu.</em></h1>
        <p>
          Từ dữ liệu theo giờ đến dự đoán có đánh giá và cảnh báo có đối chiếu.
        </p>
      </div>
      <div v-if="error && !uploadOpen" class="alert error" role="alert">
        <AppIcon name="info" :size="17" /><span>{{ error }}</span
        ><button v-if="run" :disabled="locked" @click="reloadRun">
          Đọc trạng thái mới
        </button>
      </div>
      <div v-if="notice" class="notice" role="status">
        <AppIcon name="check" :size="16" />{{ notice }}
      </div>
      <div v-if="busy" class="busy-line" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <div v-if="pendingTrain" class="alert warning">
        <span
          >Chưa biết server đã nhận huấn luyện chưa. Xác nhận lại dùng cùng mã
          để tránh chạy trùng.</span
        ><button :disabled="!!busy" @click="retryTraining">Xác nhận lại</button>
      </div>
      <div v-if="pendingPrediction" class="alert warning">
        <span
          >Dự đoán chưa nhận được phản hồi. Giữ đầu vào và mã yêu cầu để xác
          nhận lại.</span
        ><button :disabled="!!busy" @click="retryPrediction">
          Xác nhận dự đoán
        </button>
      </div>
      <template v-if="current"
        ><section class="card dataset-header">
          <div class="dataset-heading">
            <span class="dataset-icon large"
              ><AppIcon name="layers" :size="27"
            /></span>
            <div>
              <p class="eyebrow">CHUỖI GIỜ VÀ NGUỒN ĐƯỢC GIỮ THEO PHIÊN BẢN</p>
              <h2>{{ current.dataset.title }}</h2>
              <p>
                {{ current.dataset.row_count }} giờ ·
                {{ formatTime(current.dataset.start_at) }} →
                {{ formatTime(current.dataset.end_at) }}
              </p>
            </div>
            <button
              class="icon-button danger"
              aria-label="Xóa dữ liệu"
              :disabled="
                locked || !!activeRun || predictionDirty || reviewDirty
              "
              @click="remove"
            >
              <AppIcon name="trash" :size="17" />
            </button>
          </div>
          <div class="dataset-footer">
            <span
              >SHA-256
              <code>{{ current.dataset.hash.slice(0, 16) }}…</code></span
            ><span
              >{{ current.dataset.labeled_rows }} incident chỉ dùng đối
              chiếu</span
            >
          </div>
        </section>
        <div v-if="activeRun" class="job-banner" role="status">
          <span class="spinner" />
          <div>
            <strong>{{ statusLabels[activeRun.status] }}</strong>
            <p>
              Fit model trong process riêng. Có thể đọc những lần chạy đã hoàn
              tất trong lúc chờ.
            </p>
          </div>
          <span>CPU · local</span>
        </div>
        <div
          class="document-tabs"
          role="group"
          aria-label="Nội dung phòng mô hình"
        >
          <button
            v-for="item in tabs"
            :key="item.id"
            :class="{ active: tab === item.id }"
            :aria-pressed="tab === item.id"
            @click="tab = item.id"
          >
            <AppIcon :name="item.icon" :size="16" />{{ item.label }}
          </button>
        </div>
        <section v-if="tab === 'data'" class="card data-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">ĐIỀU GÌ ĐÃ BIẾT, ĐIỀU GÌ CẦN DỰ ĐOÁN?</p>
              <h2>Nhìn dữ liệu trước khi học</h2>
            </div>
            <button class="button primary" @click="tab = 'training'">
              Đi tới huấn luyện<AppIcon name="right" :size="15" />
            </button>
          </div>
          <div class="learning-cards">
            <article>
              <b>Đầu vào</b>
              <p>
                Giờ, thứ, người dùng, lưu lượng, tỷ lệ lỗi, độ trễ và số yêu cầu
                giờ vừa qua.
              </p>
            </article>
            <article>
              <b>Target</b>
              <p>
                <code>next_hour_tickets</code>: kết quả của giờ kế tiếp, chỉ có
                sau khi giờ đó kết thúc.
              </p>
            </article>
            <article>
              <b>Nhãn đối chiếu</b>
              <p>
                <code>incident</code> không được đưa vào đặc trưng hoặc dùng fit
                IsolationForest.
              </p>
            </article>
          </div>
          <p class="hint">
            Schema có 7 đặc trưng; cột mục tiêu và incident không được đưa vào
            suy luận mới. Chuỗi giờ liên tục, calendar khớp timestamp,
            previous_tickets khớp target của giờ liền trước. Không tự bỏ hoặc
            điền ô lỗi.
          </p>
          <div
            class="table-scroll"
            tabindex="0"
            aria-label="Bảng nguồn theo giờ"
          >
            <table>
              <thead>
                <tr>
                  <th>Bản ghi</th>
                  <th>Thời điểm</th>
                  <th
                    v-for="field in fields"
                    :key="field.name"
                    :title="field.label"
                  >
                    {{ field.name }}
                  </th>
                  <th>next_hour_tickets</th>
                  <th>incident</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in current.dataset.rows ?? []" :key="row.record">
                  <th>#{{ row.record }}</th>
                  <td>{{ formatTime(row.observed_at) }}</td>
                  <td v-for="field in fields" :key="field.name">
                    {{ formatNumber(row.features[field.name], 4) }}
                  </td>
                  <td>{{ row.actual }}</td>
                  <td>{{ row.incident ?? "Chưa có nhãn" }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="pagination">
            <span>{{ current.dataset.row_count }} bản ghi · 25 dòng/trang</span>
            <div>
              <button
                class="button compact"
                :disabled="locked || current.page <= 1"
                @click="dataPage(current.page - 1)"
              >
                Trước</button
              ><b
                >{{ current.page }} /
                {{ Math.ceil(current.dataset.row_count / 25) }}</b
              ><button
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
        </section>
        <template v-else-if="tab === 'training'"
          ><section class="card training-controls">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">MỘT LẦN CHẠY, MỘT BỘ KẾT QUẢ CÓ NGUỒN</p>
                <h2>Huấn luyện và đặt ngưỡng</h2>
              </div>
              <span class="source-pill"
                >{{ current.runs.length }} / 5 lần local</span
              >
            </div>
            <div class="training-form">
              <label
                >Độ nhạy cảnh báo<select
                  v-model.number="tail"
                  :disabled="locked || !!activeRun"
                >
                  <option :value="1">Ít cảnh báo · đuôi 1% train</option>
                  <option :value="3">Đuôi 3% train</option>
                  <option :value="5">Mặc định · đuôi 5% train</option>
                  <option :value="10">Nhạy hơn · đuôi 10% train</option>
                </select></label
              ><button
                class="button primary"
                :disabled="locked || !!activeRun || current.runs.length >= 5"
                @click="startTraining"
              >
                <AppIcon name="play" :size="16" />{{
                  activeRun ? "Đang huấn luyện…" : "Huấn luyện model"
                }}
              </button>
            </div>
            <p class="hint">
              Không tải model có sẵn: Random Forest và Isolation Forest được fit
              trên dữ liệu train của CSV này. Ngưỡng phần đuôi là quy tắc cảnh
              báo, không phải xác suất sự cố.
            </p>
          </section>
          <section v-if="run" class="run-strip">
            <div>
              <span class="status-dot" :class="run.status" /><strong>{{
                statusLabels[run.status]
              }}</strong
              ><span
                >Run {{ run.id.slice(0, 8) }} · đuôi {{ run.tail_percent }}% ·
                {{ new Date(run.created_at).toLocaleString("vi-VN") }}</span
              >
            </div>
            <button class="text-button" :disabled="locked" @click="reloadRun">
              <AppIcon name="refresh" :size="14" />Đọc trạng thái
            </button>
          </section>
          <p v-if="run?.error" class="alert warning">{{ run.error }}</p>
          <template v-if="ready && report"
            ><div class="report-actions">
              <span
                >Kết quả thuộc run đang mở, không đổi theo cấu hình lần huấn
                luyện kế tiếp.</span
              >
              <div>
                <a
                  class="button compact"
                  :href="exportUrl(run!.id, 'csv')"
                  download
                  ><AppIcon name="download" :size="14" />CSV</a
                ><a
                  class="button compact"
                  :href="exportUrl(run!.id, 'json')"
                  download
                  >JSON</a
                >
              </div>
            </div>
            <EvaluationPanel :report="report" />
            <div class="next-actions">
              <button class="button" @click="tab = 'scores'">
                Xem điểm và bỏ sót<AppIcon name="right" :size="15" /></button
              ><button class="button primary" @click="tab = 'predict'">
                Thử dự đoán mới<AppIcon name="spark" :size="15" />
              </button></div
          ></template>
          <section v-else class="card empty-panel">
            <AppIcon name="chart" :size="37" />
            <h3>
              {{
                run && ["queued", "running"].includes(run.status)
                  ? "Model đang học từ phần train."
                  : "Bắt đầu bằng một mốc so sánh rõ ràng."
              }}
            </h3>
            <p>
              Baseline lấy trung bình train. Random Forest phải được đối chiếu
              với baseline trước khi bạn dùng kết quả dự đoán.
            </p>
          </section></template
        >
        <template v-else-if="tab === 'scores'"
          ><section v-if="ready && rows" class="card scores-panel">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">DỰ ĐOÁN VÀ CẢNH BÁO ĐƯỢC GIỮ RIÊNG</p>
                <h2>Những điểm cần nhìn kỹ</h2>
              </div>
              <span class="source-pill">Run {{ run!.id.slice(0, 8) }}</span>
            </div>
            <TimeSeriesChart
              v-if="mode === 'all'"
              :rows="rows.rows"
            /><ScoreTable
              :data="rows"
              :split="split"
              :mode="mode"
              :disabled="locked"
              @filter="loadRows"
              @page="loadRows(split, mode, $event)"
              @use="useRow"
              @review="beginReview"
            />
            <p class="hint">
              Train là điểm model đã học, không phải bằng chứng khái quát. Cảnh
              báo dựa trên 4 chỉ số vận hành; sai số dự đoán dựa target giờ tới.
              Nhãn incident trống không được coi là âm tính.
            </p>
          </section>
          <section v-else class="card empty-panel">
            <AppIcon name="search" :size="35" />
            <h3>Cần một lần huấn luyện hoàn tất</h3>
            <p>
              Mở tab Huấn luyện & đánh giá hoặc chọn một model đã sẵn sàng trong
              Phiên bản.
            </p>
          </section></template
        >
        <template v-else-if="tab === 'predict'"
          ><PredictionPanel
            v-if="ready"
            v-model:features="predictionForm"
            :fields="fields"
            :prediction="prediction"
            :history="run?.predictions ?? []"
            :dirty="predictionDirty"
            :disabled="locked"
            @predict="makePrediction"
            @reset="resetPrediction"
            @open="openPrediction"
          />
          <section v-else class="card empty-panel">
            <AppIcon name="spark" :size="35" />
            <h3>Chọn model đã huấn luyện để suy luận</h3>
            <p>
              Mỗi đầu vào và kết quả được gắn đúng run ID và fingerprint, không
              tự đổi sang model mới nhất.
            </p>
          </section></template
        >
        <section v-else class="card history-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">MODEL, NGUỒN VÀ NGƯỠNG ĐI CÙNG NHAU</p>
              <h2>Phiên bản huấn luyện</h2>
            </div>
          </div>
          <div v-if="!current.runs.length" class="empty-note">
            Chưa huấn luyện model trên dữ liệu này.
          </div>
          <button
            v-for="item in current.runs"
            :key="item.id"
            class="history-row"
            :class="{ active: run?.id === item.id }"
            :disabled="locked"
            @click="selectRun(item.id)"
          >
            <span class="history-symbol"
              ><AppIcon name="layers" :size="19"
            /></span>
            <div>
              <strong
                >{{
                  item.report
                    ? modelLabels[item.report.selected_model]
                    : statusLabels[item.status]
                }}
                · đuôi {{ item.tail_percent }}%</strong
              >
              <p>
                {{ new Date(item.created_at).toLocaleString("vi-VN") }} ·
                {{
                  item.duration_ms
                    ? (item.duration_ms / 1000).toFixed(1) + " giây"
                    : statusLabels[item.status]
                }}
              </p>
              <small v-if="item.artifact_hash"
                >SHA {{ item.artifact_hash.slice(0, 16) }}…</small
              >
            </div>
            <span class="run-status" :class="item.status">{{
              statusLabels[item.status]
            }}</span><AppIcon name="right" :size="16" />
          </button>
          <p class="hint">
            Huấn luyện lại tạo lần chạy mới. Chọn một lần để đọc metric, chấm
            điểm và dự đoán bằng đúng model đó. Những lần cũ vẫn giữ nguồn
            riêng; xem test nhiều lần để chỉnh model sẽ làm đánh giá lạc quan.
          </p>
        </section></template
      >
      <section v-else class="card welcome-panel">
        <div class="signal-art" aria-hidden="true">
          <div><span /><span /><span /><span /><span /><span /><span /></div>
          <i><AppIcon name="spark" :size="23" /></i>
        </div>
        <p class="eyebrow">TỪ MODEL CHẠY ĐƯỢC ĐẾN MODEL KIỂM ĐƯỢC</p>
        <h2>Dự đoán một con số.<br />Kiểm tra cả những điều bị bỏ sót.</h2>
        <p>
          Học cách chia thời gian, so baseline và dùng cảnh báo có ngưỡng. Bắt
          đầu bằng 720 giờ dữ liệu mô phỏng.
        </p>
        <div class="welcome-actions">
          <button
            class="button primary"
            :disabled="locked"
            @click="chooseSample('support-load')"
          >
            <AppIcon name="play" :size="16" />Thử dữ liệu tải hỗ trợ</button
          ><button class="button" :disabled="locked" @click="openUpload">
            Tải CSV đúng schema
          </button>
        </div>
        <div class="welcome-steps">
          <article>
            <b>01</b>
            <h3>Hiểu đầu vào</h3>
            <p>Tách đặc trưng đã biết và kết quả tương lai cần đoán.</p>
          </article>
          <article>
            <b>02</b>
            <h3>Đo trước khi dùng</h3>
            <p>Fit train, chọn validation và đối chiếu test.</p>
          </article>
          <article>
            <b>03</b>
            <h3>Nhìn cả lỗi</h3>
            <p>Kiểm cảnh báo nhầm, bỏ sót và dữ liệu khác train.</p>
          </article>
        </div>
      </section>
      <footer class="page-footer">
        <span>REPO 09 / AI ENGINEER</span
        ><span>scikit-learn · Random Forest · Isolation Forest · Local</span>
      </footer>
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
    <header class="panel-heading">
      <div>
        <p class="eyebrow">GHI NHẬN CỦA NGƯỜI DÙNG</p>
        <h2 id="review-title">Đối chiếu cảnh báo #{{ reviewRow?.record }}</h2>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng đối chiếu"
        :disabled="locked"
        @click="cancelReview"
      >
        <AppIcon name="close" />
      </button>
    </header>
    <template v-if="reviewRow"
      ><p class="hint">
        {{ formatTime(reviewRow.observed_at) }} · score
        {{ formatNumber(reviewRow.raw_score, 5) }} · incident
        {{ reviewRow.incident ?? "chưa có nhãn" }}. Ghi chú không sửa nhãn gốc
        hoặc huấn luyện lại model.
      </p>
      <p v-if="error" class="alert error" role="alert">{{ error }}</p>
      <div class="review-source">
        <span v-for="(value, name) in reviewRow.features" :key="name"
          ><code>{{ name }}</code
          ><b>{{ formatNumber(value, 4) }}</b></span
        >
      </div>
      <form @submit.prevent="saveReview">
        <label
          >Kết quả đối chiếu<select v-model="reviewStatus" :disabled="locked">
            <option value="needs_context">Cần thêm ngữ cảnh</option>
            <option value="confirmed">Xác nhận có vấn đề</option>
            <option value="false_alarm">Cảnh báo nhầm</option>
          </select></label
        ><label
          >Ghi chú đối chiếu<textarea
            v-model="reviewText"
            rows="3"
            minlength="5"
            maxlength="600"
            required
            :disabled="locked"
            placeholder="Đã kiểm những chỉ số nào? Cần xem thêm điều gì?"
          />
        </label>
        <footer class="dialog-footer">
          <button
            type="button"
            class="button"
            :disabled="locked"
            @click="cancelReview"
          >
            Đóng</button
          ><button
            class="button primary"
            :disabled="locked || reviewText.trim().length < 5"
          >
            Lưu đối chiếu<AppIcon name="check" :size="15" />
          </button>
        </footer></form
    ></template>
  </dialog>
</template>
