<script setup lang="ts">
import { ref } from "vue";
import type { ConversationDetail } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  conversation: ConversationDetail | null;
  waiting: boolean;
  loading: boolean;
  isDemo: boolean;
}>();
const emit = defineEmits<{ send: []; handoff: []; resume: [] }>();
const draft = defineModel<string>({ default: "" });
const textarea = ref<HTMLTextAreaElement>();
function keydown(event: KeyboardEvent) {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    emit("send");
  }
}
defineExpose({ focus: () => textarea.value?.focus() });
</script>
<template>
  <div class="composer-area">
    <div v-if="conversation?.status === 'handoff'" class="handoff-card">
      <AppIcon name="user" :size="21" />
      <div>
        <strong>Đã ghi nhận yêu cầu hỗ trợ</strong
        ><span
          >Mã {{ conversation.ticket?.id.slice(0, 8).toUpperCase() }} · Lưu
          local, chưa gửi tới nhân viên thật.</span
        >
      </div>
      <button @click="emit('resume')">Quay lại chatbot</button>
    </div>
    <form v-else class="composer" @submit.prevent="emit('send')">
      <textarea
        ref="textarea"
        v-model="draft"
        rows="2"
        maxlength="2000"
        placeholder="Bạn muốn Mây hỗ trợ điều gì?"
        aria-label="Tin nhắn cho Mây"
        :disabled="waiting || loading"
        @keydown="keydown"
      ></textarea>
      <div class="composer-bottom">
        <span
          ><AppIcon name="chat" :size="14" />{{
            conversation
              ? isDemo
                ? "Luồng mẫu"
                : "Ollama local"
              : "Chọn chế độ trước khi bắt đầu"
          }}</span
        >
        <div>
          <small>{{ draft.length }}/2000</small
          ><button
            class="send-button"
            type="submit"
            aria-label="Gửi tin nhắn"
            :disabled="!draft.trim() || waiting || loading"
          >
            <span v-if="waiting" class="spinner"></span
            ><AppIcon v-else name="arrow" :size="19" />
          </button>
        </div>
      </div>
    </form>
    <div class="composer-caption">
      <span
        >Enter để gửi<span class="caption-dot">·</span>Shift + Enter để xuống
        dòng</span
      ><button
        v-if="conversation && conversation.status !== 'handoff'"
        :disabled="waiting"
        @click="emit('handoff')"
      >
        <AppIcon name="user" :size="13" />Nhờ nhân viên hỗ trợ
      </button>
    </div>
  </div>
</template>
