<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import { api, imageUrl } from "../services/api";
import type { Asset, Kind, SearchResult } from "../types";
import AppIcon from "./AppIcon.vue";

const CATEGORY_OPTIONS = [
  "",
  "thời trang",
  "công nghệ",
  "ẩm thực",
  "thú cưng",
  "thiên nhiên",
  "kiến trúc",
  "chân dung",
  "nội thất",
  "tài liệu",
  "khác",
];

const props = defineProps<{
  open: boolean;
  kind: Kind;
  asset: Asset | null;
  result?: SearchResult;
  busy: boolean;
  add: (action: () => Promise<unknown>) => Promise<boolean>;
  remove: (id: string) => Promise<boolean>;
  error: string;
}>();
const emit = defineEmits<{ close: []; similar: [id: string] }>();
const dialog = ref<HTMLDialogElement>();
const title = ref("");
const body = ref("");
const tagsInput = ref("");
const category = ref("");
const autoEnrich = ref(false);
const files = ref<File[]>([]);
const preview = ref("");
const localError = ref("");

function clearPreview() {
  if (preview.value) URL.revokeObjectURL(preview.value);
  preview.value = "";
}

function parseTags(raw: string): string[] {
  return raw
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean)
    .slice(0, 10);
}

watch(
  () => props.open,
  (value) => {
    if (value) {
      title.value = "";
      body.value = "";
      tagsInput.value = "";
      category.value = "";
      autoEnrich.value = false;
      files.value = [];
      localError.value = "";
      clearPreview();
      dialog.value?.showModal();
    } else {
      dialog.value?.close();
    }
  },
);
onBeforeUnmount(clearPreview);

function close() {
  if (props.busy) return;
  if (
    !props.asset &&
    (title.value || body.value || files.value.length > 0) &&
    !window.confirm("Bỏ nội dung đang nhập?")
  )
    return;
  emit("close");
}

function choose(event: Event) {
  const chosenList = Array.from(
    (event.target as HTMLInputElement).files ?? [],
  );
  clearPreview();
  files.value = [];
  localError.value = "";
  if (!chosenList.length) return;
  if (chosenList.length > 20) {
    localError.value = "Mỗi lượt nạp hàng loạt tối đa 20 ảnh.";
    return;
  }
  const oversized = chosenList.find((f) => f.size > 5 * 1024 * 1024);
  if (oversized) {
    localError.value = `Ảnh "${oversized.name}" vượt quá giới hạn 5 MiB.`;
    return;
  }
  files.value = chosenList;
  preview.value = URL.createObjectURL(chosenList[0]);
  if (!title.value && chosenList.length === 1) {
    title.value = chosenList[0].name.replace(/\.[^.]+$/, "").slice(0, 120);
  }
}

async function save() {
  if (props.kind === "text") {
    if (!title.value.trim() || !body.value.trim()) {
      localError.value = "Điền tiêu đề và nội dung trước khi lưu.";
      return;
    }
    localError.value = "";
    const tags = parseTags(tagsInput.value);
    const saved = await props.add(() =>
      api.addText(title.value, body.value, tags),
    );
    if (saved) emit("close");
    return;
  }

  if (!files.value.length) {
    localError.value = "Chọn ít nhất 1 ảnh trước khi lưu.";
    return;
  }
  if (files.value.length === 1 && !title.value.trim()) {
    localError.value = "Điền tiêu đề cho ảnh trước khi lưu.";
    return;
  }
  localError.value = "";
  const tags = parseTags(tagsInput.value);
  const saved = await props.add(() =>
    files.value.length > 1
      ? api.uploadBatch(files.value, tags, category.value, autoEnrich.value)
      : api.upload(
          title.value,
          files.value[0],
          tags,
          category.value,
          autoEnrich.value,
        ),
  );
  if (saved) emit("close");
}

async function remove() {
  if (!props.asset || !window.confirm("Xóa tài nguyên và vector của nó?"))
    return;
  if (await props.remove(props.asset.id)) emit("close");
}
</script>

<template>
  <dialog
    ref="dialog"
    class="asset-dialog"
    aria-labelledby="dialog-title"
    @cancel.prevent="close"
  >
    <header class="dialog-header">
      <div>
        <p class="eyebrow">
          {{ asset ? "NGUỒN ĐỐI CHIẾU & DỮ LIỆU OFFLINE" : "THÊM VÀO THƯ VIỆN" }}
        </p>
        <h2 id="dialog-title">
          {{ asset?.title ?? (kind === "text" ? "Văn bản mới" : "Nạp ảnh mới") }}
        </h2>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng"
        :disabled="busy"
        @click="close"
      >
        <AppIcon name="close" />
      </button>
    </header>
    <div v-if="localError || error" class="alert error" role="alert">
      {{ localError || error }}
    </div>
    <div v-if="asset" class="source-content">
      <div class="source-badges">
        <span v-if="asset.category" class="cat-chip">{{ asset.category }}</span>
        <span v-for="tag in asset.tags" :key="tag" class="source-tag"
          >#{{ tag }}</span
        >
      </div>
      <img
        v-if="asset.kind === 'image'"
        :src="imageUrl(asset.id)"
        :alt="asset.title"
        class="source-image"
      />
      <div
        v-if="asset.kind === 'image' && asset.visual_meta"
        class="offline-meta-box"
      >
        <p class="eyebrow">TÍN HIỆU OFFLINE ĐÃ CHUẨN BỊ SẴN</p>
        <p v-if="asset.visual_meta.caption_vi" class="meta-caption">
          <strong>Mô tả:</strong> {{ asset.visual_meta.caption_vi }}
        </p>
        <p v-if="asset.visual_meta.ocr_text" class="meta-ocr">
          <strong>Chữ trong ảnh (OCR):</strong> {{ asset.visual_meta.ocr_text }}
        </p>
        <div
          v-if="asset.visual_meta.palette && asset.visual_meta.palette.length"
          class="meta-row"
        >
          <span><strong>Bảng màu:</strong></span>
          <span
            v-for="hex in asset.visual_meta.palette"
            :key="hex"
            class="swatch-dot"
            :style="{ backgroundColor: hex }"
            :title="hex"
          />
          <span class="muted small">{{
            (asset.visual_meta.color_names || []).join(", ")
          }}</span>
        </div>
        <div class="meta-row muted small">
          <span v-if="asset.visual_meta.regions?.length"
            >Đã lập chỉ mục
            <strong>{{ asset.visual_meta.regions.length }} vùng</strong> (Multi-Region
            CLIP)</span
          >
          <span v-if="asset.visual_meta.dhash"
            >· dHash <code>{{ asset.visual_meta.dhash }}</code></span
          >
        </div>
      </div>
      <template v-else-if="asset.kind === 'text'">
        <div v-if="result?.snippet" class="matched-chunk">
          <p class="eyebrow">
            ĐOẠN KHỚP NHẤT · ĐIỂM {{ (result.score * 100).toFixed(0) }}%
          </p>
          <blockquote>{{ result.snippet }}</blockquote>
        </div>
        <h3>Toàn bộ văn bản</h3>
        <p class="source-body">{{ asset.body }}</p>
      </template>
      <p class="muted small">
        Thêm lúc {{ new Date(asset.created_at).toLocaleString("vi-VN") }}
      </p>
    </div>

    <form v-else id="asset-form" class="asset-form" @submit.prevent="save">
      <label v-if="kind === 'text' || files.length <= 1"
        >Tiêu đề<input
          v-model="title"
          maxlength="120"
          :required="kind === 'text' || files.length <= 1"
          :disabled="busy"
          placeholder="Tên dễ nhận biết khi mở kết quả"
      /></label>
      <label v-if="kind === 'image'"
        >Danh mục (tùy chọn)
        <select v-model="category" :disabled="busy">
          <option v-for="cat in CATEGORY_OPTIONS" :key="cat" :value="cat">
            {{ cat || "— Tự nhận diện hoặc để trống —" }}
          </option>
        </select>
      </label>
      <label
        >Thẻ phân loại (Tags — tùy chọn, cách nhau dấu phẩy)<input
          v-model="tagsInput"
          maxlength="160"
          :disabled="busy"
          placeholder="Ví dụ: giày thể thao, màu đỏ"
      /></label>
      <label v-if="kind === 'text'"
        >Nội dung<textarea
          v-model="body"
          rows="8"
          maxlength="4000"
          required
          :disabled="busy"
          placeholder="Dán một ghi chú, hướng dẫn hoặc chính sách…"
        /><span class="field-hint"
          >{{ body.length }}/4.000 ký tự · Tự động lập chỉ mục ngay khi lưu.</span
        ></label
      >
      <template v-else>
        <label class="file-picker"
          ><AppIcon name="upload" :size="26" /><strong
            >{{
              files.length > 1
                ? `Đã chọn ${files.length} ảnh (Nạp hàng loạt)`
                : "Chọn 1 ảnh hoặc nhiều ảnh cùng lúc (tối đa 20 ảnh)"
            }}</strong
          ><span>JPEG, PNG, WebP · Tự trích màu, dHash & Multi-Region CLIP</span
          ><input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            multiple
            :disabled="busy"
            @change="choose" /><img
            v-if="preview"
            :src="preview"
            alt="Ảnh đã chọn"
        /></label>
        <label class="checkbox-row">
          <input v-model="autoEnrich" type="checkbox" :disabled="busy" />
          <span
            >Tự phân tích AI Vision khi nạp (sinh mô tả tiếng Việt, đọc chữ OCR
            & tự gắn thẻ)</span
          >
        </label>
      </template>
    </form>

    <footer class="dialog-footer">
      <template v-if="asset"
        ><button class="button danger" :disabled="busy" @click="remove">
          <AppIcon name="trash" />Xóa</button
        ><button
          v-if="asset.kind === 'image'"
          class="button primary"
          :disabled="busy"
          @click="emit('similar', asset.id)"
        >
          <AppIcon name="search" />Tìm ảnh tương tự</button
        ><button v-else class="button" :disabled="busy" @click="close">
          Đóng
        </button></template
      >
      <template v-else
        ><button class="button" :disabled="busy" @click="close">Hủy</button
        ><button
          class="button primary"
          type="submit"
          form="asset-form"
          :disabled="busy"
        >
          {{
            busy
              ? "Đang lập chỉ mục…"
              : files.length > 1
                ? `Nạp ${files.length} ảnh & lập chỉ mục`
                : "Lưu & lập chỉ mục"
          }}<AppIcon name="right" /></button
      ></template>
    </footer>
  </dialog>
</template>
