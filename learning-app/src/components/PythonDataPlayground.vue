<script setup lang="ts">
import { computed, ref, watch } from "vue";

export type PyDataLabMode =
  | "py-validate"
  | "numpy-axis"
  | "pandas-groupby"
  | "crud-flow";

const props = defineProps<{
  path: string;
}>();

const LAB_OPTIONS: { id: PyDataLabMode; label: string }[] = [
  { id: "py-validate", label: "Kiểm tra & JSON" },
  { id: "numpy-axis", label: "NumPy Shape & Axis" },
  { id: "pandas-groupby", label: "Pandas Lọc & Nhóm" },
  { id: "crud-flow", label: "Luồng FastAPI CRUD" },
];

function inferMode(path: string): PyDataLabMode | null {
  if (!path.startsWith("01-python-and-data/")) return null;
  if (path === "01-python-and-data/README.md" || path.includes("00-setup/")) {
    return "py-validate";
  }
  if (
    path.includes("01-python-basics/") ||
    path.includes("02-functions-and-validation/") ||
    path.includes("03-csv-and-json/")
  ) {
    return "py-validate";
  }
  if (path.includes("04-numpy/")) return "numpy-axis";
  if (path.includes("05-pandas/") || path.includes("06-csv-pipeline/")) {
    return "pandas-groupby";
  }
  if (path.includes("07-crud-web-app/")) return "crud-flow";
  return null;
}

const inferred = computed(() => inferMode(props.path));
const activeMode = ref<PyDataLabMode>(inferred.value ?? "py-validate");

watch(
  () => props.path,
  () => {
    const next = inferMode(props.path);
    if (next) activeMode.value = next;
  },
);

/* ===== 1. Validation & CSV -> JSON ===== */
const rawRecords = [
  { id: "O-01", region: "North", qty: "2", price: "12.00" },
  { id: "O-02", region: "Central", qty: "3", price: "14.50" },
  { id: "O-03", region: "South", qty: "-1", price: "20.00" },
  { id: "O-04", region: "North", qty: "2", price: "abc" },
  { id: "O-05", region: "", qty: "1", price: "15.00" },
];
const dropInvalid = ref(true);

const validatedRecords = computed(() =>
  rawRecords.map((r) => {
    const qtyNum = Number(r.qty);
    const priceNum = Number(r.price);
    let error = "";
    if (!r.region.trim()) error = "Thiếu region";
    else if (!Number.isInteger(qtyNum) || qtyNum <= 0) error = "qty phải nguyên dương";
    else if (!Number.isFinite(priceNum) || priceNum < 0) error = "price không phải số hợp lệ";
    return {
      ...r,
      valid: !error,
      error,
      total: !error ? Number((qtyNum * priceNum).toFixed(2)) : 0,
    };
  }),
);

const cleanTotal = computed(() =>
  validatedRecords.value
    .filter((r) => r.valid)
    .reduce((acc, r) => acc + r.total, 0)
    .toFixed(2),
);

/* ===== 2. NumPy Shape, Axis & Standardization ===== */
const npMode = ref<"axis0" | "axis1" | "zscore">("axis0");
const npMatrix = [
  [10, 20, 30],
  [20, 40, 60],
  [30, 60, 90],
];

const npAxis0Means = [20, 40, 60];
const npAxis1Means = [20, 40, 60];
const npZRows = [
  [-1.22, -1.22, -1.22],
  [0.0, 0.0, 0.0],
  [1.22, 1.22, 1.22],
];

/* ===== 3. Pandas Clean, Dedup & GroupBy ===== */
const pdDropErrors = ref(true);
const pdDropDups = ref(true);
const pdRows = [
  { id: "D01", region: "North", amount: 120 },
  { id: "D01", region: "North", amount: 120 },
  { id: "D02", region: "South", amount: 250 },
  { id: "D03", region: "North", amount: -40 },
  { id: "D04", region: "South", amount: 150 },
];

const pdGrouped = computed(() => {
  let rows = [...pdRows];
  if (pdDropErrors.value) rows = rows.filter((r) => r.amount > 0);
  if (pdDropDups.value) {
    const seen = new Set<string>();
    rows = rows.filter((r) => {
      if (seen.has(r.id)) return false;
      seen.add(r.id);
      return true;
    });
  }
  const byRegion: Record<string, { count: number; sum: number }> = {};
  for (const r of rows) {
    if (!byRegion[r.region]) byRegion[r.region] = { count: 0, sum: 0 };
    byRegion[r.region].count += 1;
    byRegion[r.region].sum += r.amount;
  }
  return {
    keptRows: rows.length,
    groups: Object.entries(byRegion).map(([region, st]) => ({
      region,
      count: st.count,
      sum: st.sum,
      avg: (st.sum / st.count).toFixed(1),
    })),
  };
});

/* ===== 4. FastAPI CRUD Layer Tracer ===== */
type CrudOp = "POST" | "GET" | "PATCH" | "DELETE";
const crudOp = ref<CrudOp>("POST");
const CRUD_FLOWS: Record<
  CrudOp,
  { endpoint: string; status: string; steps: { layer: string; detail: string }[] }
> = {
  POST: {
    endpoint: "POST /api/items",
    status: "201 Created",
    steps: [
      { layer: "1. Schema (Pydantic)", detail: "Kiểm tên không rỗng, giá > 0, ép kiểu chuẩn." },
      { layer: "2. Router (FastAPI)", detail: "Nhận HTTP POST và chuyển payload sạch sang Service." },
      { layer: "3. Service", detail: "Áp luật nghiệp vụ (kiểm trùng mã, chuẩn hóa nhãn)." },
      { layer: "4. Repository → SQLite", detail: "INSERT bản ghi mới, commit và trả ID vừa tạo." },
    ],
  },
  GET: {
    endpoint: "GET /api/items?region=North",
    status: "200 OK",
    steps: [
      { layer: "1. Query Params", detail: "Validate bộ lọc region, limit, offset." },
      { layer: "2. Router", detail: "Gọi hàm đọc trong Service (chỉ đọc, không sửa DB)." },
      { layer: "3. Service", detail: "Gọi Repository và định dạng kết quả theo Response Schema." },
      { layer: "4. Repository → SQLite", detail: "SELECT có WHERE parameterized (chống SQL injection)." },
    ],
  },
  PATCH: {
    endpoint: "PATCH /api/items/1",
    status: "200 OK (hoặc 404)",
    steps: [
      { layer: "1. Update Schema", detail: "Chỉ validate các trường gửi lên muốn cập nhật." },
      { layer: "2. Router", detail: "Đọc item_id từ đường dẫn và gọi Service." },
      { layer: "3. Service", detail: "Kiểm bản ghi tồn tại (không thấy → 404 Not Found)." },
      { layer: "4. Repository → SQLite", detail: "UPDATE có điều kiện WHERE id = ? và commit." },
    ],
  },
  DELETE: {
    endpoint: "DELETE /api/items/1",
    status: "204 No Content",
    steps: [
      { layer: "1. Path Param", detail: "Kiểm item_id là số nguyên hợp lệ." },
      { layer: "2. Router", detail: "Chuyển yêu cầu xóa xuống Service." },
      { layer: "3. Service", detail: "Kiểm tồn tại và quyền xóa trước khi thao tác." },
      { layer: "4. Repository → SQLite", detail: "DELETE WHERE id = ? và commit sạch." },
    ],
  },
};
</script>

<template>
  <section v-if="inferred" class="math-lab ml-lab py-lab" aria-label="Phòng thí nghiệm Python và Dữ liệu tương tác">
    <div class="math-lab-head">
      <div>
        <span class="eyebrow">PHÒNG THÍ NGHIỆM PYTHON & DỮ LIỆU TƯƠNG TÁC</span>
        <h3>Thực hành kiểm tra dữ liệu bẩn, NumPy axis, pandas groupby và luồng API CRUD</h3>
      </div>
      <div class="math-lab-tabs" role="tablist">
        <button
          v-for="opt in LAB_OPTIONS"
          :key="opt.id"
          role="tab"
          :aria-selected="activeMode === opt.id"
          :class="{ active: activeMode === opt.id }"
          @click="activeMode = opt.id"
        >
          {{ opt.label }}
        </button>
      </div>
    </div>

    <!-- 1. Validation & CSV -> JSON -->
    <div v-if="activeMode === 'py-validate'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label class="lab-check">
          <input v-model="dropInvalid" type="checkbox" />
          <span>Tách riêng bản ghi lỗi thay vì làm crash toàn bộ pipeline CSV</span>
        </label>
        <div class="math-lab-metrics">
          <div>
            <small>Bản ghi hợp lệ</small>
            <strong>{{ validatedRecords.filter((r) => r.valid).length }} / {{ validatedRecords.length }}</strong>
          </div>
          <div>
            <small>Tổng doanh thu sạch</small>
            <strong>{{ cleanTotal }} USD</strong>
          </div>
        </div>
        <p class="math-lab-note">
          Đọc CSV luôn trả về <strong>chuỗi (`str`)</strong> — phải ép kiểu (`int/float`) và kiểm miền giá trị từng dòng trước khi cộng tổng hay xuất JSON!
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div
          v-for="r in validatedRecords"
          :key="r.id"
          class="dl-layer-row"
          :class="{ trainable: r.valid, frozen: !r.valid && dropInvalid }"
          :style="!r.valid ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span><code>{{ r.id }}</code> · region="{{ r.region || 'rỗng' }}" · qty={{ r.qty }} · price={{ r.price }}</span>
          <strong>{{ r.valid ? `${r.total} USD` : r.error }}</strong>
        </div>
      </div>
    </div>

    <!-- 2. NumPy Shape & Axis -->
    <div v-else-if="activeMode === 'numpy-axis'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: npMode === 'axis0' }" @click="npMode = 'axis0'">mean(axis=0) theo cột</button>
          <button :class="{ active: npMode === 'axis1' }" @click="npMode = 'axis1'">mean(axis=1) theo hàng</button>
          <button :class="{ active: npMode === 'zscore' }" @click="npMode = 'zscore'">Chuẩn hóa Z-score</button>
        </div>
        <div class="math-lab-metrics">
          <div>
            <small>Shape ma trận X</small>
            <strong>(3, 3)</strong>
          </div>
          <div>
            <small>Kết quả đầu ra</small>
            <strong>
              {{
                npMode === "axis0"
                  ? "[20, 40, 60] · shape (3,)"
                  : npMode === "axis1"
                    ? "[20, 40, 60] · shape (3,)"
                    : "mean=0, std=1 · shape (3, 3)"
              }}
            </strong>
          </div>
        </div>
        <p class="math-lab-note">
          Mẹo nhớ nhanh: <strong><code>axis=0</code> nén trục hàng → ra thống kê cho từng CỘT</strong> (từng đặc trưng); <strong><code>axis=1</code> nén trục cột → ra thống kê cho từng HÀNG</strong> (từng mẫu).
        </p>
      </div>
      <div class="math-lab-visual">
        <small class="dl-grid-title">
          {{ npMode === "zscore" ? "Ma trận sau chuẩn hóa (X - mean) / std theo từng cột:" : "Ma trận gốc X shape (3, 3):" }}
        </small>
        <div class="dl-pixel-grid" style="grid-template-columns: repeat(3, 1fr)">
          <template v-for="(row, r) in npMode === 'zscore' ? npZRows : npMatrix" :key="'nr' + r">
            <div
              v-for="(val, c) in row"
              :key="'nc' + r + '-' + c"
              class="dl-cell"
              :class="{
                highlight:
                  (npMode === 'axis0' && c === 0) ||
                  (npMode === 'axis1' && r === 0) ||
                  npMode === 'zscore',
              }"
            >
              {{ val }}
            </div>
          </template>
        </div>
        <p class="math-lab-note" style="margin-top: 8px">
          {{
            npMode === "axis0"
              ? `Trung bình từng cột: [${npAxis0Means.join(", ")}] (cột sáng xanh: (10+20+30)/3 = 20).`
              : npMode === "axis1"
                ? `Trung bình từng hàng: [${npAxis1Means.join(", ")}] (hàng sáng xanh: (10+20+30)/3 = 20).`
                : "Chuẩn hóa đưa các cột khác đơn vị về cùng thang đo (mean=0, std=1) — bước bắt buộc trước ML/DL!"
          }}
        </p>
      </div>
    </div>

    <!-- 3. Pandas Clean & GroupBy -->
    <div v-else-if="activeMode === 'pandas-groupby'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label class="lab-check">
          <input v-model="pdDropErrors" type="checkbox" />
          <span>Lọc bỏ bản ghi có <code>amount &lt;= 0</code> (dòng <code>D03: -40</code>)</span>
        </label>
        <label class="lab-check">
          <input v-model="pdDropDups" type="checkbox" />
          <span>Khử trùng lặp <code>drop_duplicates(subset=["id"])</code> (dòng <code>D01</code> bị lặp 2 lần)</span>
        </label>
        <p class="math-lab-note">
          Chỉ cần quên 1 bước làm sạch (không xóa <code>D01</code> trùng hoặc để lọt <code>-40</code>), bảng tổng hợp <code>groupby("region")</code> lập tức sai con số kinh doanh!
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div class="dl-shape-card accent">
          <small>Số bản ghi đưa vào GroupBy</small>
          <code>{{ pdGrouped.keptRows }} / {{ pdRows.length }} dòng</code>
        </div>
        <div v-for="g in pdGrouped.groups" :key="g.region" class="dl-layer-row trainable">
          <span>Khu vực <strong>{{ g.region }}</strong> ({{ g.count }} đơn)</span>
          <strong>Tổng = {{ g.sum }} · TB = {{ g.avg }}</strong>
        </div>
      </div>
    </div>

    <!-- 4. FastAPI CRUD Layer Tracer -->
    <div v-else class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button
            v-for="op in ['POST', 'GET', 'PATCH', 'DELETE']"
            :key="op"
            :class="{ active: crudOp === op }"
            @click="crudOp = op as CrudOp"
          >
            {{ op }}
          </button>
        </div>
        <div class="math-lab-metrics">
          <div>
            <small>Endpoint mẫu</small>
            <strong>{{ CRUD_FLOWS[crudOp].endpoint }}</strong>
          </div>
          <div>
            <small>HTTP Status</small>
            <strong>{{ CRUD_FLOWS[crudOp].status }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          Tách rõ 4 lớp <strong>Schema → Router → Service → Repository</strong> giúp bạn dùng đúng kiến trúc này xuyên suốt Chặng 3, 4, 5, 6 và toàn bộ 12 Repo AI!
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div v-for="st in CRUD_FLOWS[crudOp].steps" :key="st.layer" class="dl-layer-row trainable">
          <span><strong>{{ st.layer }}</strong>: {{ st.detail }}</span>
        </div>
      </div>
    </div>
  </section>
</template>
