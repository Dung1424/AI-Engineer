<script setup lang="ts">
import { ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  open: boolean;
  busy: boolean;
  error: string;
  upload: (title: string, file: File) => Promise<boolean>;
}>();
const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>(),
  title = ref(""),
  file = ref<File | null>(null),
  localError = ref("");
watch(
  () => props.open,
  (value) => {
    if (value) {
      title.value = "";
      file.value = null;
      localError.value = "";
      dialog.value?.showModal();
    } else dialog.value?.close();
  },
);
function close() {
  if (props.busy) return;
  if (
    (title.value || file.value) &&
    !window.confirm("Bỏ thông tin tải lên đang nhập?")
  )
    return;
  emit("close");
}
function choose(event: Event) {
  const item = (event.target as HTMLInputElement).files?.[0];
  file.value = null;
  localError.value = "";
  if (!item) return;
  if (item.size > 15 * 1024 * 1024) {
    localError.value = "Bản ghi tối đa 15 MiB.";
    return;
  }
  file.value = item;
  if (!title.value)
    title.value = item.name.replace(/\.[^.]+$/, "").slice(0, 120);
}
async function save() {
  if (!file.value || !title.value.trim()) {
    localError.value = "Nhập tiêu đề và chọn bản ghi âm trước khi lưu.";
    return;
  }
  if (await props.upload(title.value, file.value)) emit("close");
}
</script>
<template>
  <dialog
    ref="dialog"
    class="upload-dialog"
    aria-labelledby="upload-title"
    @cancel.prevent="close"
  >
    <header class="panel-heading">
      <div>
        <p class="eyebrow">THÊM BẢN GHI CỦA BẠN</p>
        <h2 id="upload-title">Từ âm thanh đến ghi chú</h2>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng tải lên"
        :disabled="busy"
        @click="close"
      >
        <AppIcon name="close" />
      </button>
    </header>
    <div v-if="error || localError" class="alert error" role="alert">
      {{ localError || error }}
    </div>
    <form id="upload-form" @submit.prevent="save">
      <label
        >Tiêu đề<input
          v-model="title"
          maxlength="120"
          required
          :disabled="busy"
          placeholder="Ví dụ: Hỏi tình trạng giao hàng" /></label
      ><label class="file-drop"
        ><AppIcon name="audio" :size="34" /><strong
          >Chọn bản ghi âm từ máy</strong
        ><span>WAV, MP3, M4A, FLAC, OGG, AAC, WebM audio</span
        ><input
          type="file"
          accept="audio/*,.webm"
          :disabled="busy"
          @change="choose"
        /><small
          >Tối đa 15 MiB / 3 phút · một track mono hoặc stereo</small
        ></label
      >
      <p class="privacy-note">
        <AppIcon name="shield" :size="16" />Audio được chuẩn hóa và lưu trên
        máy. Chép lời dùng Whisper local; Ollama chỉ được cấu hình qua loopback.
      </p>
    </form>
    <footer class="dialog-footer">
      <button class="button" :disabled="busy" @click="close">Hủy</button
      ><button
        class="button primary"
        form="upload-form"
        type="submit"
        :disabled="busy"
      >
        {{ busy ? "Đang xử lý âm thanh…" : "Lưu bản ghi"
        }}<AppIcon name="right" :size="16" />
      </button>
    </footer>
  </dialog>
</template>
