<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import type { ReviewDraft } from "./types";
import { useImages } from "./composables/useImages";
import AppIcon from "./components/AppIcon.vue";
import ImageGallery from "./components/ImageGallery.vue";
import ImageInspector from "./components/ImageInspector.vue";
import UploadDialog from "./components/UploadDialog.vue";
const store = useImages();
const {
  workspace,
  current,
  draft,
  loading,
  busy,
  error,
  notice,
  conflict,
  dirty,
  canSave,
} = store;
const uploadOpen = ref(false),
  query = ref(""),
  filter = ref("all");
const counts = computed(() => ({
  all: workspace.value?.images.length ?? 0,
  pending:
    workspace.value?.images.filter((image) => image.status === "pending")
      .length ?? 0,
  approved:
    workspace.value?.images.filter((image) => image.status === "approved")
      .length ?? 0,
  rejected:
    workspace.value?.images.filter((image) => image.status === "rejected")
      .length ?? 0,
}));
const images = computed(
  () =>
    workspace.value?.images.filter(
      (image) =>
        (filter.value === "all" || image.status === filter.value) &&
        `${image.name} ${image.category} ${image.top_label ?? ""}`
          .toLocaleLowerCase("vi")
          .includes(query.value.toLocaleLowerCase("vi")),
    ) ?? [],
);
const tabs = [
  { id: "all", title: "Tất cả ảnh", icon: "layers" },
  { id: "pending", title: "Chờ duyệt", icon: "clock" },
  { id: "approved", title: "Đã duyệt", icon: "check" },
  { id: "rejected", title: "Đã từ chối", icon: "close" },
] as const;
function openUpload() {
  error.value = "";
  uploadOpen.value = true;
}
function edit(patch: Partial<ReviewDraft>) {
  Object.assign(draft.value, patch);
}
async function upload(file: File) {
  if (await store.upload(file)) uploadOpen.value = false;
}
watch(
  () => current.value?.id,
  async (id) => {
    if (!id) return;
    await nextTick();
    if (window.matchMedia("(max-width: 1100px)").matches)
      document
        .querySelector(".image-inspector")
        ?.scrollIntoView({ block: "start" });
  },
);
onMounted(store.refresh);
</script>
<template>
  <div class="app-shell">
    <header class="app-header">
      <a class="brand" href="/"
        ><span class="brand-icon"
          ><svg viewBox="0 0 28 28" fill="none">
            <rect
              x="4"
              y="6"
              width="20"
              height="18"
              rx="5"
              stroke="currentColor"
              stroke-width="1.6"
            />
            <circle
              cx="14"
              cy="15"
              r="4.5"
              stroke="currentColor"
              stroke-width="1.6"
            />
            <path
              d="M10 3h8"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            /></svg></span
        ><span>Mây <b>Lens</b><small>HIỂU ẢNH. DUYỆT RÕ RÀNG.</small></span></a
      >
      <div class="header-path">
        <span>Không gian làm việc</span
        ><AppIcon name="right" :size="12" /><strong
          >Phân loại & duyệt ảnh</strong
        >
      </div>
      <div class="header-actions">
        <span class="local-status"><i></i>Xử lý trên máy của bạn</span
        ><a href="/api/docs" target="_blank" rel="noreferrer" class="api-link"
          >API<AppIcon name="external" :size="13" /></a
        ><span class="avatar">D</span>
      </div>
    </header>
    <div class="app-layout">
      <aside class="sidebar">
        <div class="sidebar-label">KHÔNG GIAN ẢNH</div>
        <nav aria-label="Lọc kho ảnh">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            :class="{ active: filter === tab.id }"
            @click="filter = tab.id"
          >
            <AppIcon :name="tab.icon" :size="18" /><span>{{ tab.title }}</span
            ><b>{{ counts[tab.id] }}</b>
          </button>
        </nav>
        <div class="sidebar-divider"></div>
        <div class="sidebar-label">BỘ PHÂN TÍCH</div>
        <div class="engine-status">
          <span
            :class="{ ready: workspace?.classifier.weights_present }"
          ></span>
          <div>
            <strong>Phân loại hình ảnh</strong
            ><small>{{
              workspace?.classifier.weights_present
                ? "Có trọng số local"
                : "Chưa có trọng số"
            }}</small>
          </div>
        </div>
        <div class="engine-status">
          <span :class="{ ready: workspace?.safety_enabled }"></span>
          <div>
            <strong>Nội dung nhạy cảm</strong
            ><small>{{
              workspace?.safety_enabled
                ? "Đã bật cấu hình model"
                : "Cần người kiểm tra"
            }}</small>
          </div>
        </div>
        <div class="sidebar-principle">
          <span><AppIcon name="shield" :size="20" /></span>
          <h3>Nhìn kỹ trước khi duyệt.</h3>
          <p>
            Phân loại ảnh không đồng nghĩa ảnh phù hợp. Luôn xem ảnh và phạm vi
            model.
          </p>
        </div>
        <footer class="sidebar-footer">
          <i></i>LOCAL WORKSPACE<span>REPO 04</span>
        </footer>
      </aside>
      <main class="main-workspace">
        <div class="workspace-title">
          <div>
            <span class="eyebrow"><i></i>IMAGE INTELLIGENCE</span>
            <h1>Mỗi bức ảnh, một góc nhìn rõ hơn<span>.</span></h1>
            <p>
              Khám phá nội dung, kiểm tra chất lượng và đưa ra quyết định có cơ
              sở.
            </p>
          </div>
          <button
            class="primary-button upload-primary"
            :disabled="busy || loading"
            @click="openUpload"
          >
            <AppIcon name="plus" :size="18" />Thêm ảnh mới
          </button>
        </div>
        <div class="overview">
          <div>
            <span class="stat-icon teal"
              ><AppIcon name="layers" :size="21"
            /></span>
            <div>
              <small>Ảnh trong không gian</small
              ><strong
                >{{ counts.all
                }}<span>/ {{ workspace?.max_images ?? 60 }} ảnh</span></strong
              >
            </div>
            <span class="stat-number">01</span>
          </div>
          <div>
            <span class="stat-icon amber"
              ><AppIcon name="clock" :size="21"
            /></span>
            <div>
              <small>Chờ bạn xem lại</small
              ><strong
                >{{ counts.pending }}<span>ảnh chưa có quyết định</span></strong
              >
            </div>
            <span class="stat-number">02</span>
          </div>
          <div>
            <span class="stat-icon green"
              ><AppIcon name="shield" :size="21"
            /></span>
            <div>
              <small>Đã được duyệt</small
              ><strong
                >{{ counts.approved }}<span>quyết định thủ công</span></strong
              >
            </div>
            <span class="stat-number">03</span>
          </div>
        </div>
        <div v-if="error" class="message-banner error" role="alert">
          <AppIcon name="info" :size="18" /><span>{{ error }}</span
          ><button
            v-if="conflict && current"
            class="text-button"
            :disabled="busy || loading"
            @click="store.select(current.id, true)"
          >
            Tải bản mới</button
          ><button
            v-else-if="!workspace"
            class="text-button"
            @click="store.refresh"
          >
            Thử kết nối lại
          </button>
        </div>
        <div v-if="notice" class="message-banner success" role="status">
          <AppIcon name="check" :size="17" />{{ notice }}
        </div>
        <div v-if="busy || loading" class="processing" role="status">
          <span></span
          >{{ busy ? "Đang phân tích hoặc lưu dữ liệu…" : "Đang tải dữ liệu…" }}
        </div>
        <div class="content-layout" :class="{ 'has-selection': current }">
          <section class="gallery-area">
            <div class="gallery-toolbar">
              <div>
                <h2>
                  {{
                    filter === "all"
                      ? "Kho ảnh của bạn"
                      : filter === "pending"
                        ? "Ảnh đang chờ duyệt"
                        : filter === "approved"
                          ? "Ảnh đã duyệt"
                          : "Ảnh đã từ chối"
                  }}
                </h2>
                <span
                  >{{ images.length }} ảnh<span>·</span
                  >{{
                    filter === "all"
                      ? "Tất cả góc nhìn ở cùng một nơi"
                      : "Lọc theo quyết định đã lưu"
                  }}</span
                >
              </div>
              <label class="search-field"
                ><AppIcon name="search" :size="16" /><input
                  v-model="query"
                  placeholder="Tìm tên hoặc nhãn ảnh…"
                  aria-label="Tìm ảnh"
              /></label>
            </div>
            <ImageGallery
              v-if="images.length"
              :images="images"
              :selected-id="current?.id"
              :disabled="busy || loading"
              @select="store.select"
            />
            <div v-else-if="counts.all" class="filtered-empty">
              <AppIcon name="search" :size="28" />
              <h3>Chưa có ảnh phù hợp.</h3>
              <p>Thử đổi từ khóa hoặc bộ lọc để xem lại kho ảnh.</p>
            </div>
            <div v-else class="empty-hero">
              <div class="empty-lens">
                <span></span
                ><svg viewBox="0 0 90 90" fill="none">
                  <rect
                    x="16"
                    y="22"
                    width="58"
                    height="48"
                    rx="13"
                    stroke="currentColor"
                    stroke-width="2"
                  />
                  <circle
                    cx="45"
                    cy="46"
                    r="13"
                    stroke="currentColor"
                    stroke-width="2"
                  />
                  <circle
                    cx="45"
                    cy="46"
                    r="6"
                    fill="currentColor"
                    opacity=".15"
                  />
                  <path
                    d="M34 15h22"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                  /></svg
                ><i><AppIcon name="spark" :size="20" /></i>
              </div>
              <span class="section-label">MỘT KHÔNG GIAN ĐỂ NHÌN KỸ HƠN</span>
              <h2>Từ hình ảnh đến sự thấu hiểu.</h2>
              <p>
                Thêm ảnh đầu tiên, xem model gợi ý và<br
                  class="desktop-break"
                />
                giữ quyết định cuối cùng trong tay bạn.
              </p>
              <button
                class="primary-button"
                :disabled="busy || loading"
                @click="openUpload"
              >
                <AppIcon name="upload" :size="17" />Thêm ảnh đầu tiên<AppIcon
                  name="right"
                  :size="14"
                />
              </button>
              <div class="simple-flow">
                <span>01<b>Phân tích ảnh</b></span
                ><i></i><span>02<b>Xem các tín hiệu</b></span
                ><i></i><span>03<b>Quyết định rõ ràng</b></span>
              </div>
            </div>
            <section class="sample-section">
              <div class="sample-title">
                <div>
                  <span class="eyebrow">THỬ TRƯỚC, HIỂU DẦN</span>
                  <h3>Bắt đầu từ một ảnh mẫu</h3>
                </div>
                <span>ẢNH THẬT & BIẾN THỂ CHẤT LƯỢNG</span>
              </div>
              <div class="sample-grid">
                <button
                  v-for="sample in workspace?.samples ?? []"
                  :key="sample.id"
                  :disabled="busy || loading"
                  @click="store.sample(sample.id)"
                >
                  <span class="sample-photo"
                    ><img
                      :src="`/api/v1/samples/${sample.id}/preview`"
                      :alt="sample.title"
                      loading="lazy" /><span
                      v-if="sample.id === 'dark' || sample.id === 'blurred'"
                      class="sample-variant"
                      >{{
                        sample.id === "dark" ? "THIẾU SÁNG" : "LÀM MỜ"
                      }}</span
                    ><span class="sample-arrow"
                      ><AppIcon name="right" :size="15" /></span></span
                  ><strong>{{ sample.title }}</strong>
                  <p>{{ sample.description }}</p>
                </button>
              </div>
              <p class="sample-attribution">
                Ảnh gốc từ bộ mẫu scikit-learn, giấy phép CC BY 2.0. Hai biến
                thể dùng để học tín hiệu chất lượng; không dùng làm đánh giá độ
                chính xác model.
              </p>
            </section>
          </section>
          <ImageInspector
            v-if="current"
            :key="current.id"
            :image="current"
            :draft="draft"
            :disabled="busy || loading"
            :dirty="dirty"
            :can-save="canSave"
            @edit="edit"
            @close="store.close"
            @save="store.save"
            @reanalyze="store.reanalyze"
            @remove="store.remove"
            @reload="store.select(current.id, true)"
          />
        </div>
        <footer class="workspace-footer">
          <span>Mây Lens<span>·</span>Nhìn rõ hơn, quyết định tốt hơn.</span
          ><span
            >Phân loại, chất lượng và kiểm duyệt là những bước riêng biệt.</span
          >
        </footer>
      </main>
    </div>
    <UploadDialog
      :open="uploadOpen"
      :busy="busy"
      :server-error="error"
      @close="uploadOpen = false"
      @upload="upload"
    />
  </div>
</template>
