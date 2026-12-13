<script setup lang="ts">
import { ref } from "vue";
import type { Message, Source } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{ message: Message; disabled: boolean; staffView?: boolean }>();
defineEmits<{
  retry: [message: Message];
  rate: [message: Message, rating: -1 | 1];
  source: [source: Source];
}>();
const copied = ref(false);
async function copy(content: string) {
  try {
    await navigator.clipboard.writeText(content);
    copied.value = true;
    window.setTimeout(() => (copied.value = false), 1800);
  } catch {
    copied.value = false;
  }
}
function formatTime(date: string) {
  return new Intl.DateTimeFormat("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(date));
}
</script>
<template>
  <article class="message-row" :class="message.role">
    <div
      v-if="message.role === 'assistant'"
      class="assistant-avatar"
      aria-label="Trợ lý Mây"
    >
      <AppIcon name="spark" :size="18" />
    </div>
    <div class="message-body">
      <div class="message-label">
        {{
          message.role === "assistant"
            ? "Mây Assistant"
            : message.role === "staff"
              ? "Nhân viên hỗ trợ"
              : message.role === "system"
                ? "Thông báo"
                : staffView
                  ? "Khách hàng"
                  : "Bạn"
        }}<time :datetime="message.created_at">{{
          formatTime(message.created_at)
        }}</time>
      </div>
      <div class="message-content">{{ message.content }}</div>
      <div v-if="message.sources.length" class="source-buttons">
        <button
          v-for="(item, index) in message.sources"
          :key="index"
          @click="$emit('source', item)"
        >
          <AppIcon
            :name="item.type === 'order' ? 'box' : 'book'"
            :size="13"
          />{{ item.title }}<AppIcon name="right" :size="12" />
        </button>
      </div>
      <div
        v-if="message.role === 'assistant' && !staffView"
        class="message-actions"
      >
        <button
          :aria-label="
            message.rating === 1 ? 'Bỏ đánh giá hữu ích' : 'Đánh giá hữu ích'
          "
          :class="{ selected: message.rating === 1 }"
          @click="$emit('rate', message, 1)"
        >
          <AppIcon name="thumb" :size="14" /></button
        ><button
          aria-label="Đánh giá chưa hữu ích"
          :class="{ selected: message.rating === -1 }"
          @click="$emit('rate', message, -1)"
        >
          <AppIcon name="thumb" :size="14" class="rotate" /></button
        ><button @click="copy(message.content)">
          {{ copied ? "Đã sao chép" : "Sao chép" }}</button
        ><span v-if="message.tool_calls"
          >{{ message.tool_calls }} công cụ đã gọi</span
        >
      </div>
      <div
        v-if="
          !staffView &&
          message.role === 'user' &&
          message.turn_status === 'failed'
        "
        class="turn-error"
      >
        <span>{{ message.error_message }}</span><button
          :disabled="disabled"
          @click="$emit('retry', message)"
        >
          <AppIcon name="refresh" :size="13" />Thử lại
        </button>
      </div>
    </div>
  </article>
</template>
