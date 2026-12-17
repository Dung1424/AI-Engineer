<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  open: boolean;
  busy: boolean;
  serverError: string;
}>();
const emit = defineEmits<{ close: []; upload: [File]; uploadMany: [File[]] }>();
const dialog = ref<HTMLDialogElement>();
const files = ref<File[]>([]);
const preview = ref("");
const error = ref("");

function clearPreview() {
  if (preview.value) URL.revokeObjectURL(preview.value);
  preview.value = "";
}

function chooseList(list?: FileList | File[] | null) {
  files.value = [];
  error.value = "";
  clearPreview();
  if (!list || !list.length) return;
  const arr = Array.from(list).slice(0, 10);
  const valid: File[] = [];
  for (const item of arr) {
    if (!item.size || item.size > 5 * 1024 * 1024) {
      error.value = `Ảnh "${item.name}" vượt giới hạn tối đa 5 MiB hoặc trống.`;
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp"].includes(item.type)) {
      error.value = `Ảnh "${item.name}" cần là JPEG, PNG hoặc WebP tĩnh.`;
      return;
    }
    valid.push(item);
  }
  files.value = valid;
  if (valid[0]) preview.value = URL.createObjectURL(valid[0]);
}

function submitFiles() {
  if (!files.value.length || props.busy) return;
  if (files.value.length === 1) {
    emit("upload", files.value[0]!);
  } else {
    emit("uploadMany", files.value);
  }
}

watch(
  () => props.open,
  async (value) => {
    await nextTick();
    if (value) {
      files.value = [];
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
    <form @submit.prevent="submitFiles">
      <div class="dialog-heading">
        <div>
          <span class="section-label">TIẾP NHẬN NHANH (202 ASYNC QUEUE)</span>
          <h2 id="upload-title">Tải một hoặc nhiều ảnh cùng lúc.</h2>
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
        @drop.prevent="!busy && chooseList($event.dataTransfer?.files)"
        ><img
          v-if="preview"
          :src="preview"
          alt="Ảnh bạn chọn để tải" /><template v-else
          ><span class="upload-icon"><AppIcon name="upload" :size="27" /></span
          ><strong>Chọn 1–10 ảnh hoặc kéo thả vào đây</strong
          ><span>JPEG, PNG, WebP tĩnh · tối đa 5 MiB/ảnh</span></template
        ><input
          type="file"
          multiple
          accept="image/jpeg,image/png,image/webp"
          :disabled="busy"
          aria-label="Chọn ảnh để tải"
          @change="chooseList(($event.target as HTMLInputElement).files)"
      /></label>
      <div v-if="files.length" class="upload-file-info">
        <span>{{
          files.length === 1
            ? files[0]!.name
            : `${files.length} ảnh đã chọn (${files[0]!.name}…)`
        }}</span
        ><small
          >{{
            (
              files.reduce((sum, item) => sum + item.size, 0) / 1024
            ).toFixed(0)
          }}
          KB</small
        >
      </div>
      <p class="upload-help">
        Upload chạy chuẩn hóa JPEG, xóa EXIF và đối chiếu Blocklist dHash tức thì
        (&lt;100 ms), sau đó trả 202 và để worker nền chạy Tầng 1 → 2 → 3 mà
        không làm treo giao diện.
      </p>
      <p v-if="error || serverError" class="inline-error" role="alert">
        {{ error || serverError }}
      </p>
      <div class="dialog-footer">
        <span
          ><AppIcon name="shield" :size="14" />Blocklist dHash bật Blur Guard
          ngay từ giây đầu</span
        ><button
          class="primary-button"
          type="submit"
          :disabled="!files.length || busy"
        >
          <AppIcon :name="busy ? 'clock' : 'spark'" :size="16" />{{
            busy
              ? "Đang gửi hàng đợi…"
              : files.length > 1
                ? `Tải ${files.length} ảnh vào hàng đợi`
                : "Tải ảnh vào hàng đợi"
          }}
        </button>
      </div>
    </form>
  </dialog>
</template>
