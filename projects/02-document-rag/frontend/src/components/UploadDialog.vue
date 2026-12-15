<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  open: boolean;
  busy: boolean;
  error: string;
  replacing?: boolean;
}>();
defineEmits<{ close: []; upload: [files: File[]] }>();
const dialog = ref<HTMLDialogElement>(),
  input = ref<HTMLInputElement>(),
  files = ref<File[]>([]),
  localError = ref(""),
  dragging = ref(false);
watch(
  () => props.open,
  async (value) => {
    if (value) {
      files.value = [];
      localError.value = "";
      await nextTick();
      dialog.value?.showModal();
    } else dialog.value?.close();
  },
);
function choose(values: FileList | null) {
  if (!values) return;
  const selected = Array.from(values);
  if (props.replacing && selected.length !== 1) {
    localError.value = "Chọn một file để cập nhật phiên bản.";
    return;
  }
  if (selected.length > 5) {
    localError.value = "Mỗi lần chọn tối đa 5 file.";
    return;
  }
  if (selected.some((file) => file.size > 3 * 1024 * 1024)) {
    localError.value = "Mỗi file không vượt 3 MB.";
    return;
  }
  if (
    selected.some(
      (file) =>
        !["md", "txt", "pdf"].includes(
          file.name.split(".").pop()?.toLowerCase() ?? "",
        ),
    )
  ) {
    localError.value = "Chỉ nhận TXT, Markdown và PDF có chữ.";
    return;
  }
  localError.value = "";
  files.value = selected;
}
function dropped(event: DragEvent) {
  dragging.value = false;
  if (!props.busy) choose(event.dataTransfer?.files ?? null);
}
</script>
<template>
  <dialog
    ref="dialog"
    class="upload-dialog"
    @cancel.prevent="!busy && $emit('close')"
  >
    <button
      class="icon-button dialog-close"
      aria-label="Đóng tải tài liệu"
      :disabled="busy"
      @click="$emit('close')"
    >
      <AppIcon name="close" /></button
    ><span class="eyebrow">{{
      replacing ? "CẬP NHẬT PHIÊN BẢN" : "THÊM VÀO KHO TRI THỨC"
    }}</span>
    <h2>Tài liệu của bạn,<br />nguồn cho mọi câu trả lời.</h2>
    <p>
      {{
        replacing
          ? "Phiên bản cũ được giữ để đối chiếu trong lịch sử. Chọn một file có nội dung mới."
          : "Mây đọc nội dung và chia đoạn trong kho riêng của bạn."
      }}
    </p>
    <input
      ref="input"
      type="file"
      accept=".txt,.md,.pdf"
      :multiple="!replacing"
      hidden
      aria-label="Chọn file tài liệu"
      @change="choose(($event.target as HTMLInputElement).files)"
    /><button
      class="drop-zone"
      :class="{ dragging }"
      :disabled="busy"
      @click="input?.click()"
      @dragover.prevent="dragging = true"
      @dragleave="dragging = false"
      @drop.prevent="dropped"
    >
      <span class="upload-icon"><AppIcon name="upload" :size="26" /></span
      ><strong>Kéo thả file vào đây</strong><span>hoặc chọn từ máy của bạn</span
      ><small>TXT, MD, PDF có chữ · tối đa 3 MB/file</small>
    </button>
    <div v-if="files.length" class="selected-files">
      <div v-for="(file, index) in files" :key="index">
        <AppIcon name="file" :size="16" /><span>{{ file.name }}</span
        ><small>{{ Math.ceil(file.size / 1024) }} KB</small>
      </div>
    </div>
    <p v-if="localError || error" class="inline-error" role="alert">
      {{ localError || error }}
    </p>
    <p class="upload-note">
      <AppIcon name="info" :size="14" />PDF scan chưa được OCR. Sau khi thêm
      file, bạn cần cập nhật chỉ mục.
    </p>
    <button
      class="primary-button full"
      :disabled="busy || !files.length || Boolean(localError)"
      @click="$emit('upload', files)"
    >
      <span v-if="busy" class="spinner"></span
      ><AppIcon v-else name="upload" :size="17" />{{
        busy
          ? "Đang đọc và thêm tài liệu…"
          : `Thêm ${files.length || ""} tài liệu`
      }}
    </button>
  </dialog>
</template>
