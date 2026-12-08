<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import AppIcon from "./components/AppIcon.vue";
import ChatComposer from "./components/ChatComposer.vue";
import ConversationSidebar from "./components/ConversationSidebar.vue";
import MessageBubble from "./components/MessageBubble.vue";
import ModeDialog from "./components/ModeDialog.vue";
import StoreContext from "./components/StoreContext.vue";
import WelcomeScreen from "./components/WelcomeScreen.vue";
import { useChat } from "./composables/useChat";
import type { Provider, Source } from "./types";
const chat = useChat();
const {
  conversations,
  total,
  active,
  activeId,
  system,
  store,
  error,
  loading,
  starting,
  sending,
  pendingIds,
} = chat;
const draft = ref("");
const queuedDraft = ref("");
const modeDialog = ref(false);
const initialProvider = ref<Provider>("ollama");
const sidebarOpen = ref(false);
const contextOpen = ref(false);
const selectedSource = ref<Source | null>(null);
const messageArea = ref<HTMLElement>();
const composer = ref<InstanceType<typeof ChatComposer>>();
const renameDialog = ref<HTMLDialogElement>();
const renameTitle = ref("");
const copied = ref(false);
const isDemo = computed(
  () => (active.value?.provider ?? initialProvider.value) === "demo",
);
const waiting = computed(() =>
  Boolean(
    sending.value ||
    active.value?.messages.some((row) => row.turn_status === "running"),
  ),
);
onMounted(() => chat.initialize());
watch(activeId, () => {
  draft.value = "";
  selectedSource.value = null;
  sidebarOpen.value = false;
});
watch(
  () => [active.value?.messages.length, waiting.value],
  async () => {
    await nextTick();
    messageArea.value?.scrollTo({
      top: messageArea.value.scrollHeight,
      behavior: "smooth",
    });
  },
);
function openNew(provider: Provider = "ollama") {
  initialProvider.value = provider;
  modeDialog.value = true;
}
async function createConversation(provider: Provider) {
  initialProvider.value = provider;
  const queued = queuedDraft.value;
  const id = await chat.create(provider);
  if (id) {
    modeDialog.value = false;
    draft.value = queued;
    queuedDraft.value = "";
    await nextTick();
    composer.value?.focus();
  }
}
async function submit(content = draft.value) {
  if (!content.trim() || waiting.value || active.value?.status === "handoff")
    return;
  // Chưa có hội thoại thì chọn chế độ rõ ràng trước khi gửi.
  if (!activeId.value) {
    queuedDraft.value = content.trim();
    openNew(initialProvider.value);
    return;
  }
  const value = content.trim();
  draft.value = "";
  const sent = await chat.send(value, initialProvider.value);
  if (!sent) draft.value = value;
  await nextTick();
  composer.value?.focus();
}
function suggestion(value: string) {
  if (active.value) void submit(value);
  else {
    queuedDraft.value = value;
    openNew(initialProvider.value);
  }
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
async function copySample(code: string, email: string) {
  draft.value = `Kiểm tra giúp tôi đơn ${code}, email ${email}.`;
  copied.value = true;
  await nextTick();
  composer.value?.focus();
  window.setTimeout(() => (copied.value = false), 2000);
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
  <div class="workspace">
    <div
      v-if="sidebarOpen"
      class="mobile-scrim"
      @click="sidebarOpen = false"
    ></div>
    <ConversationSidebar
      :conversations="conversations"
      :total="total"
      :active-id="activeId"
      :pending-ids="pendingIds"
      :open="sidebarOpen"
      @new="openNew(system?.default_provider ?? 'ollama')"
      @select="chat.select"
      @remove="deleteConversation"
      @more="loadMore"
    />
    <main class="main-panel">
      <header class="workspace-header">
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
          <span class="private-label"
            ><AppIcon name="shield" :size="14" />Phiên riêng tư</span
          ><button
            class="icon-button info-toggle"
            aria-label="Thông tin cửa hàng"
            @click="contextOpen = !contextOpen"
          >
            <AppIcon name="info" /></button
          ><span class="header-avatar">D</span>
        </div>
      </header>
      <div class="chat-heading">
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
      <div v-if="active" class="mode-strip" :class="{ demo: isDemo }">
        <span class="mode-dot"></span
        ><strong>{{ isDemo ? "Thử luồng mẫu" : "Model local · Ollama" }}</strong
        ><span>{{
          isDemo
            ? "Kịch bản cố định, không gọi LLM"
            : (system?.model ?? "Chưa cấu hình model")
        }}</span>
      </div>
      <section
        ref="messageArea"
        class="chat-scroll"
        aria-label="Nội dung hội thoại"
        aria-live="polite"
      >
        <div v-if="loading && !active" class="loading-state">
          <span class="spinner"></span>Đang mở cuộc trò chuyện…
        </div>
        <WelcomeScreen
          v-else-if="!active?.messages.length"
          :has-conversation="Boolean(active)"
          @query="suggestion"
          @start="openNew"
        />
        <div v-else class="message-list">
          <div class="day-divider"><span>Cuộc trò chuyện của bạn</span></div>
          <MessageBubble
            v-for="message in active.messages"
            :key="message.id"
            :message="message"
            :disabled="waiting"
            @retry="
              (value) => chat.send(value.content, active!.provider, value)
            "
            @rate="chat.rate"
            @source="viewSource"
          />
          <div v-if="waiting" class="typing-indicator" role="status">
            <div class="assistant-avatar">
              <AppIcon name="spark" :size="17" />
            </div>
            <span><i></i><i></i><i></i></span
            ><small>Mây đang xử lý yêu cầu…</small>
          </div>
        </div>
      </section>
      <ChatComposer
        ref="composer"
        v-model="draft"
        :conversation="active"
        :waiting="waiting"
        :loading="loading"
        :is-demo="isDemo"
        @send="submit()"
        @handoff="chat.handoff"
        @resume="chat.resume"
      />
    </main>
    <StoreContext
      :open="contextOpen"
      :source="selectedSource"
      :store="store"
      :system="system"
      :copied="copied"
      @close="contextOpen = false"
      @clear-source="selectedSource = null"
      @sample="copySample"
    />
    <ModeDialog
      :open="modeDialog"
      :busy="starting"
      :system="system"
      :initial="initialProvider"
      @close="modeDialog = false"
      @create="createConversation"
    />
    <dialog ref="renameDialog" class="mode-dialog rename-dialog">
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
