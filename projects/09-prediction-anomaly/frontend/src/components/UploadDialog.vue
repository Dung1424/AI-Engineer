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
  input = ref<HTMLInputElement>(),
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
      if (input.value) input.value.value = "";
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
  file.value = null;
  localError.value = "";
  const item = (event.target as HTMLInputElement).files?.[0];
  if (!item) return;
  if (item.size > 2 * 1024 * 1024) {
    localError.value = "CSV tối đa 2 MiB.";
    return;
  }
  file.value = item;
  if (!title.value)
    title.value = item.name.replace(/\.[^.]+$/, "").slice(0, 100);
}
async function save() {
  if (!file.value || !title.value.trim()) {
    localError.value = "Nhập tiêu đề và chọn CSV trước.";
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
        <p class="eyebrow">CHUỖI GIỜ CÓ SCHEMA RÕ RÀNG</p>
        <h2 id="upload-title">Thêm dữ liệu huấn luyện</h2>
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
    <p v-if="localError || error" class="alert error" role="alert">
      {{ localError || error }}
    </p>
    <form id="upload-form" @submit.prevent="save">
      <label
        >Tiêu đề<input
          v-model="title"
          maxlength="100"
          :disabled="busy"
          required /></label
      ><label class="file-drop"
        ><AppIcon name="upload" :size="30" /><strong
          >Chọn CSV UTF-8, dấu phẩy</strong
        ><span>120–1.000 giờ liên tục · tối đa 2 MiB</span
        ><input
          ref="input"
          type="file"
          accept=".csv,text/csv"
          :disabled="busy"
          @change="choose"
      /></label>
      <p class="hint">
        Cần observed_at có timezone, 7 đặc trưng và next_hour_tickets. incident
        là cột tùy chọn chỉ để đối chiếu. Tải file mẫu trong tài liệu để giữ
        đúng schema; không nhận file model hoặc pickle.
      </p>
    </form>
    <footer class="dialog-footer">
      <button class="button" :disabled="busy" @click="close">Hủy</button
      ><button class="button primary" form="upload-form" :disabled="busy">
        {{ busy ? "Đang kiểm tra…" : "Kiểm tra và lưu"
        }}<AppIcon name="right" :size="15" />
      </button>
    </footer>
  </dialog>
</template>
