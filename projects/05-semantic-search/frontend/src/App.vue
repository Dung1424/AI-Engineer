<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import AppIcon from "./components/AppIcon.vue";
import AssetDialog from "./components/AssetDialog.vue";
import ResultList from "./components/ResultList.vue";
import { useSearch } from "./composables/useSearch";
import { imageUrl } from "./services/api";
import type { Asset, Kind, Mode, SearchResult } from "./types";

const store = useSearch();
const {
  workspace,
  mode,
  strategy,
  query,
  sourceId,
  selectedTags,
  topK,
  minScore,
  busy,
  error,
  notice,
  response,
  textAssets,
  imageAssets,
  availableTags,
  indexed,
  needsReindexKind,
  load,
  seed,
  buildIndex,
  search,
  searchByImage,
  changeMode,
  toggleTag,
  remove,
  add,
} = store;

const libraryTab = ref<Kind>("text");
const dialogOpen = ref(false);
const addKind = ref<Kind>("text");
const selectedAsset = ref<Asset | null>(null);
const selectedResult = ref<SearchResult>();
const visualFile = ref<File | null>(null);
const visualPreview = ref("");

const modes: { id: Mode; title: string; icon: string }[] = [
  { id: "all", title: "Tất cả", icon: "search" },
  { id: "text", title: "Văn bản", icon: "file" },
  { id: "description", title: "Tìm ảnh", icon: "spark" },
  { id: "visual", title: "Tìm bằng ảnh", icon: "layers" },
];

const suggestions = computed(() => {
  if (mode.value === "description") {
    return [
      "bông hoa màu hồng trong vườn",
      "phi hành gia mặc đồ màu cam",
      "kiến trúc cổ cột đỏ",
    ];
  }
  return [
    "Mua rồi có trả lại được không?",
    "Phí và thời gian giao hàng",
    "Tôi quên mật khẩu đăng nhập",
  ];
});

const libraryItems = computed(() =>
  libraryTab.value === "text" ? textAssets.value : imageAssets.value,
);

const canSearch = computed(() => {
  if (busy.value || !indexed.value) return false;
  if (mode.value === "visual") return !!visualFile.value || !!sourceId.value;
  if (mode.value === "similar") return !!sourceId.value;
  return !!query.value.trim();
});

function clearVisualPreview() {
  if (visualPreview.value) URL.revokeObjectURL(visualPreview.value);
  visualPreview.value = "";
}

function chooseVisualFile(file?: File | null) {
  clearVisualPreview();
  visualFile.value = null;
  if (!file) return;
  if (file.size > 5 * 1024 * 1024) {
    error.value = "Ảnh truy vấn tối đa 5 MiB.";
    return;
  }
  sourceId.value = null;
  visualFile.value = file;
  visualPreview.value = URL.createObjectURL(file);
  void searchByImage(file);
}

function submitSearch() {
  if (mode.value === "visual") {
    if (visualFile.value) void searchByImage(visualFile.value);
    else if (sourceId.value) {
      changeMode("similar");
      void search();
    }
    return;
  }
  void search();
}

function openAsset(asset: Asset, result?: SearchResult) {
  selectedAsset.value = asset;
  selectedResult.value = result;
  error.value = "";
  dialogOpen.value = true;
}

function openResult(result: SearchResult) {
  const asset = workspace.value?.assets.find(
    (item) => item.id === result.asset_id,
  );
  if (asset) openAsset(asset, result);
}

function openAdd(targetKind: Kind) {
  addKind.value = targetKind;
  selectedAsset.value = null;
  selectedResult.value = undefined;
  error.value = "";
  dialogOpen.value = true;
}

function similar(id: string) {
  dialogOpen.value = false;
  clearVisualPreview();
  visualFile.value = null;
  changeMode("similar");
  sourceId.value = id;
  void search();
}

function onMinScoreSelect(event: Event) {
  const val = (event.target as HTMLSelectElement).value;
  minScore.value = val === "" ? null : Number(val);
}

async function showAllCandidates() {
  minScore.value = -1;
  if (mode.value === "visual" && visualFile.value) {
    await searchByImage(visualFile.value);
  } else {
    await search();
  }
}

onMounted(() => {
  void load();
});

onBeforeUnmount(clearVisualPreview);
</script>
<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="search" :size="22" /></span
      ><span
        >Mây<span class="brand-light">Search</span
        ><small>TÌM KIẾM NGỮ NGHĨA · VĂN BẢN &amp; ẢNH</small></span
      ></a
    >
    <div class="topbar-right">
      <span class="local-badge"><i />Kho làm việc local</span>
      <a class="docs-link" href="/api/docs" target="_blank" rel="noopener"
        >API<AppIcon name="external" :size="14"
      /></a>
    </div>
  </header>

  <div class="workspace compact-search-workspace">
    <aside class="library">
      <div class="library-heading">
        <div>
          <h2>Thư viện</h2>
          <p class="muted small">
            {{ textAssets.length }} văn bản · {{ imageAssets.length }} ảnh
          </p>
        </div>
        <button
          class="icon-button"
          aria-label="Tải lại thư viện"
          :disabled="!!busy"
          @click="load"
        >
          <AppIcon name="refresh" :size="17" />
        </button>
      </div>

      <div class="library-tabs">
        <button
          :class="{ active: libraryTab === 'text' }"
          :disabled="!!busy"
          @click="libraryTab = 'text'"
        >
          Văn bản <span>{{ textAssets.length }}</span></button
        ><button
          :class="{ active: libraryTab === 'image' }"
          :disabled="!!busy"
          @click="libraryTab = 'image'"
        >
          Ảnh <span>{{ imageAssets.length }}</span>
        </button>
      </div>

      <button
        class="button add-button"
        :disabled="!!busy || !workspace"
        @click="openAdd(libraryTab)"
      >
        <AppIcon name="plus" :size="17" />Thêm
        {{ libraryTab === "text" ? "văn bản" : "ảnh" }}
      </button>

      <div class="asset-list">
        <button
          v-for="asset in libraryItems"
          :key="asset.id"
          class="asset-row"
          :disabled="!!busy"
          @click="openAsset(asset)"
        >
          <img
            v-if="asset.kind === 'image'"
            :src="imageUrl(asset.id)"
            alt=""
          /><span v-else class="asset-icon"
            ><AppIcon name="file" :size="18" /></span
          ><span
            ><strong>{{ asset.title }}</strong
            ><small>{{
              asset.tags.length
                ? asset.tags.map((t) => `#${t}`).join(" ")
                : asset.kind === "text"
                  ? `${asset.body.length} ký tự`
                  : "Ảnh"
            }}</small></span
          ><AppIcon name="right" :size="14" />
        </button>
        <div v-if="!libraryItems.length" class="library-empty">
          <AppIcon name="box" :size="26" />
          <p>Chưa có dữ liệu</p>
          <span>Thêm mới hoặc bấm nạp bộ mẫu bên dưới.</span>
        </div>
      </div>

      <div class="sample-box">
        <h3>Bộ dữ liệu mẫu sẵn có</h3>
        <p>8 ghi chú tiếng Việt (có thẻ) + 4 ảnh mẫu, tự động lập chỉ mục.</p>
        <button :disabled="!!busy || !workspace" @click="seed">
          Nạp bộ dữ liệu mẫu <AppIcon name="right" :size="15" />
        </button>
      </div>

      <button
        v-if="needsReindexKind"
        class="button reindex-inline"
        :disabled="!!busy"
        @click="buildIndex(needsReindexKind)"
      >
        <AppIcon name="refresh" :size="15" />Cập nhật chỉ mục
        {{ needsReindexKind === "text" ? "văn bản" : "ảnh" }}
      </button>
    </aside>

    <main class="search-main">
      <div v-if="error && !dialogOpen" class="alert error" role="alert">
        <AppIcon name="info" />{{ error }}
      </div>
      <div v-if="notice" class="alert success" role="status">
        <AppIcon name="check" />{{ notice }}
      </div>

      <section
        id="search-panel"
        class="search-panel clean-search-panel"
        aria-label="Tìm kiếm ngữ nghĩa"
      >
        <div class="search-tabs" role="group" aria-label="Chế độ tìm kiếm">
          <button
            v-for="tab in modes"
            :key="tab.id"
            :class="{
              active:
                mode === tab.id ||
                (tab.id === 'visual' && mode === 'similar'),
            }"
            :disabled="!!busy"
            @click="changeMode(tab.id)"
          >
            <AppIcon :name="tab.icon" :size="16" />{{ tab.title }}
          </button>
        </div>

        <form
          v-if="mode !== 'visual' && mode !== 'similar'"
          class="search-bar-form"
          @submit.prevent="submitSearch"
        >
          <div class="search-input-wrap">
            <AppIcon name="search" :size="18" />
            <input
              v-model="query"
              :disabled="!!busy"
              maxlength="500"
              :placeholder="
                mode === 'description'
                  ? 'Mô tả ảnh bằng tiếng Việt hoặc tiếng Anh (vd: bông hoa màu hồng)…'
                  : 'Nhập câu hỏi hoặc từ khóa (vd: mua rồi có trả lại được không?)…'
              "
              aria-label="Nội dung tìm kiếm"
            />
            <button
              class="button primary"
              type="submit"
              :disabled="!canSearch"
            >
              {{ busy ? "Đang tìm…" : "Tìm kiếm" }}
            </button>
          </div>
          <div class="quick-suggestions">
            <button
              v-for="item in suggestions"
              :key="item"
              type="button"
              class="suggestion-chip"
              :disabled="!!busy"
              @click="
                query = item;
                submitSearch();
              "
            >
              {{ item }}
            </button>
          </div>
        </form>

        <div v-else class="visual-search-box">
          <label
            class="visual-dropzone"
            @dragover.prevent
            @drop.prevent="
              !busy && chooseVisualFile($event.dataTransfer?.files?.[0])
            "
          >
            <img
              v-if="visualPreview"
              :src="visualPreview"
              alt="Ảnh truy vấn"
              class="visual-preview"
            />
            <template v-else>
              <AppIcon name="upload" :size="26" />
              <strong>Kéo thả 1 ảnh từ máy vào đây để tìm ảnh tương tự</strong>
              <span
                >Không lưu rác vào thư viện · đối chiếu trực tiếp bằng
                OpenCLIP</span
              >
            </template>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              :disabled="!!busy"
              @change="
                chooseVisualFile(($event.target as HTMLInputElement).files?.[0])
              "
            />
          </label>

          <div v-if="imageAssets.length" class="similar-picker">
            <span class="muted small"
              >Hoặc chọn nhanh ảnh đã có trong kho:</span
            >
            <div class="similar-thumbs">
              <button
                v-for="img in imageAssets"
                :key="img.id"
                type="button"
                class="thumb-chip"
                :class="{ active: sourceId === img.id && !visualFile }"
                :disabled="!!busy"
                @click="similar(img.id)"
              >
                <img :src="imageUrl(img.id)" :alt="img.title" />
                <span>{{ img.title }}</span>
              </button>
            </div>
          </div>
        </div>

        <div v-if="availableTags.length" class="tag-filter-strip">
          <span class="muted small">Lọc thẻ:</span>
          <button
            v-for="tag in availableTags"
            :key="tag"
            type="button"
            class="tag-filter-chip"
            :class="{ active: selectedTags.includes(tag) }"
            @click="toggleTag(tag)"
          >
            #{{ tag }}
          </button>
          <button
            v-if="selectedTags.length"
            type="button"
            class="tag-clear-btn"
            @click="selectedTags = []"
          >
            Bỏ lọc
          </button>
        </div>

        <details class="advanced-controls">
          <summary>Tùy chọn tìm kiếm (Chiến lược Hybrid / Top-K / Ngưỡng)</summary>
          <div class="advanced-grid">
            <label>
              <span>Thuật toán xếp hạng</span>
              <select v-model="strategy">
                <option value="hybrid">
                  Hybrid (Vector + BM25 RRF — khuyên dùng)
                </option>
                <option value="dense">Thuần Vector (Dense Cosine)</option>
                <option value="lexical">Thuần từ khóa (BM25)</option>
              </select>
            </label>
            <label>
              <span>Số kết quả (Top-K)</span>
              <input v-model.number="topK" type="number" min="1" max="20" />
            </label>
            <label>
              <span>Bộ lọc độ liên quan</span>
              <select
                :value="minScore === null ? '' : String(minScore)"
                @change="onMinScoreSelect"
              >
                <option value="">Lọc thông minh tự động (khuyên dùng)</option>
                <option value="-1">Tắt lọc — hiện tất cả ứng viên</option>
                <option value="0.25">Thủ công ≥ 25%</option>
                <option value="0.4">Thủ công ≥ 40%</option>
                <option value="0.6">Thủ công ≥ 60%</option>
                <option value="0.75">Thủ công ≥ 75%</option>
              </select>
            </label>
          </div>
        </details>
      </section>

      <ResultList
        v-if="response"
        :response="response"
        :disabled="!!busy"
        @open="openResult"
        @show-all="showAllCandidates"
      />
      <section v-else class="search-empty-hint">
        <p v-if="!workspace?.assets.length">
          Thư viện đang trống — bấm <strong>Nạp bộ dữ liệu mẫu</strong> bên trái
          để dùng thử ngay (tự động lập chỉ mục).
        </p>
        <p v-else>
          Nhập câu hỏi tiếng Việt, mô tả ảnh, hoặc chuyển sang
          <strong>Tìm bằng ảnh</strong> để kéo thả ảnh đối chiếu trực tiếp.
        </p>
      </section>
    </main>
  </div>

  <AssetDialog
    :open="dialogOpen"
    :kind="addKind"
    :asset="selectedAsset"
    :result="selectedResult"
    :busy="!!busy"
    :add="add"
    :remove="remove"
    :error="error"
    @close="dialogOpen = false"
    @similar="similar"
  />
</template>
