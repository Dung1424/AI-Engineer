<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import AppIcon from "../../components/AppIcon.vue";
import ChatComposer from "../../components/ChatComposer.vue";
import ConversationSidebar from "../../components/ConversationSidebar.vue";
import MessageBubble from "../../components/MessageBubble.vue";
import StoreContext from "../../components/StoreContext.vue";
import WelcomeScreen from "../../components/WelcomeScreen.vue";
import { useChat } from "../../composables/useChat";
import { useChatScroll } from "../../composables/useChatScroll";
import type { Source } from "../../types";
import { user, logout as logoutSession } from "../../services/auth";
const props = withDefaults(
  defineProps<{ embedded?: boolean; visible?: boolean }>(),
  {
    visible: true,
  },
);
defineEmits<{ close: [] }>();
const route = useRoute();
const orderCode = computed(() =>
  typeof route.query.order_code === "string" &&
  /^MAY-[0-9]{4}$/.test(route.query.order_code)
    ? route.query.order_code
    : null,
);
const chat = useChat(user.value?.id);
const {
  conversations,
  total,
  active,
  activeId,
  store,
  error,
  loading,
  starting,
  sending,
  pendingIds,
  connection,
  failedSend,
  supportBusy,
  supportRetry,
} = chat;
const draft = ref("");
const sidebarOpen = ref(false);
const contextOpen = ref(false);
const selectedSource = ref<Source | null>(null);
const messageArea = ref<HTMLElement>();
const composer = ref<InstanceType<typeof ChatComposer>>();
const renameDialog = ref<HTMLDialogElement>();
const renameTitle = ref("");
const waiting = computed(() =>
  Boolean(
    sending.value ||
    active.value?.messages.some((row) => row.turn_status === "running"),
  ),
);
const { onScroll } = useChatScroll(
  messageArea,
  () => active.value?.id,
  () => active.value?.messages.length,
  () => waiting.value,
  () => props.visible,
);
onMounted(() => chat.initialize());
watch(activeId, () => {
  draft.value = "";
  selectedSource.value = null;
  sidebarOpen.value = false;
});
async function logout() {
  try {
    await logoutSession();
  } catch (cause) {
    error.value =
      cause instanceof Error
        ? cause.message
        : "Chưa đăng xuất được. Vui lòng thử lại.";
  }
}
async function openNew() {
  const id = await chat.create();
  if (id) {
    await nextTick();
    composer.value?.focus();
  }
}
async function selectConversation(id: string) {
  sidebarOpen.value = false;
  await chat.select(id);
}
async function submit(content = draft.value) {
  if (
    !content.trim() ||
    waiting.value ||
    starting.value ||
    loading.value ||
    active.value?.status === "resolved"
  )
    return;
  const value = content.trim();
  const originId = activeId.value;
  draft.value = "";
  const sent = await chat.send(value);
  if (!sent && (!originId || activeId.value === originId) && !draft.value)
    draft.value = value;
  await nextTick();
  composer.value?.focus();
}
async function retrySend() {
  if (await chat.retrySend()) draft.value = "";
}
async function showRename() {
  if (active.value) {
    renameTitle.value = active.value.title;
    renameDialog.value?.showModal();
  }
}
async function saveRename() {
  if (activeId.value && renameTitle.value.trim()) {
    await chat.rename(activeId.value, renameTitle.value);
    renameDialog.value?.close();
  }
}
async function deleteConversation(id: string) {
  if (window.confirm("Xóa cuộc trò chuyện và các tin nhắn của nó?"))
    await chat.remove(id);
}
function viewSource(source: Source) {
  selectedSource.value = source;
  contextOpen.value = true;
}
async function loadMore() {
  try {
    await chat.refreshList(true);
  } catch {
    error.value = "Chưa tải được thêm hội thoại.";
  }
}
</script>
<template>
  <div class="workspace" :class="{ 'chat-embedded': embedded }">
    <button
      v-if="embedded && sidebarOpen"
      class="widget-history-close"
      aria-label="Quay lại chat"
      @click="sidebarOpen = false"
    >
      ← Quay lại
    </button>
    <div
      v-if="sidebarOpen"
      class="mobile-scrim"
      @click="sidebarOpen = false"
    ></div>
    <ConversationSidebar
      v-if="!embedded || sidebarOpen"
      :conversations="conversations"
      :total="total"
      :active-id="activeId"
      :pending-ids="pendingIds"
      :open="sidebarOpen"
      :starting="starting"
      @new="openNew()"
      @select="selectConversation"
      @remove="deleteConversation"
      @more="loadMore"
    />
    <main class="main-panel">
      <header v-if="embedded" class="widget-chat-header">
        <span class="widget-mark">m</span>
        <div>
          <strong>Mây hỗ trợ</strong
          ><small>{{
            active?.status === "staff_active"
              ? "Nhân viên đang hỗ trợ bạn"
              : active?.status === "waiting_staff"
                ? "Đang chờ nhân viên tiếp nhận"
                : "Luôn sẵn lòng lắng nghe"
          }}</small>
        </div>
        <button
          class="icon-button"
          aria-label="Lịch sử trò chuyện"
          @click="sidebarOpen = !sidebarOpen"
        >
          <AppIcon name="clock" :size="18" />
        </button>
        <button
          class="icon-button"
          aria-label="Cuộc trò chuyện mới"
          :disabled="starting"
          @click="openNew"
        >
          <AppIcon name="plus" :size="18" />
        </button>
        <button
          class="icon-button"
          aria-label="Thu gọn chat hỗ trợ"
          @click="$emit('close')"
        >
          <AppIcon name="close" :size="19" />
        </button>
      </header>
      <header v-else class="workspace-header">
        <div class="header-start">
          <button
            class="icon-button mobile-menu"
            aria-label="Mở danh sách hội thoại"
            @click="sidebarOpen = true"
          >
            <AppIcon name="menu" />
          </button>
          <div class="header-breadcrumb">
            Ứng dụng<span>/</span><strong>Trợ lý khách hàng</strong>
          </div>
        </div>
        <div class="header-actions">
          <RouterLink class="chat-shop-link" to="/shop">Cửa hàng ↗</RouterLink>
          <RouterLink class="chat-shop-link" to="/orders"
            >Đơn của tôi</RouterLink
          >
          <span class="private-label"
            ><AppIcon name="shield" :size="14" />{{ user?.email }}</span
          ><button
            class="icon-button info-toggle"
            aria-label="Thông tin cửa hàng"
            @click="contextOpen = !contextOpen"
          >
            <AppIcon name="info" /></button
          ><button class="text-button" @click="logout">Đăng xuất</button>
        </div>
      </header>
      <div v-if="!embedded" class="chat-heading">
        <div>
          <div class="heading-topline">
            <span class="live-dot"></span>MÂY STORE ASSISTANT
          </div>
          <h1>{{ active?.title ?? "Hỗ trợ, theo cách gần gũi hơn." }}</h1>
          <p>
            {{
              active
                ? "Tiếp tục câu chuyện của bạn cùng Mây."
                : "Thông tin rõ ràng. Câu trả lời có nơi đối chiếu."
            }}
          </p>
        </div>
        <button
          v-if="active"
          class="icon-button rename-button"
          aria-label="Đổi tên cuộc trò chuyện"
          @click="showRename"
        >
          <AppIcon name="edit" :size="18" />
        </button>
      </div>
      <div v-if="orderCode" class="conversation-notice order-action-notice">
        <span>Bạn cần kiểm tra đơn {{ orderCode }}?</span>
        <button
          class="outline-button"
          :disabled="
            waiting ||
            loading ||
            starting ||
            Boolean(active && active.status !== 'active')
          "
          @click="chat.lookupOrder(orderCode)"
        >
          Tra trạng thái đơn
        </button>
      </div>
      <div v-if="error" class="error-banner" role="alert">
        <AppIcon name="info" :size="17" /><span>{{ error }}</span
        ><button
          class="icon-button"
          aria-label="Ẩn thông báo lỗi"
          @click="error = ''"
        >
          <AppIcon name="close" :size="16" />
        </button>
      </div>
      <div
        v-if="active && active.provider !== 'cloudflare'"
        class="conversation-notice"
      >
        {{
          active.provider === "demo"
            ? "Hội thoại mẫu đã lưu, không gọi AI."
            : "Hội thoại local đã lưu."
        }}
        Tạo cuộc trò chuyện mới để dùng trợ lý hiện tại.
      </div>
      <section
        ref="messageArea"
        class="chat-scroll"
        aria-label="Nội dung hội thoại"
        aria-live="polite"
        @scroll="onScroll"
      >
        <div v-if="loading && !active" class="loading-state">
          <span class="spinner"></span>Đang mở cuộc trò chuyện…
        </div>
        <WelcomeScreen
          v-else-if="!active?.messages.length"
          :has-conversation="Boolean(active)"
          :busy="starting"
          @query="submit"
          @start="openNew"
        />
        <div v-else class="message-list">
          <div class="day-divider"><span>Cuộc trò chuyện của bạn</span></div>
          <MessageBubble
            v-for="message in active.messages"
            :key="message.id"
            :message="message"
            :disabled="waiting"
            @retry="(value) => chat.send(value.content, value)"
            @rate="chat.rate"
            @source="viewSource"
          />
          <div
            v-if="waiting && active.status === 'active'"
            class="typing-indicator"
            role="status"
          >
            <div class="assistant-avatar">
              <AppIcon name="spark" :size="17" />
            </div>
            <span><i></i><i></i><i></i></span
            ><small>Mây đang xử lý yêu cầu…</small>
          </div>
        </div>
      </section>
      <p v-if="connection" class="support-connection" role="status">
        {{ connection }} Đang thử kết nối lại…
      </p>
      <div
        v-if="failedSend?.id === activeId"
        class="support-connection"
        role="alert"
      >
        Chưa xác nhận được tin nhắn đã gửi. Nội dung được giữ để thử lại.
        <button :disabled="sending" @click="retrySend">Thử gửi lại</button>
      </div>
      <div
        v-if="supportRetry?.id === activeId && !supportBusy"
        class="support-connection"
        role="alert"
      >
        Chưa xác nhận được thao tác hỗ trợ.
        <button
          @click="
            supportRetry?.kind === 'handoff' ? chat.handoff() : chat.resume()
          "
        >
          Thử lại thao tác
        </button>
      </div>
      <ChatComposer
        ref="composer"
        v-model="draft"
        :conversation="active"
        :waiting="waiting"
        :loading="
          loading ||
          starting ||
          supportBusy ||
          Boolean(failedSend?.id === activeId) ||
          Boolean(supportRetry?.id === activeId)
        "
        @send="submit()"
        @handoff="chat.handoff"
        @resume="chat.resume"
      />
    </main>
    <StoreContext
      v-if="!embedded || contextOpen"
      :open="contextOpen"
      :source="selectedSource"
      :store="store"
      @close="contextOpen = false"
      @clear-source="selectedSource = null"
    />
    <dialog ref="renameDialog" class="rename-dialog">
      <form @submit.prevent="saveRename">
        <span class="eyebrow">SẮP XẾP HỘI THOẠI</span>
        <h2>Đổi tên cuộc trò chuyện</h2>
        <label
          >Tên cuộc trò chuyện<input
            v-model="renameTitle"
            maxlength="100"
            required
            autofocus
        /></label>
        <div class="dialog-actions">
          <button
            type="button"
            class="text-button"
            @click="renameDialog?.close()"
          >
            Hủy</button
          ><button class="primary-button" type="submit">Lưu tên</button>
        </div>
      </form>
    </dialog>
  </div>
</template>
