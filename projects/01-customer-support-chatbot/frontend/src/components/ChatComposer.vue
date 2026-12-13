<script setup lang="ts">
import { ref } from "vue";
import type { ConversationDetail } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  conversation: ConversationDetail | null;
  waiting: boolean;
  loading: boolean;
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
    <div
      v-if="conversation && conversation.status !== 'active'"
      class="handoff-card"
      role="status"
    >
      <AppIcon name="user" :size="21" />
      <div>
        <strong>{{
          conversation.status === "waiting_staff"
            ? "Đang chờ nhân viên"
            : conversation.status === "staff_active"
              ? "Nhân viên đang hỗ trợ"
              : "Đã kết thúc hỗ trợ"
        }}</strong>
        <span>{{
          conversation.status === "waiting_staff"
            ? "Bạn có thể gửi thêm thông tin trong lúc chờ tiếp nhận."
            : conversation.status === "staff_active"
              ? "Tin nhắn được gửi tới nhân viên; bot đang tạm dừng."
              : "Quay lại chatbot hoặc gửi yêu cầu hỗ trợ mới để tiếp tục."
        }}</span>
      </div>
      <button
        v-if="conversation.status !== 'staff_active'"
        :disabled="loading"
        @click="emit('resume')"
      >
        Quay lại chatbot
      </button>
    </div>
    <form
      v-if="conversation?.status !== 'resolved'"
      class="composer"
      @submit.prevent="emit('send')"
    >
      <textarea
        ref="textarea"
        v-model="draft"
        rows="2"
        maxlength="2000"
        :placeholder="
          conversation && conversation.status !== 'active'
            ? 'Nhắn cho nhân viên hỗ trợ…'
            : 'Bạn muốn Mây hỗ trợ điều gì?'
        "
        aria-label="Tin nhắn cho Mây"
        :disabled="waiting || loading"
        @keydown="keydown"
      ></textarea>
      <div class="composer-bottom">
        <span><AppIcon name="chat" :size="14" />Tin nhắn của bạn</span>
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
        v-if="
          conversation && ['active', 'resolved'].includes(conversation.status)
        "
        :disabled="loading"
        @click="emit('handoff')"
      >
        <AppIcon name="user" :size="13" />Nhờ nhân viên hỗ trợ
      </button>
    </div>
  </div>
</template>
