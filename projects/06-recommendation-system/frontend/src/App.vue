<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import ActivityPanel from "./components/ActivityPanel.vue";
import AdminStudio from "./components/AdminStudio.vue";
import AppIcon from "./components/AppIcon.vue";
import AuthPanel from "./components/AuthPanel.vue";
import ResourceCard from "./components/ResourceCard.vue";
import ResourceDialog from "./components/ResourceDialog.vue";
import { useRecommendations } from "./composables/useRecommendations";
import { api } from "./services/api";
import {
  roleLabels,
  type Item,
  type Mode,
  type Tab,
  type UserAccount,
} from "./types";

const store = useRecommendations();
const {
  workspace,
  response,
  mode,
  category,
  excludeSeen,
  diversityLambda,
  tab,
  busy,
  error,
  notice,
  pending,
  locked,
  catalog,
  profile,
  analytics,
  isAdmin,
  preferredCategories,
  categories,
  byId,
  stateFor,
  load,
  refresh,
  feedback,
  retry,
  changeMode,
  updatePolicy,
  retrain,
  createCatalogItem,
  deleteCatalogItem,
} = store;

const user = ref<UserAccount | null>(null);
const authChecked = ref(false);
const selectedItem = ref<Item | null>(null);
const searchText = ref("");
const catalogCategory = ref<string | null>(null);
const catalogLimit = ref(24);
const onboardingDraft = ref<string[]>([]);

const modes: { id: Mode; label: string }[] = [
  { id: "hybrid", label: "Kết hợp (Khuyên dùng)" },
  { id: "content", label: "Theo nội dung" },
  { id: "collaborative", label: "Theo cộng đồng" },
  { id: "popular", label: "Phổ biến" },
];

const tabs = computed<{ id: Tab; label: string }[]>(() => [
  { id: "recommendations", label: "Dành cho bạn" },
  { id: "catalog", label: `Kho bài (${catalog.value.length})` },
  { id: "activity", label: "Hồ sơ & Lịch sử" },
  ...(isAdmin.value ? [{ id: "studio" as const, label: "Admin Studio" }] : []),
]);

const likedItems = computed(
  () =>
    profile.value?.states
      .filter((s) => s.liked && !s.hidden)
      .flatMap((s) => {
        const it = byId.value.get(s.item_id);
        return it ? [it] : [];
      }) ?? [],
);
const viewedCount = computed(
  () => profile.value?.states.filter((s) => s.views > 0).length ?? 0,
);
const hiddenItems = computed(
  () =>
    profile.value?.states
      .filter((s) => s.hidden)
      .flatMap((s) => {
        const it = byId.value.get(s.item_id);
        return it ? [it] : [];
      }) ?? [],
);
const hasPersonalHistory = computed(
  () =>
    likedItems.value.length > 0 ||
    viewedCount.value > 0 ||
    preferredCategories.value.length > 0,
);

const normalize = (value: string) =>
  value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();

const catalogItems = computed(() =>
  catalog.value.filter(
    (item) =>
      (!catalogCategory.value || item.category === catalogCategory.value) &&
      normalize(item.title + " " + item.tags.join(" ")).includes(
        normalize(searchText.value.trim()),
      ),
  ),
);
const visibleCatalogItems = computed(() =>
  catalogItems.value.slice(0, catalogLimit.value),
);

const rankedItems = computed(
  () =>
    response.value?.results.flatMap((result) => {
      const item = byId.value.get(result.item_id);
      return item ? [{ item, result }] : [];
    }) ?? [],
);

async function onAuthenticated(account: UserAccount) {
  user.value = account;
  await load();
  onboardingDraft.value = [...preferredCategories.value];
}

async function logout() {
  try {
    await api.logout();
  } finally {
    user.value = null;
    selectedItem.value = null;
    store.resetSession();
  }
}

async function open(item: Item) {
  if (locked.value) return;
  selectedItem.value = item;
  await feedback({ action: "view", item_id: item.id });
}

async function openById(itemId: string) {
  const target = byId.value.get(itemId);
  if (target) await open(target);
}

const toggleLike = (item: Item) =>
  feedback({
    action: "like",
    item_id: item.id,
    value: !stateFor(item.id).liked,
  });

const toggleHide = (item: Item) =>
  feedback({
    action: "hide",
    item_id: item.id,
    value: !stateFor(item.id).hidden,
  });

function toggleTopic(catId: string) {
  if (onboardingDraft.value.includes(catId)) {
    onboardingDraft.value = onboardingDraft.value.filter((c) => c !== catId);
  } else if (onboardingDraft.value.length < 3) {
    onboardingDraft.value = [...onboardingDraft.value, catId];
  }
}

async function applyOnboarding() {
  await feedback({ action: "onboarding", categories: onboardingDraft.value });
}

async function applyPreset(presetId: "foundation" | "backend" | "vision") {
  await feedback({ action: "preset", preset_id: presetId });
}

async function reset() {
  if (window.confirm("Đặt lại toàn bộ sở thích (thích, xem, ẩn) về trống?")) {
    onboardingDraft.value = [];
    await feedback({ action: "reset" });
  }
}

function selectCategory(next: string | null) {
  if (locked.value || category.value === next) return;
  category.value = next;
  refresh();
}

function onDiversitySelect(event: Event) {
  const val = (event.target as HTMLSelectElement).value;
  diversityLambda.value = val === "" ? null : Number(val);
  refresh();
}

onMounted(async () => {
  try {
    const auth = await api.authMe();
    user.value = auth.user;
    if (auth.user) {
      await load();
      onboardingDraft.value = [...preferredCategories.value];
    }
  } finally {
    authChecked.value = true;
  }
});
</script>
<template>
  <div v-if="!authChecked" class="auth-stage">
    <p class="muted">Đang kiểm tra phiên đăng nhập…</p>
  </div>
  <AuthPanel v-else-if="!user" @authenticated="onAuthenticated" />
  <template v-else>
    <header class="topbar">
      <div class="topbar-inner">
        <a class="brand" href="/" @click.prevent="tab = 'recommendations'">
          <span class="brand-mark"><AppIcon name="spark" :size="19" /></span>
          <span class="brand-text">Mây<strong>Picks</strong></span>
        </a>

        <nav class="nav-tabs" aria-label="Điều hướng chính">
          <button
            v-for="item in tabs"
            :key="item.id"
            type="button"
            :class="{ active: tab === item.id }"
            @click="tab = item.id"
          >
            {{ item.label }}
          </button>
        </nav>

        <div class="topbar-right">
          <span class="user-badge" :class="user.role">
            {{ user.name }}
            <small>{{ roleLabels[user.role] }}</small>
          </span>
          <button type="button" class="button subtle" @click="logout">
            Đăng xuất
          </button>
        </div>
      </div>
    </header>

    <main class="page-shell">
      <div v-if="error" class="toast error" role="alert">
        <span>{{ error }}</span>
        <button v-if="pending" class="button" :disabled="!!busy" @click="retry">
          Thử lại
        </button>
      </div>
      <div v-else-if="notice" class="toast success" role="status">
        {{ notice }}
      </div>

      <!-- TAB 1: DÀNH CHO BẠN (2 CỘT TRỰC QUAN) -->
      <div
        v-if="tab === 'recommendations'"
        id="recommendations"
        class="feed-layout"
      >
        <section class="feed-main">
          <div class="feed-header">
            <div>
              <h1>Dành cho bạn</h1>
              <p class="muted small">
                <template v-if="response?.fallback_reason === 'cold_start'">
                  Đang hiện bài phổ biến — hãy chọn chủ đề bên phải hoặc bấm
                  <strong>Thích</strong> 1 bài bất kỳ để cá nhân hóa ngay.
                </template>
                <template v-else-if="response?.fallback_reason === 'onboarding_topics'">
                  Đang gợi ý theo chủ đề bạn chọn. Bấm <strong>Đọc</strong>,
                  <strong>Thích</strong> hoặc <strong>× Ẩn</strong> để hệ thống
                  học gu sát hơn.
                </template>
                <template v-else>
                  Tự động xếp lại mỗi khi bạn đọc, thích hoặc ẩn bài.
                </template>
              </p>
            </div>
          </div>

          <!-- Lọc chủ đề dạng pill sạch sẽ -->
          <div class="category-strip">
            <button
              type="button"
              class="cat-pill"
              :class="{ active: category === null }"
              :disabled="locked"
              @click="selectCategory(null)"
            >
              Tất cả
            </button>
            <button
              v-for="[id, label] in categories"
              :key="id"
              type="button"
              class="cat-pill"
              :class="{ active: category === id }"
              :disabled="locked"
              @click="selectCategory(id)"
            >
              {{ label }}
            </button>
          </div>

          <!-- Gập gọn phần tùy chỉnh thuật toán để không gây rối -->
          <details class="algo-drawer">
            <summary>
              <AppIcon name="layers" :size="14" />
              <span>
                Tùy chỉnh thuật toán &amp; so sánh chế độ
                <small class="muted">
                  ({{ modes.find((m) => m.id === mode)?.label }}
                  <template v-if="response">
                    · {{ response.duration_ms }} ms · đa dạng
                    {{ Math.round((response.intra_list_diversity ?? 0) * 100) }}%
                  </template>)
                </small>
              </span>
            </summary>
            <div class="algo-body">
              <div class="algo-row">
                <span class="algo-label">Phương pháp gợi ý:</span>
                <div class="mode-pills">
                  <button
                    v-for="item in modes"
                    :key="item.id"
                    type="button"
                    :class="{ active: mode === item.id }"
                    :disabled="locked"
                    @click="changeMode(item.id)"
                  >
                    {{ item.label }}
                  </button>
                </div>
              </div>

              <div class="algo-row">
                <label class="algo-select">
                  <span>Mức độ đa dạng (MMR):</span>
                  <select
                    :value="diversityLambda === null ? '' : String(diversityLambda)"
                    :disabled="locked"
                    @change="onDiversitySelect"
                  >
                    <option value="">Mặc định theo Policy</option>
                    <option value="1">Tập trung 1 gu (λ=1.0)</option>
                    <option value="0.78">Cân bằng (λ=0.78)</option>
                    <option value="0.58">Khám phá nhiều chủ đề (λ=0.58)</option>
                  </select>
                </label>

                <label class="checkbox-inline">
                  <input
                    v-model="excludeSeen"
                    type="checkbox"
                    :disabled="locked"
                    @change="refresh"
                  />
                  <span>Ẩn bài đã đọc</span>
                </label>
              </div>

              <div v-if="response" class="algo-stats">
                <span>Ứng viên: <strong>{{ response.candidate_count }}</strong></span>
                <span>
                  Trọng số: ND {{ Math.round(response.active_weights.content * 100) }}% ·
                  CĐ {{ Math.round(response.active_weights.collaborative * 100) }}% ·
                  PB {{ Math.round(response.active_weights.popular * 100) }}%
                </span>
                <span>ILD: <strong>{{ (response.intra_list_diversity ?? 0).toFixed(3) }}</strong></span>
              </div>
            </div>
          </details>

          <div v-if="!workspace?.model.ready" class="empty-box">
            <h3>Chưa có model gợi ý</h3>
            <p class="muted">
              Mở <strong>Admin Studio → Retrain Model</strong> để tạo model ngay.
            </p>
          </div>

          <div
            v-else-if="rankedItems.length"
            class="cards-grid"
            :class="{ 'is-updating': !!busy }"
          >
            <ResourceCard
              v-for="{ item, result } in rankedItems"
              :key="item.id"
              :item="item"
              :state="stateFor(item.id)"
              :result="result"
              :weights="response?.active_weights"
              :disabled="locked"
              @open="open"
              @like="toggleLike"
              @hide="toggleHide"
            />
          </div>

          <div v-else-if="response" class="empty-box">
            <h3>Không còn bài nào trong mục này</h3>
            <p class="muted">
              Bạn đã xem hoặc ẩn hết bài ở chủ đề này. Thử chọn
              <strong>Tất cả</strong> hoặc tắt "Ẩn bài đã đọc".
            </p>
          </div>
        </section>

        <!-- CỘT PHẢI: HỒ SƠ GU CỦA BẠN (HƯỚNG DẪN + CHỌN CHỦ ĐỀ + TRẠNG THÁI LIVE) -->
        <aside class="taste-sidebar">
          <div class="sidebar-card">
            <h3>Cách dùng nhanh</h3>
            <ol class="howto-steps">
              <li>
                <strong>Chọn chủ đề</strong> bên dưới hoặc bấm
                <strong>Thích</strong> một bài bất kỳ.
              </li>
              <li>
                Bấm <strong>Đọc bài</strong> để xem nội dung và các bài tương tự.
              </li>
              <li>
                Bấm <strong>×</strong> trên bài không thích → hệ thống tự giảm
                điểm các bài giống nó.
              </li>
            </ol>
          </div>

          <div class="sidebar-card">
            <div class="sidebar-head">
              <h3>Chủ đề bạn quan tâm</h3>
              <span class="muted small">{{ onboardingDraft.length }}/3</span>
            </div>
            <div class="topic-picker">
              <button
                v-for="[catId, catLabel] in categories"
                :key="catId"
                type="button"
                class="topic-chip"
                :class="{ active: onboardingDraft.includes(catId) }"
                :disabled="locked"
                @click="toggleTopic(catId)"
              >
                {{ catLabel }}
              </button>
            </div>
            <button
              type="button"
              class="button primary full-width"
              :disabled="locked"
              @click="applyOnboarding"
            >
              Áp dụng sở thích
            </button>
            <div class="preset-box">
              <span class="muted small">Hoặc nạp nhanh gu mẫu:</span>
              <div class="preset-row">
                <button
                  type="button"
                  class="chip-mini"
                  :disabled="locked"
                  @click="applyPreset('vision')"
                >
                  Thị giác máy tính
                </button>
                <button
                  type="button"
                  class="chip-mini"
                  :disabled="locked"
                  @click="applyPreset('backend')"
                >
                  Backend Python
                </button>
              </div>
            </div>
          </div>

          <div class="sidebar-card">
            <div class="sidebar-head">
              <h3>Hồ sơ gu hiện tại</h3>
              <button
                v-if="hasPersonalHistory || hiddenItems.length"
                type="button"
                class="link-btn"
                :disabled="locked"
                @click="reset"
              >
                Đặt lại
              </button>
            </div>

            <div class="taste-counters">
              <div>
                <strong>{{ likedItems.length }}</strong>
                <span>Thích</span>
              </div>
              <div>
                <strong>{{ viewedCount }}</strong>
                <span>Đã đọc</span>
              </div>
              <div>
                <strong>{{ hiddenItems.length }}</strong>
                <span>Đã ẩn</span>
              </div>
            </div>

            <div v-if="likedItems.length" class="taste-list">
              <p class="muted small">Đang định hình gu từ bài thích:</p>
              <div v-for="it in likedItems.slice(0, 4)" :key="it.id" class="taste-item">
                <span>❤️ {{ it.title }}</span>
                <button
                  type="button"
                  class="link-btn"
                  :disabled="locked"
                  @click="toggleLike(it)"
                >
                  Bỏ
                </button>
              </div>
            </div>

            <div v-if="hiddenItems.length" class="taste-list">
              <p class="muted small">Đang né các bài gần:</p>
              <div v-for="it in hiddenItems.slice(0, 3)" :key="it.id" class="taste-item">
                <span>× {{ it.title }}</span>
                <button
                  type="button"
                  class="link-btn"
                  :disabled="locked"
                  @click="toggleHide(it)"
                >
                  Hiện
                </button>
              </div>
            </div>
          </div>
        </aside>
      </div>

      <!-- TAB 2: KHO BÀI -->
      <section v-else-if="tab === 'catalog'" class="catalog-section">
        <div class="catalog-toolbar">
          <input
            v-model="searchText"
            type="search"
            class="catalog-search"
            placeholder="Tìm bài theo tiêu đề hoặc nhãn (không cần dấu)…"
            @input="catalogLimit = 24"
          />
          <select
            v-model="catalogCategory"
            aria-label="Lọc danh mục"
            @change="catalogLimit = 24"
          >
            <option :value="null">Tất cả chủ đề ({{ catalog.length }})</option>
            <option v-for="[id, label] in categories" :key="id" :value="id">
              {{ label }}
            </option>
          </select>
        </div>
        <p class="muted small" style="margin-bottom: 12px">
          Đang hiển thị {{ visibleCatalogItems.length }} /
          {{ catalogItems.length }} tài nguyên
        </p>
        <div class="cards-grid cards-grid-3">
          <ResourceCard
            v-for="item in visibleCatalogItems"
            :key="item.id"
            :item="item"
            :state="stateFor(item.id)"
            :disabled="locked"
            @open="open"
            @like="toggleLike"
            @hide="toggleHide"
          />
        </div>
        <div
          v-if="visibleCatalogItems.length < catalogItems.length"
          style="text-align: center; margin-top: 18px"
        >
          <button
            type="button"
            class="button"
            @click="catalogLimit += 24"
          >
            Xem thêm bài (còn {{ catalogItems.length - visibleCatalogItems.length }})
          </button>
        </div>
      </section>

      <!-- TAB 3: HỒ SƠ & LỊCH SỬ -->
      <ActivityPanel
        v-else-if="tab === 'activity' && profile"
        :profile="profile"
        :catalog="byId"
        :disabled="locked"
        @like="toggleLike"
        @hide="toggleHide"
      />

      <!-- TAB 4: ADMIN STUDIO -->
      <AdminStudio
        v-else-if="tab === 'studio' && isAdmin && workspace"
        :workspace="workspace"
        :analytics="analytics"
        :categories="categories"
        :busy="locked"
        @update-policy="updatePolicy"
        @retrain="retrain"
        @create-item="createCatalogItem"
        @delete-item="deleteCatalogItem"
      />
    </main>

    <ResourceDialog
      :item="selectedItem"
      :state="selectedItem ? stateFor(selectedItem.id) : null"
      :disabled="locked"
      :busy="!!busy"
      :error="error"
      @close="selectedItem = null"
      @like="toggleLike"
      @select-similar="openById"
    />
  </template>
</template>
