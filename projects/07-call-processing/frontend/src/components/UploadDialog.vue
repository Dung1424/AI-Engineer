<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
import { formatTime } from "../services/api";

const props = defineProps<{
  open: boolean;
  busy: boolean;
  error: string;
  upload: (
    title: string,
    file: File,
    agentName?: string,
    language?: "vi" | "en" | "auto",
  ) => Promise<boolean>;
}>();

const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>(),
  mode = ref<"file" | "mic">("file"),
  title = ref(""),
  agentName = ref(""),
  language = ref<"vi" | "en" | "auto">("vi"),
  file = ref<File | null>(null),
  localError = ref("");

// Browser MediaRecorder state
const recording = ref(false),
  recordSeconds = ref(0),
  previewUrl = ref("");
let recorder: MediaRecorder | null = null;
let stream: MediaStream | null = null;
let chunks: BlobPart[] = [];
let recordTimer: ReturnType<typeof setInterval> | undefined;

function cleanupRecorder() {
  if (recordTimer) clearInterval(recordTimer);
  recordTimer = undefined;
  if (recorder && recorder.state !== "inactive") {
    try {
      recorder.stop();
    } catch {
      // ignore
    }
  }
  recorder = null;
  if (stream) {
    stream.getTracks().forEach((t) => t.stop());
    stream = null;
  }
  recording.value = false;
}

function revokePreview() {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value);
    previewUrl.value = "";
  }
}

watch(
  () => props.open,
  (value) => {
    if (value) {
      mode.value = "file";
      title.value = "";
      agentName.value = "";
      language.value = "vi";
      file.value = null;
      localError.value = "";
      recordSeconds.value = 0;
      revokePreview();
      dialog.value?.showModal();
    } else {
      cleanupRecorder();
      revokePreview();
      dialog.value?.close();
    }
  },
);

onBeforeUnmount(() => {
  cleanupRecorder();
  revokePreview();
});

function close() {
  if (props.busy) return;
  if (
    (title.value || file.value || recording.value) &&
    !window.confirm("Bỏ thông tin tải lên / bản ghi âm đang nhập?")
  )
    return;
  cleanupRecorder();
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

async function startMic() {
  localError.value = "";
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    localError.value = "Trình duyệt hiện tại không hỗ trợ ghi âm micro trực tiếp.";
    return;
  }
  try {
    revokePreview();
    file.value = null;
    chunks = [];
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mime =
      [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/mp4",
        "audio/ogg;codecs=opus",
      ].find((m) => MediaRecorder.isTypeSupported(m)) || "";
    recorder = mime
      ? new MediaRecorder(stream, { mimeType: mime })
      : new MediaRecorder(stream);
    recorder.ondataavailable = (ev) => {
      if (ev.data.size > 0) chunks.push(ev.data);
    };
    recorder.onstop = () => {
      const actualMime = recorder?.mimeType || mime || "audio/webm";
      const ext = actualMime.includes("mp4")
        ? "m4a"
        : actualMime.includes("ogg")
          ? "ogg"
          : "webm";
      const blob = new Blob(chunks, { type: actualMime });
      const recordedFile = new File(
        [blob],
        `ghi-am-${Date.now()}.${ext}`,
        { type: blob.type || actualMime },
      );
      file.value = recordedFile;
      previewUrl.value = URL.createObjectURL(blob);
      if (!title.value.trim()) {
        title.value = `Cuộc gọi ghi âm ${new Date().toLocaleTimeString("vi-VN")}`;
      }
      if (stream) {
        stream.getTracks().forEach((t) => t.stop());
        stream = null;
      }
    };
    recorder.start(250);
    recording.value = true;
    recordSeconds.value = 0;
    recordTimer = setInterval(() => {
      recordSeconds.value += 1;
      if (recordSeconds.value >= 120) {
        stopMic();
      }
    }, 1000);
  } catch {
    localError.value =
      "Không mở được micro. Hãy cấp quyền micro cho trình duyệt hoặc tải file audio lên.";
    cleanupRecorder();
  }
}

function stopMic() {
  if (recordTimer) clearInterval(recordTimer);
  recordTimer = undefined;
  if (recorder && recorder.state !== "inactive") {
    recorder.stop();
  }
  recording.value = false;
}

async function save() {
  if (recording.value) {
    localError.value = "Dừng ghi âm trước khi lưu bản ghi.";
    return;
  }
  if (!file.value || !title.value.trim()) {
    localError.value = "Nhập tiêu đề và chọn hoặc ghi âm trước khi lưu.";
    return;
  }
  if (await props.upload(title.value, file.value, agentName.value, language.value)) {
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
        <p class="eyebrow">THÊM CUỘC GỌI MỚI</p>
        <h2 id="upload-title">Tải file hoặc ghi âm trực tiếp</h2>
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

    <div class="subtab-bar" role="tablist">
      <button
        type="button"
        :class="{ active: mode === 'file' }"
        :disabled="busy || recording"
        @click="mode = 'file'"
      >
        Tải file audio
      </button>
      <button
        type="button"
        :class="{ active: mode === 'mic' }"
        :disabled="busy"
        @click="mode = 'mic'"
      >
        Ghi âm bằng Micro
      </button>
    </div>

    <div v-if="error || localError" class="alert error" role="alert">
      {{ localError || error }}
    </div>

    <form id="upload-form" @submit.prevent="save">
      <label>
        Tiêu đề cuộc gọi
        <input
          v-model="title"
          maxlength="120"
          required
          :disabled="busy"
          placeholder="Ví dụ: Khách khiếu nại giao trễ đơn #8821"
        />
      </label>

      <label>
        Nhân viên tiếp nhận (tùy chọn)
        <input
          v-model="agentName"
          maxlength="80"
          :disabled="busy"
          placeholder="Ví dụ: Nguyễn Thị Lan"
        />
      </label>

      <label>
        Ngôn ngữ cuộc gọi
        <select v-model="language" :disabled="busy">
          <option value="vi">Tiếng Việt</option>
          <option value="en">Tiếng Anh</option>
          <option value="auto">Tự nhận diện</option>
        </select>
      </label>

      <label v-if="mode === 'file'" class="file-drop">
        <AppIcon name="audio" :size="30" />
        <strong>{{ file ? file.name : "Chọn bản ghi âm từ máy" }}</strong>
        <span>WAV, MP3, M4A, FLAC, OGG, AAC, WebM audio</span>
        <input
          type="file"
          accept="audio/*,.webm"
          :disabled="busy"
          @change="choose"
        />
        <small>Tối đa 15 MiB / 3 phút · tự chuẩn hóa mono 16 kHz</small>
      </label>

      <div v-else class="mic-recorder">
        <div class="mic-status">
          <span class="rec-dot" :class="{ active: recording }" />
          <strong>{{
            recording
              ? `Đang ghi âm… ${formatTime(recordSeconds)} / 02:00`
              : file
                ? `Đã ghi xong (${formatTime(recordSeconds)})`
                : "Sẵn sàng ghi âm bằng Micro"
          }}</strong>
        </div>
        <div class="mic-actions">
          <button
            v-if="!recording"
            type="button"
            class="button primary"
            :disabled="busy"
            @click="startMic"
          >
            <AppIcon name="audio" :size="16" />{{
              file ? "Ghi lại" : "Bắt đầu ghi âm"
            }}
          </button>
          <button
            v-else
            type="button"
            class="button danger-btn"
            @click="stopMic"
          >
            Dừng ghi âm
          </button>
        </div>
        <audio
          v-if="previewUrl && !recording"
          :src="previewUrl"
          controls
          class="mic-preview"
        />
      </div>

      <p class="privacy-note">
        <AppIcon name="shield" :size="15" />Âm thanh được chuẩn hóa mono 16 kHz, sau đó hệ thống tự chép lời bằng Cloudflare Whisper v3 và chấm điểm QA, cảm xúc ngay khi lưu.
      </p>
    </form>

    <footer class="dialog-footer">
      <button class="button" :disabled="busy" @click="close">Hủy</button>
      <button
        class="button primary"
        form="upload-form"
        type="submit"
        :disabled="busy || recording"
      >
        {{ busy ? "Đang xử lý âm thanh…" : "Tải lên & tự phân tích" }}
        <AppIcon name="right" :size="15" />
      </button>
    </footer>
  </dialog>
</template>
