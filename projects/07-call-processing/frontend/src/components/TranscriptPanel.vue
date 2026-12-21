<script setup lang="ts">
import { computed, ref } from "vue";
import AppIcon from "./AppIcon.vue";
import { formatTime, redactPiiText } from "../services/api";
import type { Segment, Transcript } from "../types";

const props = defineProps<{
  transcript: Transcript | null;
  speakerMap?: Record<string, "agent" | "customer" | "unknown">;
  editing: boolean;
  draft: Segment[];
  draftVersion: number;
  disabled: boolean;
  canEdit: boolean;
  highlight: number | null;
  playbackTime?: number;
  maskPii?: boolean;
}>();

defineEmits<{
  edit: [];
  cancel: [];
  save: [];
  seek: [id: number];
  change: [id: number, text: string];
  changeSpeaker: [id: number, speaker: "agent" | "customer" | "unknown"];
}>();

const searchQuery = ref("");

const sourceLabels: Record<string, string> = {
  reference: "Tham chiếu · giọng máy",
  cloudflare_whisper: "Cloudflare Whisper v3",
  manual: "Đã hiệu chỉnh",
};

const speakerMeta: Record<string, { label: string; cls: string }> = {
  agent: { label: "Nhân viên", cls: "agent" },
  customer: { label: "Khách hàng", cls: "customer" },
  unknown: { label: "Chưa gán", cls: "unknown" },
};

const rows = computed(() =>
  props.editing ? props.draft : (props.transcript?.segments ?? []),
);

const filteredRows = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  if (!q || props.editing) return rows.value;
  return rows.value.filter((seg) =>
    displayText(seg.text).toLowerCase().includes(q),
  );
});

function resolveSpeaker(seg: Segment): "agent" | "customer" | "unknown" {
  if (seg.speaker) return seg.speaker;
  const fromReport = props.speakerMap?.[String(seg.id)];
  if (fromReport) return fromReport;
  return "unknown";
}

function displayText(text: string): string {
  return props.maskPii ? redactPiiText(text) : text;
}

function isPlaying(seg: Segment): boolean {
  const t = props.playbackTime ?? 0;
  return t > 0 && t >= seg.start && t <= seg.end + 0.15;
}
</script>

<template>
  <section class="transcript-panel">
    <div class="panel-heading compact-heading">
      <div>
        <h2>
          Bản chép lời
          <span v-if="transcript"
            >v{{ editing ? draftVersion : transcript.version }}</span
          >
        </h2>
      </div>
      <div v-if="editing" class="inline-actions">
        <button class="button" :disabled="disabled" @click="$emit('cancel')">
          Hủy
        </button>
        <button
          class="button primary"
          :disabled="disabled"
          @click="$emit('save')"
        >
          <AppIcon name="check" :size="15" />Lưu phiên bản
        </button>
      </div>
      <button
        v-else
        class="button"
        :disabled="!canEdit || !transcript?.segments.length"
        @click="$emit('edit')"
      >
        <AppIcon name="edit" :size="15" />Hiệu chỉnh
      </button>
    </div>

    <template v-if="transcript">
      <div class="transcript-toolbar">
        <div class="transcript-meta">
          <span class="source-pill" :class="transcript.source">{{
            sourceLabels[transcript.source] ?? transcript.source
          }}</span>
          <code v-if="transcript.engine" class="model-chip" :title="transcript.engine">{{
            transcript.engine
          }}</code>
          <span class="muted small"
            >{{ transcript.language.toUpperCase() }} ·
            {{ transcript.segments.length }} đoạn</span
          >
        </div>
        <div v-if="!editing && transcript.segments.length" class="transcript-search">
          <AppIcon name="search" :size="14" />
          <input
            v-model="searchQuery"
            type="search"
            placeholder="Tìm trong hội thoại…"
            aria-label="Tìm từ khóa trong bản chép"
          />
          <span v-if="searchQuery.trim()" class="muted small">
            {{ filteredRows.length }}/{{ transcript.segments.length }}
          </span>
        </div>
      </div>

      <p v-if="editing" class="inline-help">
        Sửa câu chữ hoặc gán vai trò Nhân viên / Khách hàng. Lưu sẽ tạo phiên bản bản chép mới để chạy lại QA.
      </p>

      <div v-if="transcript.warnings.length" class="transcript-warnings">
        <p v-for="warning in transcript.warnings" :key="warning">
          <AppIcon name="info" :size="14" />{{ warning }}
        </p>
      </div>

      <div v-if="!transcript.segments.length" class="empty-panel">
        <AppIcon name="audio" :size="28" />
        <h3>Chưa nhận được lời nói</h3>
        <p>Hãy nghe lại âm thanh và thử bấm Chép lại & phân tích.</p>
      </div>

      <div v-else-if="!filteredRows.length" class="empty-note">
        Không có đoạn hội thoại nào khớp với “{{ searchQuery }}”.
      </div>

      <ol v-else class="segment-list">
        <li
          v-for="segment in filteredRows"
          :id="`segment-${segment.id}`"
          :key="segment.id"
          :class="{
            highlight: highlight === segment.id,
            playing: isPlaying(segment),
            'role-agent': resolveSpeaker(segment) === 'agent',
            'role-customer': resolveSpeaker(segment) === 'customer',
          }"
        >
          <button
            class="timestamp"
            :aria-label="`Nghe đoạn ${formatTime(segment.start)}`"
            @click="$emit('seek', segment.id)"
          >
            <AppIcon name="play" :size="12" />{{ formatTime(segment.start) }}
            <span>{{ formatTime(segment.end) }}</span>
          </button>

          <div class="segment-content">
            <div class="segment-head">
              <span
                v-if="!editing && resolveSpeaker(segment) !== 'unknown'"
                class="speaker-badge"
                :class="speakerMeta[resolveSpeaker(segment)]?.cls"
              >
                {{ speakerMeta[resolveSpeaker(segment)]?.label }}
              </span>
              <select
                v-else-if="editing"
                class="speaker-select"
                :value="resolveSpeaker(segment)"
                :disabled="disabled"
                aria-label="Vai trò người nói"
                @change="
                  $emit(
                    'changeSpeaker',
                    segment.id,
                    ($event.target as HTMLSelectElement).value as
                      | 'agent'
                      | 'customer'
                      | 'unknown',
                  )
                "
              >
                <option value="unknown">Chưa gán vai</option>
                <option value="agent">Nhân viên</option>
                <option value="customer">Khách hàng</option>
              </select>
              <span class="seg-index">Đoạn {{ segment.id + 1 }}</span>
            </div>

            <label v-if="editing">
              <span class="sr-only">Nội dung đoạn {{ segment.id + 1 }}</span>
              <textarea
                :value="segment.text"
                rows="3"
                maxlength="1400"
                :disabled="disabled"
                @input="
                  $emit(
                    'change',
                    segment.id,
                    ($event.target as HTMLTextAreaElement).value,
                  )
                "
              />
            </label>
            <p v-else>{{ displayText(segment.text) }}</p>

            <span v-if="segment.flags.length" class="quality-note">
              <AppIcon name="info" :size="12" />ASR chưa chắc chắn, nên bấm nghe lại đoạn này.
            </span>
          </div>
        </li>
      </ol>
    </template>

    <div v-else class="empty-panel">
      <AppIcon name="audio" :size="32" />
      <h3>Chưa có bản chép</h3>
      <p>
        Hệ thống tự chép lời bằng <strong>Cloudflare Whisper v3</strong> sau khi tải lên. Nếu chưa thấy, bấm <strong>Chép lại &amp; phân tích</strong>.
      </p>
    </div>
  </section>
</template>
