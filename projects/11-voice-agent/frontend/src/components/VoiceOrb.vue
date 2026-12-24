<script setup lang="ts">
import { computed } from "vue";
import type { SessionState } from "../types";

const props = defineProps<{
  state: SessionState;
  micLevel: number;
  callActive: boolean;
  isRecording: boolean;
}>();

const stateMeta = computed(() => {
  if (!props.callActive && props.state === "idle") {
    return { label: "Chưa kết nối cuộc gọi", tone: "muted" };
  }
  switch (props.state) {
    case "listening":
      return { label: "Đang nghe bạn nói…", tone: "listening" };
    case "transcribing":
      return { label: "Đang chép lời (Whisper STT)…", tone: "working" };
    case "thinking":
      return { label: "AI đang tra cứu & suy nghĩ…", tone: "working" };
    case "speaking":
      return { label: "Tổng đài AI đang nói (nói chen để ngắt lời)", tone: "speaking" };
    case "transferred":
      return { label: "Đã chuyển máy cho nhân viên thật", tone: "transferred" };
    case "ended":
      return { label: "Cuộc gọi đã kết thúc", tone: "muted" };
    default:
      return { label: "Đang trực máy — bấm nói hoặc chọn kịch bản", tone: "ready" };
  }
});

const barHeights = computed(() => {
  const base = props.isRecording
    ? Math.max(22, props.micLevel)
    : props.state === "speaking"
      ? 68
      : props.state === "thinking" || props.state === "transcribing"
        ? 40
        : 16;
  return [0.55, 0.9, 1.0, 0.78, 0.5].map((mul) => Math.max(12, Math.min(100, Math.round(base * mul))));
});
</script>

<template>
  <div class="orb-wrap" :data-tone="stateMeta.tone">
    <div class="orb-circle" :class="stateMeta.tone">
      <div class="wave-bars" aria-hidden="true">
        <span
          v-for="(h, i) in barHeights"
          :key="i"
          class="wave-bar"
          :style="{ height: `${h}%` }"
        />
      </div>
    </div>
    <div class="orb-info">
      <strong class="orb-label">{{ stateMeta.label }}</strong>
      <span class="orb-hint">
        {{
          callActive
            ? "Hỗ trợ ngắt lời tức thì (Barge-in) và gọi công cụ trực tiếp vào kho đơn hàng."
            : "Bấm Bắt đầu cuộc gọi ở phía trên để kết nối tổng đài AI (LiveKit WebRTC / WebSocket)."
        }}
      </span>
    </div>
  </div>
</template>
