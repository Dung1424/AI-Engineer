<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import UploadDialog from "./components/UploadDialog.vue";
import DataTable from "./components/DataTable.vue";
import { useReports } from "./composables/useReports";
import { displayNumber, exportUrl, metricLabels } from "./services/api";
import type { AnalysisSummary, Group } from "./types";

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
  question,
  lastPlan,
  askQuestion,
  enrichColumn,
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
const totalOutliers = computed(() =>
  columns.value.reduce((sum, c) => sum + (c.outliers ?? 0), 0),
);
const selectedGroupColumn = computed(
  () => columns.value.find((c) => c.name === form.value.group_by) ?? null,
);
const freeTextColumns = computed(() =>
  columns.value.filter((c) => c.free_text),
);
const enrichmentsBySource = computed(() => {
  const map: Record<string, NonNullable<typeof current.value>["dataset"]["enrichments"] extends (infer U)[] | undefined ? U : never> = {};
  for (const item of current.value?.dataset.enrichments ?? []) {
    map[item.source_column] = item;
  }
  return map;
});
const pendingFreeTextCols = computed(() =>
  freeTextColumns.value.filter((c) => !enrichmentsBySource.value[c.name]),
);

const suggestedQuestions = computed(() => {
  const cols = columns.value;
  if (!cols.length) return [];
  const numCol =
    cols.find((c) => c.name === "amount" && c.numbers > 0) ??
    cols.find((c) => c.numbers > 0);
  const dateCol = cols.find((c) => c.kind === "date");
  const segmentCol = cols.find((c) => c.name === "segment");
  const regionCol = cols.find((c) => c.name === "region");
  const textCol =
    segmentCol ??
    regionCol ??
    cols.find((c) => c.name === "category") ??
    cols.find((c) => c.name === "channel") ??
    cols.find((c) => c.kind === "text");
  const statusCol = cols.find((c) => c.name === "status");
  const list: string[] = [];
  if (numCol && dateCol) {
    list.push(
      statusCol
        ? `Tổng ${numCol.name} các đơn completed theo từng tháng là bao nhiêu?`
        : `Tổng ${numCol.name} theo từng tháng là bao nhiêu?`,
    );
  }
  if (numCol && segmentCol) {
    list.push(`Tổng ${numCol.name} theo phân khúc khách hàng (segment)?`);
  }
  if (numCol && textCol && list.length < 3) {
    list.push(`Giá trị trung bình ${numCol.name} theo từng ${textCol.name}?`);
  }
  if (textCol && list.length < 3) {
    list.push(`Đếm số dòng theo từng ${textCol.name}`);
  }
  return list.slice(0, 3);
});

const noteHighlights = computed(() => {
  const brief = latestNote.value?.brief;
  if (brief?.highlights?.length) {
    return brief.highlights.map((h) => ({
      fact_id: h.fact_id,
      text: h.text,
      group_id: analysis.value?.result.facts.find((f) => f.id === h.fact_id)
        ?.group_id,
    }));
  }
  return (
    latestNote.value?.selected_fact_ids
      .map((id) => analysis.value?.result.facts.find((f) => f.id === id))
      .filter((f) => !!f)
      .map((f) => ({ fact_id: f!.id, text: f!.text, group_id: f!.group_id })) ??
    []
  );
});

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
  date: "Ngày tháng",
  mixed: "Số lẫn văn bản",
  text: "Văn bản",
  empty: "Toàn ô trống",
};

const statuses: Record<string, string> = {
  queued: "Đang xếp hàng viết báo cáo…",
  running: "AI đang viết Báo cáo điều hành…",
  ready: "Hoàn tất",
  failed: "Chưa thành công",
  interrupted: "Bị gián đoạn",
};

const tabs = [
  { id: "report" as const, title: "Báo cáo chuẩn", icon: "chart" },
  { id: "explore" as const, title: "Hỏi thêm (AI) & Tùy chỉnh", icon: "spark" },
  { id: "data" as const, title: "Dữ liệu gốc & Chất lượng", icon: "file" },
];

function friendlyCol(name: string): string {
  const low = name.toLowerCase();
  if (low.endsWith("_ai_group")) {
    const base = name.slice(0, -9);
    return `Nhóm AI (${friendlyCol(base)})`;
  }
  const map: Record<string, string> = {
    amount: "Giá trị / Doanh thu",
    revenue: "Doanh thu",
    total: "Tổng tiền",
    sales: "Doanh số",
    price: "Đơn giá",
    category: "Danh mục",
    segment: "Phân khúc khách hàng",
    region: "Khu vực",
    city: "Tỉnh / Thành phố",
    channel: "Kênh bán hàng",
    product: "Sản phẩm",
    status: "Trạng thái",
    date: "Thời gian",
    customer_note: "Phản hồi khách hàng",
    _source_file: "Tệp nguồn",
  };
  return map[low] ?? name;
}

function groupLabel(group: Group) {
  if (!analysis.value?.query.group_by) return "Toàn bộ";
  return group.missing ? "(chưa phân loại)" : group.key;
}

function viewLabel(item: AnalysisSummary): string {
  const q = item.query;
  if (q.group_by && q.group_by_period === "month") {
    return "Diễn biến theo tháng";
  }
  if (q.group_by) {
    const filterTag = q.filters.length ? ` · ${q.filters.length} lọc` : "";
    return `Theo ${friendlyCol(q.group_by)}${filterTag}`;
  }
  return `${metricLabels[q.metric] ?? q.metric} toàn bảng`;
}

function printReport() {
  window.print();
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

watch(
  () => form.value.group_by,
  (colName) => {
    const col = columns.value.find((c) => c.name === colName);
    if (!col || col.kind !== "date") {
      form.value.group_by_period = "";
    }
  },
);

watch(evidenceOpen, (value) => {
  if (value) evidenceDialog.value?.showModal();
  else evidenceDialog.value?.close();
});

onMounted(load);
</script>

<template>
  <header class="topbar no-print">
    <a class="brand" href="/">
      <span class="brand-mark"><AppIcon name="chart" :size="27" /></span>
      <span>
        Mây<span class="brand-light">Reports</span>
        <small>CSV &amp; EXCEL · BÁO CÁO CHUẨN CÓ NGUỒN</small>
      </span>
    </a>
    <div class="topbar-actions">
      <button class="mobile-library button compact" @click="showLibrary">
        <AppIcon name="file" :size="15" />CSV
      </button>
      <details class="ai-status-menu">
        <summary
          class="engine-pill"
          :class="{ ready: workspace?.ai?.ready }"
        >
          <i />
          <span>{{
            workspace?.ai?.ready
              ? "Cloudflare AI sẵn sàng"
              : "Chưa bật Cloudflare AI"
          }}</span>
          <AppIcon name="down" :size="13" />
        </summary>
        <div class="ai-status-popover">
          <p class="eyebrow">TRẠNG THÁI AI &amp; ENGINE ĐANG DÙNG</p>
          <div class="model-status-list">
            <div class="model-status-row">
              <span class="status-dot ready" />
              <div class="model-status-info">
                <strong>Ghép bảng &amp; Tính chính xác (Go)</strong>
                <code>exact-rational-v1 (big.Rat)</code>
              </div>
              <span class="model-state ready">Sẵn sàng</span>
            </div>
            <div class="model-status-row">
              <span
                class="status-dot"
                :class="{ ready: workspace?.ai?.ready }"
              />
              <div class="model-status-info">
                <strong>Hỏi tiếng Việt &amp; Báo cáo (LLM)</strong>
                <code :title="workspace?.ai?.model">{{
                  workspace?.ai?.model || "Chưa cấu hình"
                }}</code>
              </div>
              <span
                class="model-state"
                :class="{ ready: workspace?.ai?.ready }"
              >
                {{ workspace?.ai?.ready ? "Sẵn sàng" : "Chưa bật" }}
              </span>
            </div>
          </div>
        </div>
      </details>
      <a class="api-link" href="/api" target="_blank" rel="noopener">
        API<AppIcon name="external" :size="14" />
      </a>
    </div>
  </header>

  <div class="workspace">
    <aside id="dataset-library" class="library no-print">
      <div class="library-heading">
        <div>
          <p class="eyebrow">KHO BÁO CÁO CSV</p>
          <h2>
            Báo cáo <span>{{ workspace?.datasets.length ?? 0 }}</span>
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
        class="button primary upload-button"
        :disabled="locked"
        @click="openUpload"
      >
        <AppIcon name="plus" :size="18" />Tải CSV / Excel (.xlsx)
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
          <span class="dataset-icon"><AppIcon name="file" :size="19" /></span>
          <span>
            <strong>{{ dataset.title }}</strong>
            <small>{{ dataset.row_count }} dòng</small>
          </span>
        </button>
        <div v-if="!workspace?.datasets.length" class="library-empty">
          <AppIcon name="layers" :size="28" />
          <p>Chưa có báo cáo nào</p>
          <span>Tải 1 hoặc nhiều file CSV lên để tự động tạo báo cáo chuẩn.</span>
        </div>
      </div>

      <section class="sample-box">
        <span class="sample-icon"><AppIcon name="spark" :size="18" /></span>
        <h3>Thử nhanh bộ mẫu chuẩn</h3>
        <p>Chọn 1 mẫu để tự ghép bảng (nếu nhiều file) và xuất báo cáo ngay.</p>
        <button
          v-for="item in workspace?.samples ?? []"
          :key="item.id"
          :disabled="locked"
          @click="chooseSample(item.id)"
        >
          {{ item.title }}<AppIcon name="right" :size="15" />
        </button>
      </section>

      <p class="session-note">
        <AppIcon name="shield" :size="15" />Lưu bền vững trong SQLite local
        (<code>local-workspace</code>).
      </p>
    </aside>

    <main id="report-content">
      <div v-if="error && !uploadOpen" class="alert error no-print" role="alert">
        <AppIcon name="info" :size="18" /><span>{{ error }}</span>
        <button v-if="analysis" :disabled="locked" @click="reloadReport">
          Đọc trạng thái mới
        </button>
      </div>
      <div v-if="notice" class="notice no-print" role="status">
        <AppIcon name="check" :size="16" />{{ notice }}
      </div>
      <div v-if="busy" class="busy-line no-print" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <div v-if="pending" class="alert warning no-print">
        <AppIcon name="info" :size="18" />
        <span>Chưa rõ server đã nhận tác vụ báo cáo chưa. Xác nhận lại dùng cùng mã.</span>
        <button :disabled="!!busy" @click="retryNote">Xác nhận lại</button>
      </div>

      <template v-if="current">
        <!-- COMPACT REPORT HEADER + EXPORT BAR -->
        <section class="dataset-header card compact-header">
          <div class="dataset-heading">
            <span class="dataset-icon large no-print">
              <AppIcon name="chart" :size="24" />
            </span>
            <div>
              <h2>{{ current.dataset.title }}</h2>
              <p>
                {{ current.dataset.row_count }} dòng · {{ columns.length }} cột ·
                {{
                  new Date(current.dataset.created_at).toLocaleDateString(
                    "vi-VN",
                  )
                }}
                <template v-if="current.dataset.duplicate_rows > 0">
                  · {{ current.dataset.duplicate_rows }} dòng trùng
                </template>
              </p>
            </div>
            <div class="export-actions no-print">
              <details v-if="analysis" class="export-menu">
                <summary class="button primary compact">
                  <AppIcon name="download" :size="15" />Tải báo cáo
                  <AppIcon name="down" :size="13" />
                </summary>
                <div class="export-popover">
                  <a
                    :href="exportUrl(analysis.id, 'docx')"
                    download
                  >
                    <strong>Word (.docx)</strong>
                    <span>Báo cáo chuẩn mở trên Word / Docs</span>
                  </a>
                  <button type="button" @click="printReport">
                    <strong>In / Lưu PDF</strong>
                    <span>In hoặc lưu tệp PDF gọn đẹp</span>
                  </button>
                  <a
                    :href="exportUrl(analysis.id, 'markdown')"
                    download
                  >
                    <strong>Markdown (.md)</strong>
                    <span>Báo cáo văn bản kèm bảng tỷ trọng</span>
                  </a>
                  <a
                    :href="exportUrl(analysis.id, 'csv')"
                    download
                  >
                    <strong>Bảng tổng hợp (.csv)</strong>
                    <span>Mở nhanh trong Excel / Sheets</span>
                  </a>
                  <a
                    :href="exportUrl(analysis.id, 'json')"
                    download
                  >
                    <strong>Dữ liệu gốc (.json)</strong>
                    <span>Giữ phân số chính xác &amp; snapshot</span>
                  </a>
                </div>
              </details>
              <button
                class="icon-button danger"
                aria-label="Xóa báo cáo này"
                title="Xóa báo cáo này"
                :disabled="locked || !!activeNote || formDirty || reviewDirty"
                @click="remove"
              >
                <AppIcon name="trash" :size="17" />
              </button>
            </div>
          </div>

          <div
            v-if="current.dataset.relation && current.dataset.relation.mode !== 'single'"
            class="relation-banner"
          >
            <AppIcon name="layers" :size="15" />
            <span>{{ current.dataset.relation.summary }}</span>
          </div>

          <div
            v-for="col in pendingFreeTextCols"
            :key="'pending-' + col.name"
            class="enrich-banner no-print"
          >
            <AppIcon name="spark" :size="15" />
            <span>
              Phát hiện cột văn bản tự do <code>{{ col.name }}</code> ({{
                col.distinct
              }}
              nội dung khác nhau). Bấm để AI gom nhóm theo lô (có cache) rồi Go
              thống kê tỷ trọng 100,0%.
            </span>
            <button
              type="button"
              class="button compact primary"
              :disabled="locked || !workspace?.ai?.ready || reviewDirty"
              @click="enrichColumn(col.name)"
            >
              AI phân loại nhóm
            </button>
          </div>

          <div
            v-for="item in current.dataset.enrichments ?? []"
            :key="'done-' + item.target_column"
            class="enrich-banner done"
          >
            <AppIcon name="check" :size="15" />
            <span>
              Đã gom cột <code>{{ item.source_column }}</code> →
              <code>{{ item.target_column }}</code> thành
              <strong>{{ item.categories.length }} nhóm</strong> ({{
                item.processed
              }}
              dòng xử lý · {{ item.skipped_empty }} ô bỏ trống ·
              {{ item.cache_hits }} cache).
            </span>
            <button
              type="button"
              class="button compact no-print"
              :disabled="locked || !workspace?.ai?.ready || reviewDirty"
              @click="enrichColumn(item.source_column)"
            >
              Chạy lại
            </button>
          </div>
        </section>

        <div
          class="document-tabs no-print"
          role="group"
          aria-label="Chế độ xem"
        >
          <button
            v-for="item in tabs"
            :key="item.id"
            :class="{ active: tab === item.id }"
            :aria-pressed="tab === item.id"
            @click="tab = item.id"
          >
            <AppIcon :name="item.icon" :size="16" />{{ item.title }}
          </button>
          <span v-if="formDirty || reviewDirty" class="draft-label">
            Có phần chưa lưu
          </span>
        </div>

        <!-- TAB 1: STANDARD EXECUTIVE REPORT (DEFAULT) -->
        <template v-if="tab === 'report'">
          <template v-if="analysis">
            <div v-if="lastPlan" class="plan-banner no-print">
              <AppIcon name="spark" :size="15" />
              <span>
                <strong>Câu hỏi “{{ lastPlan.question }}”:</strong>
                {{ lastPlan.explanation }}
              </span>
            </div>

            <!-- 4 KPI TILES -->
            <div class="stats-grid">
              <article class="stat-card featured">
                <span>
                  {{ metricLabels[analysis.query.metric] }}
                  {{ analysis.query.value_column || "" }}
                </span>
                <strong>{{
                  displayNumber(analysis.result.overall.display)
                }}</strong>
                <small>{{
                  analysis.result.overall.rounded
                    ? "Số chính xác lưu trong JSON"
                    : "Tính chính xác tuyệt đối (Go big.Rat)"
                }}</small>
              </article>

              <button
                class="stat-card"
                :disabled="locked"
                @click="showEvidence('used')"
              >
                <span>Dòng được dùng</span>
                <strong>
                  {{ analysis.result.used_rows }}
                  <small>/ {{ analysis.result.total_rows }}</small>
                </strong>
                <small>
                  Mở dòng đóng góp<AppIcon name="right" :size="12" />
                </small>
              </button>

              <button
                class="stat-card"
                :disabled="locked"
                @click="
                  analysis.result.missing_rows + analysis.result.invalid_rows > 0
                    ? showEvidence('excluded')
                    : (tab = 'data')
                "
              >
                <span>Chất lượng dữ liệu</span>
                <strong>{{
                  analysis.result.missing_rows +
                  analysis.result.invalid_rows +
                  current.dataset.duplicate_rows +
                  totalOutliers
                }}</strong>
                <small>
                  {{ current.dataset.duplicate_rows }} trùng ·
                  {{ totalOutliers }} ngoại lai ·
                  {{
                    analysis.result.missing_rows + analysis.result.invalid_rows
                  }}
                  ô lỗi
                </small>
              </button>

              <button
                class="stat-card"
                :disabled="locked"
                @click="showEvidence('filtered')"
              >
                <span>Ngoài bộ lọc</span>
                <strong>{{ analysis.result.filtered_rows }}</strong>
                <small>
                  {{ analysis.query.filters.length }} điều kiện đang áp dụng
                </small>
              </button>
            </div>

            <!-- EXECUTIVE BRIEF (AUTO-GENERATED) -->
            <section class="card notes-panel">
              <div class="panel-heading compact-row">
                <div>
                  <p class="eyebrow">BÁO CÁO ĐIỀU HÀNH CÓ DẪN NGUỒN</p>
                  <h2>Tóm tắt &amp; Điểm nổi bật</h2>
                </div>
                <div class="inline-brief-actions no-print">
                  <select
                    v-model="provider"
                    aria-label="Chế độ viết báo cáo"
                    :disabled="locked || !!activeNote"
                  >
                    <option
                      value="cloudflare"
                      :disabled="!workspace?.ai?.ready"
                    >
                      Cloudflare AI{{
                        workspace?.ai?.ready ? "" : " (chưa bật)"
                      }}
                    </option>
                    <option value="template">Mẫu xác định</option>
                  </select>
                  <button
                    class="button compact"
                    :disabled="
                      locked || !!activeNote || queryChanged || reviewDirty
                    "
                    @click="createNote"
                  >
                    <AppIcon name="spark" :size="14" />{{
                      activeNote
                        ? "Đang viết…"
                        : latestNote
                          ? "Viết lại"
                          : "Tạo báo cáo"
                    }}
                  </button>
                </div>
              </div>

              <div v-if="activeNote" class="job-banner" role="status">
                <span class="spinner" />{{ statuses[activeNote.status] }} · Số
                liệu Go đã tính sẵn sàng bên dưới.
              </div>
              <p v-if="report?.notes[0]?.error" class="alert warning">
                {{ report.notes[0].error }}
              </p>

              <template v-if="latestNote">
                <div class="note-meta">
                  <span>{{
                    latestNote.provider === "cloudflare"
                      ? `Cloudflare AI (${latestNote.engine.replace("cloudflare:", "")})`
                      : "Mẫu xác định"
                  }}</span>
                  <span>{{
                    latestNote.review_status === "reviewed"
                      ? "Đã đối chiếu"
                      : latestNote.review_status === "needs_changes"
                        ? "Cần xem lại"
                        : "Tự động tạo · sẵn sàng đối chiếu"
                  }}</span>
                </div>

                <div v-if="latestNote.brief?.summary" class="brief-summary">
                  <p>{{ latestNote.brief.summary }}</p>
                </div>

                <ol class="fact-list">
                  <li v-for="item in noteHighlights" :key="item.fact_id">
                    <span>{{ item.text }}</span>
                    <button
                      v-if="item.group_id"
                      class="text-button no-print"
                      :disabled="locked"
                      @click="showEvidence('group', item.group_id)"
                    >
                      Dòng nguồn<AppIcon name="right" :size="13" />
                    </button>
                    <button
                      v-else
                      class="text-button no-print"
                      :disabled="locked"
                      @click="showEvidence('used')"
                    >
                      Nguồn tính<AppIcon name="right" :size="13" />
                    </button>
                  </li>
                </ol>

                <div
                  v-if="latestNote.brief?.cautions?.length"
                  class="brief-cautions"
                >
                  <p class="eyebrow">LƯU Ý CHẤT LƯỢNG &amp; PHẠM VI</p>
                  <ul>
                    <li
                      v-for="(caution, idx) in latestNote.brief.cautions"
                      :key="idx"
                    >
                      {{ caution }}
                    </li>
                  </ul>
                </div>

                <details class="review-drawer no-print">
                  <summary>
                    Đối chiếu &amp; ghi chú kiểm duyệt
                    <template v-if="latestNote.review_note"> (đã ghi)</template>
                  </summary>
                  <form class="review-form" @submit.prevent="saveReview">
                    <div>
                      <label>
                        Trạng thái đối chiếu
                        <select v-model="reviewStatus" :disabled="locked">
                          <option value="reviewed">Đã đối chiếu</option>
                          <option value="needs_changes">Cần xem lại</option>
                        </select>
                      </label>
                      <label>
                        Ghi chú đối chiếu
                        <textarea
                          v-model="reviewText"
                          rows="2"
                          minlength="5"
                          maxlength="600"
                          required
                          :disabled="locked"
                          placeholder="Ví dụ: Đã kiểm tra dòng trùng và 2 đơn giá trị lớn…"
                        />
                      </label>
                    </div>
                    <button
                      class="button compact primary"
                      :disabled="locked || reviewText.trim().length < 5"
                    >
                      Lưu đối chiếu<AppIcon name="check" :size="14" />
                    </button>
                  </form>
                </details>
              </template>

              <div v-else-if="!activeNote" class="empty-note">
                Chưa có bản tóm tắt cho góc nhìn này. Bấm
                <strong>Tạo báo cáo</strong> ở góc trên để AI viết tóm tắt điều
                hành.
              </div>
            </section>

            <!-- BREAKDOWN CHART + QUICK VIEW SWITCHER -->
            <section class="card groups-panel">
              <div class="panel-heading">
                <div>
                  <p class="eyebrow">CHI TIẾT PHÂN BỔ (BẤM NHÓM XEM DÒNG GỐC)</p>
                  <h2>
                    {{ metricLabels[analysis.query.metric] }}
                    {{
                      analysis.query.value_column
                        ? friendlyCol(analysis.query.value_column)
                        : ""
                    }}
                    ·
                    {{
                      analysis.query.group_by
                        ? analysis.query.group_by_period === "month"
                          ? "Diễn biến theo tháng"
                          : friendlyCol(analysis.query.group_by)
                        : "Toàn bộ dữ liệu"
                    }}
                  </h2>
                </div>
                <span class="muted small">
                  {{ analysis.result.groups.length }} nhóm
                </span>
              </div>

              <!-- QUICK SWITCHER ACROSS AUTO-GENERATED VIEWS -->
              <div
                v-if="current.analyses.length > 1"
                class="view-switcher no-print"
              >
                <span>Góc nhìn đã tính:</span>
                <button
                  v-for="item in current.analyses.slice(0, 5)"
                  :key="item.id"
                  type="button"
                  :class="{ active: item.id === analysis.id }"
                  :disabled="locked"
                  @click="openAnalysis(item.id)"
                >
                  {{ viewLabel(item) }}
                </button>
              </div>

              <button
                v-for="group in analysis.result.groups"
                :key="group.id"
                class="group-row"
                :disabled="locked"
                @click="showEvidence('group', group.id)"
              >
                <div class="group-label">
                  <strong>{{ groupLabel(group) }}</strong>
                  <span>{{ group.count }} dòng</span>
                </div>
                <div class="bar-track">
                  <span
                    :class="{ negative: Number(group.value.display) < 0 }"
                    :style="{
                      width: `${Math.max(0.5, (Math.abs(Number(group.value.display)) / maxBar) * 100)}%`,
                    }"
                  />
                </div>
                <b class="group-value-col">
                  <span>
                    {{ displayNumber(group.value.display)
                    }}<small v-if="group.value.rounded">≈</small>
                  </span>
                  <span v-if="group.share_pct !== undefined" class="share-chip">
                    {{ group.share_pct.toFixed(1).replace(".", ",") }}%
                  </span>
                </b>
                <AppIcon name="right" :size="15" class="no-print" />
              </button>

              <div
                v-if="analysis.query.group_by && analysis.result.groups.length > 1"
                class="group-row group-total-row"
              >
                <div class="group-label">
                  <strong>Tổng cộng</strong>
                  <span>{{ analysis.result.used_rows }} dòng</span>
                </div>
                <div />
                <b class="group-value-col">
                  <span>{{ displayNumber(analysis.result.overall.display) }}</span>
                  <span
                    v-if="analysis.result.groups[0]?.share_pct !== undefined"
                    class="share-chip total"
                  >
                    100,0%
                  </span>
                </b>
                <span />
              </div>

              <details class="exact-details no-print">
                <summary>Xem phân số chính xác (big.Rat)</summary>
                <p>
                  Toàn bộ: <code>{{ analysis.result.overall.exact }}</code>
                </p>
                <p v-for="group in analysis.result.groups" :key="group.id">
                  {{ groupLabel(group) }}: <code>{{ group.value.exact }}</code>
                </p>
              </details>
            </section>

            <div v-if="analysis.result.warnings.length" class="result-warnings">
              <p v-for="warning in analysis.result.warnings" :key="warning">
                <AppIcon name="info" :size="14" />{{ warning }}
              </p>
            </div>
          </template>

          <section v-else class="card empty-results">
            <AppIcon name="chart" :size="36" />
            <h3>Chưa có góc nhìn báo cáo nào.</h3>
            <p>
              Chuyển sang tab <strong>Hỏi thêm (AI) &amp; Tùy chỉnh</strong> để
              đặt câu hỏi hoặc bấm <strong>Chạy phân tích</strong>.
            </p>
          </section>
        </template>

        <!-- TAB 2: AI COPILOT + ADVANCED MANUAL QUERY + SNAPSHOTS -->
        <template v-else-if="tab === 'explore'">
          <section class="card copilot-card">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">HỎI THÊM BẰNG TIẾNG VIỆT (NL-TO-QUERY)</p>
                <h2>Đặt câu hỏi bất kỳ cho bộ dữ liệu</h2>
              </div>
              <span class="step-badge">Cloudflare AI → Go</span>
            </div>
            <form class="copilot-form" @submit.prevent="askQuestion()">
              <input
                v-model="question"
                type="text"
                maxlength="400"
                :disabled="locked || !workspace?.ai?.ready || reviewDirty"
                placeholder="Ví dụ: Tổng doanh thu các đơn completed theo phân khúc khách hàng?"
              />
              <button
                type="submit"
                class="button primary"
                :disabled="
                  locked ||
                  !workspace?.ai?.ready ||
                  reviewDirty ||
                  question.trim().length < 3
                "
              >
                <AppIcon name="spark" :size="16" />Hỏi &amp; tính ngay
              </button>
            </form>
            <div v-if="suggestedQuestions.length" class="copilot-chips">
              <span>Gợi ý nhanh:</span>
              <button
                v-for="sampleQ in suggestedQuestions"
                :key="sampleQ"
                type="button"
                :disabled="locked || !workspace?.ai?.ready || reviewDirty"
                @click="askQuestion(sampleQ)"
              >
                {{ sampleQ }}
              </button>
            </div>
          </section>

          <details class="card advanced-query" open>
            <summary>Tùy chỉnh phép tính &amp; bộ lọc thủ công (Go)</summary>
            <form @submit.prevent="analyze">
              <div class="query-fields">
                <label>
                  Phép tính
                  <select v-model="form.metric" :disabled="locked">
                    <option
                      v-for="(label, key) in metricLabels"
                      :key="key"
                      :value="key"
                    >
                      {{ label }}
                    </option>
                  </select>
                </label>
                <label>
                  Cột giá trị
                  <select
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
                  </select>
                </label>
                <label>
                  Nhóm theo
                  <select v-model="form.group_by" :disabled="locked">
                    <option value="">Toàn bộ dữ liệu</option>
                    <option
                      v-for="column in columns"
                      :key="column.name"
                      :value="column.name"
                    >
                      {{ column.name }}
                    </option>
                  </select>
                </label>
                <label v-if="selectedGroupColumn?.kind === 'date'">
                  Chu kỳ nhóm ngày
                  <select v-model="form.group_by_period" :disabled="locked">
                    <option value="">Từng ngày gốc</option>
                    <option value="month">Theo tháng (YYYY-MM)</option>
                  </select>
                </label>
                <label>
                  Ô thiếu hoặc sai số
                  <select
                    v-model="form.invalid_policy"
                    :disabled="locked || form.metric === 'count'"
                  >
                    <option value="reject">Dừng và báo lỗi</option>
                    <option value="exclude">Loại dòng, ghi rõ số bị loại</option>
                  </select>
                </label>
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
                  </option>
                </select>
                <select
                  v-model="filter.operator"
                  :aria-label="`Toán tử lọc ${index + 1}`"
                  :disabled="locked"
                >
                  <option value="eq">Bằng (văn bản)</option>
                  <option value="contains">Chứa (không phân biệt hoa)</option>
                  <option value="gte">Số / Ngày ≥</option>
                  <option value="lte">Số / Ngày ≤</option>
                </select>
                <input
                  v-model="filter.value"
                  :aria-label="`Giá trị lọc ${index + 1}`"
                  :disabled="locked"
                  maxlength="2000"
                  placeholder="Nhập giá trị"
                />
                <button
                  type="button"
                  class="icon-button"
                  :aria-label="`Bỏ điều kiện ${index + 1}`"
                  :disabled="locked"
                  @click="form.filters.splice(index, 1)"
                >
                  <AppIcon name="close" :size="17" />
                </button>
              </div>

              <div class="query-footer">
                <p>
                  <AppIcon name="shield" :size="15" />Go tính bằng
                  <code>big.Rat</code>, không tự suy đoán hay làm tròn sớm.
                </p>
                <button
                  v-if="formDirty"
                  type="button"
                  class="button"
                  :disabled="locked"
                  @click="resetForm"
                >
                  Bỏ thay đổi
                </button>
                <button
                  type="submit"
                  class="button primary"
                  :disabled="locked || reviewDirty"
                >
                  <AppIcon name="chart" :size="16" />Chạy phân tích
                </button>
              </div>
            </form>
          </details>

          <section class="card history-panel">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">CÁC GÓC NHÌN ĐÃ LƯU</p>
                <h2>Snapshot báo cáo ({{ current.analyses.length }})</h2>
              </div>
            </div>
            <div v-if="!current.analyses.length" class="empty-note">
              Chưa có snapshot nào.
            </div>
            <button
              v-for="item in current.analyses"
              :key="item.id"
              class="history-row"
              :disabled="locked"
              @click="openAnalysis(item.id)"
            >
              <span class="dataset-icon"><AppIcon name="chart" :size="18" /></span>
              <div>
                <strong>{{ viewLabel(item) }}</strong>
                <p>
                  {{ item.used_rows }} dòng dùng ·
                  {{ new Date(item.created_at).toLocaleString("vi-VN") }}
                </p>
              </div>
              <b>{{ displayNumber(item.overall.display) }}</b>
              <AppIcon name="right" :size="15" />
            </button>
          </section>
        </template>

        <!-- TAB 3: SOURCE DATA & DATA QUALITY -->
        <section v-else class="card data-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">KIỂM ĐỊNH ĐẦU VÀO &amp; BẢNG NGUỒN</p>
              <h2>Hồ sơ chất lượng dữ liệu</h2>
            </div>
            <button class="button primary compact" @click="tab = 'report'">
              Về Báo cáo chuẩn<AppIcon name="right" :size="14" />
            </button>
          </div>
          <div class="profile-summary">
            <span><b>{{ current.dataset.row_count }}</b> dòng dữ liệu</span>
            <span><b>{{ columns.length }}</b> cột</span>
            <span :class="{ warn: qualityCells > 0 }">
              <b>{{ qualityCells }}</b> ô trống
            </span>
            <span :class="{ warn: current.dataset.duplicate_rows > 0 }">
              <b>{{ current.dataset.duplicate_rows }}</b> dòng trùng lặp
            </span>
            <span :class="{ warn: totalOutliers > 0 }">
              <b>{{ totalOutliers }}</b> giá trị ngoại lai (IQR)
            </span>
          </div>
          <div class="column-grid">
            <article
              v-for="column in columns"
              :key="column.name"
              class="column-card"
            >
              <div>
                <strong>{{ column.name }}</strong>
                <span class="kind-pill" :class="column.kind">
                  {{ kinds[column.kind] ?? column.kind }}
                </span>
              </div>
              <p>
                {{ column.distinct }} giá trị khác nhau · {{ column.missing }} ô
                trống
              </p>
              <small v-if="column.kind === 'date'">
                {{ column.dates }} ô ngày hợp lệ · nhóm được theo tháng
              </small>
              <small v-else>
                {{ column.numbers }} ô số · {{ column.non_numeric }} ô văn bản
                <template v-if="column.outliers > 0">
                  · <b>{{ column.outliers }} ngoại lai</b>
                </template>
                <template v-if="column.free_text">
                  · <b>văn bản tự do</b>
                </template>
              </small>
              <button
                v-if="column.free_text"
                type="button"
                class="text-button no-print"
                :disabled="locked || !workspace?.ai?.ready || reviewDirty"
                @click="enrichColumn(column.name)"
              >
                <AppIcon name="spark" :size="13" />{{
                  enrichmentsBySource[column.name]
                    ? "AI phân loại lại cột này"
                    : "AI gom nhóm cột này"
                }}
              </button>
            </article>
          </div>
          <div class="table-heading">
            <h3>Bảng dữ liệu nguồn</h3>
            <span>SHA-256: <code>{{ current.dataset.hash.slice(0, 16) }}…</code></span>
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
      </template>

      <section v-else class="card welcome-panel">
        <p class="eyebrow">CSV &amp; EXCEL AUTO-REPORT · CHÍNH XÁC TUYỆT ĐỐI</p>
        <h2>Tải 1 hoặc nhiều file CSV / Excel.<br />Nhận ngay báo cáo chuẩn.</h2>
        <p>
          Hỗ trợ trực tiếp file Excel (.xlsx) và CSV, tự chuẩn hóa tiếng Việt
          NFC, tự ghép bảng (Left Join) hoặc gộp kỳ (Union), dùng AI gom nhóm
          cột văn bản tự do theo lô và xuất báo cáo chuẩn có dẫn chứng từng dòng
          gốc.
        </p>
        <div class="welcome-actions">
          <button
            class="button primary"
            :disabled="locked"
            @click="chooseSample('multi-orders-customers')"
          >
            <AppIcon name="play" :size="16" />Thử ghép 2 bảng (Đơn hàng + Khách
            hàng)
          </button>
          <button class="button" :disabled="locked" @click="openUpload">
            Tải CSV / Excel từ máy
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
    <template v-if="evidence">
      <p class="hint">
        Hash nguồn {{ evidence.dataset_hash.slice(0, 16) }}… ·
        {{ evidence.total }} dòng gốc.
      </p>
      <DataTable
        :columns="evidence.columns"
        :rows="evidence.rows"
        :total="evidence.total"
        :page="evidence.page"
        :disabled="locked"
        @page="showEvidence(evidenceScope, evidenceGroup, $event)"
      />
    </template>
  </dialog>
</template>
