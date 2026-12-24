<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import type { CallTurn } from "../types";

const props = defineProps<{
  turns: CallTurn[];
  liveTranscriptPreview: string;
}>();

const emit = defineEmits<{
  (e: "replay", text: string): void;
}>();

const listEl = ref<HTMLElement | null>(null);

watch(
  () => [props.turns.length, props.liveTranscriptPreview],
  async () => {
    await nextTick();
    if (listEl.value) {
      listEl.value.scrollTop = listEl.value.scrollHeight;
    }
  },
);

const toolLabels: Record<string, string> = {
  lookup_order: "Tra đơn hàng DB",
  check_policy: "Tra chính sách",
  book_appointment: "Đặt lịch kỹ thuật",
  create_refund_request: "Tạo phiếu hoàn tiền",
  transfer_to_human: "Chuyển máy nhân viên",
};
</script>

<template>
  <div ref="listEl" class="transcript-list">
    <div v-if="!turns.length" class="empty-chat">
      Bấm <strong>Bắt đầu cuộc gọi</strong> để kết nối với tổng đài AI Mây Voice (có thể nói bằng Micro hoặc bấm 4 kịch bản mẫu bên dưới).
    </div>

    <div
      v-for="turn in turns"
      :key="turn.id"
      class="bubble-row"
      :class="turn.role"
    >
      <div class="bubble">
        <div class="bubble-head">
          <span class="bubble-role">
            {{ turn.role === "user" ? "Bạn (Khách hàng)" : "Tổng đài AI Mây Voice" }}
          </span>
          <span v-if="turn.interrupted" class="badge-interrupted">Đã ngắt lời</span>
          <button
            v-if="turn.role === 'assistant'"
            type="button"
            class="btn-replay"
            @click="emit('replay', turn.spoken_text || turn.text)"
          >
            🔊 Nghe lại
          </button>
        </div>

        <p class="bubble-text">{{ turn.text }}</p>

        <div v-if="turn.security_flags && turn.security_flags.length" class="security-alert">
          <strong>Cảnh báo bảo mật (Prompt Injection):</strong>
          <ul>
            <li v-for="(flag, idx) in turn.security_flags" :key="idx">{{ flag }}</li>
          </ul>
        </div>

        <div v-if="turn.tool_calls && turn.tool_calls.length" class="tool-chips">
          <span
            v-for="(tc, idx) in turn.tool_calls"
            :key="idx"
            class="tool-chip"
            :class="tc.ok ? 'ok' : 'blocked'"
          >
            {{ toolLabels[tc.name] || tc.name }} · {{ tc.ok ? "OK" : "Chặn" }}
          </span>
        </div>

        <div v-if="turn.latency && turn.latency.total_ms" class="latency-row">
          <span>STT {{ turn.latency.stt_ms ?? 0 }}ms</span>
          <span>LLM+Tool {{ turn.latency.llm_ms ?? 0 }}ms</span>
          <span>TTS đầu {{ turn.latency.tts_first_ms ?? 0 }}ms</span>
          <strong>Tổng {{ turn.latency.total_ms }}ms</strong>
        </div>
      </div>
    </div>

    <div v-if="liveTranscriptPreview" class="bubble-row user preview">
      <div class="bubble">
        <div class="bubble-head">
          <span class="bubble-role">Bạn (vừa nhận diện)</span>
        </div>
        <p class="bubble-text">{{ liveTranscriptPreview }}</p>
      </div>
    </div>
  </div>
</template>
