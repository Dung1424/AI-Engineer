<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import TranscriptPanel from "./components/TranscriptPanel.vue";
import NotesPanel from "./components/NotesPanel.vue";
import UploadDialog from "./components/UploadDialog.vue";
import { useCalls } from "./composables/useCalls";
import { audioUrl, exportUrl, formatTime } from "./services/api";

const {
  workspace,
  current,
  snapshot,
  selectedId,
  tab,
  busy,
  error,
  notice,
  language,
  provider,
  editing,
  draftSegments,
  draftVersion,
  reviewNote,
  reviewStatus,
  reviewDirty,
  dirty,
  pendingJob,
  activeJob,
  transcript,
  report,
  locked,
  processBlocked,
  load,
  select,
  sample,
  upload,
  startJob,
  retryJob,
  startEdit,
  cancelEdit,
  saveEdit,
  saveReview,
  openSnapshot,
  returnCurrent,
  remove,
} = useCalls();
const uploadOpen = ref(false),
  audio = ref<HTMLAudioElement>(),
  highlight = ref<number | null>(null),
  playback = ref(0);
const calls = computed(() => workspace.value?.calls ?? []);
const caps = computed(() => workspace.value?.capabilities);
const sourceLabels: Record<string, string> = {
  reference: "Tham chiếu · giọng máy",
  whisper: "Whisper nhận dạng",
  manual: "Đã hiệu chỉnh",
};
const jobLabels: Record<string, string> = {
  queued: "Đang chờ",
  running: "Đang xử lý",
  succeeded: "Hoàn tất",
  failed: "Chưa thành công",
  interrupted: "Bị gián đoạn",
};
const lastFailure = computed(() =>
  current.value?.jobs[0] &&
  ["failed", "interrupted"].includes(current.value.jobs[0].status)
    ? current.value.jobs[0]
    : null,
);
const tabs = [
  { id: "transcript" as const, label: "Bản chép lời", icon: "file" },
  { id: "notes" as const, label: "Ghi chú có nguồn", icon: "book" },
  { id: "history" as const, label: "Phiên bản & tác vụ", icon: "clock" },
];
function showLibrary() {
  document
    .querySelector("#call-library")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}
function focusContent() {
  if (window.matchMedia("(max-width: 640px)").matches)
    document
      .querySelector("#call-content")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
}
async function chooseCall(id: string) {
  if (await select(id)) focusContent();
}
async function chooseSample(id: string) {
  if (await sample(id)) focusContent();
}
function openUpload() {
  if (dirty.value) {
    error.value = "Lưu hoặc hủy phần đang sửa trước khi thêm bản ghi khác.";
    return;
  }
  error.value = "";
  uploadOpen.value = true;
}
function updateSegment(id: number, text: string) {
  const segment = draftSegments.value.find((item) => item.id === id);
  if (segment) segment.text = text;
}
async function seek(id: number) {
  const segment = transcript.value?.segments.find((item) => item.id === id);
  if (!segment) return;
  tab.value = "transcript";
  highlight.value = id;
  await nextTick();
  try {
    if (audio.value) {
      audio.value.currentTime = segment.start;
      await audio.value.play();
    }
  } catch {
    notice.value =
      "Đã chọn đoạn nguồn. Bấm phát trên trình nghe nếu trình duyệt chưa cho tự phát.";
  }
  document
    .querySelector(`#segment-${id}`)
    ?.scrollIntoView({ behavior: "smooth", block: "center" });
}
watch(selectedId, () => {
  highlight.value = null;
  playback.value = 0;
});
watch(
  () => transcript.value?.version,
  () => {
    highlight.value = null;
  },
);
onMounted(load);
</script>
<template>
  <header class="topbar">
    <a class="brand" href="/"
      ><span class="brand-mark"><AppIcon name="audio" :size="26" /></span
      ><span
        >Mây<span class="brand-light">Notes</span
        ><small>NGHE LẠI, HIỂU RÕ</small></span
      ></a
    >
    <div class="topbar-right">
      <button class="mobile-library-button" @click="showLibrary">
        <AppIcon name="file" :size="17" />Thư viện
      </button>
      <span class="local-badge"><i />Xử lý trên máy của bạn</span
      ><a href="/api/docs" target="_blank" rel="noopener" class="api-link"
        >API<AppIcon name="external" :size="14"
      /></a>
    </div>
  </header>
  <div class="workspace">
    <aside id="call-library" class="call-library">
      <div class="library-heading">
        <div>
          <p class="eyebrow">KHÔNG GIAN BẢN GHI</p>
          <h2>
            Thư viện của bạn <span>{{ calls.length }}</span>
          </h2>
        </div>
        <button
          class="icon-button"
          :disabled="!!busy"
          aria-label="Tải lại bản ghi"
          @click="load"
        >
          <AppIcon name="refresh" :size="17" />
        </button>
      </div>
      <button
        class="button upload-button"
        :disabled="!!busy || !!pendingJob"
        @click="openUpload"
      >
        <AppIcon name="plus" :size="18" />Thêm bản ghi âm
      </button>
      <div class="call-list">
        <button
          v-for="call in calls"
          :key="call.id"
          class="call-row"
          :class="{ active: selectedId === call.id }"
          :disabled="!!busy || !!pendingJob"
          @click="chooseCall(call.id)"
        >
          <span class="call-symbol"><AppIcon name="audio" :size="20" /></span
          ><span
            ><strong>{{ call.title }}</strong
            ><small
              >{{ formatTime(call.duration_ms / 1000) }} ·
              {{
                call.current_version ? "Có bản chép" : "Chưa chép lời"
              }}</small
            ></span
          >
        </button>
        <div v-if="!calls.length" class="library-empty">
          <AppIcon name="audio" :size="30" />
          <p>Chưa có bản ghi</p>
          <span>Thêm audio của bạn hoặc thử bản ghi mẫu bên dưới.</span>
        </div>
      </div>
      <div class="sample-box">
        <span class="sample-icon"><AppIcon name="play" :size="17" /></span>
        <h3>Thử một cuộc hội thoại mẫu</h3>
        <p>
          Audio giọng máy, có bản chép tham chiếu. Bạn có thể chạy Whisper rồi
          so với nguồn.
        </p>
        <button
          v-for="item in workspace?.samples ?? []"
          :key="item.id"
          :disabled="!!busy || !!pendingJob"
          @click="chooseSample(item.id)"
        >
          {{ item.id === "vietnamese" ? "Mẫu tiếng Việt" : "Mẫu tiếng Anh"
          }}<AppIcon name="right" :size="15" />
        </button>
      </div>
      <div class="capability-list">
        <p class="eyebrow">CÔNG CỤ TRÊN MÁY</p>
        <div>
          <span
            class="status-dot"
            :class="{ ready: caps?.ffmpeg }"
          />FFmpeg<span>{{ caps?.ffmpeg ? "Sẵn sàng" : "Chưa có" }}</span>
        </div>
        <div>
          <span
            class="status-dot"
            :class="{ ready: caps?.whisper.ready }"
          />Whisper base<span>{{
            caps?.whisper.ready ? "Có model" : "Chưa tải model"
          }}</span>
        </div>
        <div>
          <span
            class="status-dot"
            :class="{ ready: caps?.ollama.ready }"
          />Ollama<span>{{
            caps?.ollama.ready ? "Sẵn sàng" : "Chưa sẵn sàng"
          }}</span>
        </div>
      </div>
      <p class="session-note">
        <AppIcon name="shield" :size="15" />Bản ghi và lịch sử lưu theo phiên
        trình duyệt. Bản giọng máy chỉ dùng học và kiểm luồng.
      </p>
    </aside>
    <main id="call-content">
      <div class="page-intro">
        <p class="eyebrow">
          <span class="repo-chip">07</span>ỨNG DỤNG AI · CALL PROCESSING
        </p>
        <h1>Nghe trọn câu chuyện.<br /><em>Giữ đúng điều cần làm.</em></h1>
        <p>Chép lời, hiệu chỉnh và tạo ghi chú có đoạn nguồn để đối chiếu.</p>
      </div>
      <div v-if="error && !uploadOpen" class="alert error" role="alert">
        <AppIcon name="info" :size="17" /><span>{{ error }}</span
        ><button :disabled="!!busy" @click="load">Tải bản mới</button>
      </div>
      <div v-if="pendingJob" class="alert warning">
        <AppIcon name="clock" :size="17" /><span
          >Chưa rõ yêu cầu đã tạo tác vụ hay chưa. Gửi lại cùng mã để tránh chạy
          trùng.</span
        ><button :disabled="!!busy" @click="retryJob">Thử lại yêu cầu</button>
      </div>
      <div v-if="notice" class="notice" role="status">
        <AppIcon name="check" :size="15" />{{ notice }}
      </div>
      <div v-if="busy" class="loading-banner" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <template v-if="current"
        ><section class="record-header">
          <div class="record-heading">
            <span class="record-icon"><AppIcon name="audio" :size="25" /></span>
            <div>
              <h2>{{ current.title }}</h2>
              <p>
                {{ formatTime(current.duration_ms / 1000) }} · WAV mono 16 kHz ·
                Thêm
                {{ new Date(current.created_at).toLocaleDateString("vi-VN") }}
              </p>
            </div>
            <button
              class="icon-button danger"
              :disabled="locked || editing || dirty"
              aria-label="Xóa bản ghi"
              @click="remove"
            >
              <AppIcon name="trash" :size="17" />
            </button>
          </div>
          <div class="pipeline-steps">
            <span class="done"
              ><b>01</b>Âm thanh<AppIcon name="check" :size="13" /></span
            ><AppIcon name="right" :size="13" /><span
              :class="{ done: !!current.transcript }"
              ><b>02</b>Bản chép<AppIcon
                v-if="current.transcript"
                name="check"
                :size="13" /></span
            ><AppIcon name="right" :size="13" /><span
              :class="{ done: !!current.report }"
              ><b>03</b>Ghi chú<AppIcon
                v-if="current.report"
                name="check"
                :size="13" /></span
            ><AppIcon name="right" :size="13" /><span
              :class="{ done: current.report?.review_status === 'reviewed' }"
              ><b>04</b>Đối chiếu</span
            >
          </div>
          <div class="audio-player">
            <span class="player-label"
              ><AppIcon name="headphones" :size="18" />Nghe bản gốc đã chuẩn
              hóa</span
            ><audio
              ref="audio"
              :key="current.id"
              :src="audioUrl(current.id)"
              controls
              preload="metadata"
              @timeupdate="playback = audio?.currentTime ?? 0"
            /><span class="player-time"
              >{{ formatTime(playback) }} /
              {{ formatTime(current.duration_ms / 1000) }}</span
            >
          </div>
          <div class="processing-controls">
            <div class="control-group">
              <label
                >Ngôn ngữ<select v-model="language" :disabled="processBlocked">
                  <option value="vi">Tiếng Việt</option>
                  <option value="en">Tiếng Anh</option>
                  <option value="auto">Tự nhận diện</option>
                </select></label
              ><button
                class="button"
                :disabled="processBlocked || !caps?.whisper.ready"
                @click="startJob('transcribe')"
              >
                <AppIcon name="audio" :size="16" />{{
                  current.transcript ? "Chép lại bằng Whisper" : "Chép lời"
                }}
              </button>
            </div>
            <div class="control-group">
              <label
                >Tạo ghi chú bằng<select
                  v-model="provider"
                  :disabled="processBlocked"
                >
                  <option value="extractive">Baseline trích đoạn</option>
                  <option value="ollama" :disabled="!caps?.ollama.ready">
                    Ollama{{ caps?.ollama.ready ? "" : " · chưa sẵn sàng" }}
                  </option>
                </select></label
              ><button
                class="button primary"
                :disabled="
                  processBlocked || !current.transcript?.segments.length
                "
                @click="startJob('summarize')"
              >
                <AppIcon name="spark" :size="16" />Tạo ghi chú
              </button>
            </div>
          </div>
          <p class="processing-help">
            Chép lại tạo phiên bản mới. Ghi chú cũ vẫn giữ nguồn riêng trong
            lịch sử. Không tự xác định người nói.
          </p>
        </section>
        <div v-if="activeJob" class="job-banner" role="status">
          <span class="spinner" />
          <div>
            <strong>{{
              activeJob.status === "queued"
                ? "Đang chờ xử lý"
                : activeJob.kind === "transcribe"
                  ? "Whisper đang chép lời"
                  : "Đang tạo ghi chú có nguồn"
            }}</strong>
            <p>
              Model chạy local; có thể đọc dữ liệu đã lưu trong lúc chờ. Tác vụ
              có giới hạn thời gian.
            </p>
          </div>
          <span>{{
            activeJob.provider === "whisper"
              ? "ASR"
              : activeJob.provider === "ollama"
                ? "LLM"
                : "Trích đoạn"
          }}</span>
        </div>
        <div v-if="lastFailure" class="alert warning">
          <AppIcon name="info" :size="17" /><span
            >{{ lastFailure.error_message }} Dữ liệu đã lưu trước đó vẫn được
            giữ.</span
          >
        </div>
        <div v-if="snapshot" class="historical-banner">
          <AppIcon name="clock" :size="17" /><span
            >Đang xem nguồn lịch sử: bản chép v{{
              snapshot.transcript.version
            }}. Các thao tác ghi tạm khóa.</span
          ><button @click="returnCurrent">Về bản hiện hành</button>
        </div>
        <div class="document-tabs" role="group" aria-label="Nội dung bản ghi">
          <button
            v-for="item in tabs"
            :key="item.id"
            :class="{ active: tab === item.id }"
            :aria-pressed="tab === item.id"
            @click="tab = item.id"
          >
            <AppIcon :name="item.icon" :size="17" />{{ item.label }}</button
          ><span v-if="dirty" class="unsaved-label">Có phần chưa lưu</span>
        </div>
        <div class="document-surface">
          <TranscriptPanel
            v-if="tab === 'transcript'"
            :transcript="transcript"
            :editing="editing"
            :draft="draftSegments"
            :draft-version="draftVersion"
            :disabled="!!busy || !!activeJob || !!pendingJob"
            :can-edit="!locked && !reviewDirty"
            :highlight="highlight"
            @edit="startEdit"
            @cancel="cancelEdit"
            @save="saveEdit"
            @seek="seek"
            @change="updateSegment"
          /><NotesPanel
            v-else-if="tab === 'notes'"
            :report="report"
            :historical="!!snapshot"
            :disabled="locked || editing"
            :review-note="reviewNote"
            :review-status="reviewStatus"
            :can-review="!locked && !editing"
            :export-link="report ? exportUrl(current.id, report.id) : ''"
            @update:review-note="reviewNote = $event"
            @update:review-status="reviewStatus = $event"
            @review="saveReview"
            @seek="seek"
          />
          <section v-else class="history-panel">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">NGUỒN ĐƯỢC GIỮ THEO PHIÊN BẢN</p>
                <h2>Lịch sử xử lý</h2>
              </div>
              <span class="muted small">Bản ghi v{{ current.revision }}</span>
            </div>
            <h3>Phiên bản bản chép</h3>
            <div v-if="!current.versions.length" class="empty-note">
              Chưa có bản chép.
            </div>
            <div
              v-for="version in current.versions"
              :key="version.version"
              class="history-row"
            >
              <span class="history-symbol"
                ><AppIcon name="file" :size="18"
              /></span>
              <div>
                <strong>Bản chép v{{ version.version }}</strong>
                <p>
                  {{ sourceLabels[version.source] }} ·
                  {{ new Date(version.created_at).toLocaleString("vi-VN") }}
                </p>
              </div>
              <button
                class="text-button"
                :disabled="!!busy"
                @click="openSnapshot(version.version)"
              >
                Mở nguồn<AppIcon name="right" :size="14" />
              </button>
            </div>
            <h3>Ghi chú đã tạo</h3>
            <div v-if="!current.reports.length" class="empty-note">
              Chưa có ghi chú.
            </div>
            <div
              v-for="item in current.reports"
              :key="item.id"
              class="history-row"
            >
              <span class="history-symbol"
                ><AppIcon name="book" :size="18"
              /></span>
              <div>
                <strong
                  >{{
                    item.provider === "ollama"
                      ? "Ollama"
                      : "Baseline trích đoạn"
                  }}
                  · nguồn v{{ item.transcript_version }}</strong
                >
                <p>
                  {{
                    item.id === current.report?.id
                      ? "Bản mới nhất của nguồn hiện hành"
                      : "Bản lịch sử"
                  }}
                  · {{ new Date(item.created_at).toLocaleString("vi-VN") }}
                </p>
              </div>
              <button
                class="text-button"
                :disabled="!!busy"
                @click="openSnapshot(undefined, item.id)"
              >
                Mở cùng nguồn<AppIcon name="right" :size="14" />
              </button>
            </div>
            <h3>Tác vụ</h3>
            <div v-if="!current.jobs.length" class="empty-note">
              Chưa chạy tác vụ model.
            </div>
            <div
              v-for="job in current.jobs"
              :key="job.id"
              class="history-row job-row"
            >
              <span class="history-symbol"
                ><AppIcon
                  :name="job.kind === 'transcribe' ? 'audio' : 'spark'"
                  :size="18"
              /></span>
              <div>
                <strong
                  >{{
                    job.kind === "transcribe" ? "Chép lời" : "Tạo ghi chú"
                  }}
                  · {{ job.provider }}</strong
                >
                <p>
                  {{ new Date(job.created_at).toLocaleString("vi-VN")
                  }}{{
                    job.duration_ms
                      ? ` · ${(job.duration_ms / 1000).toFixed(1)} giây`
                      : ""
                  }}
                </p>
                <p v-if="job.error_message" class="job-error">
                  {{ job.error_message }}
                </p>
              </div>
              <span class="job-status" :class="job.status">{{
                jobLabels[job.status]
              }}</span>
            </div>
          </section>
        </div>
      </template>
      <section v-else class="welcome-panel">
        <div class="welcome-art" aria-hidden="true">
          <span />
          <div><AppIcon name="audio" :size="48" /></div>
          <i><AppIcon name="file" :size="26" /></i>
        </div>
        <p class="eyebrow">MỘT VÒNG LÀM VIỆC RÕ NGUỒN</p>
        <h2>Từ lời nói<br />đến ghi chú có căn cứ.</h2>
        <p>
          Thêm bản ghi, nghe lại từng đoạn, sửa câu chữ rồi mới lưu kết quả đối
          chiếu.
        </p>
        <button class="button primary" :disabled="!!busy" @click="openUpload">
          <AppIcon name="upload" :size="17" />Thêm bản ghi đầu tiên
        </button>
        <div class="welcome-steps">
          <article>
            <b>01</b>
            <h3>Chép lời</h3>
            <p>FFmpeg chuẩn hóa, Whisper nhận dạng kèm mốc thời gian.</p>
          </article>
          <article>
            <b>02</b>
            <h3>Đọc và nghe lại</h3>
            <p>Sửa từ sai trong một phiên bản mới, giữ bản gốc để so.</p>
          </article>
          <article>
            <b>03</b>
            <h3>Ghi chú có nguồn</h3>
            <p>Mỗi ý có đoạn dẫn, cần người dùng đối chiếu trước khi dùng.</p>
          </article>
        </div>
      </section>
      <footer class="page-footer">
        <span>REPO 07 / AI ENGINEER</span
        ><span>FFmpeg · Whisper · Ghi chú có nguồn · Local</span>
      </footer>
    </main>
  </div>
  <UploadDialog
    :open="uploadOpen"
    :busy="!!busy"
    :error="error"
    :upload="upload"
    @close="
      uploadOpen = false;
      error = '';
    "
  />
</template>
