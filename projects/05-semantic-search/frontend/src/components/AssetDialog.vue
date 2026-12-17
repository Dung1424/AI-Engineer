<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import { api, imageUrl } from "../services/api";
import type { Asset, Kind, SearchResult } from "../types";
import AppIcon from "./AppIcon.vue";

const props = withDefaults(
  defineProps<{
    open: boolean;
    kind: Kind;
    asset: Asset | null;
    result?: SearchResult;
    busy: boolean;
    canEdit?: boolean;
    add: (action: () => Promise<unknown>) => Promise<boolean>;
    remove: (id: string) => Promise<boolean>;
    error: string;
  }>(),
  { canEdit: true },
);
const emit = defineEmits<{ close: []; similar: [id: string] }>();
const dialog = ref<HTMLDialogElement>();
const title = ref("");
const body = ref("");
const tagsInput = ref("");
const file = ref<File | null>(null);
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
      file.value = null;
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
    (title.value || body.value || file.value) &&
    !window.confirm("Bỏ nội dung đang nhập?")
  )
    return;
  emit("close");
}

function choose(event: Event) {
  const chosen = (event.target as HTMLInputElement).files?.[0];
  clearPreview();
  file.value = null;
  localError.value = "";
  if (!chosen) return;
  if (chosen.size > 5 * 1024 * 1024) {
    localError.value = "Ảnh tối đa 5 MiB.";
    return;
  }
  file.value = chosen;
  preview.value = URL.createObjectURL(chosen);
  if (!title.value)
    title.value = chosen.name.replace(/\.[^.]+$/, "").slice(0, 120);
}

async function save() {
  if (
    !title.value.trim() ||
    (props.kind === "text" ? !body.value.trim() : !file.value)
  ) {
    localError.value = "Điền tiêu đề và nội dung hoặc chọn ảnh trước khi lưu.";
    return;
  }
  localError.value = "";
  const tags = parseTags(tagsInput.value);
  const saved = await props.add(() =>
    props.kind === "text"
      ? api.addText(title.value, body.value, tags)
      : api.upload(title.value, file.value!, tags),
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
          {{ asset ? "NGUỒN ĐỐI CHIẾU" : "THÊM VÀO THƯ VIỆN" }}
        </p>
        <h2 id="dialog-title">
          {{ asset?.title ?? (kind === "text" ? "Văn bản mới" : "Ảnh mới") }}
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
      <div v-if="asset.tags && asset.tags.length" class="card-tags">
        <span v-for="tag in asset.tags" :key="tag">#{{ tag }}</span>
      </div>
      <img
        v-if="asset.kind === 'image'"
        :src="imageUrl(asset.id)"
        :alt="asset.title"
        class="source-image"
      />
      <template v-else>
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
      <label
        >Tiêu đề<input
          v-model="title"
          maxlength="120"
          required
          :disabled="busy"
          placeholder="Tên dễ nhận biết khi mở kết quả"
      /></label>
      <label
        >Thẻ phân loại (Tags — tùy chọn, cách nhau dấu phẩy)<input
          v-model="tagsInput"
          maxlength="160"
          :disabled="busy"
          placeholder="Ví dụ: chính sách, giao hàng"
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
      <label v-else class="file-picker"
        ><AppIcon name="upload" :size="26" /><strong>Chọn một ảnh từ máy</strong
        ><span>JPEG, PNG, WebP tĩnh · tối đa 5 MiB / 20 MP</span
        ><input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          :disabled="busy"
          @change="choose" /><img
          v-if="preview"
          :src="preview"
          alt="Ảnh đã chọn"
      /></label>
    </form>
    <footer class="dialog-footer">
      <template v-if="asset"
        ><button
          v-if="canEdit"
          class="button danger"
          :disabled="busy"
          @click="remove"
        >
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
          {{ busy ? "Đang lưu…" : "Lưu & lập chỉ mục"
          }}<AppIcon name="right" /></button
      ></template>
    </footer>
  </dialog>
</template>
