<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import MessageBubble from "../../components/MessageBubble.vue";
import AppIcon from "../../components/AppIcon.vue";
import StoreContext from "../../components/StoreContext.vue";
import { useSupport } from "../../composables/useSupport";
import { useChatScroll } from "../../composables/useChatScroll";
import { user, logout } from "../../services/auth";
import { api } from "../../services/api";
import type { Source, StoreInfo } from "../../types";
import type { InboxView } from "../../services/support";
import "./support.css";
const support = useSupport();
const {
  view,
  tickets,
  counts,
  nextCursor,
  selectedId,
  detail,
  error,
  connection,
  loading,
  busy,
  pending,
} = support;
const draft = ref("");
const drafts = new Map<string, string>();
const messages = ref<HTMLElement>();
const { onScroll } = useChatScroll(
  messages,
  () => detail.value?.id,
  () => detail.value?.messages.length,
);
const source = ref<Source | null>(null);
const sourceOpen = ref(false);
const store = ref<StoreInfo | null>(null);
const tabs: { id: InboxView; label: string }[] = [
  { id: "waiting", label: "Chờ tiếp nhận" },
  {
    id: "mine",
    label: user.value?.role === "admin" ? "Đang xử lý" : "Tôi phụ trách",
  },
  { id: "closed", label: "Đã kết thúc" },
];
const selected = computed(() => detail.value?.selected_ticket);
const canReply = computed(
  () =>
    selected.value?.status === "assigned" &&
    detail.value?.ticket?.id === selected.value.id &&
    (user.value?.role === "admin" ||
      selected.value.assignee_id === user.value?.id),
);
const statusLabel = (status?: string) =>
  ({
    waiting: "Chờ tiếp nhận",
    assigned: "Đang hỗ trợ",
    resolved: "Đã kết thúc",
    cancelled: "Khách đã hủy chờ",
  })[status ?? ""] ?? "";
const formatDate = (date: string) =>
  new Intl.DateTimeFormat("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(date));
watch(selectedId, (id, previous) => {
  if (previous) drafts.set(previous, draft.value);
  draft.value = id ? (drafts.get(id) ?? "") : "";
  sourceOpen.value = false;
});
onMounted(async () => {
  await support.poll();
  try {
    store.value = await api.store();
  } catch {
    /* Nguồn lịch sử vẫn xem được khi store tạm lỗi. */
  }
});
async function send() {
  const id = selectedId.value,
    content = draft.value.trim();
  if (!canReply.value || !content || content.length > 2000 || pending.value)
    return;
  if (await support.act("messages", content)) {
    drafts.delete(id!);
    if (selectedId.value === id) draft.value = "";
  }
}
async function retry() {
  const command = pending.value;
  if ((await support.retry()) && command?.action === "messages") {
    drafts.delete(command.ticketId);
    if (selectedId.value === command.ticketId) draft.value = "";
  }
}
async function signOut() {
  try {
    await logout();
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa đăng xuất được.";
  }
}
function keydown(event: KeyboardEvent) {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    void send();
  }
}
</script>
<template>
  <div class="support-layout">
    <header class="support-header">
      <div class="support-brand">
        <span class="support-logo">mây</span><span>KHÔNG GIAN HỖ TRỢ</span>
      </div>
      <div>
        <span class="workspace-environment support-environment"
          ><span></span>Cửa hàng thực hành</span
        >
        <RouterLink v-if="user?.role === 'admin'" to="/admin/products"
          >Khu quản trị</RouterLink
        ><span class="support-account"
          ><span class="workspace-avatar">{{
            user?.email?.charAt(0).toUpperCase()
          }}</span
          >{{ user?.email }}</span
        ><button
          class="support-signout"
          aria-label="Đăng xuất"
          @click="signOut"
        >
          <AppIcon name="logout" :size="17" /><span>Đăng xuất</span>
        </button>
      </div>
    </header>
    <div v-if="error" class="support-notice error" role="alert">
      {{ error }}
    </div>
    <div v-if="connection" class="support-notice" role="status">
      {{ connection }} Đang tự kết nối lại…
      <button @click="support.poll">Thử kết nối</button>
    </div>
    <div v-if="pending && !busy" class="support-notice" role="alert">
      Thao tác trước chưa rõ kết quả; thử lại sẽ dùng cùng mã yêu cầu.<button
        @click="retry"
      >
        Thử lại thao tác
      </button>
    </div>
    <div class="support-columns" :class="{ 'has-selection': selectedId }">
      <aside class="support-inbox">
        <div class="support-inbox-heading">
          <span class="eyebrow">CHĂM SÓC KHÁCH HÀNG</span>
          <h1>Hộp thư hỗ trợ</h1>
          <p>Tiếp nhận từng yêu cầu, giữ trọn cuộc trò chuyện.</p>
        </div>
        <nav class="support-tabs" aria-label="Lọc yêu cầu hỗ trợ">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            :aria-pressed="view === tab.id"
            @click="support.switchView(tab.id)"
          >
            {{ tab.label }} <span>{{ counts[tab.id] }}</span>
          </button>
        </nav>
        <div class="support-ticket-list" aria-label="Danh sách yêu cầu">
          <button
            v-for="ticket in tickets"
            :key="ticket.id"
            class="support-ticket"
            :class="{ selected: selectedId === ticket.id }"
            @click="support.select(ticket.id)"
          >
            <div>
              <span class="support-status" :class="ticket.status">{{
                statusLabel(ticket.status)
              }}</span><time>{{ formatDate(ticket.created_at) }}</time>
            </div>
            <strong>{{ ticket.title }}</strong><span class="support-customer">{{
              ticket.customer_email
            }}</span>
            <p>{{ ticket.reason }}</p>
            <small>#{{ ticket.id.slice(0, 8).toUpperCase() }}</small>
          </button>
          <div v-if="!tickets.length" class="support-list-empty">
            <span class="inbox-empty-icon"
              ><AppIcon name="check" :size="26" /></span
            ><strong>{{
              view === "waiting"
                ? "Chưa có yêu cầu chờ"
                : view === "mine"
                  ? "Chưa có yêu cầu đang xử lý"
                  : "Chưa có yêu cầu đã kết thúc"
            }}</strong>
            <p>Danh sách tự cập nhật khi có thay đổi.</p>
          </div>
          <button
            v-if="nextCursor"
            class="support-load-more"
            @click="
              support
                .refreshList(true)
                .catch((cause) => (error = String(cause)))
            "
          >
            Xem thêm yêu cầu
          </button>
        </div>
        <footer>
          <span class="support-live-dot"></span> Tự cập nhật mỗi 3 giây
        </footer>
      </aside>
      <main class="support-thread">
        <div v-if="loading" class="support-empty" role="status">
          Đang tải hội thoại…
        </div>
        <template v-else-if="detail && selected">
          <header class="support-thread-header">
            <button class="support-back" @click="support.clearSelection">
              ← Hộp thư
            </button>
            <div>
              <span class="eyebrow"
                >YÊU CẦU #{{ selected.id.slice(0, 8).toUpperCase() }}</span
              >
              <h2>{{ detail.title }}</h2>
              <span class="support-status" :class="selected.status">{{
                statusLabel(selected.status)
              }}</span>
            </div>
            <button
              v-if="selected.status === 'waiting'"
              class="primary-button"
              :disabled="busy || Boolean(pending)"
              @click="support.act('claim')"
            >
              Tiếp nhận yêu cầu
            </button>
          </header>
          <div class="support-reason">
            <strong>Lý do hỗ trợ</strong>
            <p>{{ selected.reason }}</p>
            <span v-if="selected.status === 'assigned' && !canReply"
              >Một nhân viên khác đang phụ trách yêu cầu này.</span
            ><span v-if="detail.ticket?.id !== selected.id"
              >Đây là lần hỗ trợ cũ; các tin nhắn mới vẫn được hiển thị trong
              lịch sử hội thoại.</span
            >
          </div>
          <section
            ref="messages"
            class="support-messages"
            aria-label="Hội thoại hỗ trợ"
            @scroll="onScroll"
          >
            <MessageBubble
              v-for="message in detail.messages"
              :key="message.id"
              :message="message"
              :disabled="true"
              :staff-view="true"
              @source="
                source = $event;
                sourceOpen = true;
              "
            />
          </section>
          <div v-if="canReply" class="support-reply">
            <form @submit.prevent="send">
              <label for="staff-reply">Trả lời khách hàng</label
              ><textarea
                id="staff-reply"
                v-model="draft"
                rows="3"
                maxlength="2000"
                placeholder="Viết lời hỗ trợ cho khách…"
                :disabled="busy || Boolean(pending)"
                @keydown="keydown"
              ></textarea>
              <div>
                <small
                  >Enter để gửi · Shift + Enter xuống dòng
                  <span>{{ draft.length }}/2000</span></small
                ><button
                  class="primary-button"
                  :disabled="!draft.trim() || busy || Boolean(pending)"
                >
                  Gửi trả lời ↗
                </button>
              </div>
            </form>
            <div class="support-resolution">
              <span>Hoàn tất cuộc trao đổi?</span
              ><button
                :disabled="busy || Boolean(pending)"
                @click="support.act('resolve', undefined, 'bot')"
              >
                Chuyển về chatbot</button
              ><button
                :disabled="busy || Boolean(pending)"
                @click="support.act('resolve', undefined, 'resolved')"
              >
                Kết thúc hỗ trợ
              </button>
            </div>
          </div>
          <div v-else class="support-read-only">
            {{
              selected.status === "waiting"
                ? "Tiếp nhận yêu cầu để bắt đầu trả lời khách."
                : selected.status === "assigned"
                  ? "Chỉ người phụ trách hoặc quản trị viên được trả lời."
                  : "Yêu cầu đã kết thúc. Bạn có thể xem lại lịch sử trao đổi."
            }}
          </div>
        </template>
        <div v-else class="support-empty">
          <span class="support-empty-icon"
            ><AppIcon name="headphones" :size="34" /></span
          ><span class="eyebrow">SẴN SÀNG LẮNG NGHE</span>
          <h2>Mỗi yêu cầu, một cuộc trò chuyện</h2>
          <p>
            Chọn yêu cầu bên trái để xem ngữ cảnh<br />và tiếp tục hỗ trợ khách
            hàng.
          </p>
          <div>
            <span>01 · Xem lịch sử</span><span>02 · Tiếp nhận</span
            ><span>03 · Trả lời khách</span>
          </div>
        </div>
      </main>
    </div>
    <StoreContext
      v-if="sourceOpen"
      :open="sourceOpen"
      :source="source"
      :store="store"
      @close="sourceOpen = false"
      @clear-source="source = null"
    />
  </div>
</template>
