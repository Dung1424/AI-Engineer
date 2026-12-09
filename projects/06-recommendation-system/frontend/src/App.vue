<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import AppIcon from "./components/AppIcon.vue";
import ResourceCard from "./components/ResourceCard.vue";
import ResourceDialog from "./components/ResourceDialog.vue";
import ActivityPanel from "./components/ActivityPanel.vue";
import { useRecommendations } from "./composables/useRecommendations";
import type { Item, Mode, Tab } from "./types";

const {
  workspace,
  response,
  mode,
  category,
  excludeSeen,
  topK,
  tab,
  busy,
  error,
  notice,
  pending,
  locked,
  catalog,
  profile,
  categories,
  byId,
  stateFor,
  load,
  refresh,
  feedback,
  retry,
  changeMode,
} = useRecommendations();
const selectedItem = ref<Item | null>(null);
const searchText = ref("");
const catalogCategory = ref<string | null>(null);
const modes: { id: Mode; label: string; description: string }[] = [
  {
    id: "hybrid",
    label: "Kết hợp",
    description:
      "Kết hợp nội dung, cộng đồng mẫu và độ phổ biến. Trọng số được điều chỉnh khi thiếu tín hiệu.",
  },
  {
    id: "content",
    label: "Theo nội dung",
    description:
      "Tìm tài nguyên gần với những mục bạn đã xem hoặc yêu thích, bằng đặc trưng TF-IDF.",
  },
  {
    id: "collaborative",
    label: "Theo cộng đồng",
    description:
      "Tận dụng các cặp tài nguyên được cùng tương tác trong 72 hồ sơ cộng đồng mô phỏng.",
  },
  {
    id: "popular",
    label: "Phổ biến",
    description:
      "Xếp theo số hồ sơ cộng đồng mẫu đã tương tác, không dùng sở thích để tính điểm.",
  },
];
const tabs: { id: Tab; label: string }[] = [
  { id: "recommendations", label: "Đề xuất cho bạn" },
  { id: "catalog", label: "Khám phá tất cả" },
  { id: "activity", label: "Sở thích & hoạt động" },
];
const viewed = computed(
  () => profile.value?.states.filter((item) => item.views > 0).length ?? 0,
);
const liked = computed(
  () => profile.value?.states.filter((item) => item.liked).length ?? 0,
);
const seeds = computed(
  () =>
    profile.value?.states
      .filter((item) => !item.hidden && (item.views > 0 || item.liked))
      .slice(0, 4) ?? [],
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
const rankedItems = computed(
  () =>
    response.value?.results.flatMap((result) => {
      const item = byId.value.get(result.item_id);
      return item ? [{ item, result }] : [];
    }) ?? [],
);
const activeDescription = computed(
  () => modes.find((item) => item.id === mode.value)!.description,
);
const effectiveLabel = computed(
  () =>
    modes.find((item) => item.id === response.value?.effective_mode)?.label ??
    "Đang chuẩn bị",
);
async function open(item: Item) {
  if (locked.value) return;
  selectedItem.value = item;
  await feedback({ action: "view", item_id: item.id });
}
async function applyPreset(presetId: "foundation" | "backend" | "vision") {
  const saved = await feedback({ action: "preset", preset_id: presetId });
  if (saved && window.matchMedia("(max-width: 640px)").matches) {
    tab.value = "recommendations";
    await nextTick();
    document
      .querySelector("#recommendations")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
function showProfile() {
  document
    .querySelector("#profile-panel")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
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
async function reset() {
  if (
    window.confirm(
      "Đặt lại lượt xem, yêu thích và mục ẩn? Nhật ký thao tác vẫn được giữ.",
    )
  )
    await feedback({ action: "reset" });
}
onMounted(load);
</script>
<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="spark" :size="25" /></span
      ><span
        >Mây<span class="brand-light">Picks</span
        ><small>MỖI SỞ THÍCH, MỘT KHÁM PHÁ</small></span
      ></a
    >
    <nav aria-label="Không gian gợi ý">
      <button
        v-for="item in tabs"
        :key="item.id"
        :class="{ active: tab === item.id }"
        :aria-current="tab === item.id ? 'page' : undefined"
        @click="tab = item.id"
      >
        {{ item.label }}
      </button>
    </nav>
    <div class="topbar-right">
      <span class="local-badge"><i />MODEL LOCAL</span
      ><a href="/api/docs" target="_blank" rel="noopener" class="docs-link"
        >API<AppIcon name="external" :size="14"
      /></a>
    </div>
  </header>
  <div class="workspace">
    <aside id="profile-panel" class="profile-sidebar">
      <div class="profile-title">
        <p class="eyebrow">GỢI Ý BẮT ĐẦU TỪ BẠN</p>
        <button
          class="icon-button"
          aria-label="Tải lại hồ sơ"
          :disabled="!!busy"
          @click="load"
        >
          <AppIcon name="refresh" :size="17" />
        </button>
      </div>
      <div class="profile-avatar">
        <AppIcon name="user" :size="26" /><span>PHIÊN CỦA BẠN</span>
      </div>
      <h2>
        {{ seeds.length ? "Sở thích đang thành hình" : "Một khởi đầu mới" }}
      </h2>
      <p class="profile-intro">
        Mỗi lần đọc và yêu thích giúp những gợi ý tiếp theo có thêm cơ sở.
      </p>
      <div class="profile-stats">
        <div>
          <strong>{{ viewed }}</strong><span>Bài đã mở</span>
        </div>
        <div>
          <strong>{{ liked }}</strong><span>Yêu thích</span>
        </div>
      </div>
      <div class="seed-panel">
        <p class="eyebrow">TÍN HIỆU ĐANG DÙNG</p>
        <div v-for="state in seeds" :key="state.item_id" class="seed-row">
          <AppIcon :name="state.liked ? 'heart' : 'book'" :size="16" /><span>{{
            byId.get(state.item_id)?.title
          }}</span>
        </div>
        <p v-if="!seeds.length" class="seed-empty">
          Chưa có sở thích. Mình sẽ bắt đầu bằng các mục phổ biến trong cộng
          đồng mẫu.
        </p>
      </div>
      <div class="preset-panel">
        <p class="eyebrow">THỬ MỘT HỒ SƠ MẪU</p>
        <p>Thêm vài tín hiệu để thấy thứ hạng thay đổi.</p>
        <button
          :disabled="locked || !profile"
          @click="applyPreset('foundation')"
        >
          <span class="preset-icon">01</span>Học từ nền tảng<AppIcon
            name="right"
            :size="15"
          /></button
        ><button :disabled="locked || !profile" @click="applyPreset('backend')">
          <span class="preset-icon">02</span>Quan tâm backend<AppIcon
            name="right"
            :size="15"
          /></button
        ><button :disabled="locked || !profile" @click="applyPreset('vision')">
          <span class="preset-icon">03</span>Khám phá thị giác máy tính<AppIcon
            name="right"
            :size="15"
          />
        </button>
      </div>
      <button
        class="reset-button"
        :disabled="locked || !profile?.states.length"
        @click="reset"
      >
        <AppIcon name="refresh" :size="14" />Bắt đầu lại hồ sơ
      </button>
      <p class="session-note">
        <AppIcon name="shield" :size="16" />Hồ sơ được lưu theo phiên trong
        SQLite. Tương tác của bạn không cộng vào dữ liệu cộng đồng mô phỏng.
      </p>
    </aside>
    <main>
      <section class="hero">
        <div>
          <p class="eyebrow">
            <span class="repo-chip">06</span>ỨNG DỤNG AI · RECOMMENDER SYSTEM
          </p>
          <h1>Một điều bạn thích.<br /><em>Nhiều điều để khám phá.</em></h1>
          <p>
            Không cần một câu tìm kiếm. Bắt đầu bằng sự quan tâm,<br
              class="desktop-break"
            />
            rồi xem hệ thống đề xuất điều gì tiếp theo.
          </p>
          <button class="mobile-profile-link" @click="showProfile">
            Thử hồ sơ mẫu<AppIcon name="right" :size="15" />
          </button>
        </div>
        <div class="hero-art" aria-hidden="true">
          <span class="hero-ring" />
          <div class="hero-tile tile-one">
            <AppIcon name="code" :size="24" />
          </div>
          <div class="hero-tile tile-two">
            <AppIcon name="image" :size="25" />
          </div>
          <div class="hero-center"><AppIcon name="heart" :size="30" /></div>
          <span class="art-caption">từ sở thích đến khám phá</span><i /><b />
        </div>
      </section>
      <div v-if="error && !selectedItem" class="alert error" role="alert">
        <AppIcon name="info" :size="18" /><span>{{ error }}</span
        ><button :disabled="!!busy" @click="load">Tải lại hồ sơ</button>
      </div>
      <div v-if="pending" class="alert warning" role="status">
        <AppIcon name="clock" :size="18" /><span
          >Chưa xác định thao tác đã được ghi hay chưa. Gửi lại cùng mã để tránh
          cộng trùng.</span
        ><button :disabled="!!busy" @click="retry">Thử lại thao tác</button>
      </div>
      <div v-if="notice" class="notice" role="status">
        <AppIcon name="check" :size="16" />{{ notice }}
      </div>
      <div v-if="busy" class="loading-banner" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <div class="dataset-strip">
        <AppIcon name="layers" :size="17" /><span
          ><strong>Dữ liệu minh họa</strong> · {{ catalog.length }} tài nguyên ·
          {{ workspace?.model.training_users ?? 0 }} hồ sơ cộng đồng mô
          phỏng</span
        ><span class="dataset-status"
          ><i :class="{ ready: workspace?.model.ready }" />{{
            workspace?.model.ready ? "Model sẵn sàng" : "Chưa có model"
          }}</span
        >
      </div>
      <section
        v-if="tab === 'recommendations'"
        id="recommendations"
        class="recommendation-workspace"
      >
        <div class="strategy-panel">
          <div class="section-heading">
            <div>
              <p class="eyebrow">THỬ VÀ HIỂU CÁCH XẾP HẠNG</p>
              <h2>Gợi ý theo cách nào?</h2>
            </div>
            <span class="strategy-local">pandas + scikit-learn</span>
          </div>
          <div
            class="strategy-tabs"
            role="group"
            aria-label="Phương pháp gợi ý"
          >
            <button
              v-for="option in modes"
              :key="option.id"
              :disabled="locked"
              :class="{ active: mode === option.id }"
              :aria-pressed="mode === option.id"
              @click="changeMode(option.id)"
            >
              <AppIcon
                :name="
                  option.id === 'hybrid'
                    ? 'spark'
                    : option.id === 'content'
                      ? 'file'
                      : option.id === 'collaborative'
                        ? 'users'
                        : 'chart'
                "
                :size="16"
              />{{ option.label }}
            </button>
          </div>
          <p class="strategy-description">{{ activeDescription }}</p>
          <div class="filters">
            <label
              >Chủ đề<select
                v-model="category"
                :disabled="locked"
                @change="refresh"
              >
                <option :value="null">Tất cả chủ đề</option>
                <option v-for="[id, label] in categories" :key="id" :value="id">
                  {{ label }}
                </option>
              </select></label
            ><label
              >Số gợi ý<select
                v-model.number="topK"
                :disabled="locked"
                @change="refresh"
              >
                <option :value="6">6</option>
                <option :value="12">12</option>
              </select></label
            ><label class="checkbox-label"
              ><input
                v-model="excludeSeen"
                type="checkbox"
                :disabled="locked"
                @change="refresh"
              />Bỏ mục đã xem</label
            >
          </div>
        </div>
        <div v-if="response?.fallback_reason" class="fallback-note">
          <span class="fallback-icon"><AppIcon name="spark" :size="20" /></span>
          <div>
            <strong>{{
              response.fallback_reason === "cold_start"
                ? "Chưa có lịch sử? Bắt đầu từ điều phổ biến."
                : "Chưa đủ tín hiệu cho cách gợi ý này."
            }}</strong>
            <p>
              Đang dùng thứ hạng phổ biến từ cộng đồng mẫu. Thử đọc hoặc yêu
              thích vài mục để tạo sở thích riêng.
            </p>
          </div>
          <span class="fallback-tag">{{ effectiveLabel }}</span>
        </div>
        <div v-if="!workspace?.model.ready && workspace" class="alert warning">
          Chạy từ backend: <code>.venv/bin/recommendation build-model</code>,
          rồi khởi động lại API.
        </div>
        <div class="section-heading results-heading">
          <div>
            <p class="eyebrow">ĐƯỢC CHỌN CHO BẠN</p>
            <h2>
              {{
                response?.positive_seeds
                  ? "Tiếp nối điều bạn quan tâm"
                  : "Bắt đầu một khám phá mới"
              }}
            </h2>
          </div>
          <span v-if="response" class="muted small"
            >{{ response.results.length }} gợi ý ·
            {{ response.candidate_count }} ứng viên</span
          >
        </div>
        <div v-if="response && !rankedItems.length" class="empty-state">
          <AppIcon name="box" :size="32" />
          <h3>Chưa có gợi ý phù hợp</h3>
          <p>
            Thử đổi chủ đề, cho phép mục đã xem hoặc thêm tương tác ở “Khám phá
            tất cả”. Mục yêu thích và mục ẩn luôn được loại.
          </p>
        </div>
        <div class="resource-grid">
          <ResourceCard
            v-for="entry in rankedItems"
            :key="entry.item.id"
            :item="entry.item"
            :state="stateFor(entry.item.id)"
            :result="entry.result"
            :weights="response?.active_weights"
            :disabled="locked"
            @open="open"
            @like="toggleLike"
            @hide="toggleHide"
          />
        </div>
        <details v-if="response" class="trace-panel">
          <summary>
            <AppIcon name="layers" :size="18" />Một lượt gợi ý đã đi qua
            đâu?<span>Xem luồng xử lý<AppIcon name="down" :size="14" /></span>
          </summary>
          <div class="trace-body">
            <ol>
              <li>
                <strong>Đọc hồ sơ v{{ response.revision }}</strong>
                <p>
                  {{ response.positive_seeds }} tài nguyên có tín hiệu dương,
                  tổng trọng số {{ response.profile_weight }}.
                </p>
              </li>
              <li>
                <strong>Lọc {{ response.candidate_count }} ứng viên</strong>
                <p>
                  Loại mục ẩn, đã thích{{ excludeSeen ? ", đã xem" : "" }} và
                  mục ngoài chủ đề đã chọn.
                </p>
              </li>
              <li>
                <strong>Tính điểm và xếp hạng</strong>
                <p>
                  Nội dung
                  {{ (response.active_weights.content * 100).toFixed(0) }}% ·
                  Cộng đồng
                  {{
                    (response.active_weights.collaborative * 100).toFixed(0)
                  }}% · Phổ biến
                  {{ (response.active_weights.popular * 100).toFixed(0) }}%. Đây
                  là trọng số công thức, không phải xác suất thích.
                </p>
              </li>
              <li>
                <strong>Kiểm lại phiên bản</strong>
                <p>
                  Trả {{ response.results.length }} mục có điểm dương sau
                  {{ response.duration_ms }} ms tính xếp hạng; không tính toàn
                  bộ thời gian mạng.
                </p>
              </li>
            </ol>
            <code
              >Model {{ response.fingerprint.slice(0, 16) }} · Dữ liệu trước
              {{ workspace?.model.cutoff.slice(0, 10) }}</code
            >
          </div>
        </details>
      </section>
      <section v-else-if="tab === 'catalog'" class="catalog-section">
        <div class="section-heading">
          <div>
            <p class="eyebrow">CHỌN ĐIỀU KHIẾN BẠN TÒ MÒ</p>
            <h2>Khám phá {{ catalogItems.length }} tài nguyên</h2>
          </div>
        </div>
        <div class="catalog-toolbar">
          <label class="catalog-search"
            ><AppIcon name="search" :size="18" /><input
              v-model="searchText"
              placeholder="Tìm tên hoặc nhãn tài nguyên…"
              aria-label="Tìm trong catalog" /></label
          ><select v-model="catalogCategory" aria-label="Chủ đề catalog">
            <option :value="null">Tất cả chủ đề</option>
            <option v-for="[id, label] in categories" :key="id" :value="id">
              {{ label }}
            </option>
          </select>
        </div>
        <p class="catalog-hint">
          Catalog vẫn hiển thị cả mục đã xem, yêu thích và mục ẩn để bạn chủ
          động quản lý. Mở bài sẽ ghi nhận lượt xem.
        </p>
        <div class="resource-grid">
          <ResourceCard
            v-for="item in catalogItems"
            :key="item.id"
            :item="item"
            :state="stateFor(item.id)"
            :disabled="locked"
            @open="open"
            @like="toggleLike"
            @hide="toggleHide"
          />
        </div>
        <div v-if="!catalogItems.length" class="empty-state">
          Không tìm thấy tài nguyên. Thử bỏ bộ lọc.
        </div>
      </section>
      <ActivityPanel
        v-else-if="profile"
        :profile="profile"
        :catalog="byId"
        :disabled="locked"
        @like="toggleLike"
        @hide="toggleHide"
      />
      <footer class="page-footer">
        <span>REPO 06 / AI ENGINEER</span
        ><span>Gợi ý có giải thích · Dữ liệu mô phỏng · Chạy local</span>
      </footer>
    </main>
  </div>
  <ResourceDialog
    :item="selectedItem"
    :state="selectedItem ? stateFor(selectedItem.id) : null"
    :disabled="locked"
    :busy="!!busy"
    :error="error"
    @close="
      selectedItem = null;
      error = '';
    "
    @like="toggleLike"
  />
</template>
