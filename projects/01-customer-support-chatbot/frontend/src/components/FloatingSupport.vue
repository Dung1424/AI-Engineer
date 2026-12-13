<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import { user } from "../services/auth";
import AppIcon from "./AppIcon.vue";
import ChatView from "../views/chat/ChatView.vue";
import "./floating-support.css";

const route = useRoute();
const open = ref(false);
const opened = ref(false);
const launcher = ref<HTMLButtonElement>();
const panel = ref<HTMLElement>();
function show() {
  opened.value = true;
  open.value = true;
  void nextTick(() => panel.value?.focus({ preventScroll: true }));
}
function minimize() {
  open.value = false;
  void nextTick(() => launcher.value?.focus({ preventScroll: true }));
}
watch(
  [() => route.query.support, () => route.query.order_code],
  () => {
    if (route.query.support === "open") show();
  },
  { immediate: true },
);
onMounted(() => window.addEventListener("support-widget-open", show));
onUnmounted(() => window.removeEventListener("support-widget-open", show));
</script>
<template>
  <div class="support-widget">
    <section
      v-if="opened"
      v-show="open"
      id="may-support-widget"
      ref="panel"
      class="support-widget-panel"
      role="dialog"
      aria-label="Chat hỗ trợ Mây"
      tabindex="-1"
      @keydown.esc="minimize"
    >
      <ChatView
        v-if="user?.role === 'customer'"
        :embedded="true"
        :visible="open"
        @close="minimize"
      />
      <div v-else class="widget-guest">
        <header class="widget-chat-header">
          <span class="widget-mark">m</span>
          <div>
            <strong>Mây hỗ trợ</strong
            ><small>Mình có thể giúp gì cho bạn?</small>
          </div>
          <button
            class="icon-button"
            aria-label="Thu gọn chat hỗ trợ"
            @click="minimize"
          >
            <AppIcon name="close" />
          </button>
        </header>
        <div>
          <AppIcon name="chat" :size="38" />
          <h2>Chào bạn, mình là Mây</h2>
          <p>
            Đăng nhập để trò chuyện, tra đơn của bạn hoặc kết nối với nhân viên
            hỗ trợ.
          </p>
          <RouterLink
            class="primary-button"
            :to="{ path: '/login', query: { returnTo: '/chat' } }"
            >Đăng nhập để trò chuyện</RouterLink
          >
        </div>
      </div>
    </section>
    <button
      ref="launcher"
      class="support-widget-launcher"
      :class="{ 'is-open': open }"
      aria-controls="may-support-widget"
      :aria-expanded="open"
      :aria-label="open ? 'Thu gọn chat hỗ trợ' : 'Mở chat hỗ trợ'"
      @click="open ? minimize() : show()"
    >
      <AppIcon :name="open ? 'close' : 'chat'" :size="25" /><span>{{
        open ? "Thu gọn" : "Chat với Mây"
      }}</span>
    </button>
  </div>
</template>
