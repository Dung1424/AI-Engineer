<script setup lang="ts">
import AppIcon from "./AppIcon.vue";
import { formatTime } from "../services/api";
import type { Segment, Transcript } from "../types";
defineProps<{
  transcript: Transcript | null;
  editing: boolean;
  draft: Segment[];
  draftVersion: number;
  disabled: boolean;
  canEdit: boolean;
  highlight: number | null;
}>();
defineEmits<{
  edit: [];
  cancel: [];
  save: [];
  seek: [id: number];
  change: [id: number, text: string];
}>();
const sourceLabels: Record<string, string> = {
  reference: "Bản chép tham chiếu · giọng máy",
  whisper: "Whisper nhận dạng",
  manual: "Đã hiệu chỉnh thủ công",
};
</script>
<template>
  <section class="transcript-panel">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">NGHE LẠI ĐỂ ĐỐI CHIẾU</p>
        <h2>
          Bản chép lời
          <span v-if="transcript"
            >v{{ editing ? draftVersion : transcript.version }}</span
          >
        </h2>
      </div>
      <div v-if="editing" class="inline-actions">
        <button class="button" :disabled="disabled" @click="$emit('cancel')">
          Hủy sửa</button
        ><button
          class="button primary"
          :disabled="disabled"
          @click="$emit('save')"
        >
          <AppIcon name="check" :size="16" />Lưu phiên bản
        </button>
      </div>
      <button
        v-else
        class="button"
        :disabled="!canEdit || !transcript?.segments.length"
        @click="$emit('edit')"
      >
        <AppIcon name="edit" :size="16" />Hiệu chỉnh
      </button>
    </div>
    <template v-if="transcript"
      ><div class="transcript-meta">
        <span class="source-pill" :class="transcript.source">{{
          sourceLabels[transcript.source]
        }}</span><span
          >{{ transcript.language.toUpperCase() }} ·
          {{ transcript.segments.length }} đoạn</span
        >
      </div>
      <p v-if="editing" class="inline-help">
        Chỉ sửa câu chữ. Mốc thời gian được giữ nguyên; lưu sẽ tạo phiên bản mới
        và cần tạo lại ghi chú.
      </p>
      <div class="transcript-warnings">
        <p v-for="warning in transcript.warnings" :key="warning">
          <AppIcon name="info" :size="14" />{{ warning }}
        </p>
      </div>
      <div v-if="!transcript.segments.length" class="empty-panel">
        <AppIcon name="audio" :size="30" />
        <h3>Chưa nhận được lời nói</h3>
        <p>
          Nghe lại âm thanh và kiểm tra âm lượng/ngôn ngữ. Hệ thống không tự
          viết câu để thay thế phần thiếu.
        </p>
      </div>
      <ol class="segment-list">
        <li
          v-for="segment in editing ? draft : transcript.segments"
          :id="`segment-${segment.id}`"
          :key="segment.id"
          :class="{ highlight: highlight === segment.id }"
        >
          <button
            class="timestamp"
            :aria-label="`Nghe đoạn ${formatTime(segment.start)}`"
            @click="$emit('seek', segment.id)"
          >
            <AppIcon name="play" :size="13" />{{ formatTime(segment.start)
            }}<span>{{ formatTime(segment.end) }}</span>
          </button>
          <div class="segment-content">
            <label v-if="editing"
              ><span class="sr-only">Nội dung đoạn {{ segment.id + 1 }}</span
              ><textarea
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
            <p v-else>{{ segment.text }}</p>
            <span v-if="segment.flags.length" class="quality-note"
              ><AppIcon name="info" :size="12" />ASR có tín hiệu chưa chắc chắn,
              nên nghe kỹ đoạn này.</span
            >
          </div>
        </li>
      </ol></template
    >
    <div v-else class="empty-panel">
      <AppIcon name="audio" :size="34" />
      <h3>Chưa có bản chép</h3>
      <p>
        Chọn ngôn ngữ và bấm “Chép lời” để Whisper xử lý bản ghi. Bản mẫu có thể
        kèm bản chép tham chiếu được ghi rõ nguồn.
      </p>
    </div>
  </section>
</template>
