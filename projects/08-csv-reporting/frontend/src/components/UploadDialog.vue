<script setup lang="ts">
import { ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  open: boolean;
  busy: boolean;
  error: string;
  upload: (title: string, delimiter: string, file: File) => Promise<boolean>;
}>();
const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>(),
  fileInput = ref<HTMLInputElement>(),
  title = ref(""),
  delimiter = ref("comma"),
  file = ref<File | null>(null),
  localError = ref("");
watch(
  () => props.open,
  (value) => {
    if (value) {
      title.value = "";
      delimiter.value = "comma";
      file.value = null;
      localError.value = "";
      if (fileInput.value) fileInput.value.value = "";
      dialog.value?.showModal();
    } else dialog.value?.close();
  },
);
function close() {
  if (props.busy) return;
  if (
    (title.value || file.value) &&
    !window.confirm("Bỏ thông tin tải CSV đang nhập?")
  )
    return;
  emit("close");
}
function choose(event: Event) {
  file.value = null;
  localError.value = "";
  const value = (event.target as HTMLInputElement).files?.[0];
  if (!value) return;
  if (value.size > 2 * 1024 * 1024) {
    localError.value = "CSV tối đa 2 MiB.";
    return;
  }
  file.value = value;
  if (!title.value)
    title.value = value.name.replace(/\.[^.]+$/, "").slice(0, 100);
}
async function save() {
  if (!file.value || !title.value.trim()) {
    localError.value = "Nhập tiêu đề và chọn CSV trước.";
    return;
  }
  if (await props.upload(title.value, delimiter.value, file.value))
    emit("close");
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
        <p class="eyebrow">ĐƯA DỮ LIỆU VÀO KHÔNG GIAN</p>
        <h2 id="upload-title">Thêm một bảng CSV</h2>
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
          required
          :disabled="busy"
          placeholder="Ví dụ: Doanh số tháng 11" /></label
      ><label
        >Dấu phân cách<select v-model="delimiter" :disabled="busy">
          <option value="comma">Dấu phẩy (,)</option>
          <option value="semicolon">Chấm phẩy (;)</option>
          <option value="tab">Tab</option>
        </select></label
      ><label class="file-drop"
        ><AppIcon name="upload" :size="30" /><strong
          >Chọn file CSV từ máy</strong
        ><span>UTF-8 · Có hàng tiêu đề · Tối đa 2 MiB / 5.000 dòng</span
        ><input
          ref="fileInput"
          type="file"
          accept=".csv,.tsv,text/csv"
          :disabled="busy"
          @change="choose"
      /></label>
      <p class="muted small">
        Số thập phân dùng dấu chấm, không có dấu hàng nghìn. Không tự đổi
        “1,200” thành một số để tránh đoán sai.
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
