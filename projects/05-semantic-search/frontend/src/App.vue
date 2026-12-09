<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import AppIcon from "./components/AppIcon.vue";
import AssetDialog from "./components/AssetDialog.vue";
import ResultList from "./components/ResultList.vue";
import { useSearch } from "./composables/useSearch";
import { imageUrl } from "./services/api";
import type { Asset, Mode, SearchResult } from "./types";

const {
  workspace,
  mode,
  query,
  sourceId,
  topK,
  minScore,
  busy,
  error,
  notice,
  response,
  kind,
  assets,
  collection,
  model,
  indexed,
  load,
  seed,
  buildIndex,
  search,
  changeMode,
  remove,
  add,
} = useSearch();
const dialogOpen = ref(false);
const selectedAsset = ref<Asset | null>(null);
const selectedResult = ref<SearchResult>();
const modes: { id: Mode; title: string; icon: string }[] = [
  { id: "text", title: "Tìm văn bản", icon: "file" },
  { id: "description", title: "Mô tả → ảnh", icon: "spark" },
  { id: "similar", title: "Ảnh → ảnh", icon: "layers" },
];
const suggestions = computed(() =>
  mode.value === "text"
    ? [
        "Mua rồi có trả lại được không?",
        "Tôi quên mật khẩu",
        "Bao lâu thì nhận được hàng?",
      ]
    : [
        "a pink flower in a garden",
        "a traditional Chinese building",
        "a courtyard with red columns",
      ],
);
const canSearch = computed(
  () =>
    !busy.value &&
    indexed.value &&
    assets.value.length > 0 &&
    (mode.value === "similar" ? !!sourceId.value : !!query.value.trim()),
);
const indexLabel = computed(() =>
  !model.value?.ready
    ? "Chưa có model"
    : !assets.value.length
      ? "Chưa có dữ liệu"
      : indexed.value
        ? "Chỉ mục sẵn sàng"
        : "Cần tạo chỉ mục",
);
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
function openAdd() {
  selectedAsset.value = null;
  selectedResult.value = undefined;
  error.value = "";
  dialogOpen.value = true;
}
function similar(id: string) {
  dialogOpen.value = false;
  changeMode("similar");
  sourceId.value = id;
  document
    .querySelector("#search-panel")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}
onMounted(load);
</script>
<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="search" :size="25" /></span
      ><span
        >Mây<span class="brand-light">Search</span
        ><small>KHÁM PHÁ THEO Ý NGHĨA</small></span
      ></a
    >
    <div class="topbar-right">
      <span class="local-badge"><i />Chạy trên máy của bạn</span
      ><a class="docs-link" href="/api/docs" target="_blank" rel="noopener"
        >API<AppIcon name="external" :size="15"
      /></a>
    </div>
  </header>
  <div class="workspace">
    <aside class="library">
      <div class="library-heading">
        <div>
          <p class="eyebrow">KHÔNG GIAN DỮ LIỆU</p>
          <h2>Thư viện của bạn</h2>
        </div>
        <button
          class="icon-button"
          aria-label="Tải lại thư viện"
          :disabled="!!busy"
          @click="load"
        >
          <AppIcon name="refresh" :size="18" />
        </button>
      </div>
      <div class="library-tabs">
        <button
          :class="{ active: kind === 'text' }"
          :disabled="!!busy"
          @click="mode !== 'text' && changeMode('text')"
        >
          Văn bản
          <span>{{
            workspace?.assets.filter((a) => a.kind === "text").length ?? 0
          }}</span></button
        ><button
          :class="{ active: kind === 'image' }"
          :disabled="!!busy"
          @click="kind !== 'image' && changeMode('description')"
        >
          Ảnh
          <span>{{
            workspace?.assets.filter((a) => a.kind === "image").length ?? 0
          }}</span>
        </button>
      </div>
      <button
        class="button add-button"
        :disabled="!!busy || !workspace"
        @click="openAdd"
      >
        <AppIcon name="plus" :size="18" />Thêm
        {{ kind === "text" ? "văn bản" : "ảnh" }}
      </button>
      <div class="asset-list">
        <button
          v-for="asset in assets"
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
            ><AppIcon name="file" :size="19" /></span
          ><span
            ><strong>{{ asset.title }}</strong
            ><small>{{
              asset.kind === "text"
                ? `${asset.body.length} ký tự`
                : "Ảnh trong thư viện"
            }}</small></span
          ><AppIcon name="right" :size="14" />
        </button>
        <div v-if="!assets.length" class="library-empty">
          <AppIcon name="box" :size="30" />
          <p>{{ busy ? "Đang chuẩn bị thư viện…" : "Chưa có tài nguyên" }}</p>
          <span>Thêm dữ liệu của bạn hoặc dùng bộ mẫu để bắt đầu.</span>
        </div>
      </div>
      <div class="sample-box">
        <span class="sample-icon"><AppIcon name="spark" /></span>
        <h3>Thử một vòng trước nhé?</h3>
        <p>
          8 ghi chú tiếng Việt và 4 ảnh có nguồn. Thêm lại không tạo bản trùng.
        </p>
        <button :disabled="!!busy || !workspace" @click="seed">
          Thêm bộ dữ liệu mẫu <AppIcon name="right" :size="16" />
        </button>
      </div>
      <p class="session-note">
        <AppIcon name="shield" :size="15" />Lưu trong SQLite theo phiên trình
        duyệt. Nội dung không gửi tới API AI bên ngoài.
      </p>
    </aside>
    <main>
      <section class="hero">
        <div>
          <p class="eyebrow">
            <span class="repo-number">05</span>ỨNG DỤNG AI · SEMANTIC SEARCH
          </p>
          <h1>Tìm đúng ý,<br /><em>không chỉ đúng từ.</em></h1>
          <p>
            Biến câu chữ và hình ảnh thành vector.<br class="desktop-break" />
            Tìm điều bạn cần, rồi mở nguồn để kiểm chứng.
          </p>
        </div>
        <div class="hero-art" aria-hidden="true">
          <span class="orbit orbit-one" /><span class="orbit orbit-two" /><span
            class="art-node node-one"
            ><AppIcon name="file" :size="25" /></span
          ><span class="art-node node-two"
            ><AppIcon name="layers" :size="25" /></span
          ><span class="art-center"><AppIcon name="search" :size="34" /></span
          ><span class="art-caption">gần nhau về ý nghĩa</span
          ><i class="dot dot-one" /><i class="dot dot-two" /><i
            class="dot dot-three"
          />
        </div>
      </section>
      <div v-if="error && !dialogOpen" class="alert error" role="alert">
        <AppIcon name="info" />{{ error
        }}<button :disabled="!!busy" @click="load">Tải lại thư viện</button>
      </div>
      <div v-if="notice" class="alert success" role="status">
        <AppIcon name="check" />{{ notice }}
      </div>
      <div v-if="busy" class="progress-banner" role="status">
        <span class="spinner" />{{ busy
        }}<span>Model chạy CPU; vui lòng đợi thao tác hoàn tất.</span>
      </div>
      <section
        id="search-panel"
        class="search-panel"
        aria-labelledby="search-heading"
      >
        <div class="search-tabs" role="group" aria-label="Cách tìm kiếm">
          <button
            v-for="tab in modes"
            :key="tab.id"
            :class="{ active: mode === tab.id }"
            :aria-pressed="mode === tab.id"
            :disabled="!!busy"
            @click="changeMode(tab.id)"
          >
            <AppIcon :name="tab.icon" :size="18" />{{ tab.title }}
          </button>
        </div>
        <div class="search-panel-body">
          <div class="search-mode-heading">
            <h2 id="search-heading">
              {{
                mode === "text"
                  ? "Bạn muốn tìm nội dung gì?"
                  : mode === "description"
                    ? "Bạn đang hình dung bức ảnh nào?"
                    : "Chọn một ảnh làm điểm bắt đầu"
              }}
            </h2>
            <span class="model-pill">{{
              mode === "text" ? "MiniLM · đa ngôn ngữ" : "OpenCLIP · ViT-B/32"
            }}</span>
          </div>
          <p class="search-description">
            {{
              mode === "text"
                ? "Diễn đạt tự nhiên bằng tiếng Việt. Model tìm các đoạn có ý nghĩa gần câu hỏi."
                : mode === "description"
                  ? "Dùng mô tả tiếng Anh ngắn để tìm ảnh. Model CLIP này không bảo đảm hiểu tốt tiếng Việt."
                  : "Chọn ảnh đã lưu trong thư viện. Hệ thống tìm các ảnh còn lại có vector gần nhất."
            }}
          </p>
          <form @submit.prevent="search">
            <div v-if="mode !== 'similar'" class="query-box">
              <AppIcon name="search" :size="22" /><input
                v-model="query"
                :disabled="!!busy"
                maxlength="500"
                :placeholder="
                  mode === 'text'
                    ? 'Ví dụ: Mua rồi có trả lại được không?'
                    : 'Ví dụ: a pink flower in a garden'
                "
                aria-label="Câu tìm kiếm"
              /><button
                class="button primary"
                :disabled="!canSearch"
                type="submit"
              >
                Tìm kiếm<AppIcon name="right" :size="17" />
              </button>
            </div>
            <div v-else class="similar-picker">
              <label for="source-image">Ảnh nguồn</label
              ><select id="source-image" v-model="sourceId" :disabled="!!busy">
                <option :value="null">Chọn ảnh trong thư viện…</option>
                <option
                  v-for="asset in assets"
                  :key="asset.id"
                  :value="asset.id"
                >
                  {{ asset.title }}
                </option></select
              ><img
                v-if="sourceId"
                :src="imageUrl(sourceId)"
                alt="Ảnh nguồn đang chọn"
              /><button
                class="button primary"
                :disabled="!canSearch"
                type="submit"
              >
                Tìm ảnh tương tự<AppIcon name="right" :size="17" />
              </button>
            </div>
            <div v-if="mode !== 'similar'" class="suggestions">
              <span>Thử tìm</span
              ><button
                v-for="suggestion in suggestions"
                :key="suggestion"
                type="button"
                :disabled="!!busy"
                @click="query = suggestion"
              >
                {{ suggestion }}
              </button>
            </div>
            <div class="search-options">
              <label
                >Số kết quả<select v-model.number="topK" :disabled="!!busy">
                  <option :value="3">3</option>
                  <option :value="5">5</option>
                  <option :value="10">10</option>
                </select></label
              ><label
                >Ngưỡng cosine<input
                  v-model.number="minScore"
                  type="number"
                  min="-1"
                  max="1"
                  step="0.05"
                  required
                  :disabled="!!busy" /></label
              ><span>−1: xem tất cả · 1: khớp rất cao</span>
            </div>
          </form>
        </div>
        <footer class="index-bar">
          <div>
            <span class="status-dot" :class="{ ready: indexed }" /><strong>{{
              indexLabel
            }}</strong
            ><span v-if="collection" class="index-version"
              >Thư viện v{{ collection.revision }} · Chỉ mục
              {{
                collection.indexed_revision < 0
                  ? "chưa có"
                  : `v${collection.indexed_revision}`
              }}</span
            >
          </div>
          <button
            class="button small-button"
            :disabled="!!busy || !model?.ready || !assets.length"
            @click="buildIndex"
          >
            <AppIcon name="layers" :size="16" />{{
              indexed ? "Tạo lại chỉ mục" : "Tạo chỉ mục"
            }}
          </button>
        </footer>
      </section>
      <div v-if="workspace && !model?.ready" class="model-help">
        <AppIcon name="info" />
        <div>
          <strong>Cần chuẩn bị model trước khi tìm</strong>
          <p>
            Chạy từ thư mục backend:
            <code
              >.venv/bin/semantic-search prepare-models --kind {{ kind }}</code
            >. Tải xong, bấm tải lại thư viện. Không tự tải model khi bạn gửi
            truy vấn.
          </p>
        </div>
      </div>
      <ResultList
        v-if="response"
        :response="response"
        :disabled="!!busy"
        @open="openResult"
      />
      <section v-else class="start-guide">
        <div class="section-heading">
          <div>
            <p class="eyebrow">MỘT VÒNG TÌM KIẾM</p>
            <h2>Từ dữ liệu đến điều bạn cần</h2>
          </div>
          <AppIcon name="arrow" :size="21" />
        </div>
        <div class="guide-steps">
          <article>
            <span>01</span>
            <h3>Thêm dữ liệu</h3>
            <p>Ghi chú hoặc ảnh của bạn. Có bộ mẫu để thử ngay.</p>
          </article>
          <article>
            <span>02</span>
            <h3>Tạo chỉ mục</h3>
            <p>Model mã hóa dữ liệu thành vector, lưu cùng phiên bản.</p>
          </article>
          <article>
            <span>03</span>
            <h3>Tìm và đối chiếu</h3>
            <p>Xem thứ hạng, điểm cosine và mở nội dung gốc.</p>
          </article>
        </div>
        <p class="learning-note">
          <AppIcon name="book" :size="17" />Repo này chỉ truy xuất và xếp hạng,
          chưa dùng LLM sinh câu trả lời.
        </p>
      </section>
      <footer class="page-footer">
        <span>REPO 05 / AI ENGINEER</span
        ><span>Sentence Transformers + OpenCLIP · FastAPI · Vue 3</span>
      </footer>
    </main>
  </div>
  <AssetDialog
    :open="dialogOpen"
    :kind="kind"
    :asset="selectedAsset"
    :result="selectedResult"
    :busy="!!busy"
    :add="add"
    :remove="remove"
    :error="error"
    @close="
      dialogOpen = false;
      error = '';
    "
    @similar="similar"
  />
</template>
