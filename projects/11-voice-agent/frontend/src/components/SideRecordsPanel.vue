<script setup lang="ts">
import { ref } from "vue";
import { api } from "../services/api";
import type { VoiceCallDetail, WorkspaceData } from "../types";

defineProps<{
  workspace: WorkspaceData | null;
  activeCall: VoiceCallDetail | null;
}>();

const emit = defineEmits<{
  (e: "select-call", callId: string): void;
}>();

const tab = ref<"records" | "history">("records");

function formatMoney(v: number): string {
  return `${v.toLocaleString("vi-VN")}đ`;
}

function orderStatusLabel(status: string): string {
  if (status === "refund_pending") return "Chờ duyệt hoàn tiền";
  return "Chưa xử lý";
}

function callStatusLabel(status: string): string {
  if (status === "active") return "Đang gọi";
  if (status === "transferred") return "Đã chuyển máy";
  return "Đã kết thúc";
}

function intentLabel(intent?: string): string {
  if (intent === "refund") return "Yêu cầu hoàn tiền";
  if (intent === "booking") return "Đặt lịch kỹ thuật";
  if (intent === "order_lookup") return "Tra cứu đơn hàng";
  if (intent === "policy") return "Hỏi chính sách";
  return "Chưa xác định";
}
</script>

<template>
  <aside class="side-panel">
    <div class="side-tabs">
      <button
        type="button"
        class="side-tab"
        :class="{ active: tab === 'records' }"
        @click="tab = 'records'"
      >
        Dữ liệu trực tiếp
      </button>
      <button
        type="button"
        class="side-tab"
        :class="{ active: tab === 'history' }"
        @click="tab = 'history'"
      >
        Lịch sử ({{ workspace?.calls.length ?? 0 }})
      </button>
    </div>

    <div v-if="tab === 'records'" class="side-scroll">
      <section v-if="activeCall && activeCall.dialog_state" class="card dialog-state-card">
        <div class="card-head">
          <h3>Bộ nhớ hội thoại (DialogState)</h3>
          <span
            v-if="activeCall.dialog_state.pending_confirmation"
            class="mini-tag pending"
          >
            Chờ xác nhận lời nói
          </span>
          <span v-else class="mini-tag">{{ intentLabel(activeCall.dialog_state.active_intent) }}</span>
        </div>
        <div class="slot-grid">
          <span>Xưng hô: <b>{{ activeCall.dialog_state.caller_pronoun }}</b></span>
          <span v-if="activeCall.dialog_state.order_id">Mã đơn: <b>{{ activeCall.dialog_state.order_id }}</b></span>
          <span v-if="activeCall.dialog_state.customer_name">Tên: <b>{{ activeCall.dialog_state.customer_name }}</b></span>
          <span v-if="activeCall.dialog_state.phone">SĐT: <b>{{ activeCall.dialog_state.phone }}</b></span>
          <span v-if="activeCall.dialog_state.slot">Giờ hẹn: <b>{{ activeCall.dialog_state.slot }}</b></span>
        </div>
      </section>

      <section v-if="activeCall && activeCall.summary" class="card summary-card">
        <div class="card-head">
          <h3>Tóm tắt sau cuộc gọi</h3>
          <a
            class="link-export"
            :href="api.exportMarkdownUrl(activeCall.id)"
            target="_blank"
            rel="noopener"
          >
            Tải biên bản (.md)
          </a>
        </div>
        <p class="summary-text">{{ activeCall.summary }}</p>
      </section>

      <section class="card">
        <div class="card-head">
          <h3>Phiếu hoàn tiền chờ duyệt</h3>
          <span class="count-pill">{{ workspace?.refund_requests.length ?? 0 }}</span>
        </div>
        <div v-if="!workspace?.refund_requests.length" class="empty-mini">
          Chưa có phiếu hoàn tiền nào được tạo trong phiên này.
        </div>
        <div
          v-for="refItem in workspace?.refund_requests"
          :key="refItem.id"
          class="record-item highlight-amber"
        >
          <div class="record-top">
            <strong>{{ refItem.id }} · {{ refItem.order_id }}</strong>
            <span class="money-tag">{{ formatMoney(refItem.amount_vnd) }}</span>
          </div>
          <div class="record-sub">Trạng thái: Chờ quản lý duyệt (không tự chuyển tiền)</div>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h3>Lịch hẹn kỹ thuật đã đặt</h3>
          <span class="count-pill">{{ workspace?.appointments.length ?? 0 }}</span>
        </div>
        <div v-if="!workspace?.appointments.length" class="empty-mini">
          Chưa có lịch hẹn nào. Khung trống:
          {{
            workspace?.appointment_slots
              .filter((s) => s.available)
              .map((s) => s.slot)
              .slice(0, 3)
              .join(", ")
          }}
        </div>
        <div
          v-for="apt in workspace?.appointments"
          :key="apt.id"
          class="record-item highlight-indigo"
        >
          <div class="record-top">
            <strong>{{ apt.id }} · {{ apt.slot }}</strong>
            <span class="status-ok">Đã xác nhận</span>
          </div>
          <div class="record-sub">{{ apt.customer_name }} · {{ apt.phone }}</div>
          <div class="record-sub">{{ apt.reason }}</div>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h3>Kho đơn hàng DB</h3>
          <span class="count-pill">{{ workspace?.orders.length ?? 0 }}</span>
        </div>
        <div v-for="order in workspace?.orders" :key="order.id" class="record-item">
          <div class="record-top">
            <strong>{{ order.id }} · {{ order.customer_name }}</strong>
            <span v-if="order.customer_tier === 'vip'" class="vip-badge">VIP</span>
          </div>
          <div class="record-sub">
            {{ order.item }} · {{ formatMoney(order.amount_vnd) }} · mua {{ order.days_since_purchase }} ngày
          </div>
          <div class="record-tags">
            <span class="mini-tag" :class="order.payment_status === 'double_charged' ? 'warn' : ''">
              {{ order.payment_status === "double_charged" ? "Trừ tiền 2 lần" : "Đã thanh toán" }}
            </span>
            <span class="mini-tag" :class="order.delivery_status === 'damaged' ? 'warn' : ''">
              {{ order.delivery_status === "damaged" ? "Hàng rách hỏng" : order.delivery_status }}
            </span>
            <span v-if="order.resolution_status !== 'none'" class="mini-tag pending">
              {{ orderStatusLabel(order.resolution_status) }}
            </span>
          </div>
        </div>
      </section>
    </div>

    <div v-else class="side-scroll">
      <div v-if="!workspace?.calls.length" class="empty-mini">Chưa có cuộc gọi nào.</div>
      <button
        v-for="call in workspace?.calls"
        :key="call.id"
        type="button"
        class="history-item"
        :class="{ selected: activeCall?.id === call.id }"
        @click="emit('select-call', call.id)"
      >
        <div class="record-top">
          <strong>{{ call.id }}</strong>
          <span class="mini-tag">{{ callStatusLabel(call.status) }}</span>
        </div>
        <div class="record-sub">
          {{ call.mode === "cloudflare" ? "Cloudflare AI" : "Offline mẫu" }} · Ngắt lời:
          {{ call.barge_in_count }}
        </div>
      </button>
    </div>
  </aside>
</template>
