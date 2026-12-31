<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import AppIcon from "./components/AppIcon.vue";
import AssetDialog from "./components/AssetDialog.vue";
import ResultList from "./components/ResultList.vue";
import VisualCropper from "./components/VisualCropper.vue";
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
  selectedCategory,
  selectedColor,
  refineText,
  textWeight,
  useRerank,
  cropBox,
  detectedRegions,
  queryPalette,
  queryColorNames,
  topK,
  minScore,
  busy,
  error,
  notice,
  response,
  textAssets,
  imageAssets,
  availableTags,
  availableCategories,
  availableColors,
  indexed,
  needsReindexKind,
  load,
  seed,
  buildIndex,
  search,
  searchByImage,
  searchByImageUrl,
  sendFeedback,
  changeMode,
  toggleTag,
  toggleCategory,
  toggleColor,
  clearFacets,
  remove,
  add,
} = store;

const libraryTab = ref<Kind>("image");
const dialogOpen = ref(false);
const addKind = ref<Kind>("image");
const selectedAsset = ref<Asset | null>(null);
const selectedResult = ref<SearchResult>();
const visualFile = ref<File | null>(null);
const visualPreview = ref("");
const imageUrlInput = ref("");

const modes: { id: Mode; title: string; icon: string }[] = [
  { id: "all", title: "Tất cả", icon: "search" },
  { id: "text", title: "Văn bản", icon: "file" },
  { id: "description", title: "Tìm ảnh bằng chữ", icon: "spark" },
  { id: "visual", title: "Tìm bằng ảnh (Lens)", icon: "layers" },
];

const suggestions = computed(() => {
  if (mode.value === "description") {
    return [
      "cảnh đẹp",
      "không gian thư giãn",
      "đồ ăn ngon",
      "phụ kiện đi chơi",
      "giày sneaker thể thao màu đỏ",
    ];
  }
  return [
    "cảnh đẹp",
    "Mua rồi có trả lại được không?",
    "đồ uống buổi sáng",
    "máy ảnh cổ điển EXAKTA",
  ];
});

const refineSuggestions = [
  "màu đen tối giản",
  "màu đỏ nổi bật",
  "phong cách cổ điển",
  "phiên bản ảnh mờ",
];

const libraryItems = computed(() =>
  libraryTab.value === "text" ? textAssets.value : imageAssets.value,
);

const hasActiveFacets = computed(
  () =>
    selectedTags.value.length > 0 ||
    !!selectedCategory.value ||
    !!selectedColor.value,
);

const canSearch = computed(() => {
  if (busy.value || !indexed.value) return false;
  if (mode.value === "visual")
    return !!visualFile.value || !!imageUrlInput.value.trim() || !!sourceId.value;
  if (mode.value === "similar") return !!sourceId.value;
  return !!query.value.trim();
});

function clearVisualPreview() {
  if (visualPreview.value) URL.revokeObjectURL(visualPreview.value);
  visualPreview.value = "";
}

function resetVisualQuery() {
  clearVisualPreview();
  visualFile.value = null;
  imageUrlInput.value = "";
  cropBox.value = null;
  detectedRegions.value = [];
  queryPalette.value = [];
  queryColorNames.value = [];
}

function chooseVisualFile(file?: File | null) {
  resetVisualQuery();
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

async function pickLibraryImageAsVisual(asset: Asset) {
  if (busy.value) return;
  try {
    const res = await fetch(imageUrl(asset.id));
    const blob = await res.blob();
    const file = new File([blob], `${asset.id}.jpg`, {
      type: blob.type || "image/jpeg",
    });
    chooseVisualFile(file);
  } catch {
    similar(asset.id);
  }
}

function onPaste(event: ClipboardEvent) {
  if (mode.value !== "visual" && mode.value !== "similar") return;
  if (dialogOpen.value || busy.value) return;
  const items = event.clipboardData?.items;
  if (!items) return;
  for (const item of Array.from(items)) {
    if (item.type.startsWith("image/")) {
      const pasted = item.getAsFile();
      if (pasted) {
        event.preventDefault();
        if (mode.value === "similar") changeMode("visual");
        chooseVisualFile(pasted);
        return;
      }
    }
  }
}

function submitSearch() {
  if (mode.value === "visual") {
    if (visualFile.value) {
      void searchByImage(visualFile.value);
    } else if (imageUrlInput.value.trim()) {
      void searchByImageUrl(imageUrlInput.value.trim());
    } else if (sourceId.value) {
      changeMode("similar");
      void search();
    }
    return;
  }
  void search();
}

function onCropApplied(nextBox: [number, number, number, number] | null) {
  cropBox.value = nextBox;
  if (visualFile.value && !busy.value) {
    void searchByImage(visualFile.value);
  }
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
  resetVisualQuery();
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
  } else if (mode.value === "visual" && imageUrlInput.value.trim()) {
    await searchByImageUrl(imageUrlInput.value.trim());
  } else {
    await search();
  }
}

onMounted(() => {
  void load();
  window.addEventListener("paste", onPaste);
});

onBeforeUnmount(() => {
  window.removeEventListener("paste", onPaste);
  clearVisualPreview();
});
</script>

<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="search" :size="22" /></span
      ><span
        >Mây<span class="brand-light">Search</span
        ><small>VISUAL SEARCH ĐA TẦNG · GOOGLE LENS &amp; MULTISEARCH</small></span
      ></a
    >
    <div class="topbar-right">
      <span class="local-badge"
        ><i />{{
          workspace?.vision?.state === "configured"
            ? "VLM Re-rank sẵn sàng"
            : "Multi-Region CLIP local"
        }}</span
      >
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
          :class="{ active: libraryTab === 'image' }"
          :disabled="!!busy"
          @click="libraryTab = 'image'"
        >
          Ảnh <span>{{ imageAssets.length }}</span></button
        ><button
          :class="{ active: libraryTab === 'text' }"
          :disabled="!!busy"
          @click="libraryTab = 'text'"
        >
          Văn bản <span>{{ textAssets.length }}</span>
        </button>
      </div>

      <button
        class="button add-button"
        :disabled="!!busy || !workspace"
        @click="openAdd(libraryTab)"
      >
        <AppIcon name="plus" :size="17" />{{
          libraryTab === "text" ? "Thêm văn bản" : "Nạp ảnh (1 hoặc nhiều)"
        }}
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
            loading="lazy"
          /><span v-else class="asset-icon"
            ><AppIcon name="file" :size="18" /></span
          ><span
            ><strong>{{ asset.title }}</strong
            ><small>{{
              asset.category
                ? `${asset.category}${asset.tags.length ? ` · #${asset.tags[0]}` : ""}`
                : asset.tags.length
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
        <h3>Bộ dữ liệu mẫu 18 ảnh + 8 ghi chú</h3>
        <p>
          Thời trang, công nghệ, ẩm thực, thú cưng, thiên nhiên — tự động lập
          chỉ mục đa vùng + màu sắc + dHash.
        </p>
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
        aria-label="Tìm kiếm ngữ nghĩa và thị giác"
      >
        <div class="search-tabs" role="group" aria-label="Chế độ tìm kiếm">
          <button
            v-for="tab in modes"
            :key="tab.id"
            :class="{
              active:
                mode === tab.id || (tab.id === 'visual' && mode === 'similar'),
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
                  ? 'Mô tả ảnh bằng tiếng Việt hoặc tiếng Anh (vd: giày sneaker đỏ, bàn làm việc)…'
                  : 'Nhập câu hỏi, mã chữ OCR hoặc mô tả ảnh…'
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
          <div class="visual-studio-grid">
            <div class="visual-left-col">
              <VisualCropper
                v-if="visualPreview"
                :src="visualPreview"
                :regions="detectedRegions"
                :crop-box="cropBox"
                :palette="queryPalette"
                :color-names="queryColorNames"
                :disabled="!!busy"
                @update:crop-box="cropBox = $event"
                @apply="onCropApplied"
              />
              <label
                v-else
                class="visual-dropzone"
                @dragover.prevent
                @drop.prevent="
                  !busy && chooseVisualFile($event.dataTransfer?.files?.[0])
                "
              >
                <AppIcon name="upload" :size="26" />
                <strong
                  >Kéo thả ảnh, chọn file hoặc nhấn Ctrl/Cmd + V để dán
                  ảnh</strong
                >
                <span
                  >Không lưu rác vào kho · tự gợi ý khung vật thể (Google Lens
                  Crop) &amp; trích bảng màu</span
                >
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  :disabled="!!busy"
                  @change="
                    chooseVisualFile(
                      ($event.target as HTMLInputElement).files?.[0],
                    )
                  "
                />
              </label>

              <div v-if="visualPreview" class="visual-file-actions">
                <label class="button subtle upload-replace-btn">
                  <AppIcon name="upload" :size="14" />Đổi ảnh khác
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    :disabled="!!busy"
                    @change="
                      chooseVisualFile(
                        ($event.target as HTMLInputElement).files?.[0],
                      )
                    "
                  />
                </label>
                <button
                  type="button"
                  class="button subtle"
                  :disabled="!!busy"
                  @click="resetVisualQuery"
                >
                  Xóa ảnh truy vấn
                </button>
              </div>
            </div>

            <div class="visual-right-col">
              <form class="multisearch-panel" @submit.prevent="submitSearch">
                <label class="ms-label">
                  <span>Multisearch — Tinh chỉnh thêm bằng chữ (tùy chọn)</span>
                  <div class="search-input-wrap compact">
                    <AppIcon name="spark" :size="16" />
                    <input
                      v-model="refineText"
                      :disabled="!!busy"
                      maxlength="300"
                      placeholder="Vd: nhưng màu đen, bản ảnh mờ, phong cách cổ điển…"
                    />
                  </div>
                </label>

                <div class="quick-suggestions tight">
                  <button
                    v-for="chip in refineSuggestions"
                    :key="chip"
                    type="button"
                    class="suggestion-chip"
                    :disabled="!!busy"
                    @click="
                      refineText = chip;
                      if (visualFile || imageUrlInput.trim()) submitSearch();
                    "
                  >
                    + {{ chip }}
                  </button>
                </div>

                <label v-if="refineText.trim()" class="slider-row">
                  <span
                    >Tỉ trọng Multisearch:
                    <strong>{{ Math.round((1 - textWeight) * 100) }}% Ảnh</strong>
                    ·
                    <strong>{{ Math.round(textWeight * 100) }}% Chữ</strong></span
                  >
                  <input
                    v-model.number="textWeight"
                    type="range"
                    min="0.1"
                    max="0.7"
                    step="0.05"
                    :aria-valuetext="`${Math.round(textWeight * 100)} phần trăm ưu tiên chữ`"
                    :disabled="!!busy"
                  />
                </label>

                <label v-if="!visualFile" class="ms-label">
                  <span>Hoặc dán link URL ảnh công khai (có SSRF Guard)</span>
                  <div class="search-input-wrap compact">
                    <AppIcon name="external" :size="15" />
                    <input
                      v-model="imageUrlInput"
                      type="url"
                      :disabled="!!busy"
                      placeholder="https://upload.wikimedia.org/.../sample.jpg"
                    />
                  </div>
                </label>

                <div class="visual-run-row">
                  <label class="checkbox-row compact">
                    <input
                      v-model="useRerank"
                      type="checkbox"
                      :disabled="!!busy"
                    />
                    <span>Bật Tầng 3 · AI Vision Re-rank &amp; Giải thích</span>
                  </label>
                  <button
                    class="button primary"
                    type="submit"
                    :disabled="!canSearch"
                  >
                    {{ busy ? "Đang đối chiếu…" : "Tìm kiếm ngay" }}
                  </button>
                </div>
              </form>
            </div>
          </div>

          <div v-if="imageAssets.length" class="similar-picker">
            <span class="muted small"
              >Test nhanh bằng cách chọn 1 ảnh có sẵn rồi thử kéo khung Crop
              hoặc thêm chữ Multisearch:</span
            >
            <div class="similar-thumbs">
              <button
                v-for="img in imageAssets.slice(0, 10)"
                :key="img.id"
                type="button"
                class="thumb-chip"
                :class="{ active: sourceId === img.id && !visualFile }"
                :disabled="!!busy"
                @click="pickLibraryImageAsVisual(img)"
              >
                <img :src="imageUrl(img.id)" :alt="img.title" loading="lazy" />
                <span>{{ img.title }}</span>
              </button>
            </div>
          </div>
        </div>

        <div
          v-if="
            availableCategories.length ||
            availableColors.length ||
            availableTags.length
          "
          class="facet-bar"
        >
          <div v-if="availableCategories.length" class="facet-row">
            <span class="muted small">Danh mục:</span>
            <button
              v-for="cat in availableCategories"
              :key="cat"
              type="button"
              class="tag-filter-chip"
              :class="{ active: selectedCategory === cat }"
              @click="toggleCategory(cat)"
            >
              {{ cat }}
            </button>
          </div>

          <div
            v-if="availableColors.length && mode !== 'text'"
            class="facet-row"
          >
            <span class="muted small">Tông màu:</span>
            <button
              v-for="c in availableColors"
              :key="c.name"
              type="button"
              class="color-filter-chip"
              :class="{ active: selectedColor === c.name }"
              @click="toggleColor(c.name)"
            >
              <i :style="{ backgroundColor: c.hex }" />{{ c.name }}
            </button>
          </div>

          <div v-if="availableTags.length" class="facet-row">
            <span class="muted small">Thẻ:</span>
            <button
              v-for="tag in availableTags.slice(0, 14)"
              :key="tag"
              type="button"
              class="tag-filter-chip"
              :class="{ active: selectedTags.includes(tag) }"
              @click="toggleTag(tag)"
            >
              #{{ tag }}
            </button>
            <button
              v-if="hasActiveFacets"
              type="button"
              class="tag-clear-btn"
              @click="clearFacets"
            >
              Xóa tất cả bộ lọc
            </button>
          </div>
        </div>

        <details class="advanced-controls">
          <summary>
            Tùy chọn tìm kiếm (Thuật toán / Top-K / Ngưỡng lọc tự động)
          </summary>
          <div class="advanced-grid">
            <label>
              <span>Thuật toán văn bản</span>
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
                <option value="0.55">Thủ công ≥ 55%</option>
                <option value="0.7">Thủ công ≥ 70%</option>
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
        @feedback="sendFeedback"
      />
      <section v-else class="search-empty-hint">
        <p v-if="!workspace?.assets.length">
          Thư viện đang trống — bấm <strong>Nạp bộ dữ liệu mẫu</strong> bên trái
          để tải ngay 18 ảnh đa chủ đề + 8 ghi chú tiếng Việt.
        </p>
        <p v-else>
          Chuyển sang <strong>Tìm bằng ảnh (Lens)</strong> để thử kéo khung Crop
          vật thể, dán ảnh <code>Cmd+V</code>, kết hợp chữ
          <strong>Multisearch</strong> và bật
          <strong>VLM Re-rank 3 tầng</strong>.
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
