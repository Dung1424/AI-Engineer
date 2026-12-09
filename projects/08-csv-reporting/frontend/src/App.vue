<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import UploadDialog from "./components/UploadDialog.vue";
import DataTable from "./components/DataTable.vue";
import { useReports } from "./composables/useReports";
import { displayNumber, exportUrl, metricLabels } from "./services/api";
import type { Group } from "./types";
const {
  workspace,
  current,
  report,
  analysis,
  evidence,
  busy,
  error,
  notice,
  tab,
  form,
  formDirty,
  resetForm,
  queryChanged,
  reviewText,
  reviewStatus,
  reviewDirty,
  latestNote,
  chooseNote,
  activeNote,
  provider,
  pending,
  evidenceScope,
  evidenceGroup,
  evidenceOpen,
  locked,
  load,
  select,
  sample,
  upload,
  changePage,
  analyze,
  openAnalysis,
  showEvidence,
  closeEvidence,
  createNote,
  retryNote,
  reloadReport,
  saveReview,
  remove,
} = useReports();
const uploadOpen = ref(false),
  evidenceDialog = ref<HTMLDialogElement>();
const columns = computed(() => current.value?.dataset.columns ?? []);
const qualityCells = computed(() =>
  columns.value.reduce((sum, c) => sum + c.missing, 0),
);
const noteFacts = computed(
  () =>
    latestNote.value?.selected_fact_ids
      .map((id) => analysis.value?.result.facts.find((f) => f.id === id))
      .filter((f) => !!f) ?? [],
);
const maxBar = computed(() =>
  Math.max(
    1,
    ...(analysis.value?.result.groups.map((g) =>
      Math.abs(Number(g.value.display)),
    ) ?? []),
  ),
);
const kinds: Record<string, string> = {
  number: "Dạng số",
  mixed: "Số lẫn văn bản",
  text: "Văn bản",
  empty: "Toàn ô trống",
};
const statuses: Record<string, string> = {
  queued: "Đang chờ",
  running: "Đang chọn kết quả",
  ready: "Hoàn tất",
  failed: "Chưa thành công",
  interrupted: "Bị gián đoạn",
};
const tabs = [
  { id: "data" as const, title: "Dữ liệu & chất lượng", icon: "file" },
  { id: "analysis" as const, title: "Phân tích & báo cáo", icon: "chart" },
  { id: "history" as const, title: "Snapshot đã lưu", icon: "clock" },
];
function groupLabel(group: Group) {
  if (!analysis.value?.query.group_by) return "Toàn bộ";
  return group.missing ? "(nhóm trống)" : group.key;
}
function focusContent() {
  if (window.matchMedia("(max-width: 700px)").matches)
    document
      .querySelector("#report-content")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
}
async function chooseDataset(id: string) {
  if (await select(id)) focusContent();
}
async function chooseSample(id: string) {
  if (await sample(id)) focusContent();
}
function openUpload() {
  if (formDirty.value || reviewDirty.value) {
    error.value =
      "Chạy phân tích hoặc bỏ cấu hình/ghi chú đang sửa trước khi thêm CSV.";
    return;
  }
  error.value = "";
  uploadOpen.value = true;
}
function showLibrary() {
  document
    .querySelector("#dataset-library")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}
function addFilter() {
  if (form.value.filters.length < 3)
    form.value.filters.push({
      column: columns.value[0]?.name ?? "",
      operator: "eq",
      value: "",
    });
}
watch(
  () => form.value.metric,
  (metric) => {
    if (metric === "count") form.value.value_column = "";
    else if (!form.value.value_column)
      form.value.value_column =
        columns.value.find((c) => c.numbers > 0)?.name ??
        columns.value[0]?.name ??
        "";
  },
);
watch(evidenceOpen, (value) => {
  if (value) evidenceDialog.value?.showModal();
  else evidenceDialog.value?.close();
});
onMounted(load);
</script>
<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="chart" :size="27" /></span
      ><span
        >Mây<span class="brand-light">Reports</span
        ><small>DỮ LIỆU RÕ, BÁO CÁO ĐÚNG</small></span
      ></a
    >
    <div class="topbar-actions">
      <button class="mobile-library button compact" @click="showLibrary">
        <AppIcon name="file" :size="15" />CSV</button
      ><span class="local-badge"><i />Go tính · Nguồn đối chiếu được</span
      ><a class="api-link" href="/api" target="_blank" rel="noopener"
        >API<AppIcon name="external" :size="14"
      /></a>
    </div>
  </header>
  <div class="workspace">
    <aside id="dataset-library" class="library">
      <div class="library-heading">
        <div>
          <p class="eyebrow">KHÔNG GIAN DỮ LIỆU</p>
          <h2>
            Thư viện CSV <span>{{ workspace?.datasets.length ?? 0 }}</span>
          </h2>
        </div>
        <button
          class="icon-button"
          aria-label="Tải lại thư viện"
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
        <AppIcon name="plus" :size="18" />Thêm bảng dữ liệu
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
          <span class="dataset-icon"><AppIcon name="file" :size="20" /></span
          ><span
            ><strong>{{ dataset.title }}</strong
            ><small>{{ dataset.row_count }} dòng · CSV bất biến</small></span
          >
        </button>
        <div v-if="!workspace?.datasets.length" class="library-empty">
          <AppIcon name="layers" :size="30" />
          <p>Chưa có bảng dữ liệu</p>
          <span>Thử CSV mẫu để học cả luồng kiểm tra và tính toán.</span>
        </div>
      </div>
      <section class="sample-box">
        <span class="sample-icon"><AppIcon name="spark" :size="18" /></span>
        <h3>Bắt đầu bằng một ví dụ</h3>
        <p>Dữ liệu hư cấu, có mẫu sạch và mẫu chứa ô lỗi để đối chiếu.</p>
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
        <p class="eyebrow">CÁCH BÁO CÁO ĐƯỢC TẠO</p>
        <div><i class="ready" />Go · Số hữu tỷ<span>Xác định</span></div>
        <div><i class="ready" />Mẫu nhận xét<span>Sẵn sàng</span></div>
        <div>
          <i :class="{ ready: workspace?.ollama.ready }" />Ollama<span>{{
            workspace?.ollama.ready ? "Sẵn sàng" : "Chưa sẵn sàng"
          }}</span>
        </div>
      </div>
      <p class="session-note">
        <AppIcon name="shield" :size="16" />CSV và snapshot lưu trong SQLite
        trên máy, theo phiên trình duyệt. Chưa có tài khoản đăng nhập.
      </p>
    </aside>
    <main id="report-content">
      <div class="page-intro">
        <p class="eyebrow">
          <span class="repo-chip">08</span>ỨNG DỤNG AI · CSV ANALYTICS
        </p>
        <h1>Từ bảng dữ liệu.<br /><em>Đến báo cáo có căn cứ.</em></h1>
        <p>
          Kiểm tra đầu vào, chọn cách tính và xem lại từng dòng tạo nên kết quả.
        </p>
      </div>
      <div v-if="error && !uploadOpen" class="alert error" role="alert">
        <AppIcon name="info" :size="18" /><span>{{ error }}</span
        ><button v-if="analysis" :disabled="locked" @click="reloadReport">
          Đọc trạng thái mới
        </button>
      </div>
      <div v-if="notice" class="notice" role="status">
        <AppIcon name="check" :size="16" />{{ notice }}
      </div>
      <div v-if="busy" class="busy-line" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <div v-if="pending" class="alert warning">
        <AppIcon name="info" :size="18" /><span
          >Chưa biết server đã nhận tác vụ nhận xét chưa. Xác nhận lại dùng cùng
          mã để tránh chạy trùng.</span
        ><button :disabled="!!busy" @click="retryNote">Xác nhận lại</button>
      </div>
      <template v-if="current"
        ><section class="dataset-header card">
          <div class="dataset-heading">
            <span class="dataset-icon large"
              ><AppIcon name="layers" :size="27"
            /></span>
            <div>
              <p class="eyebrow">BẢNG NGUỒN ĐƯỢC GIỮ NGUYÊN</p>
              <h2>{{ current.dataset.title }}</h2>
              <p>
                {{ current.dataset.row_count }} dòng · {{ columns.length }} cột
                ·
                {{
                  new Date(current.dataset.created_at).toLocaleDateString(
                    "vi-VN",
                  )
                }}
              </p>
            </div>
            <button
              class="icon-button danger"
              aria-label="Xóa CSV"
              :disabled="locked || !!activeNote || formDirty || reviewDirty"
              @click="remove"
            >
              <AppIcon name="trash" :size="18" />
            </button>
          </div>
          <div class="dataset-footer">
            <span
              ><AppIcon name="shield" :size="14" />SHA-256
              <code>{{ current.dataset.hash.slice(0, 16) }}…</code></span
            ><span>Không tự điền hoặc sửa ô lỗi</span>
          </div>
        </section>
        <div class="document-tabs" role="group" aria-label="Nội dung dữ liệu">
          <button
            v-for="item in tabs"
            :key="item.id"
            :class="{ active: tab === item.id }"
            :aria-pressed="tab === item.id"
            @click="tab = item.id"
          >
            <AppIcon :name="item.icon" :size="17" />{{ item.title }}</button
          ><span v-if="formDirty || reviewDirty" class="draft-label"
            >Có phần chưa lưu</span
          >
        </div>
        <section v-if="tab === 'data'" class="card data-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">HIỂU BẢNG TRƯỚC KHI TÍNH</p>
              <h2>Hồ sơ dữ liệu</h2>
            </div>
            <button class="button primary" @click="tab = 'analysis'">
              Đi tới phân tích<AppIcon name="right" :size="15" />
            </button>
          </div>
          <div class="profile-summary">
            <span
              ><b>{{ current.dataset.row_count }}</b> dòng dữ liệu</span
            ><span
              ><b>{{ columns.length }}</b> cột</span
            ><span :class="{ warn: qualityCells > 0 }"
              ><b>{{ qualityCells }}</b> ô trống toàn bảng</span
            >
          </div>
          <div class="column-grid">
            <article
              v-for="column in columns"
              :key="column.name"
              class="column-card"
            >
              <div>
                <strong>{{ column.name }}</strong><span
                  class="kind-pill"
                  :class="column.kind"
                  >{{ kinds[column.kind] }}</span
                >
              </div>
              <p>
                {{ column.distinct }} giá trị khác nhau · {{ column.missing }} ô
                trống
              </p>
              <small
                >{{ column.numbers }} ô đúng dạng số ·
                {{ column.non_numeric }} ô khác dạng số</small
              >
            </article>
          </div>
          <p class="hint">
            <AppIcon name="info" :size="16" />“Khác dạng số” là bình thường với
            cột văn bản. Chỉ coi là lỗi khi bạn chọn cột đó để tính số. Ngày và
            mã đơn không tự chuyển kiểu.
          </p>
          <div class="table-heading">
            <h3>Xem bảng nguồn</h3>
            <span
              >Bản ghi là thứ tự dữ liệu; dòng là vị trí trong file CSV.</span
            >
          </div>
          <DataTable
            :columns="columns"
            :rows="current.dataset.rows"
            :total="current.dataset.row_count"
            :page="current.page"
            :disabled="locked"
            @page="changePage"
          />
        </section>
        <template v-else-if="tab === 'analysis'"
          ><section class="card query-panel">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">BẠN CHỌN PHÉP TÍNH, GO THỰC HIỆN</p>
                <h2>Đặt câu hỏi cho dữ liệu</h2>
              </div>
              <span class="step-badge">01 / Cấu hình</span>
            </div>
            <form @submit.prevent="analyze">
              <div class="query-fields">
                <label
                  >Phép tính<select v-model="form.metric" :disabled="locked">
                    <option
                      v-for="(label, key) in metricLabels"
                      :key="key"
                      :value="key"
                    >
                      {{ label }}
                    </option>
                  </select></label
                ><label
                  >Cột giá trị<select
                    v-model="form.value_column"
                    :disabled="locked || form.metric === 'count'"
                  >
                    <option value="">Không cần khi đếm dòng</option>
                    <option
                      v-for="column in columns"
                      :key="column.name"
                      :value="column.name"
                    >
                      {{ column.name }}
                    </option>
                  </select></label
                ><label
                  >Nhóm theo<select v-model="form.group_by" :disabled="locked">
                    <option value="">Toàn bộ dữ liệu</option>
                    <option
                      v-for="column in columns"
                      :key="column.name"
                      :value="column.name"
                    >
                      {{ column.name }}
                    </option>
                  </select></label
                ><label
                  >Ô thiếu hoặc sai số<select
                    v-model="form.invalid_policy"
                    :disabled="locked || form.metric === 'count'"
                  >
                    <option value="reject">Dừng và báo lỗi</option>
                    <option value="exclude">
                      Loại dòng, ghi rõ số bị loại
                    </option>
                  </select></label
                >
              </div>
              <div class="filter-heading">
                <h3>
                  Bộ lọc <span>{{ form.filters.length }}/3 · kết hợp AND</span>
                </h3>
                <button
                  type="button"
                  class="text-button"
                  :disabled="locked || form.filters.length >= 3"
                  @click="addFilter"
                >
                  <AppIcon name="plus" :size="15" />Thêm điều kiện
                </button>
              </div>
              <div
                v-for="(filter, index) in form.filters"
                :key="index"
                class="filter-row"
              >
                <select
                  v-model="filter.column"
                  :aria-label="`Cột lọc ${index + 1}`"
                  :disabled="locked"
                >
                  <option
                    v-for="column in columns"
                    :key="column.name"
                    :value="column.name"
                  >
                    {{ column.name }}
                  </option></select
                ><select
                  v-model="filter.operator"
                  :aria-label="`Toán tử lọc ${index + 1}`"
                  :disabled="locked"
                >
                  <option value="eq">Bằng (văn bản)</option>
                  <option value="contains">Chứa (không phân biệt hoa)</option>
                  <option value="gte">Số ≥</option>
                  <option value="lte">Số ≤</option></select
                ><input
                  v-model="filter.value"
                  :aria-label="`Giá trị lọc ${index + 1}`"
                  :disabled="locked"
                  maxlength="2000"
                  placeholder="Nhập giá trị"
                /><button
                  type="button"
                  class="icon-button"
                  :aria-label="`Bỏ điều kiện ${index + 1}`"
                  :disabled="locked"
                  @click="form.filters.splice(index, 1)"
                >
                  <AppIcon name="close" :size="17" />
                </button>
              </div>
              <p v-if="!form.filters.length" class="empty-filter">
                Chưa có bộ lọc · tính trên tất cả dòng đủ điều kiện.
              </p>
              <div class="query-footer">
                <p>
                  <AppIcon name="shield" :size="16" />Giữ số chính xác, chỉ làm
                  tròn khi hiển thị. Chưa tự suy ra đơn vị.
                </p>
                <button
                  v-if="formDirty"
                  type="button"
                  class="button"
                  :disabled="locked"
                  @click="resetForm"
                >
                  Bỏ thay đổi cấu hình
                </button>
                <button
                  type="submit"
                  class="button primary"
                  :disabled="locked || reviewDirty"
                >
                  <AppIcon name="chart" :size="17" />{{
                    busy ? "Đang xử lý…" : "Chạy phân tích"
                  }}
                </button>
              </div>
            </form>
          </section>
          <div v-if="queryChanged" class="alert warning">
            <AppIcon name="info" :size="18" /><span
              >Cấu hình đã đổi. Kết quả bên dưới vẫn thuộc snapshot đã lưu, chưa
              áp dụng thay đổi mới.</span
            >
          </div>
          <template v-if="analysis"
            ><section class="result-heading">
              <div>
                <p class="eyebrow">02 / KẾT QUẢ TỪ GO</p>
                <h2>
                  {{ metricLabels[analysis.query.metric]
                  }}{{
                    analysis.query.value_column
                      ? ` · ${analysis.query.value_column}`
                      : ""
                  }}
                </h2>
                <p>
                  {{
                    analysis.query.group_by
                      ? `Nhóm theo ${analysis.query.group_by}`
                      : "Toàn bộ dữ liệu"
                  }}
                  · {{ analysis.query.filters.length }} điều kiện · Snapshot
                  {{ analysis.id.slice(0, 8) }}
                </p>
              </div>
              <div class="export-actions">
                <a
                  class="button compact"
                  :href="exportUrl(analysis.id, 'csv')"
                  download
                  ><AppIcon name="download" :size="15" />CSV</a
                ><a
                  class="button compact"
                  :href="exportUrl(analysis.id, 'json')"
                  download
                  >JSON</a
                >
              </div>
            </section>
            <div class="stats-grid">
              <article class="stat-card featured">
                <span>Kết quả toàn bộ dòng được dùng</span
                ><strong>{{
                  displayNumber(analysis.result.overall.display)
                }}</strong
                ><small>{{
                  analysis.result.overall.rounded
                    ? "Hiển thị đã làm tròn · exact giữ trong JSON"
                    : "Tính chính xác bằng số hữu tỷ"
                }}</small>
              </article>
              <button
                class="stat-card"
                :disabled="locked"
                @click="showEvidence('used')"
              >
                <span>Dòng được dùng</span
                ><strong
                  >{{ analysis.result.used_rows
                  }}<small>/ {{ analysis.result.total_rows }}</small></strong
                ><small
                  >Xem dòng đóng góp<AppIcon name="right" :size="12"
                /></small></button
              ><button
                class="stat-card"
                :disabled="locked"
                @click="showEvidence('excluded')"
              >
                <span>Thiếu / sai số bị loại</span
                ><strong>{{
                  analysis.result.missing_rows + analysis.result.invalid_rows
                }}</strong
                ><small
                  >{{ analysis.result.missing_rows }} thiếu ·
                  {{ analysis.result.invalid_rows }} sai</small
                ></button
              ><button
                class="stat-card"
                :disabled="locked"
                @click="showEvidence('filtered')"
              >
                <span>Ngoài bộ lọc</span
                ><strong>{{ analysis.result.filtered_rows }}</strong
                ><small
                  >Xem dòng không khớp<AppIcon name="right" :size="12"
                /></small>
              </button>
            </div>
            <section class="card groups-panel">
              <div class="panel-heading">
                <div>
                  <p class="eyebrow">MỖI NHÓM CÓ DÒNG NGUỒN</p>
                  <h2>So sánh {{ analysis.result.groups.length }} nhóm</h2>
                </div>
                <span class="muted small">Giá trị giảm dần</span>
              </div>
              <button
                v-for="group in analysis.result.groups"
                :key="group.id"
                class="group-row"
                :disabled="locked"
                @click="showEvidence('group', group.id)"
              >
                <div class="group-label">
                  <strong>{{ groupLabel(group) }}</strong><span
                    >{{ group.count }} dòng</span
                  >
                </div>
                <div class="bar-track">
                  <span
                    :class="{ negative: Number(group.value.display) < 0 }"
                    :style="{
                      width: `${Math.max(0.5, (Math.abs(Number(group.value.display)) / maxBar) * 100)}%`,
                    }"
                  />
                </div>
                <b
                  >{{ displayNumber(group.value.display)
                  }}<small v-if="group.value.rounded">≈</small></b
                ><AppIcon name="right" :size="15" />
              </button>
              <p class="hint">
                Bấm nhóm để đối chiếu. Thanh dùng trị tuyệt đối, số âm màu cam;
                độ dài chỉ minh họa gần đúng. Giá trị và phép tính chính xác lưu
                riêng.
              </p>
              <details class="exact-details">
                <summary>Xem giá trị chính xác</summary>
                <p>
                  Toàn bộ: <code>{{ analysis.result.overall.exact }}</code>
                </p>
                <p v-for="group in analysis.result.groups" :key="group.id">
                  {{ groupLabel(group) }}: <code>{{ group.value.exact }}</code>
                </p>
              </details>
            </section>
            <div class="result-warnings">
              <p v-for="warning in analysis.result.warnings" :key="warning">
                <AppIcon name="info" :size="15" />{{ warning }}
              </p>
            </div>
            <section class="card notes-panel">
              <div class="panel-heading">
                <div>
                  <p class="eyebrow">03 / NHẬN XÉT DỰA TRÊN KẾT QUẢ</p>
                  <h2>Từ con số đến điều cần chú ý</h2>
                </div>
                <AppIcon name="spark" :size="24" />
              </div>
              <p class="notes-intro">
                Go dựng câu và số liệu từ kết quả đã tính. Ollama tùy chọn chỉ
                chọn mã kết quả để làm nổi bật; không nhận toàn bộ CSV và không
                được tạo số hay kết luận mới.
              </p>
              <div class="notes-controls">
                <label
                  >Cách chọn kết quả<select
                    v-model="provider"
                    :disabled="locked || !!activeNote"
                  >
                    <option value="template">Mẫu nhận xét xác định</option>
                    <option value="ollama" :disabled="!workspace?.ollama.ready">
                      Ollama{{
                        workspace?.ollama.ready ? "" : " · chưa sẵn sàng"
                      }}
                    </option>
                  </select></label
                ><button
                  class="button primary"
                  :disabled="
                    locked || !!activeNote || queryChanged || reviewDirty
                  "
                  @click="createNote"
                >
                  <AppIcon name="spark" :size="16" />{{
                    activeNote ? "Đang tạo nhận xét…" : "Tạo nhận xét"
                  }}</button
                ><button
                  class="icon-button"
                  aria-label="Đọc lại trạng thái nhận xét"
                  :disabled="locked"
                  @click="reloadReport"
                >
                  <AppIcon name="refresh" :size="17" />
                </button>
              </div>
              <div v-if="activeNote" class="job-banner" role="status">
                <span class="spinner" />{{ statuses[activeNote.status] }} · Số
                liệu đã tính vẫn giữ nguyên.
              </div>
              <p v-if="report?.notes[0]?.error" class="alert warning">
                {{ report.notes[0].error }}
              </p>
              <template v-if="latestNote"
                ><div class="note-meta">
                  <span>{{
                    latestNote.provider === "ollama"
                      ? "Ollama chọn fact"
                      : "Mẫu xác định"
                  }}</span><span>{{
                    latestNote.review_status === "reviewed"
                      ? "Người dùng đã đối chiếu"
                      : latestNote.review_status === "needs_changes"
                        ? "Cần xem lại"
                        : "Bản nháp · chưa đối chiếu"
                  }}</span>
                </div>
                <ol class="fact-list">
                  <li v-for="fact in noteFacts" :key="fact!.id">
                    <span>{{ fact!.text }}</span><button
                      v-if="fact!.group_id"
                      class="text-button"
                      :disabled="locked"
                      @click="showEvidence('group', fact!.group_id)"
                    >
                      Dòng nguồn<AppIcon name="right" :size="13" /></button
                    ><button
                      v-else
                      class="text-button"
                      :disabled="locked"
                      @click="showEvidence('used')"
                    >
                      Nguồn tính<AppIcon name="right" :size="13" />
                    </button>
                  </li>
                </ol>
                <form class="review-form" @submit.prevent="saveReview">
                  <h3>Đối chiếu trước khi sử dụng</h3>
                  <p>
                    Đây là ghi nhận của người dùng, không phải chứng nhận chất
                    lượng tự động.
                  </p>
                  <div>
                    <label
                      >Kết quả đối chiếu<select
                        v-model="reviewStatus"
                        :disabled="locked"
                      >
                        <option value="reviewed">Đã đối chiếu</option>
                        <option value="needs_changes">Cần xem lại</option>
                      </select></label
                    ><label
                      >Ghi chú đối chiếu<textarea
                        v-model="reviewText"
                        rows="2"
                        minlength="5"
                        maxlength="600"
                        required
                        :disabled="locked"
                        placeholder="Bạn đã kiểm những nhóm/dòng nào?"
                      />
                    </label>
                  </div>
                  <button
                    class="button"
                    :disabled="locked || reviewText.trim().length < 5"
                  >
                    Lưu đối chiếu<AppIcon name="check" :size="15" />
                  </button></form
              ></template>
              <div v-else class="empty-note">
                Chưa có nhận xét. Bạn có thể dùng mẫu xác định ngay cả khi chưa
                cài Ollama.
              </div>
              <details v-if="report?.notes.length" class="note-history">
                <summary>{{ report.notes.length }} lần tạo nhận xét</summary>
                <div v-for="note in report.notes" :key="note.id">
                  <span
                    >{{
                      note.provider === "template" ? "Mẫu xác định" : "Ollama"
                    }}
                    ·
                    {{
                      new Date(note.created_at).toLocaleString("vi-VN")
                    }}</span
                  ><b>{{ statuses[note.status] }}</b
                  ><button
                    v-if="note.status === 'ready'"
                    class="text-button"
                    :disabled="locked"
                    @click="chooseNote(note.id)"
                  >
                    {{
                      latestNote?.id === note.id ? "Đang xem" : "Mở nhận xét"
                    }}
                  </button>
                </div>
              </details>
            </section></template
          >
          <section v-else class="card empty-results">
            <AppIcon name="chart" :size="36" />
            <h3>Một câu hỏi rõ, một kết quả kiểm được.</h3>
            <p>
              Chọn phép tính, cột giá trị và nhóm ở trên. Kết quả sẽ lưu cùng
              cấu hình, hash CSV và các dòng nguồn.
            </p>
          </section></template
        >
        <section v-else class="card history-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">CẤU HÌNH VÀ NGUỒN KHÔNG BỊ GHI ĐÈ</p>
              <h2>Snapshot báo cáo</h2>
            </div>
            <span class="muted small"
              >{{ current.analyses.length }} đã lưu</span
            >
          </div>
          <p class="hint">
            Chạy lại cùng cấu hình mở snapshot đã có. CSV nguồn giữ nguyên; thay
            file tạo bộ dữ liệu mới. Nhận xét luôn thuộc một snapshot cụ thể.
          </p>
          <div v-if="!current.analyses.length" class="empty-note">
            Chưa có phân tích. Mở tab Phân tích & báo cáo để bắt đầu.
          </div>
          <button
            v-for="item in current.analyses"
            :key="item.id"
            class="history-row"
            :disabled="locked"
            @click="openAnalysis(item.id)"
          >
            <span class="dataset-icon"
              ><AppIcon name="chart" :size="20"
            /></span>
            <div>
              <strong
                >{{ metricLabels[item.query.metric] }}
                {{ item.query.value_column }} ·
                {{ item.query.group_by || "Toàn bộ" }}</strong
              >
              <p>
                {{ item.used_rows }} dòng dùng ·
                {{ item.query.filters.length }} bộ lọc ·
                {{ new Date(item.created_at).toLocaleString("vi-VN") }}
              </p>
            </div>
            <b>{{ displayNumber(item.overall.display) }}</b><AppIcon
              name="right"
              :size="16"
            />
          </button></section
      ></template>
      <section v-else class="card welcome-panel">
        <div class="sheet-art" aria-hidden="true">
          <span><AppIcon name="chart" :size="43" /></span><i /><i /><i /><b
            >CSV → KẾT QUẢ CÓ NGUỒN</b
          >
        </div>
        <p class="eyebrow">BÁO CÁO BẮT ĐẦU TỪ DỮ LIỆU ĐÚNG</p>
        <h2>Hiểu từng cột.<br />Tin từng con số có căn cứ.</h2>
        <p>
          Chưa cần AI đọc cả file. Bắt đầu bằng phép tính rõ ràng, rồi kiểm
          những dòng đã tạo nên kết quả.
        </p>
        <div class="welcome-actions">
          <button
            class="button primary"
            :disabled="locked"
            @click="chooseSample('sales')"
          >
            <AppIcon name="play" :size="16" />Thử dữ liệu doanh số</button
          ><button class="button" :disabled="locked" @click="openUpload">
            Tải CSV của bạn
          </button>
        </div>
        <div class="welcome-steps">
          <article>
            <b>01</b>
            <h3>Kiểm dữ liệu</h3>
            <p>Nhìn ô thiếu, cột dạng số và bản ghi nguồn.</p>
          </article>
          <article>
            <b>02</b>
            <h3>Tính có quy tắc</h3>
            <p>Lọc, nhóm, tổng hoặc trung bình bằng Go.</p>
          </article>
          <article>
            <b>03</b>
            <h3>Đối chiếu kết quả</h3>
            <p>Mở dòng đóng góp, lưu nhận xét và xuất báo cáo.</p>
          </article>
        </div>
      </section>
      <footer class="page-footer">
        <span>REPO 08 / AI ENGINEER</span
        ><span>Go · SQLite · Phân tích xác định · Vue 3</span>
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
    ref="evidenceDialog"
    class="evidence-dialog"
    aria-labelledby="evidence-title"
    @cancel.prevent="closeEvidence"
  >
    <header class="panel-heading">
      <div>
        <p class="eyebrow">DÒNG NGUỒN CỦA SNAPSHOT</p>
        <h2 id="evidence-title">
          {{
            evidenceScope === "group"
              ? "Các dòng trong nhóm"
              : evidenceScope === "excluded"
                ? "Dòng có ô thiếu / sai số"
                : evidenceScope === "filtered"
                  ? "Dòng ngoài bộ lọc"
                  : "Các dòng đóng góp"
          }}
        </h2>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng dòng nguồn"
        @click="closeEvidence"
      >
        <AppIcon name="close" />
      </button>
    </header>
    <template v-if="evidence"
      ><p class="hint">
        Hash nguồn {{ evidence.dataset_hash.slice(0, 16) }}… ·
        {{ evidence.total }} dòng. Xem ô gốc, không tự điền số thiếu.
      </p>
      <DataTable
        :columns="evidence.columns"
        :rows="evidence.rows"
        :total="evidence.total"
        :page="evidence.page"
        :disabled="locked"
        @page="showEvidence(evidenceScope, evidenceGroup, $event)"
    /></template>
  </dialog>
</template>
