<script setup lang="ts">
import { ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  open: boolean;
  busy: boolean;
  error: string;
  upload: (title: string, delimiter: string, files: File[]) => Promise<boolean>;
}>();

const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>(),
  fileInput = ref<HTMLInputElement>(),
  title = ref(""),
  delimiter = ref("auto"),
  files = ref<File[]>([]),
  localError = ref("");

watch(
  () => props.open,
  (value) => {
    if (value) {
      title.value = "";
      delimiter.value = "auto";
      files.value = [];
      localError.value = "";
      if (fileInput.value) fileInput.value.value = "";
      dialog.value?.showModal();
    } else dialog.value?.close();
  },
);

function close() {
  if (props.busy) return;
  if (
    (title.value || files.value.length > 0) &&
    !window.confirm("Bỏ các file đang chọn?")
  )
    return;
  emit("close");
}

function addFiles(list: FileList | null) {
  localError.value = "";
  if (!list || list.length === 0) return;
  const next = [...files.value];
  for (const item of Array.from(list)) {
    if (item.size > 2 * 1024 * 1024) {
      localError.value = `File "${item.name}" vượt giới hạn 2 MiB.`;
      continue;
    }
    if (next.some((existing) => existing.name === item.name && existing.size === item.size)) {
      continue;
    }
    if (next.length >= 5) {
      localError.value = "Chọn tối đa 5 file CSV / Excel mỗi lần tải.";
      break;
    }
    next.push(item);
  }
  files.value = next;
  if (!title.value && next.length === 1) {
    title.value = next[0]!.name.replace(/\.[^.]+$/, "").slice(0, 100);
  }
}

function choose(event: Event) {
  addFiles((event.target as HTMLInputElement).files);
  if (fileInput.value) fileInput.value.value = "";
}

function removeFile(idx: number) {
  files.value.splice(idx, 1);
}

async function save() {
  if (!files.value.length) {
    localError.value = "Chọn ít nhất 1 file CSV hoặc Excel (.xlsx) để tạo báo cáo.";
    return;
  }
  if (await props.upload(title.value, delimiter.value, files.value)) {
    emit("close");
  }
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
        <p class="eyebrow">TẢI 1 HOẶC NHIỀU FILE CSV / EXCEL (.XLSX) · TỰ CHẠY BÁO CÁO</p>
        <h2 id="upload-title">Thêm dữ liệu &amp; tạo báo cáo chuẩn</h2>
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
      <label class="file-drop"
        ><AppIcon name="upload" :size="30" /><strong
          >{{
            files.length
              ? `Đã chọn ${files.length} file (bấm để thêm)`
              : "Chọn 1 hoặc nhiều file CSV / Excel (.xlsx)"
          }}</strong
        ><span
          >Hỗ trợ .xlsx, .csv, .tsv · Tối đa 5 file cùng lúc · Tự chuẩn hóa tiếng Việt NFC · ≤ 2 MiB / file</span
        ><input
          ref="fileInput"
          type="file"
          multiple
          accept=".csv,.tsv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          :disabled="busy"
          @change="choose"
      /></label>

      <ul v-if="files.length" class="selected-file-list">
        <li v-for="(item, idx) in files" :key="item.name + idx">
          <AppIcon name="file" :size="15" />
          <span class="file-name">{{ item.name }}</span>
          <small>{{ (item.size / 1024).toFixed(1) }} KB</small>
          <button
            type="button"
            class="icon-button"
            :disabled="busy"
            aria-label="Gỡ file"
            @click="removeFile(idx)"
          >
            <AppIcon name="close" :size="14" />
          </button>
        </li>
      </ul>

      <div class="upload-opts">
        <label
          >Tên báo cáo (tùy chọn)<input
            v-model="title"
            maxlength="100"
            :disabled="busy"
            placeholder="Để trống sẽ tự lấy theo tên file"
        /></label>
        <label
          >Dấu phân cách<select v-model="delimiter" :disabled="busy">
            <option value="auto">Tự động nhận diện (, ; Tab)</option>
            <option value="comma">Dấu phẩy (,)</option>
            <option value="semicolon">Chấm phẩy (;)</option>
            <option value="tab">Tab</option>
          </select></label
        >
      </div>

      <p class="muted small">
        Có thể tải lẫn <strong>Excel (.xlsx) và CSV</strong> cùng lúc: cùng cột
        sẽ tự gộp nhiều kỳ (Union), có cột khóa chung (như
        <code>customer_id</code>) sẽ tự ghép bảng (Left Join), tự chuẩn hóa
        Unicode NFC rồi chạy phân tích Go &amp; viết Báo cáo điều hành ngay.
      </p>
    </form>
    <footer class="dialog-footer">
      <button class="button" :disabled="busy" @click="close">Hủy</button
      ><button
        class="button primary"
        form="upload-form"
        :disabled="busy || !files.length"
      >
        {{ busy ? "Đang xử lý & tạo báo cáo…" : "Tải lên & tạo báo cáo ngay"
        }}<AppIcon name="right" :size="15" />
      </button>
    </footer>
  </dialog>
</template>
