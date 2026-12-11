<script setup lang="ts">
import { computed, ref } from "vue";
import type { Conversation } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  conversations: Conversation[];
  total: number;
  activeId: string | null;
  pendingIds: string[];
  open: boolean;
  starting: boolean;
}>();
defineEmits<{
  new: [];
  select: [id: string];
  remove: [id: string];
  more: [];
}>();
const search = ref("");
const visibleConversations = computed(() =>
  props.conversations.filter((row) =>
    row.title
      .toLocaleLowerCase("vi")
      .includes(search.value.toLocaleLowerCase("vi")),
  ),
);
</script>
<template>
  <aside class="sidebar" :class="{ open: open }" aria-label="Lịch sử hội thoại">
    <a class="brand" href="/" aria-label="Mây Support — Trang chủ"
      ><div class="brand-mark">m<span>·</span></div>
      <div>Mây<span>SUPPORT WORKSPACE</span></div></a
    >
    <button class="new-chat" :disabled="starting" @click="$emit('new')">
      <AppIcon name="plus" :size="18" />Cuộc trò chuyện mới<kbd>+</kbd>
    </button>
    <label class="history-search"
      ><AppIcon name="search" :size="16" /><input
        v-model="search"
        placeholder="Tìm cuộc trò chuyện"
        aria-label="Tìm cuộc trò chuyện"
    /></label>
    <div class="sidebar-section-label">
      HỘI THOẠI<span>{{ total }}</span>
    </div>
    <nav class="conversation-list" aria-label="Danh sách cuộc trò chuyện">
      <div v-if="!visibleConversations.length" class="empty-history">
        {{
          search
            ? "Không có kết quả phù hợp."
            : "Một cuộc trò chuyện mới,\nmột vấn đề được giải quyết."
        }}
      </div>
      <div
        v-for="conversation in visibleConversations"
        :key="conversation.id"
        class="conversation-item"
        :class="{ active: activeId === conversation.id }"
      >
        <button
          class="conversation-select"
          :aria-current="activeId === conversation.id ? 'page' : undefined"
          @click="$emit('select', conversation.id)"
        >
          <AppIcon name="chat" :size="16" /><span>{{ conversation.title }}</span
          ><i
            v-if="pendingIds.includes(conversation.id)"
            class="pending-dot"
          ></i>
        </button>
        <button
          class="delete-conversation"
          aria-label="Xóa cuộc trò chuyện"
          :disabled="pendingIds.includes(conversation.id)"
          @click="$emit('remove', conversation.id)"
        >
          <AppIcon name="trash" :size="14" />
        </button>
      </div>
      <button
        v-if="conversations.length < total"
        class="load-more"
        @click="$emit('more')"
      >
        Tải thêm hội thoại
      </button>
    </nav>
    <div class="sidebar-bottom">
      <div class="local-indicator"><span></span>Không gian học tập local</div>
      <div class="workspace-person">
        <div class="person-avatar">D</div>
        <div>
          <strong>Không gian của bạn</strong
          ><span>Lịch sử theo trình duyệt</span>
        </div>
        <AppIcon name="shield" :size="17" />
      </div>
    </div>
  </aside>
</template>
