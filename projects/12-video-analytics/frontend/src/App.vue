<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import EventTimelinePanel from "./components/EventTimelinePanel.vue";
import LiveFaceWebcamPanel from "./components/LiveFaceWebcamPanel.vue";
import RoiCanvasEditor from "./components/RoiCanvasEditor.vue";
import { useVisionWorkspace } from "./composables/useVisionWorkspace";
import { api } from "./services/api";

import type { AnalyticsProfileId } from "./types";

const ws = useVisionWorkspace();
const showStatusPopover = ref(false);
const confirmClearVideos = ref(false);
const confirmClearJobs = ref(false);
const videoProfileFilter = ref<"all" | AnalyticsProfileId>("all");
const fileInputRef = ref<HTMLInputElement | null>(null);
const videoElRef = ref<HTMLVideoElement | null>(null);

const filteredVideos = computed(() => {
  const list = ws.workspace.value?.videos ?? [];
  if (videoProfileFilter.value === "all") return list;
  return list.filter((v) => (v.analytics_profile ?? "mixed") === videoProfileFilter.value);
});

function profileLabel(profile?: string): string {
  if (profile === "traffic") return "Giao thông";
  if (profile === "people") return "Con người";
  if (profile === "fall_safety") return "Té ngã";
  if (profile === "face_analytics") return "Cảm xúc";
  return "Hỗn hợp";
}

function profileHint(profile?: string): string {
  if (profile === "traffic") {
    return "Chế độ Giao thông: Chỉ quét 5 lớp phương tiện (bỏ nhiễu người), tối ưu bám vết xe chạy nhanh, hỗ trợ Zoom vùng luật và đo tốc độ km/h.";
  }
  if (profile === "people") {
    return "Chế độ Con người: Chỉ quét Người & Hành lý (bỏ nhiễu xe giả), tinh chỉnh NMS tách đám đông sát nhau và giữ ID bền khi che khuất.";
  }
  if (profile === "fall_safety") {
    return "Chế độ Té ngã / Y tế: Quét khung xương 17 khớp YOLO11-Pose, đo góc nghiêng thân & bất động trên sàn để cảnh báo kiểm tra khẩn cấp (không thay thế chẩn đoán y khoa).";
  }
  if (profile === "face_analytics") {
    return "Chế độ Cảm xúc & Tuổi: Nhận diện nhiều khuôn mặt cùng lúc bằng YuNet + HSEmotion + Age/Gender ONNX, ổn định trung vị tuổi & cảm xúc chủ đạo (thống kê ẩn danh).";
  }
  return "Chế độ Hỗn hợp: Quét đồng thời cả Người và Phương tiện (phù hợp bãi xe, cổng kho, ngã tư).";
}

const EMOTION_VI_APP: Record<string, string> = {
  happiness: "Vui vẻ",
  neutral: "Trung tính",
  surprise: "Ngạc nhiên",
  sadness: "Buồn",
  anger: "Tức giận",
  fear: "Lo lắng",
  disgust: "Khó chịu",
  contempt: "Khó chịu",
};

function formatEngineLabel(engine: string): string {
  if (engine === "yolo_hybrid") return "YOLO11s + Fast-Motion";
  if (engine === "yolo_hybrid_m") return "YOLO11m + Fast-Motion";
  if (engine === "yolo_pose") return "YOLO11s-Pose (17 khớp)";
  if (engine === "face_onnx") return "YuNet + Cảm xúc & Tuổi";
  if (engine === "yolo_bytetrack") return "YOLO11s + ByteTrack";
  return "Motion Tracker";
}

async function handleClearAllVideos() {
  if (!confirmClearVideos.value) {
    confirmClearVideos.value = true;
    return;
  }
  confirmClearVideos.value = false;
  await ws.clearAllVideos();
}

async function handleClearAllJobs() {
  if (!confirmClearJobs.value) {
    confirmClearJobs.value = true;
    return;
  }
  confirmClearJobs.value = false;
  await ws.clearAllJobs();
}

onMounted(() => {
  void ws.loadInitial();
});

const currentVideoSrc = computed(() => {
  if (
    ws.videoViewMode.value === "annotated" &&
    ws.activeJob.value?.status === "completed" &&
    ws.activeJob.value.annotated_media_url
  ) {
    return ws.activeJob.value.annotated_media_url;
  }
  return ws.selectedVideo.value?.media_url ?? "";
});

const maxTimelineCount = computed(() => {
  const buckets = ws.activeJob.value?.timeline ?? [];
  return Math.max(1, ...buckets.map((b) => b.active_objects + b.intrusions));
});

function triggerUpload() {
  fileInputRef.value?.click();
}

async function onFileSelected(ev: Event) {
  const input = ev.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  const preferredProfile =
    videoProfileFilter.value === "all" ? undefined : videoProfileFilter.value;
  await ws.uploadCustomVideo(file, file.name.replace(/\.[^.]+$/, ""), preferredProfile);
  input.value = "";
}

function seekVideoTo(seconds: number) {
  ws.stageTab.value = "player";
  const el = videoElRef.value;
  if (!el) return;
  el.currentTime = Math.max(0, seconds - 0.2);
  void el.play().catch(() => {});
}
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <span class="brand-dot" />
        <div>
          <h1>Mây Vision</h1>
          <p>Phân tích Video &amp; Giám sát Khu vực · YOLO11s + ByteTrack + Vùng cấm / Vạch đếm</p>
        </div>
      </div>

      <div class="top-actions">
        <button
          type="button"
          class="btn-live-webcam"
          :class="{ active: ws.stageTab.value === 'webcam' }"
          @click="ws.stageTab.value = ws.stageTab.value === 'webcam' ? 'player' : 'webcam'"
        >
          <span class="live-dot-sm" />
          {{ ws.stageTab.value === "webcam" ? "Quay lại Video" : "Đo Webcam trực tiếp" }}
        </button>

        <div class="status-anchor">
          <button
            type="button"
            class="status-pill ready"
            @click="showStatusPopover = !showStatusPopover"
          >
            <span class="dot" />
            {{
              ws.provider.value?.ultralytics_available
                ? `${ws.provider.value.yolo_model.replace('.pt', '').toUpperCase()} + ByteTrack · ${
                    ws.provider.value.device === 'mps'
                      ? 'Apple MPS GPU'
                      : ws.provider.value.device === 'cuda'
                        ? 'CUDA GPU'
                        : 'CPU'
                  }`
                : "Motion Tracker · Offline"
            }}
          </button>

          <div v-if="showStatusPopover && ws.provider.value" class="popover">
            <div class="pop-row">
              <span>Mô hình Vision:</span>
              <code>{{ ws.provider.value.yolo_model }}</code>
            </div>
            <div class="pop-row">
              <span>Thiết bị suy luận:</span>
              <strong>{{ (ws.provider.value.device ?? "cpu").toUpperCase() }}</strong>
            </div>
            <div class="pop-row">
              <span>Ultralytics YOLO:</span>
              <strong>{{ ws.provider.value.ultralytics_available ? "Đã cài" : "Chưa cài" }}</strong>
            </div>
            <div class="pop-row">
              <span>Tóm tắt Cloudflare AI:</span>
              <strong>{{ ws.provider.value.cloudflare_available ? "Bật" : "Bản offline chuẩn" }}</strong>
            </div>
            <div class="pop-row">
              <span>Số lớp nhận diện:</span>
              <strong>{{ ws.provider.value.allowed_classes.length }} lớp</strong>
            </div>
          </div>
        </div>

        <button type="button" class="btn-ghost" :disabled="ws.busy.value" @click="ws.resetAll">
          Đặt lại
        </button>
      </div>
    </header>

    <main class="workspace-grid">
      <!-- Cột trái: Kho Video & Lịch sử Job -->
      <aside class="left-sidebar">
        <div class="sidebar-head">
          <div class="sidebar-title">
            <h2>Kho Video</h2>
            <span class="count-badge">{{ ws.workspace.value?.videos.length ?? 0 }}</span>
          </div>
          <div class="sidebar-head-actions">
            <button
              type="button"
              class="btn-upload"
              :disabled="ws.uploading.value"
              @click="triggerUpload"
            >
              {{ ws.uploading.value ? "Đang tải…" : "+ Tải MP4" }}
            </button>
            <button
              v-if="(ws.workspace.value?.videos.length ?? 0) > 0"
              type="button"
              class="btn-clear-all"
              :class="{ armed: confirmClearVideos }"
              :disabled="ws.busy.value"
              :title="confirmClearVideos ? 'Bấm lại để xác nhận xóa toàn bộ kho video' : 'Xóa hết tất cả video và lịch sử phân tích'"
              @click="handleClearAllVideos"
              @blur="confirmClearVideos = false"
            >
              {{ confirmClearVideos ? "Xác nhận?" : "Xóa hết" }}
            </button>
          </div>
          <input
            ref="fileInputRef"
            type="file"
            accept=".mp4,.mov,.avi,.mkv,.webm,video/*"
            style="display: none"
            @change="onFileSelected"
          />
        </div>

        <div class="profile-filter-bar">
          <button
            type="button"
            class="pf-chip"
            :class="{ active: videoProfileFilter === 'all' }"
            @click="videoProfileFilter = 'all'"
          >
            Tất cả
          </button>
          <button
            type="button"
            class="pf-chip"
            :class="{ active: videoProfileFilter === 'traffic' }"
            @click="videoProfileFilter = 'traffic'"
          >
            Giao thông
          </button>
          <button
            type="button"
            class="pf-chip"
            :class="{ active: videoProfileFilter === 'people' }"
            @click="videoProfileFilter = 'people'"
          >
            Con người
          </button>
          <button
            type="button"
            class="pf-chip"
            :class="{ active: videoProfileFilter === 'fall_safety' }"
            @click="videoProfileFilter = 'fall_safety'"
          >
            Té ngã
          </button>
          <button
            type="button"
            class="pf-chip"
            :class="{ active: videoProfileFilter === 'face_analytics' }"
            @click="videoProfileFilter = 'face_analytics'"
          >
            Cảm xúc
          </button>
        </div>

        <div class="video-list">
          <div v-if="!filteredVideos.length" class="empty-mini">
            {{
              (ws.workspace.value?.videos.length ?? 0) === 0
                ? "Kho video đang trống. Tải MP4 mới hoặc bấm Đặt lại để khôi phục 3 video mẫu."
                : "Chưa có video nào thuộc chế độ này."
            }}
          </div>
          <div
            v-for="vid in filteredVideos"
            :key="vid.id"
            class="video-row"
            :class="{ selected: ws.selectedVideo.value?.id === vid.id }"
          >
            <button type="button" class="video-item" @click="ws.selectVideo(vid.id)">
              <img :src="vid.poster_url" :alt="vid.title" class="video-thumb" />
              <div class="video-meta">
                <strong>{{ vid.title }}</strong>
                <div class="video-sub-row">
                  <span class="profile-pill" :class="`pf-${vid.analytics_profile ?? 'mixed'}`">
                    {{ profileLabel(vid.analytics_profile) }}
                  </span>
                  <small>{{ vid.duration_sec.toFixed(1) }}s · {{ vid.rules.length }} luật</small>
                </div>
              </div>
            </button>
            <button
              type="button"
              class="btn-icon-del"
              title="Xóa video này"
              aria-label="Xóa video này"
              @click.stop="ws.removeVideo(vid.id)"
            >
              ×
            </button>
          </div>
        </div>

        <div class="jobs-box">
          <div class="jobs-head">
            <div class="sidebar-title">
              <h3>Lịch sử phân tích</h3>
              <span class="count-badge">{{ ws.workspace.value?.jobs.length ?? 0 }}</span>
            </div>
            <button
              v-if="(ws.workspace.value?.jobs.length ?? 0) > 0"
              type="button"
              class="btn-clear-all"
              :class="{ armed: confirmClearJobs }"
              :disabled="ws.busy.value"
              :title="confirmClearJobs ? 'Bấm lại để xác nhận xóa hết lịch sử phân tích' : 'Xóa toàn bộ lịch sử phân tích (giữ nguyên video)'"
              @click="handleClearAllJobs"
              @blur="confirmClearJobs = false"
            >
              {{ confirmClearJobs ? "Xác nhận?" : "Xóa hết" }}
            </button>
          </div>

          <div class="jobs-list">
            <div v-if="!ws.workspace.value?.jobs.length" class="empty-mini">
              Chưa có phiên phân tích nào.
            </div>
            <div
              v-for="j in ws.workspace.value?.jobs ?? []"
              :key="j.id"
              class="job-row"
              :class="{ selected: ws.activeJob.value?.id === j.id }"
            >
              <button type="button" class="job-item" @click="ws.openJob(j.id)">
                <div class="job-top">
                  <strong>{{ j.id }}</strong>
                  <span class="job-status" :class="j.status">{{ j.status }}</span>
                </div>
                <small>
                  {{ formatEngineLabel(j.engine) }} ·
                  Vào {{ j.metrics.total_in ?? 0 }} / Ra {{ j.metrics.total_out ?? 0 }} ·
                  Cảnh báo {{ j.metrics.total_intrusions ?? 0 }}
                </small>
              </button>
              <button
                type="button"
                class="btn-icon-del"
                title="Xóa phiên phân tích này"
                aria-label="Xóa phiên phân tích này"
                @click.stop="ws.removeJob(j.id)"
              >
                ×
              </button>
            </div>
          </div>
        </div>
      </aside>

      <!-- Cột giữa: Video Player / Canvas vẽ ROI / Webcam trực tiếp + Cấu hình chạy + KPI + Tóm tắt AI -->
      <section class="center-stage">
        <div v-if="ws.selectedVideo.value || ws.stageTab.value === 'webcam'" class="stage-controls">
          <div class="stage-tabs">
            <button
              v-if="ws.selectedVideo.value"
              type="button"
              class="btn-tab"
              :class="{ active: ws.stageTab.value === 'player' }"
              @click="ws.stageTab.value = 'player'"
            >
              Xem Video &amp; Kết quả
            </button>
            <button
              v-if="ws.selectedVideo.value"
              type="button"
              class="btn-tab"
              :class="{ active: ws.stageTab.value === 'editor' }"
              @click="ws.stageTab.value = 'editor'"
            >
              Vẽ Vùng cấm / Vạch đếm ({{ ws.selectedVideo.value.rules.length }})
            </button>
            <button
              type="button"
              class="btn-tab btn-tab-webcam"
              :class="{ active: ws.stageTab.value === 'webcam' }"
              @click="ws.stageTab.value = 'webcam'"
            >
              Webcam trực tiếp (Cảm xúc &amp; Tuổi)
            </button>
          </div>

          <div v-if="ws.selectedVideo.value && ws.stageTab.value !== 'webcam'" class="run-controls">
            <label>
              Mô hình &amp; Bám vết
              <select v-model="ws.selectedEngine.value" :disabled="ws.jobRunning.value">
                <option value="yolo_hybrid">YOLO11s + Fast-Motion (Khuyên dùng · Xe nhanh)</option>
                <option value="yolo_hybrid_m">YOLO11m + Fast-Motion (Chính xác tối đa)</option>
                <option value="yolo_pose">YOLO11s-Pose · 17 khớp xương (Té ngã / Y tế)</option>
                <option value="face_onnx">YuNet + HSEmotion · Tuổi &amp; Cảm xúc (Đa khuôn mặt)</option>
                <option value="yolo_bytetrack">YOLO11s + ByteTrack (Ultralytics gốc)</option>
                <option value="motion_tracker">Motion Tracker (Chỉ video mô phỏng 2D)</option>
              </select>
            </label>
            <label>
              FPS mẫu
              <select v-model.number="ws.targetFps.value" :disabled="ws.jobRunning.value">
                <option :value="6">6 FPS</option>
                <option :value="10">10 FPS</option>
                <option :value="15">15 FPS (Khuyên dùng)</option>
                <option :value="30">30 FPS (Xe chạy rất nhanh)</option>
              </select>
            </label>
            <label>
              Ngưỡng
              <input
                v-model.number="ws.confidenceThreshold.value"
                type="number"
                min="0.15"
                max="0.85"
                step="0.02"
                class="input-conf"
                :disabled="ws.jobRunning.value"
              />
            </label>
            <label
              v-if="ws.selectedEngine.value !== 'motion_tracker'"
              class="toggle-check"
              title="Tự động cắt bỏ bầu trời/nền thừa để phóng to khu vực có vạch đếm & vùng cấm cho YOLO"
            >
              <input
                v-model="ws.focusCrop.value"
                type="checkbox"
                :disabled="ws.jobRunning.value"
              />
              <span>Zoom vùng luật</span>
            </label>
            <button
              type="button"
              class="btn-primary"
              :disabled="ws.jobRunning.value"
              @click="ws.runAnalysis"
            >
              {{
                ws.jobRunning.value
                  ? `Đang xử lý ${ws.activeJob.value?.progress_pct ?? 0}%…`
                  : "Chạy phân tích Video"
              }}
            </button>
          </div>
        </div>

        <div
          v-if="ws.selectedVideo.value && !ws.selectedVideo.value.is_sample && ws.selectedEngine.value === 'motion_tracker'"
          class="alert warn"
        >
          Lưu ý: Bạn đang chọn <strong>Motion Tracker</strong> trên video CCTV thật (dễ nhận nhầm bóng đổ/nền). Hãy đổi sang
          <strong>YOLO11s + ByteTrack</strong> để nhận diện chuẩn người &amp; phương tiện.
        </div>

        <div v-if="ws.jobRunning.value && ws.activeJob.value" class="progress-wrap">
          <div class="progress-bar" :style="{ width: `${ws.activeJob.value.progress_pct}%` }" />
          <span>
            Đang quét khung hình {{ ws.activeJob.value.frames_processed }}/{{ ws.activeJob.value.total_frames_sampled }}
            ({{ ws.activeJob.value.progress_pct }}%)
          </span>
        </div>

        <div v-if="ws.errorMessage.value" class="alert error">{{ ws.errorMessage.value }}</div>
        <div v-else-if="ws.noticeMessage.value" class="alert notice">{{ ws.noticeMessage.value }}</div>

        <div v-if="!ws.selectedVideo.value && ws.stageTab.value !== 'webcam'" class="empty-stage">
          <h3>Kho video đang trống</h3>
          <p>Bạn có thể tải lên video CCTV `.mp4` mới, đo trực tiếp bằng Webcam hoặc khôi phục lại 3 kịch bản mẫu.</p>
          <div class="empty-stage-actions">
            <button type="button" class="btn-primary" @click="triggerUpload">+ Tải video MP4</button>
            <button type="button" class="btn-live-webcam" @click="ws.stageTab.value = 'webcam'">
              Đo Webcam trực tiếp
            </button>
            <button type="button" class="btn-ghost" :disabled="ws.busy.value" @click="ws.resetAll">
              Khôi phục 3 video mẫu
            </button>
          </div>
        </div>

        <div v-if="ws.stageTab.value === 'webcam'" class="stage-scroll">
          <LiveFaceWebcamPanel />
        </div>

        <div v-else-if="ws.selectedVideo.value" class="stage-scroll">
          <!-- Tab 1: Player -->
          <div v-if="ws.stageTab.value === 'player'" class="player-wrap">
            <div class="player-bar">
              <div>
                <div class="title-profile-row">
                  <h3>{{ ws.selectedVideo.value.title }}</h3>
                  <div
                    class="profile-switcher"
                    :title="profileHint(ws.selectedVideo.value.analytics_profile)"
                  >
                    <button
                      type="button"
                      class="ps-btn"
                      :class="{ active: ws.selectedVideo.value.analytics_profile === 'traffic' }"
                      :disabled="ws.jobRunning.value"
                      @click="ws.changeVideoProfile(ws.selectedVideo.value.id, 'traffic')"
                    >
                      Giao thông
                    </button>
                    <button
                      type="button"
                      class="ps-btn"
                      :class="{ active: ws.selectedVideo.value.analytics_profile === 'people' }"
                      :disabled="ws.jobRunning.value"
                      @click="ws.changeVideoProfile(ws.selectedVideo.value.id, 'people')"
                    >
                      Con người
                    </button>
                    <button
                      type="button"
                      class="ps-btn"
                      :class="{ active: ws.selectedVideo.value.analytics_profile === 'fall_safety' }"
                      :disabled="ws.jobRunning.value"
                      @click="ws.changeVideoProfile(ws.selectedVideo.value.id, 'fall_safety')"
                    >
                      Té ngã / Y tế
                    </button>
                    <button
                      type="button"
                      class="ps-btn"
                      :class="{ active: ws.selectedVideo.value.analytics_profile === 'face_analytics' }"
                      :disabled="ws.jobRunning.value"
                      @click="ws.changeVideoProfile(ws.selectedVideo.value.id, 'face_analytics')"
                    >
                      Cảm xúc &amp; Tuổi
                    </button>
                    <button
                      type="button"
                      class="ps-btn"
                      :class="{ active: ws.selectedVideo.value.analytics_profile === 'mixed' }"
                      :disabled="ws.jobRunning.value"
                      @click="ws.changeVideoProfile(ws.selectedVideo.value.id, 'mixed')"
                    >
                      Hỗn hợp
                    </button>
                  </div>
                </div>
                <p class="video-desc">
                  {{ profileHint(ws.selectedVideo.value.analytics_profile) }}
                </p>
              </div>
              <div class="view-toggle">
                <button
                  type="button"
                  class="btn-chip"
                  :class="{ active: ws.videoViewMode.value === 'annotated' }"
                  :disabled="!ws.activeJob.value?.annotated_media_url"
                  @click="ws.videoViewMode.value = 'annotated'"
                >
                  Video AI (Khung &amp; Quỹ đạo)
                </button>
                <button
                  type="button"
                  class="btn-chip"
                  :class="{ active: ws.videoViewMode.value === 'original' }"
                  @click="ws.videoViewMode.value = 'original'"
                >
                  Video gốc
                </button>
              </div>
            </div>

            <video
              ref="videoElRef"
              :key="currentVideoSrc"
              :src="currentVideoSrc"
              :poster="ws.selectedVideo.value.poster_url"
              controls
              playsinline
              class="video-player"
            />
          </div>

          <!-- Tab 2: Interactive ROI Canvas -->
          <RoiCanvasEditor
            v-else
            :video="ws.selectedVideo.value"
            :classes="ws.workspace.value?.classes ?? []"
            @save-rule="ws.addRule"
            @delete-rule="ws.removeRule"
          />

          <!-- KPI + Timeline Chart + Summary + Export -->
          <div v-if="ws.activeJob.value?.status === 'completed'" class="results-block">
            <div class="kpi-grid">
              <div class="kpi-card">
                <span>Đối tượng duy nhất</span>
                <strong>{{ ws.activeJob.value.metrics.unique_tracks ?? 0 }}</strong>
              </div>
              <div class="kpi-card tone-in">
                <span>Lượt đi vào (IN)</span>
                <strong>{{ ws.activeJob.value.metrics.total_in ?? 0 }}</strong>
              </div>
              <div class="kpi-card tone-out">
                <span>Lượt đi ra (OUT)</span>
                <strong>{{ ws.activeJob.value.metrics.total_out ?? 0 }}</strong>
              </div>
              <div class="kpi-card tone-alert">
                <span>Cảnh báo xâm nhập</span>
                <strong>{{ ws.activeJob.value.metrics.total_intrusions ?? 0 }}</strong>
              </div>
              <div
                v-if="
                  ws.selectedVideo.value?.analytics_profile === 'fall_safety' ||
                  (ws.activeJob.value.metrics.total_falls ?? 0) > 0
                "
                class="kpi-card tone-fall"
              >
                <span>Cảnh báo té ngã</span>
                <strong>{{ ws.activeJob.value.metrics.total_falls ?? 0 }}</strong>
              </div>
              <div
                v-if="(ws.activeJob.value.metrics.max_speed_kmh ?? 0) > 0"
                class="kpi-card tone-speed"
              >
                <span>Tốc độ TB / Đỉnh</span>
                <strong>
                  {{ Math.round(ws.activeJob.value.metrics.avg_speed_kmh ?? 0) }} /
                  {{ Math.round(ws.activeJob.value.metrics.max_speed_kmh ?? 0) }}
                  <small class="kpi-unit">km/h</small>
                </strong>
              </div>
              <div
                v-if="(ws.activeJob.value.metrics.max_speed_kmh ?? 0) > 0"
                class="kpi-card tone-warn"
              >
                <span>Vượt tốc độ</span>
                <strong>{{ ws.activeJob.value.metrics.total_speed_violations ?? 0 }}</strong>
              </div>
              <div
                v-if="ws.activeJob.value.metrics.face_summary"
                class="kpi-card tone-face"
              >
                <span>Tuổi ước lượng TB</span>
                <strong>
                  ~{{ Math.round(ws.activeJob.value.metrics.face_summary.avg_age) }}
                  <small class="kpi-unit">tuổi</small>
                </strong>
              </div>
              <div
                v-if="ws.activeJob.value.metrics.face_summary"
                class="kpi-card tone-out"
              >
                <span>Tích cực / Tiêu cực</span>
                <strong>
                  {{ ws.activeJob.value.metrics.face_summary.sentiment_breakdown?.positive ?? 0 }} /
                  {{ ws.activeJob.value.metrics.face_summary.sentiment_breakdown?.negative ?? 0 }}
                </strong>
              </div>
            </div>

            <div v-if="ws.activeJob.value.metrics.face_summary" class="card-block face-stats-card">
              <div class="block-head">
                <h4>Phân bổ Cảm xúc &amp; Nhóm tuổi (Ẩn danh · {{ ws.activeJob.value.metrics.face_summary.faces_analyzed }} người)</h4>
                <small>
                  Nam: {{ ws.activeJob.value.metrics.face_summary.gender_breakdown?.male ?? 0 }} ·
                  Nữ: {{ ws.activeJob.value.metrics.face_summary.gender_breakdown?.female ?? 0 }}
                </small>
              </div>
              <div class="face-chips-grid">
                <span
                  v-for="(cnt, emo) in ws.activeJob.value.metrics.face_summary.emotion_breakdown"
                  :key="`emo-${emo}`"
                  class="face-stat-pill"
                >
                  {{ EMOTION_VI_APP[String(emo)] ?? emo }}: <strong>{{ cnt }}</strong>
                </span>
                <span
                  v-for="(cnt, grp) in ws.activeJob.value.metrics.face_summary.age_group_breakdown"
                  :key="`age-${grp}`"
                  class="face-stat-pill age"
                >
                  Nhóm {{ grp }}t: <strong>{{ cnt }}</strong>
                </span>
              </div>
            </div>

            <div v-if="ws.activeJob.value.timeline.length" class="card-block">
              <div class="block-head">
                <h4>Mật độ đối tượng &amp; cảnh báo theo giây</h4>
                <small>Bấm vào cột để tua video tới giây đó</small>
              </div>
              <div class="bar-chart">
                <button
                  v-for="b in ws.activeJob.value.timeline"
                  :key="b.second"
                  type="button"
                  class="bar-col"
                  :title="`${b.second}s: ${b.active_objects} đối tượng, ${b.intrusions} cảnh báo`"
                  @click="seekVideoTo(b.second)"
                >
                  <div class="bar-stack">
                    <div
                      v-if="b.intrusions > 0"
                      class="bar-seg alert"
                      :style="{ height: `${Math.max(14, (b.intrusions / maxTimelineCount) * 76)}px` }"
                    />
                    <div
                      class="bar-seg normal"
                      :style="{ height: `${Math.max(8, (b.active_objects / maxTimelineCount) * 76)}px` }"
                    />
                  </div>
                  <span class="bar-lbl">{{ b.second }}s</span>
                </button>
              </div>
            </div>

            <div class="card-block">
              <div class="block-head">
                <h4>
                  Tóm tắt ca giám sát
                  <span class="src-pill">
                    {{
                      ws.activeJob.value.summary_source === "cloudflare_ai"
                        ? "Cloudflare AI"
                        : "Tổng hợp xác định"
                    }}
                  </span>
                </h4>
                <div class="export-links">
                  <a
                    :href="api.exportUrl(ws.activeJob.value.id, 'markdown')"
                    target="_blank"
                    rel="noopener"
                    class="link-btn"
                  >
                    Tải báo cáo (.md)
                  </a>
                  <a
                    :href="api.exportUrl(ws.activeJob.value.id, 'csv')"
                    target="_blank"
                    rel="noopener"
                    class="link-btn"
                  >
                    Tải sự kiện (.csv)
                  </a>
                </div>
              </div>
              <pre class="summary-pre">{{ ws.activeJob.value.summary_text }}</pre>
            </div>
          </div>
        </div>
      </section>

      <!-- Cột phải: Dòng thời gian Sự kiện & Bằng chứng + Tracks -->
      <EventTimelinePanel
        :job="ws.activeJob.value"
        :profile="ws.selectedVideo.value?.analytics_profile"
        @seek="seekVideoTo"
      />
    </main>
  </div>
</template>
