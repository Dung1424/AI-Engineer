import { computed, onBeforeUnmount, ref } from "vue";
import { api } from "../services/api";
import type {
  AnalysisJob,
  AnalyticsProfileId,
  ProviderStatus,
  RuleType,
  TrackerEngine,
  VideoAsset,
  WorkspaceData,
} from "../types";

export function useVisionWorkspace() {
  const provider = ref<ProviderStatus | null>(null);
  const workspace = ref<WorkspaceData | null>(null);
  const selectedVideoId = ref<string>("");
  const activeJob = ref<AnalysisJob | null>(null);

  const selectedEngine = ref<TrackerEngine>("yolo_hybrid");
  const targetFps = ref<number>(10);
  const confidenceThreshold = ref<number>(0.28);
  const focusCrop = ref<boolean>(true);
  const useAiSummary = ref<boolean>(true);
  const videoViewMode = ref<"annotated" | "original">("annotated");
  const stageTab = ref<"player" | "editor" | "webcam">("player");

  const busy = ref(false);
  const uploading = ref(false);
  const errorMessage = ref("");
  const noticeMessage = ref("");

  let pollTimer: ReturnType<typeof setTimeout> | null = null;

  const selectedVideo = computed<VideoAsset | null>(() => {
    const list = workspace.value?.videos ?? [];
    return list.find((v) => v.id === selectedVideoId.value) ?? list[0] ?? null;
  });

  const jobRunning = computed(
    () => activeJob.value?.status === "queued" || activeJob.value?.status === "running",
  );

  function stopPolling() {
    if (pollTimer) {
      clearTimeout(pollTimer);
      pollTimer = null;
    }
  }

  function clearAlerts() {
    errorMessage.value = "";
    noticeMessage.value = "";
  }

  function pickDefaultEngineForVideo(video: VideoAsset | null) {
    if (!video) return;
    if (video.is_sample) {
      selectedEngine.value = "motion_tracker";
      targetFps.value = 8;
      confidenceThreshold.value = 0.35;
      focusCrop.value = false;
      return;
    }
    const profile = video.analytics_profile ?? "mixed";
    if (profile === "fall_safety") {
      selectedEngine.value = "yolo_pose";
      targetFps.value = 12;
      confidenceThreshold.value = 0.28;
      focusCrop.value = false;
      return;
    }
    if (profile === "face_analytics") {
      selectedEngine.value = "face_onnx";
      targetFps.value = 8;
      confidenceThreshold.value = 0.55;
      focusCrop.value = false;
      return;
    }
    selectedEngine.value = "yolo_hybrid";
    if (profile === "traffic") {
      targetFps.value = video.fps >= 25 ? 15 : 10;
      confidenceThreshold.value = 0.25;
      focusCrop.value = true;
    } else if (profile === "people") {
      targetFps.value = 10;
      confidenceThreshold.value = 0.26;
      focusCrop.value = false;
    } else {
      targetFps.value = 12;
      confidenceThreshold.value = 0.28;
      focusCrop.value = false;
    }
  }

  async function loadInitial() {
    busy.value = true;
    clearAlerts();
    try {
      const [prov, ws] = await Promise.all([api.provider(), api.workspace()]);
      provider.value = prov;
      workspace.value = ws;
      useAiSummary.value = Boolean(prov.cloudflare_available);
      if (ws.videos.length > 0 && !selectedVideoId.value) {
        selectedVideoId.value = ws.videos[0]!.id;
        pickDefaultEngineForVideo(ws.videos[0]!);
      }
      if (ws.jobs.length > 0) {
        const latestForVideo =
          ws.jobs.find((j) => j.video_id === selectedVideoId.value) ?? ws.jobs[0]!;
        await openJob(latestForVideo.id);
      }
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không tải được dữ liệu.";
    } finally {
      busy.value = false;
    }
  }

  async function selectVideo(videoId: string) {
    clearAlerts();
    selectedVideoId.value = videoId;
    const vid = workspace.value?.videos.find((v) => v.id === videoId) ?? null;
    pickDefaultEngineForVideo(vid);
    const matchingJob = workspace.value?.jobs.find((j) => j.video_id === videoId);
    if (matchingJob) {
      await openJob(matchingJob.id);
    } else {
      activeJob.value = null;
      videoViewMode.value = "original";
    }
  }

  async function uploadCustomVideo(
    file: File,
    title: string,
    analyticsProfile?: AnalyticsProfileId,
  ) {
    clearAlerts();
    uploading.value = true;
    try {
      const res = await api.uploadVideo(file, title, analyticsProfile);
      workspace.value = res.workspace;
      selectedVideoId.value = res.video.id;
      pickDefaultEngineForVideo(res.video);
      activeJob.value = null;
      videoViewMode.value = "original";
      stageTab.value = "editor";
      noticeMessage.value = `Đã tải lên '${res.video.title}'. Hãy vẽ thêm luật hoặc bấm Chạy phân tích ngay.`;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Tải video thất bại.";
    } finally {
      uploading.value = false;
    }
  }

  async function changeVideoProfile(videoId: string, nextProfile: AnalyticsProfileId) {
    clearAlerts();
    try {
      const res = await api.updateVideoProfile(videoId, nextProfile);
      workspace.value = res.workspace;
      if (selectedVideoId.value === videoId) {
        pickDefaultEngineForVideo(res.video);
      }
      const lbl =
        nextProfile === "traffic"
          ? "Giao thông (Phương tiện & Tốc độ)"
          : nextProfile === "people"
            ? "Con người (An ninh & Đám đông)"
            : nextProfile === "fall_safety"
              ? "Té ngã / Y tế (YOLO11-Pose 17 khớp)"
              : nextProfile === "face_analytics"
                ? "Cảm xúc & Tuổi (YuNet + HSEmotion + Age/Gender ONNX)"
                : "Hỗn hợp (Người & Phương tiện)";
      noticeMessage.value = `Đã chuyển chế độ AI sang ${lbl}. Bấm Chạy phân tích để áp dụng ngay.`;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không đổi được chế độ AI.";
    }
  }

  async function addRule(payload: {
    name: string;
    rule_type: RuleType;
    points: [number, number][];
    target_classes: string[];
    min_dwell_sec: number;
    cooldown_sec: number;
    real_width_m?: number;
    real_length_m?: number;
    speed_limit_kmh?: number;
    color: string;
  }) {
    const vid = selectedVideo.value;
    if (!vid) return;
    clearAlerts();
    try {
      const res = await api.createRule(vid.id, payload);
      workspace.value = res.workspace;
      noticeMessage.value = `Đã lưu luật '${res.rule.name}'. Bấm Chạy phân tích để áp dụng ngay.`;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không lưu được luật mới.";
    }
  }

  async function removeRule(ruleId: string) {
    const vid = selectedVideo.value;
    if (!vid) return;
    clearAlerts();
    try {
      const res = await api.deleteRule(vid.id, ruleId);
      workspace.value = res.workspace;
      noticeMessage.value = "Đã xóa luật giám sát.";
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không xóa được luật.";
    }
  }

  async function pollJob(jobId: string) {
    stopPolling();
    try {
      const detail = await api.getJob(jobId);
      activeJob.value = detail;
      if (detail.status === "queued" || detail.status === "running") {
        pollTimer = setTimeout(() => void pollJob(jobId), 450);
      } else {
        workspace.value = await api.workspace();
        if (detail.status === "completed") {
          videoViewMode.value = "annotated";
          stageTab.value = "player";
          noticeMessage.value = `Phân tích hoàn tất (${detail.metrics.unique_tracks ?? 0} đối tượng, ${detail.events?.length ?? 0} sự kiện). Bấm vào bất kỳ sự kiện nào để tua video tới đúng giây đó.`;
        } else if (detail.status === "failed") {
          errorMessage.value = detail.error_message || "Tác vụ phân tích gặp lỗi.";
        }
      }
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Lỗi cập nhật tiến độ.";
    }
  }

  async function runAnalysis() {
    const vid = selectedVideo.value;
    if (!vid) return;
    clearAlerts();
    stopPolling();
    try {
      const res = await api.startJob({
        video_id: vid.id,
        engine: selectedEngine.value,
        target_fps: targetFps.value,
        confidence_threshold: confidenceThreshold.value,
        focus_crop: focusCrop.value,
        use_ai_summary: useAiSummary.value,
      });
      activeJob.value = res.job;
      workspace.value = res.workspace;
      stageTab.value = "player";
      void pollJob(res.job.id);
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không thể khởi chạy phân tích.";
    }
  }

  async function openJob(jobId: string) {
    clearAlerts();
    stopPolling();
    try {
      const detail = await api.getJob(jobId);
      activeJob.value = detail;
      selectedVideoId.value = detail.video_id;
      const vid = workspace.value?.videos.find((v) => v.id === detail.video_id) ?? null;
      pickDefaultEngineForVideo(vid);
      if (detail.status === "completed" && detail.annotated_media_url) {
        videoViewMode.value = "annotated";
      } else if (detail.status === "queued" || detail.status === "running") {
        void pollJob(detail.id);
      }
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không tải được chi tiết job.";
    }
  }

  async function removeVideo(videoId: string) {
    clearAlerts();
    try {
      const res = await api.deleteVideo(videoId);
      workspace.value = res.workspace;
      if (selectedVideoId.value === videoId) {
        const nextVid = res.workspace.videos[0] ?? null;
        selectedVideoId.value = nextVid?.id ?? "";
        pickDefaultEngineForVideo(nextVid);
        if (nextVid) {
          const matchingJob = res.workspace.jobs.find((j) => j.video_id === nextVid.id);
          if (matchingJob) {
            await openJob(matchingJob.id);
          } else {
            activeJob.value = null;
            videoViewMode.value = "original";
          }
        } else {
          stopPolling();
          activeJob.value = null;
          videoViewMode.value = "original";
        }
      } else if (activeJob.value?.video_id === videoId) {
        stopPolling();
        activeJob.value = null;
        videoViewMode.value = "original";
      }
      noticeMessage.value = "Đã xóa video khỏi kho CCTV.";
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không xóa được video.";
    }
  }

  async function clearAllVideos() {
    clearAlerts();
    stopPolling();
    busy.value = true;
    try {
      const res = await api.deleteAllVideos();
      workspace.value = res.workspace;
      selectedVideoId.value = "";
      activeJob.value = null;
      videoViewMode.value = "original";
      noticeMessage.value = `Đã xóa sạch ${res.deleted_videos} video và ${res.deleted_jobs} phiên phân tích.`;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không xóa được toàn bộ kho video.";
    } finally {
      busy.value = false;
    }
  }

  async function removeJob(jobId: string) {
    clearAlerts();
    try {
      if (activeJob.value?.id === jobId) {
        stopPolling();
      }
      const res = await api.deleteJob(jobId);
      workspace.value = res.workspace;
      if (activeJob.value?.id === jobId) {
        const nextForVideo = res.workspace.jobs.find((j) => j.video_id === selectedVideoId.value);
        if (nextForVideo) {
          await openJob(nextForVideo.id);
        } else {
          activeJob.value = null;
          videoViewMode.value = "original";
        }
      }
      noticeMessage.value = `Đã xóa phiên phân tích ${jobId}.`;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không xóa được phiên phân tích.";
    }
  }

  async function clearAllJobs() {
    clearAlerts();
    stopPolling();
    busy.value = true;
    try {
      const res = await api.deleteAllJobs();
      workspace.value = res.workspace;
      activeJob.value = null;
      videoViewMode.value = "original";
      noticeMessage.value = `Đã xóa toàn bộ ${res.deleted_jobs} phiên phân tích (giữ nguyên kho video).`;
    } catch (err) {
      errorMessage.value =
        err instanceof Error ? err.message : "Không xóa được toàn bộ lịch sử phân tích.";
    } finally {
      busy.value = false;
    }
  }

  async function resetAll() {
    clearAlerts();
    stopPolling();
    busy.value = true;
    try {
      const ws = await api.resetWorkspace();
      workspace.value = ws;
      activeJob.value = null;
      selectedVideoId.value = ws.videos[0]?.id ?? "";
      pickDefaultEngineForVideo(ws.videos[0] ?? null);
      videoViewMode.value = "original";
      noticeMessage.value = "Đã đặt lại sạch 3 video mẫu và xóa lịch sử phân tích.";
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không đặt lại được dữ liệu.";
    } finally {
      busy.value = false;
    }
  }

  onBeforeUnmount(() => {
    stopPolling();
  });

  return {
    provider,
    workspace,
    selectedVideoId,
    selectedVideo,
    activeJob,
    selectedEngine,
    targetFps,
    confidenceThreshold,
    focusCrop,
    useAiSummary,
    videoViewMode,
    stageTab,
    busy,
    uploading,
    jobRunning,
    errorMessage,
    noticeMessage,
    loadInitial,
    selectVideo,
    uploadCustomVideo,
    changeVideoProfile,
    addRule,
    removeRule,
    removeVideo,
    clearAllVideos,
    removeJob,
    clearAllJobs,
    runAnalysis,
    openJob,
    resetAll,
  };
}
