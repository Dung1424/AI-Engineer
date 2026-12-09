<script setup lang="ts">
import { nextTick, ref, watch, onBeforeUnmount } from "vue";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  open: boolean;
  busy: boolean;
  serverError: string;
}>();
const emit = defineEmits<{ close: []; upload: [File] }>();
const dialog = ref<HTMLDialogElement>(),
  file = ref<File>(),
  preview = ref(""),
  error = ref("");
function clearPreview() {
  if (preview.value) URL.revokeObjectURL(preview.value);
  preview.value = "";
}
function choose(value?: File) {
  file.value = undefined;
  error.value = "";
  clearPreview();
  if (!value) return;
  if (!value.size || value.size > 5 * 1024 * 1024) {
    error.value = "Chọn ảnh có nội dung, tối đa 5 MiB.";
    return;
  }
  if (!["image/jpeg", "image/png", "image/webp"].includes(value.type)) {
    error.value = "Chọn JPEG, PNG hoặc WebP tĩnh.";
    return;
  }
  file.value = value;
  preview.value = URL.createObjectURL(value);
}
watch(
  () => props.open,
  async (value) => {
    await nextTick();
    if (value) {
      file.value = undefined;
      error.value = "";
      clearPreview();
      dialog.value?.showModal();
    } else {
      dialog.value?.close();
      clearPreview();
    }
  },
);
onBeforeUnmount(clearPreview);
</script>
<template>
  <dialog
    ref="dialog"
    class="upload-dialog"
    aria-labelledby="upload-title"
    @cancel.prevent="!busy && emit('close')"
  >
    <form @submit.prevent="file && !busy && emit('upload', file)">
      <div class="dialog-heading">
        <div>
          <span class="section-label">THÊM MỘT GÓC NHÌN MỚI</span>
          <h2 id="upload-title">Ảnh của bạn. Góc nhìn rõ hơn.</h2>
        </div>
        <button
          type="button"
          class="icon-button"
          :disabled="busy"
          aria-label="Đóng cửa sổ tải ảnh"
          @click="emit('close')"
        >
          <AppIcon name="close" />
        </button>
      </div>
      <label
        class="image-drop-zone"
        :class="{ hasImage: preview }"
        @dragover.prevent
        @drop.prevent="!busy && choose($event.dataTransfer?.files[0])"
        ><img
          v-if="preview"
          :src="preview"
          alt="Ảnh bạn chọn để tải" /><template v-else
          ><span class="upload-icon"><AppIcon name="upload" :size="27" /></span
          ><strong>Chọn ảnh hoặc kéo thả vào đây</strong
          ><span>JPEG, PNG, WebP tĩnh · tối đa 5 MiB</span></template
        ><input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          :disabled="busy"
          aria-label="Chọn ảnh để tải"
          @change="choose(($event.target as HTMLInputElement).files?.[0])"
      /></label>
      <div v-if="file" class="upload-file-info">
        <span>{{ file.name }}</span><small
          >{{ (file.size / 1024).toFixed(0) }} KB</small
        >
      </div>
      <p class="upload-help">
        Ảnh được đọc trên máy này, xoay theo hướng EXIF rồi bỏ metadata và chuẩn
        hóa thành JPEG. Ảnh nhiều frame hoặc trên 20 triệu điểm ảnh sẽ bị từ
        chối.
      </p>
      <p v-if="error || serverError" class="inline-error" role="alert">
        {{ error || serverError }}
      </p>
      <div class="dialog-footer">
        <span
          ><AppIcon name="shield" :size="14" />Chưa tự động duyệt sau phân
          tích</span
        ><button class="primary-button" type="submit" :disabled="!file || busy">
          <AppIcon :name="busy ? 'clock' : 'spark'" :size="16" />{{
            busy ? "Đang phân tích…" : "Tải ảnh và phân tích"
          }}
        </button>
      </div>
    </form>
  </dialog>
</template>
