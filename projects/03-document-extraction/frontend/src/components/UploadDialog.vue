<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import type { UploadKind } from "../types";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  open: boolean;
  busy: boolean;
  ocrEnabled: boolean;
  serverError?: string;
}>();
const emit = defineEmits<{ close: []; upload: [File, UploadKind] }>();
const dialog = ref<HTMLDialogElement>(),
  file = ref<File>(),
  kind = ref<UploadKind>("auto"),
  error = ref("");

watch(
  () => props.open,
  async (value) => {
    await nextTick();
    if (value) {
      file.value = undefined;
      error.value = "";
      dialog.value?.showModal();
    } else dialog.value?.close();
  },
);

function choose(value?: File) {
  error.value = "";
  file.value = undefined;
  if (!value) return;
  if (value.size > 4 * 1024 * 1024 || !value.size) {
    error.value = "Chọn file có nội dung, tối đa 4 MiB.";
    return;
  }
  if (!/\.(pdf|docx|txt|md|png|jpe?g)$/i.test(value.name)) {
    error.value = "Nhận PDF, DOCX, TXT, MD, PNG hoặc JPEG.";
    return;
  }
  file.value = value;
}

function submit() {
  if (file.value && !props.busy) emit("upload", file.value, kind.value);
}
</script>
<template>
  <dialog
    ref="dialog"
    class="upload-dialog"
    aria-labelledby="upload-heading"
    @cancel.prevent="!busy && emit('close')"
  >
    <form @submit.prevent="submit">
      <div class="dialog-heading">
        <div>
          <span class="eyebrow">THÊM VÀO KHÔNG GIAN CỦA BẠN</span>
          <h2 id="upload-heading">Một tài liệu, nhiều điều rõ hơn.</h2>
        </div>
        <button
          type="button"
          class="icon-button"
          aria-label="Đóng cửa sổ tải tài liệu"
          :disabled="busy"
          @click="emit('close')"
        >
          <AppIcon name="close" />
        </button>
      </div>
      <label class="input-label" for="document-kind">Loại tài liệu</label>
      <select id="document-kind" v-model="kind" :disabled="busy">
        <option value="auto">Tự nhận diện (Hóa đơn / Hợp đồng)</option>
        <option value="invoice">Hóa đơn</option>
        <option value="contract">Hợp đồng</option>
      </select>
      <label
        class="drop-zone"
        @dragover.prevent
        @drop.prevent="!busy && choose($event.dataTransfer?.files[0])"
        ><span class="upload-circle"><AppIcon name="upload" :size="25" /></span
        ><strong>{{ file?.name ?? "Chọn file hoặc kéo thả vào đây" }}</strong
        ><span>PDF · DOCX · TXT · MD · PNG · JPEG · tối đa 4 MiB</span
        ><input
          type="file"
          :disabled="busy"
          accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg"
          aria-label="Chọn tài liệu"
          @change="choose(($event.target as HTMLInputElement).files?.[0])"
      /></label>
      <p class="upload-help">
        PDF tối đa 10 trang; DOCX đọc cả đoạn văn và bảng.
        {{
          ocrEnabled
            ? "PaddleOCR đã bật; lần đọc ảnh có thể lâu hơn."
            : "OCR chưa bật: dùng PDF có chữ, DOCX hoặc TXT/MD để bắt đầu."
        }}
      </p>
      <p v-if="error || serverError" class="form-error" role="alert">
        {{ error || serverError }}
      </p>
      <div class="dialog-footer">
        <span>File được xử lý và lưu trong kho của bạn.</span
        ><button class="primary-button" :disabled="!file || busy" type="submit">
          <AppIcon :name="busy ? 'clock' : 'spark'" :size="16" />{{
            busy ? "Đang đọc tài liệu…" : "Đọc và trích xuất"
          }}
        </button>
      </div>
    </form>
  </dialog>
</template>
