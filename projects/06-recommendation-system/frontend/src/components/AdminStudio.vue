<script setup lang="ts">
import { onMounted, reactive, ref, watch } from "vue";
import { api } from "../services/api";
import type {
  CatalogItemInput,
  Item,
  OnlineAnalytics,
  Policy,
  UserAccount,
  UserRole,
  Workspace,
} from "../types";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  workspace: Workspace;
  analytics: OnlineAnalytics | null;
  categories: [string, string][];
  busy: boolean;
}>();

const emit = defineEmits<{
  updatePolicy: [policy: Omit<Policy, "updated_at" | "updated_by">];
  retrain: [includeLive: boolean];
  createItem: [item: CatalogItemInput];
  deleteItem: [itemId: string];
}>();

const form = reactive({
  content_weight: 0.6,
  collaborative_weight: 0.3,
  popular_weight: 0.1,
  diversity_lambda: 0.78,
  negative_penalty: 0.35,
  cold_item_boost: 0.08,
  recency_half_life_days: 14,
});

watch(
  () => props.workspace.policy,
  (p) => {
    if (!p) return;
    form.content_weight = p.content_weight;
    form.collaborative_weight = p.collaborative_weight;
    form.popular_weight = p.popular_weight;
    form.diversity_lambda = p.diversity_lambda;
    form.negative_penalty = p.negative_penalty;
    form.cold_item_boost = p.cold_item_boost;
    form.recency_half_life_days = p.recency_half_life_days;
  },
  { immediate: true },
);

const includeLive = ref(true);
const newItem = reactive({
  id: "",
  title: "",
  description: "",
  body: "",
  category: "vision",
  tagsRaw: "vision, cnn, mới",
  minutes: 7,
  level: "Trung cấp",
});

const members = ref<UserAccount[]>([]);
const memberForm = reactive({
  name: "",
  email: "",
  password: "",
  role: "member" as UserRole,
});
const memberError = ref("");
const memberBusy = ref(false);

const customItems = () => props.workspace.catalog.filter((it: Item) => it.custom);

function submitPolicy() {
  emit("updatePolicy", {
    content_weight: Number(form.content_weight),
    collaborative_weight: Number(form.collaborative_weight),
    popular_weight: Number(form.popular_weight),
    diversity_lambda: Number(form.diversity_lambda),
    negative_penalty: Number(form.negative_penalty),
    cold_item_boost: Number(form.cold_item_boost),
    recency_half_life_days: Number(form.recency_half_life_days),
  });
}

function submitItem() {
  const catLabel =
    props.categories.find(([c]) => c === newItem.category)?.[1] ??
    newItem.category;
  const tags = newItem.tagsRaw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  emit("createItem", {
    id: newItem.id.trim().toLowerCase(),
    title: newItem.title.trim(),
    description: newItem.description.trim(),
    body: newItem.body.trim(),
    category: newItem.category,
    category_label: catLabel,
    tags: tags.length ? tags : [newItem.category],
    minutes: Number(newItem.minutes),
    level: newItem.level,
  });
  newItem.id = "";
  newItem.title = "";
  newItem.description = "";
  newItem.body = "";
}

async function loadMembers() {
  try {
    members.value = (await api.listUsers()).items;
  } catch {
    members.value = [];
  }
}

async function createMember() {
  memberError.value = "";
  memberBusy.value = true;
  try {
    const res = await api.createUser(
      memberForm.email.trim(),
      memberForm.name.trim(),
      memberForm.password,
      memberForm.role,
    );
    members.value = [...members.value, res.user];
    memberForm.name = "";
    memberForm.email = "";
    memberForm.password = "";
  } catch (err) {
    memberError.value =
      err instanceof Error ? err.message : "Không tạo được thành viên.";
  } finally {
    memberBusy.value = false;
  }
}

onMounted(loadMembers);
</script>
<template>
  <section class="studio-grid">
    <!-- 1. Online CTR & Exposure Telemetry -->
    <div class="studio-card studio-wide">
      <div class="studio-head">
        <div>
          <p class="eyebrow">EXPOSURE TELEMETRY · ONLINE METRICS</p>
          <h2>Hiệu quả gợi ý thực tế (CTR &amp; Tương tác)</h2>
        </div>
        <span class="muted small"
          >Model: {{ workspace.model.total_items ?? workspace.catalog.length }} bài
          · {{ workspace.model.cold_items }} Cold-items ·
          {{ workspace.model.live_events_included ?? 0 }} tương tác thực</span
        >
      </div>
      <div v-if="analytics" class="kpi-row">
        <div class="kpi-box">
          <span class="muted small">Lượt hiển thị (Impressions)</span>
          <strong>{{ analytics.impressions }}</strong>
        </div>
        <div class="kpi-box">
          <span class="muted small">Tỷ lệ bấm đọc (CTR)</span>
          <strong>{{ (analytics.ctr * 100).toFixed(1) }}%</strong>
          <small class="muted">{{ analytics.clicks }} lượt bấm</small>
        </div>
        <div class="kpi-box">
          <span class="muted small">Tỷ lệ yêu thích</span>
          <strong>{{ (analytics.like_rate * 100).toFixed(1) }}%</strong>
          <small class="muted">{{ analytics.likes }} lượt thích</small>
        </div>
        <div class="kpi-box">
          <span class="muted small">Tỷ lệ bị ẩn (Negative)</span>
          <strong>{{ (analytics.hide_rate * 100).toFixed(1) }}%</strong>
          <small class="muted">{{ analytics.hides }} lượt ẩn</small>
        </div>
        <div class="kpi-box">
          <span class="muted small">CTR Bài mới (Cold-item)</span>
          <strong>{{ (analytics.cold_ctr * 100).toFixed(1) }}%</strong>
          <small class="muted">{{ analytics.cold_impressions }} hiển thị</small>
        </div>
        <div class="kpi-box">
          <span class="muted small">Hạng bấm trung bình</span>
          <strong>{{ analytics.avg_click_rank || "—" }}</strong>
        </div>
      </div>
    </div>

    <!-- 2. Policy & Live Retrain -->
    <div class="studio-card">
      <p class="eyebrow">RANKING POLICY &amp; HOT-SWAP RETRAIN</p>
      <h2>Chỉnh thuật toán &amp; Huấn luyện lại</h2>
      <form class="studio-form" @submit.prevent="submitPolicy">
        <div class="field-row">
          <label>
            <span>Trọng số Nội dung</span>
            <input
              v-model.number="form.content_weight"
              type="number"
              min="0"
              max="1"
              step="0.05"
            />
          </label>
          <label>
            <span>Trọng số Cộng đồng</span>
            <input
              v-model.number="form.collaborative_weight"
              type="number"
              min="0"
              max="1"
              step="0.05"
            />
          </label>
          <label>
            <span>Trọng số Phổ biến</span>
            <input
              v-model.number="form.popular_weight"
              type="number"
              min="0"
              max="1"
              step="0.05"
            />
          </label>
        </div>
        <div class="field-row">
          <label>
            <span>MMR Đa dạng λ (0.4–1.0)</span>
            <input
              v-model.number="form.diversity_lambda"
              type="number"
              min="0.4"
              max="1"
              step="0.02"
            />
          </label>
          <label>
            <span>Phạt bài gần mục ẩn</span>
            <input
              v-model.number="form.negative_penalty"
              type="number"
              min="0"
              max="0.8"
              step="0.05"
            />
          </label>
          <label>
            <span>Ưu tiên Cold-item</span>
            <input
              v-model.number="form.cold_item_boost"
              type="number"
              min="0"
              max="0.3"
              step="0.02"
            />
          </label>
        </div>
        <button type="submit" class="button primary" :disabled="busy">
          Lưu Policy &amp; áp dụng ngay
        </button>
      </form>

      <div class="retrain-box">
        <label class="checkbox-inline">
          <input v-model="includeLive" type="checkbox" />
          <span>Gộp tương tác thực từ người dùng vào ma trận cộng đồng</span>
        </label>
        <button
          type="button"
          class="button"
          :disabled="busy"
          @click="emit('retrain', includeLive)"
        >
          <AppIcon name="refresh" :size="15" />Retrain Model &amp; Hot-swap
        </button>
      </div>
    </div>

    <!-- 3. Catalog CRUD (Test Cold-item) -->
    <div class="studio-card">
      <p class="eyebrow">CATALOG CRUD · COLD-ITEM LIVE TEST</p>
      <h2>Thêm tài nguyên mới (Tự cập nhật model)</h2>
      <form class="studio-form" @submit.prevent="submitItem">
        <div class="field-row">
          <label>
            <span>Mã bài (slug)</span>
            <input
              v-model="newItem.id"
              required
              pattern="[a-z0-9][a-z0-9-]{2,58}"
              placeholder="vd: vision-yolo-fast"
            />
          </label>
          <label>
            <span>Chủ đề</span>
            <select v-model="newItem.category">
              <option v-for="[id, label] in categories" :key="id" :value="id">
                {{ label }}
              </option>
            </select>
          </label>
        </div>
        <label>
          <span>Tiêu đề</span>
          <input
            v-model="newItem.title"
            required
            minlength="3"
            placeholder="Ví dụ: Phát hiện vật thể thời gian thực"
          />
        </label>
        <label>
          <span>Mô tả ngắn</span>
          <input
            v-model="newItem.description"
            required
            minlength="10"
            placeholder="Tóm tắt nội dung để TF-IDF lập đặc trưng…"
          />
        </label>
        <label>
          <span>Nội dung chi tiết</span>
          <textarea
            v-model="newItem.body"
            rows="3"
            required
            minlength="20"
            placeholder="Nội dung hiển thị khi người dùng bấm Đọc thử…"
          />
        </label>
        <div class="field-row">
          <label>
            <span>Nhãn (phân cách dấu phẩy)</span>
            <input v-model="newItem.tagsRaw" required />
          </label>
          <label>
            <span>Thời lượng (phút)</span>
            <input v-model.number="newItem.minutes" type="number" min="1" max="120" />
          </label>
        </div>
        <button type="submit" class="button primary" :disabled="busy">
          Thêm bài mới &amp; Hot-swap Model
        </button>
      </form>

      <div v-if="customItems().length" class="custom-list">
        <p class="muted small">
          Bài tùy chỉnh gần nhất ({{ customItems().length }} bài trong kho):
        </p>
        <div
          v-for="it in customItems().slice(-8).reverse()"
          :key="it.id"
          class="custom-row"
        >
          <span><strong>{{ it.title }}</strong> ({{ it.id }})</span>
          <button
            type="button"
            class="button subtle"
            :disabled="busy"
            @click="emit('deleteItem', it.id)"
          >
            Xóa
          </button>
        </div>
      </div>
    </div>

    <!-- 4. Team RBAC -->
    <div class="studio-card studio-wide">
      <p class="eyebrow">QUẢN LÝ TÀI KHOẢN RBAC</p>
      <h2>Thành viên hệ thống ({{ members.length }})</h2>
      <div class="member-chips">
        <span v-for="m in members" :key="m.id" class="member-chip">
          <strong>{{ m.name }}</strong> · {{ m.email }}
          <em>({{ m.role }})</em>
        </span>
      </div>
      <form class="studio-form inline-member-form" @submit.prevent="createMember">
        <input v-model="memberForm.name" required placeholder="Tên" />
        <input v-model="memberForm.email" type="email" required placeholder="Email" />
        <input
          v-model="memberForm.password"
          type="password"
          required
          minlength="8"
          placeholder="Mật khẩu ≥8 ký tự"
        />
        <select v-model="memberForm.role">
          <option value="member">Thành viên (member)</option>
          <option value="admin">Quản trị (admin)</option>
        </select>
        <button type="submit" class="button primary" :disabled="memberBusy">
          Tạo tài khoản
        </button>
      </form>
      <p v-if="memberError" class="alert error">{{ memberError }}</p>
    </div>
  </section>
</template>
