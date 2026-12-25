<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import AppIcon from "../AppIcon.vue";
import CodeEditor from "./CodeEditor.vue";
import {
  RunnerApiError,
  trackRun,
  activeRun,
  cancelRun,
  getRun,
  getRunnerInfo,
  languageOf,
  runCode,
  type RunRequest,
  type RunResult,
  type RunnerInfo,
} from "../../services/runner";
const props = withDefaults(
  defineProps<{
    path: string;
    source: string;
    language?: string;
    snippetId?: number;
    compact?: boolean;
  }>(),
  { language: "python", compact: false },
);
const code = ref(""),
  stdin = ref(""),
  argumentsText = ref(""),
  timeout = ref(30),
  storageMessage = ref(""),
  error = ref(""),
  info = ref<RunnerInfo | null>(null),
  running = ref(false),
  pending = ref<RunRequest | null>(null),
  result = ref<RunResult | null>(null),
  submittedCode = ref(""),
  showInput = ref(false),
  preview = ref(""),
  savedAt = ref("");
const language = computed(() => languageOf(props.language));
const draftKey = computed(
  () =>
    props.path +
    (props.snippetId === undefined ? "" : `#snippet-${props.snippetId}`),
);
const storageKey = computed(() => "ai-path-code-v1:" + draftKey.value);
const isSnippet = computed(() => props.snippetId !== undefined);
const checkable = computed(
  () =>
    !isSnippet.value &&
    props.path.split("/").length === 3 &&
    /\/(?:[a-z_]*exercises)\.py$/.test(props.path) &&
    /^0[1-6]-/.test(props.path),
);
const localPreview = computed(() =>
  ["html", "css", "json"].includes(language.value),
);
const runnable = computed(() => language.value !== "text");
const changedAfterRun = computed(
  () => !!result.value && submittedCode.value !== code.value,
);
const title = computed(() =>
  language.value === "text"
    ? "Soạn và tải bản của bạn"
    : localPreview.value
      ? "Viết và xem kết quả"
      : "Viết, chạy và hiểu kết quả",
);
let disposed = false,
  sequence = 0,
  saveTimer: ReturnType<typeof setTimeout> | undefined;
let currentStorageKey = "";
function saveDraft() {
  if (!currentStorageKey) return;
  try {
    localStorage.setItem(
      currentStorageKey,
      JSON.stringify({
        code: code.value,
        stdin: stdin.value,
        arguments: argumentsText.value,
        source: props.source,
        savedAt: new Date().toISOString(),
      }),
    );
    savedAt.value = new Date().toLocaleTimeString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
    });
    storageMessage.value = "";
  } catch {
    storageMessage.value =
      "Trình duyệt chưa lưu được bản nháp. Dùng nút tải bài làm để giữ bản sao.";
  }
}
watch([code, stdin, argumentsText], () => {
  if (saveTimer) clearTimeout(saveTimer);
  saveTimer = setTimeout(saveDraft, 350);
});
watch(
  draftKey,
  () => {
    if (currentStorageKey) {
      if (saveTimer) clearTimeout(saveTimer);
      saveDraft();
    }
    sequence++;
    result.value = null;
    preview.value = "";
    error.value = "";
    pending.value = null;
    running.value = false;
    currentStorageKey = storageKey.value;
    code.value = props.source;
    stdin.value = "";
    argumentsText.value = "";
    storageMessage.value = "";
    savedAt.value = "";
    try {
      const raw = localStorage.getItem(currentStorageKey);
      if (raw) {
        const draft = JSON.parse(raw);
        if (typeof draft.code === "string" && draft.code.length <= 128_000) {
          code.value = draft.code;
          stdin.value =
            typeof draft.stdin === "string" ? draft.stdin.slice(0, 16_000) : "";
          argumentsText.value =
            typeof draft.arguments === "string"
              ? draft.arguments.slice(0, 512)
              : "";
          savedAt.value = "Đã khôi phục";
          if (draft.source !== props.source)
            storageMessage.value =
              "Mẫu gốc đã cập nhật. Bản nháp của bạn vẫn được giữ; có thể lấy lại code gốc để đối chiếu.";
        }
      }
    } catch {
      storageMessage.value =
        "Chưa khôi phục được bản nháp. Code mẫu vẫn có thể dùng.";
    }
  },
  { immediate: true },
);
function original() {
  if (
    code.value !== props.source &&
    !window.confirm(
      "Thay nội dung đang viết bằng code gốc? Bạn có thể tải bài làm trước để giữ bản sao.",
    )
  )
    return;
  code.value = props.source;
  preview.value = "";
  saveDraft();
}
function download() {
  const blob = new Blob([code.value], { type: "text/plain;charset=utf-8" }),
    url = URL.createObjectURL(blob),
    link = document.createElement("a");
  link.href = url;
  link.download = isSnippet.value
    ? `practice.${language.value === "python" ? "py" : language.value === "javascript" ? "js" : language.value === "typescript" ? "ts" : language.value}`
    : props.path.split("/").pop()!;
  link.click();
  URL.revokeObjectURL(url);
}
async function poll(id: string, token: number) {
  try {
    while (!disposed && token === sequence) {
      const value = await getRun(id);
      if (disposed || token !== sequence) return;
      result.value = value;
      if (value.status !== "running") {
        running.value = false;
        if (activeRun.value?.id === id) activeRun.value = null;
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 500));
    }
  } catch (cause) {
    if (!disposed && token === sequence) {
      running.value = false;
      error.value =
        cause instanceof Error
          ? cause.message
          : "Chưa đọc được kết quả. Bấm đọc lại trạng thái.";
    }
  }
}
async function send(command: RunRequest) {
  pending.value = command;
  running.value = true;
  error.value = "";
  const token = ++sequence;
  try {
    const value = await runCode(command);
    pending.value = null;
    trackRun({
      id: value.id,
      key: draftKey.value,
      label: props.path.split("/").pop() ?? "code",
    });
    if (disposed || token !== sequence) return;
    result.value = value;
    submittedCode.value = command.code;
    try {
      sessionStorage.setItem(
        "ai-path-last-code-run:" + draftKey.value,
        JSON.stringify({ id: value.id, code: command.code }),
      );
    } catch {}
    await poll(value.id, token);
  } catch (cause) {
    if (token === sequence && !disposed) {
      if (
        cause instanceof RunnerApiError &&
        cause.status >= 400 &&
        cause.status < 500
      )
        pending.value = null;
      running.value = false;
      error.value =
        cause instanceof Error ? cause.message : "Chưa chạy được code.";
    }
  }
}
function showPreview() {
  submittedCode.value = code.value;
  preview.value = "";
  error.value = "";
  try {
    if (language.value === "json") {
      result.value = {
        id: "preview",
        status: "completed",
        output: JSON.stringify(JSON.parse(code.value), null, 2),
        exitCode: 0,
        durationMs: 0,
        mode: "run",
        artifacts: [],
        message: "",
      };
      return;
    }
    const policy =
      "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'none'; base-uri 'none'; form-action 'none'";
    const body =
      language.value === "css"
        ? `<style>${code.value.replace(/<\/style/gi, "<\\/style")}</style><main><h1>Trang xem thử CSS</h1><p>Bạn có thể sửa màu sắc, khoảng cách và kiểu chữ.</p><button>Nút ví dụ</button></main>`
        : code.value;
    preview.value = `<!doctype html><html lang="vi"><head><meta http-equiv="Content-Security-Policy" content="${policy}"><meta charset="utf-8"><style>body{font-family:system-ui;padding:20px;color:#293b56}</style></head><body>${body}</body></html>`;
    result.value = {
      id: "preview",
      status: "completed",
      output:
        "Đã tạo bản xem trước HTML/CSS. Script và kết nối mạng không chạy trong khung xem trước này.",
      exitCode: 0,
      durationMs: 0,
      mode: "run",
      artifacts: [],
      message: "",
    };
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Nội dung chưa hợp lệ.";
  }
}
async function run(mode: "run" | "check" = "run") {
  if (running.value || activeRun.value || pending.value) return;
  if (localPreview.value) {
    showPreview();
    return;
  }
  if (!runnable.value) return;
  saveDraft();
  submittedCode.value = code.value;
  result.value = null;
  await send({
    request_id: crypto.randomUUID().replaceAll("-", ""),
    path: props.path,
    code: code.value,
    language: language.value,
    mode,
    snippet: isSnippet.value,
    stdin: stdin.value,
    arguments: argumentsText.value,
    timeout: timeout.value,
  });
}
async function retryPending() {
  if (pending.value && !running.value)
    await send(JSON.parse(JSON.stringify(pending.value)));
}
async function stop() {
  const id = activeRun.value?.id ?? result.value?.id;
  if (!id) return;
  try {
    const value = await cancelRun(id);
    activeRun.value = null;
    if (result.value?.id === id) {
      result.value = value;
      running.value = false;
      sequence++;
    }
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa dừng được code.";
  }
}
onMounted(async () => {
  if (!localPreview.value && runnable.value) {
    try {
      info.value = await getRunnerInfo();
    } catch (cause) {
      error.value =
        cause instanceof Error ? cause.message : "Bộ chạy chưa sẵn sàng.";
    }
  }
  try {
    const raw = sessionStorage.getItem(
      "ai-path-last-code-run:" + draftKey.value,
    );
    if (raw) {
      const last = JSON.parse(raw);
      if (typeof last.id === "string" && typeof last.code === "string") {
        const value = await getRun(last.id);
        if (disposed) return;
        submittedCode.value = last.code;
        result.value = value;
        if (value.status === "running") {
          running.value = true;
          trackRun({
            id: value.id,
            key: draftKey.value,
            label: props.path.split("/").pop()!,
          });
          void poll(value.id, ++sequence);
        }
      }
    }
  } catch {
    /* Server có thể đã khởi động lại; bản nháp vẫn còn. */
  }
});
onBeforeUnmount(() => {
  disposed = true;
  sequence++;
  if (saveTimer) clearTimeout(saveTimer);
  saveDraft();
});
const resultLabel = computed(() =>
  !result.value
    ? ""
    : result.value.status === "running"
      ? "Đang chạy"
      : result.value.status === "completed"
        ? result.value.mode === "check"
          ? "Bài làm đạt kiểm tra"
          : "Chạy thành công"
        : result.value.status === "timeout"
          ? "Đã dừng vì quá thời gian"
          : result.value.status === "cancelled"
            ? "Đã dừng theo yêu cầu"
            : result.value.status === "output_limit"
              ? "Đã dừng vì in quá nhiều"
              : result.value.mode === "check"
                ? "Bài làm cần sửa"
                : "Có lỗi cần sửa",
);
</script>
<template>
  <section class="code-lab" :class="{ compact }" :aria-label="title">
    <header v-if="!compact" class="lab-heading">
      <div>
        <span class="lab-eyebrow">THỰC HÀNH NGAY TẠI ĐÂY</span>
        <h3>{{ title }}</h3>
      </div>
      <span class="lab-language">{{
        language === "text" ? "Văn bản" : language
      }}</span>
    </header>
    <div class="lab-toolbar">
      <span
        ><AppIcon name="FileCode2" :size="14" />{{
          isSnippet ? "Ví dụ trong bài" : path.split("/").pop()
        }}</span
      >
      <div>
        <button title="Tải nội dung bạn viết thành file" @click="download">
          <AppIcon name="Download" :size="14" />Tải bài làm</button
        ><button @click="original">
          <AppIcon name="RotateCcw" :size="14" />Code gốc
        </button>
      </div>
    </div>
    <CodeEditor
      v-model="code"
      :language="language"
      :label="`Mã ${language} của bạn`"
      @run="run()"
    />
    <div class="lab-draft-status">
      <span>{{
        savedAt
          ? `Đã lưu bản nháp · ${savedAt}`
          : "Bản nháp lưu trên trình duyệt này"
      }}</span><span>Ctrl / ⌘ + Enter để chạy</span>
    </div>
    <p v-if="storageMessage" class="lab-notice">{{ storageMessage }}</p>
    <div class="lab-actions">
      <div class="lab-actions-main">
        <button
          v-if="checkable"
          class="primary-button"
          :disabled="running || !!activeRun || !!pending"
          @click="run('check')"
        >
          <AppIcon name="ListChecks" :size="16" />Kiểm tra bài làm</button
        ><button
          v-if="runnable"
          :class="checkable ? 'secondary-button' : 'primary-button'"
          :disabled="running || !!activeRun || !!pending"
          @click="run()"
        >
          <AppIcon name="Play" :size="15" />{{
            localPreview ? "Xem kết quả" : "Chạy code"
          }}</button
        ><button v-if="activeRun" class="lab-stop" @click="stop">
          <AppIcon name="Square" :size="13" />Dừng chạy
        </button>
      </div>
      <button
        v-if="!localPreview && runnable"
        class="lab-input-toggle"
        :aria-expanded="showInput"
        @click="showInput = !showInput"
      >
        <AppIcon name="Settings2" :size="15" />Đầu vào & thời gian
      </button>
    </div>
    <div v-if="showInput" class="lab-inputs">
      <label
        >Dữ liệu cho input() / stdin<textarea
          v-model="stdin"
          rows="2"
          maxlength="16000"
          placeholder="Mỗi dòng là một giá trị nhập…"
        />
      </label>
      <div>
        <label v-if="language === 'python'"
          >Tham số chương trình<input
            v-model="argumentsText"
            maxlength="512"
            placeholder="Ví dụ: --epochs 3" /></label
        ><label
          >Giới hạn chạy<select v-model.number="timeout">
            <option :value="10">10 giây</option>
            <option :value="30">30 giây</option>
            <option :value="60">60 giây</option>
          </select></label
        >
      </div>
    </div>
    <p v-if="activeRun && activeRun.key !== draftKey" class="lab-notice">
      Đang chạy {{ activeRun.label }} ở bài khác. Bạn có thể dừng hoặc quay lại
      bài đó để xem kết quả.
    </p>
    <div v-if="error" class="lab-error" role="alert">
      <p>{{ error }}</p>
      <button
        v-if="pending && !running"
        class="secondary-button"
        @click="retryPending"
      >
        Xác nhận lần chạy cũ</button
      ><button
        v-else-if="result?.id && result.id !== 'preview' && !running"
        class="secondary-button"
        @click="
          running = true;
          poll(result.id, ++sequence);
        "
      >
        Đọc lại trạng thái
      </button>
    </div>
    <div v-if="result" class="lab-results" aria-live="polite">
      <div class="lab-result-heading">
        <strong :class="result.status"
          ><AppIcon
            :name="
              result.status === 'completed'
                ? 'CheckCircle2'
                : result.status === 'running'
                  ? 'LoaderCircle'
                  : 'Info'
            "
            :size="17"
          />{{ resultLabel }}</strong
        ><span
          >{{ (result.durationMs / 1000).toFixed(1) }}s<span
            v-if="result.exitCode !== null"
          >
            · exit {{ result.exitCode }}</span
          ></span
        >
      </div>
      <p v-if="changedAfterRun" class="lab-stale">
        Bạn đã sửa code sau lần chạy này. Bấm chạy lại để xem kết quả của code
        mới.
      </p>
      <pre class="lab-output">{{
        result.output ||
        (result.status === "running"
          ? "Đang thực thi…"
          : "Code đã kết thúc, không in nội dung. Thêm print(...) hoặc dùng Kiểm tra bài làm để đối chiếu kết quả.")
      }}</pre>
      <p v-if="result.message" class="lab-notice">{{ result.message }}</p>
      <iframe
        v-if="preview"
        class="lab-preview"
        :srcdoc="preview"
        sandbox=""
        title="Kết quả xem trước HTML và CSS"
      />
      <div
        v-for="artifact in result.artifacts"
        :key="artifact.name"
        class="lab-artifact"
      >
        <div>
          <AppIcon
            :name="artifact.kind === 'image' ? 'Image' : 'FileText'"
            :size="15"
          /><strong>{{ artifact.name }}</strong>
        </div>
        <img
          v-if="artifact.kind === 'image'"
          :src="artifact.content"
          :alt="artifact.name"
        />
        <pre v-else>{{ artifact.content }}</pre>
      </div>
    </div>
    <p v-else-if="checkable && !compact" class="lab-guidance">
      Viết phần TODO rồi bấm <strong>Kiểm tra bài làm</strong>. Chạy code chỉ
      thực thi file; chưa có nghĩa các hàm đã đúng.
    </p>
    <p v-if="!localPreview && runnable && !compact" class="lab-runtime-note">
      {{
        language === "python"
          ? "Python chạy trên máy của bạn với NumPy, pandas, scikit-learn và PyTorch."
          : "Code chạy bằng bộ thực thi local của app."
      }}
      Chỉ chạy mã bạn tin cậy. Bản sao thực hành không thay đổi file mẫu.
    </p>
    <p v-if="!runnable" class="lab-runtime-note">
      File này là cấu hình hoặc một phần của dự án. Bạn có thể sửa và tải bản
      của mình; để chạy cả ứng dụng, dùng mục hướng dẫn của repo tương ứng.
    </p>
  </section>
</template>
