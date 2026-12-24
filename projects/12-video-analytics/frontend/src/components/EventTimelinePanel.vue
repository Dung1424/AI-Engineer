<script setup lang="ts">
import { computed, ref } from "vue";
import type { AnalysisJob, AnalyticsProfileId, DetectionEvent } from "../types";

const props = defineProps<{
  job: AnalysisJob | null;
  profile?: AnalyticsProfileId;
}>();

const showSpeedFilter = computed(() => {
  if (props.profile === "traffic" || props.profile === "mixed") return true;
  return Boolean(props.job?.events?.some((e) => e.event_type === "speed_violation"));
});

const emit = defineEmits<{
  (e: "seek", seconds: number): void;
}>();

const activeTab = ref<"events" | "tracks">("events");
const filterType = ref<"all" | "zone_intrusion" | "speed_violation" | "fall_detected" | "line">(
  "all",
);

const showFallFilter = computed(() => {
  if (props.profile === "fall_safety") return true;
  return Boolean(props.job?.events?.some((e) => e.event_type === "fall_detected"));
});

function matchesFilter(ev: DetectionEvent): boolean {
  if (filterType.value === "all") return true;
  if (filterType.value === "zone_intrusion") return ev.event_type === "zone_intrusion";
  if (filterType.value === "speed_violation") return ev.event_type === "speed_violation";
  if (filterType.value === "fall_detected") return ev.event_type === "fall_detected";
  return ev.event_type === "line_in" || ev.event_type === "line_out";
}

const EMOTION_VI: Record<string, string> = {
  happiness: "Vui vẻ",
  neutral: "Trung tính",
  surprise: "Ngạc nhiên",
  sadness: "Buồn",
  anger: "Tức giận",
  fear: "Lo lắng",
  disgust: "Khó chịu",
  contempt: "Khó chịu",
};

function formatGender(g?: string): string {
  if (g === "male") return "Nam";
  if (g === "female") return "Nữ";
  return "";
}

function formatEmotion(e?: string): string {
  if (!e) return "";
  return EMOTION_VI[e] ?? e;
}

function eventBadgeLabel(ev: DetectionEvent): string {
  if (ev.event_type === "fall_detected") return "Cảnh báo té ngã / bất động";
  if (ev.event_type === "emotion_alert") return "Cảm xúc tiêu cực";
  if (ev.event_type === "zone_intrusion") return "Xâm nhập vùng cấm";
  if (ev.event_type === "speed_violation")
    return `Vượt tốc độ · ${Math.round(ev.speed_kmh ?? 0)} km/h`;
  if (ev.event_type === "line_in") return "Đi vào (IN)";
  return "Đi ra (OUT)";
}
</script>

<template>
  <aside class="events-panel">
    <div class="side-tabs">
      <button
        type="button"
        class="side-tab"
        :class="{ active: activeTab === 'events' }"
        @click="activeTab = 'events'"
      >
        Sự kiện ({{ job?.events?.length ?? 0 }})
      </button>
      <button
        type="button"
        class="side-tab"
        :class="{ active: activeTab === 'tracks' }"
        @click="activeTab = 'tracks'"
      >
        Đối tượng ({{ job?.tracks?.length ?? 0 }})
      </button>
    </div>

    <div v-if="activeTab === 'events'" class="panel-body">
      <div class="filter-row">
        <button
          type="button"
          class="filter-chip"
          :class="{ active: filterType === 'all' }"
          @click="filterType = 'all'"
        >
          Tất cả
        </button>
        <button
          type="button"
          class="filter-chip"
          :class="{ active: filterType === 'zone_intrusion' }"
          @click="filterType = 'zone_intrusion'"
        >
          Xâm nhập
        </button>
        <button
          v-if="showFallFilter"
          type="button"
          class="filter-chip"
          :class="{ active: filterType === 'fall_detected' }"
          @click="filterType = 'fall_detected'"
        >
          Té ngã
        </button>
        <button
          v-if="showSpeedFilter"
          type="button"
          class="filter-chip"
          :class="{ active: filterType === 'speed_violation' }"
          @click="filterType = 'speed_violation'"
        >
          Vượt tốc độ
        </button>
        <button
          type="button"
          class="filter-chip"
          :class="{ active: filterType === 'line' }"
          @click="filterType = 'line'"
        >
          Vào / Ra
        </button>
      </div>

      <div v-if="!job || !(job.events && job.events.length)" class="empty-note">
        Chưa có sự kiện nào. Chọn video rồi bấm <strong>Chạy phân tích Video</strong> để AI tự động đếm và cắt ảnh bằng chứng.
      </div>

      <div v-else class="event-list">
        <button
          v-for="ev in job.events.filter(matchesFilter)"
          :key="ev.id"
          type="button"
          class="event-card"
          :class="
            ev.event_type === 'zone_intrusion' ||
            ev.event_type === 'speed_violation' ||
            ev.event_type === 'fall_detected'
              ? 'is-alert'
              : 'is-flow'
          "
          @click="emit('seek', ev.timestamp_sec)"
        >
          <img
            v-if="ev.snapshot_url"
            :src="ev.snapshot_url"
            :alt="ev.detail_text"
            class="event-thumb"
            loading="lazy"
          />
          <div class="event-info">
            <div class="event-top">
              <span class="ev-badge" :class="ev.severity">{{ eventBadgeLabel(ev) }}</span>
              <span class="ev-time">{{ ev.timestamp_sec.toFixed(1) }}s</span>
            </div>
            <p class="ev-detail">{{ ev.detail_text }}</p>
            <div class="ev-meta">
              <span>Track #{{ ev.track_id }} · {{ ev.object_class }}</span>
              <span v-if="ev.dwell_sec > 0">Lưu trú {{ ev.dwell_sec.toFixed(1) }}s</span>
              <span v-if="(ev.speed_kmh ?? 0) > 0">{{ Math.round(ev.speed_kmh ?? 0) }} km/h</span>
              <span class="seek-hint">Bấm để tua ▸</span>
            </div>
          </div>
        </button>
      </div>
    </div>

    <div v-else class="panel-body">
      <div v-if="!job || !(job.tracks && job.tracks.length)" class="empty-note">
        Chưa có dữ liệu bám vết track_id.
      </div>
      <div v-else class="track-list">
        <div v-for="tr in job.tracks" :key="tr.track_id" class="track-card">
          <div class="event-top">
            <strong>Track #{{ tr.track_id }} · {{ tr.object_class }}</strong>
            <span class="ev-time">{{ Math.round(tr.peak_confidence * 100) }}%</span>
          </div>
          <div class="track-sub">
            Xuất hiện: {{ tr.first_seen_sec.toFixed(1) }}s → {{ tr.last_seen_sec.toFixed(1) }}s ({{ tr.frames_seen }} khung)
          </div>
          <div v-if="tr.face_meta && (tr.face_meta.estimated_age || tr.face_meta.dominant_emotion)" class="track-sub">
            Khuôn mặt:
            <strong>
              {{ formatGender(tr.face_meta.gender) }}
              <template v-if="tr.face_meta.estimated_age">
                · ~{{ Math.round(tr.face_meta.estimated_age) }} tuổi ({{ tr.face_meta.age_group }})
              </template>
              <template v-if="tr.face_meta.dominant_emotion">
                · {{ formatEmotion(tr.face_meta.dominant_emotion) }}
              </template>
            </strong>
          </div>
          <div v-if="(tr.peak_speed_kmh ?? 0) > 0" class="track-sub">
            Tốc độ: <strong>TB {{ Math.round(tr.avg_speed_kmh ?? 0) }} · Đỉnh {{ Math.round(tr.peak_speed_kmh ?? 0) }} km/h</strong>
          </div>
          <div class="track-sub">
            Lưu trú vùng cấm tối đa: <strong>{{ tr.max_dwell_sec.toFixed(1) }}s</strong>
          </div>
          <div v-if="tr.crossed_directions.length" class="track-tags">
            <span v-for="d in tr.crossed_directions" :key="d" class="mini-tag">{{ d }}</span>
          </div>
        </div>
      </div>
    </div>
  </aside>
</template>
