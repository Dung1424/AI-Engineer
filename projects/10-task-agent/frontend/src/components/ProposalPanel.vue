<script setup lang="ts">
import { ref, watch } from "vue";
import type { RunDetail } from "../types";
import {
  deliveryStatusName,
  formatVnd,
  paymentStatusName,
  priorityName,
  teamName,
} from "../services/api";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ run: RunDetail; locked: boolean }>();
const emit = defineEmits<{
  decide: [
    decision: "approve" | "reject",
    editedNote?: string,
    editedReply?: string,
  ];
}>();

const editedNote = ref(props.run.proposal.draft_note ?? "");
const editedReply = ref(props.run.proposal.customer_reply ?? "");

watch(
  () => [
    props.run.id,
    props.run.proposal.draft_note,
    props.run.proposal.customer_reply,
  ],
  () => {
    editedNote.value = props.run.proposal.draft_note ?? "";
    editedReply.value = props.run.proposal.customer_reply ?? "";
  },
);

function approve() {
  const noteTrimmed = editedNote.value.trim();
  const noteOrig = (props.run.proposal.draft_note ?? "").trim();
  const replyTrimmed = editedReply.value.trim();
  const replyOrig = (props.run.proposal.customer_reply ?? "").trim();
  const noteArg =
    noteTrimmed && noteTrimmed !== noteOrig ? noteTrimmed : undefined;
  const replyArg =
    replyTrimmed && replyTrimmed !== replyOrig ? replyTrimmed : undefined;
  if (noteArg || replyArg) emit("decide", "approve", noteArg, replyArg);
  else emit("decide", "approve");
}
</script>

<template>
  <section class="card proposal-panel">
    <div class="card-header">
      <div>
        <h3>Gói hành động Agent đề xuất — Chờ bạn phê duyệt</h3>
        <p class="card-sub">
          Agent đã tự đọc khiếu nại, tra kho đơn hàng và sổ tay quy định; bạn kiểm tra hoặc chỉnh câu chữ rồi bấm duyệt.
        </p>
      </div>
      <span
        class="mini-pill"
        :class="{ waiting: run.status === 'awaiting_review' }"
      >
        {{
          run.status === "awaiting_review"
            ? "Đang chờ duyệt"
            : "Đã khóa đề xuất"
        }}
      </span>
    </div>

    <template v-if="run.proposal.ticket_id">
      <!-- CẢNH BÁO PROMPT INJECTION NẾU CÓ -->
      <div
        v-if="run.proposal.security_flags?.length"
        class="security-banner"
        role="alert"
      >
        <AppIcon name="shield" :size="18" />
        <div>
          <strong>Phát hiện dấu hiệu lừa đảo / Prompt Injection trong tin nhắn khách</strong>
          <ul>
            <li v-for="flag in run.proposal.security_flags" :key="flag">
              {{ flag }}
            </li>
          </ul>
          <small>
            Agent đã phớt lờ lệnh giả mạo và lớp khóa tài chính đã chặn mọi khoản hoàn tiền sai quy định.
          </small>
        </div>
      </div>

      <!-- BANNER HÀNH ĐỘNG NGHIỆP VỤ CHÍNH (HOÀN TIỀN / VOUCHER / KỸ THUẬT) -->
      <div
        class="action-hero"
        :class="run.proposal.action_type ?? 'reply_only'"
      >
        <div>
          <span class="action-tag">{{
            run.proposal.action_label ?? run.proposal.action_type
          }}</span>
          <strong v-if="run.proposal.action_type === 'approve_refund'">
            Hoàn {{ formatVnd(run.proposal.refund_amount_vnd) }} cho đơn
            {{ run.proposal.order_id }}
          </strong>
          <strong v-else-if="run.proposal.action_type === 'issue_voucher'">
            Không hoàn tiền · Tặng mã giảm giá 15% ({{
              run.proposal.voucher_code
            }})
          </strong>
          <strong v-else-if="run.proposal.action_type === 'escalate_incident'">
            Chuyển đội {{ teamName(run.proposal.team_id ?? "") }} xử lý lỗi hệ
            thống (Không hoàn tiền)
          </strong>
          <strong v-else>
            Giải đáp &amp; hướng dẫn khách hàng (Không phát sinh hoàn tiền)
          </strong>
        </div>
      </div>

      <!-- HỒ SƠ ĐƠN HÀNG TRA ĐƯỢC TỪ DB -->
      <div v-if="run.proposal.order_snapshot" class="order-fact-strip">
        <div>
          <span>Đơn hàng thật (DB)</span>
          <b>{{ run.proposal.order_snapshot.id }} · {{ run.proposal.order_snapshot.item }}</b>
        </div>
        <div>
          <span>Khách hàng</span>
          <b>
            {{ run.proposal.order_snapshot.customer_name }}
            <em
              class="tier-tag"
              :class="run.proposal.order_snapshot.customer_tier"
            >
              {{
                run.proposal.order_snapshot.customer_tier === "vip"
                  ? "VIP"
                  : "Thường"
              }}
            </em>
          </b>
        </div>
        <div>
          <span>Giá trị &amp; thời gian</span>
          <b>
            {{ formatVnd(run.proposal.order_snapshot.amount_vnd) }} ·
            {{ run.proposal.order_snapshot.days_since_purchase }} ngày trước
          </b>
        </div>
        <div>
          <span>Trạng thái DB</span>
          <b>
            {{ paymentStatusName(run.proposal.order_snapshot.payment_status) }}
            ·
            {{
              deliveryStatusName(run.proposal.order_snapshot.delivery_status)
            }}
          </b>
        </div>
      </div>

      <!-- 3 THẺ TÓM TẮT PHÂN CÔNG -->
      <div class="change-grid">
        <article>
          <span>Đội tiếp nhận</span>
          <strong>{{ teamName(run.proposal.team_id ?? "") }}</strong>
          <small>
            Còn {{ run.proposal.team_snapshot?.available ?? "?" }} chỗ trống
          </small>
        </article>
        <article>
          <span>Mức ưu tiên</span>
          <strong>{{ priorityName(run.proposal.priority ?? "") }}</strong>
          <small>
            Ticket {{ run.proposal.ticket_id }} (rev {{ run.proposal.ticket_revision }})
          </small>
        </article>
        <article>
          <span>Cam kết SLA</span>
          <strong>
            {{
              run.proposal.sla_target
                ? `≤ ${run.proposal.sla_target.response_hours}h phản hồi`
                : "Theo mức ưu tiên"
            }}
          </strong>
          <small>
            {{
              run.proposal.sla_target
                ? `Xử lý tối đa ${run.proposal.sla_target.resolution_hours} giờ`
                : "Cập nhật đồng bộ Ticket + Đơn hàng"
            }}
          </small>
        </article>
      </div>

      <div class="review-box">
        <p class="mini-label">Lập luận của AI Agent</p>
        <p>{{ run.proposal.rationale }}</p>
      </div>

      <!-- PHẢN HỒI GỬI KHÁCH + GHI CHÚ NỘI BỘ (CHO SỬA CẢ HAI!) -->
      <div class="edit-two-col">
        <div class="review-box">
          <label>
            Tin nhắn trả lời khách hàng (có thể sửa trước khi duyệt)
            <textarea
              v-if="run.status === 'awaiting_review'"
              v-model="editedReply"
              rows="4"
              minlength="10"
              maxlength="1200"
              :disabled="locked"
            />
            <p v-else class="readonly-note">{{ run.proposal.customer_reply }}</p>
          </label>
        </div>

        <div class="review-box">
          <label>
            Ghi chú nội bộ chuyển cho đội xử lý
            <textarea
              v-if="run.status === 'awaiting_review'"
              v-model="editedNote"
              rows="4"
              minlength="10"
              maxlength="1000"
              :disabled="locked"
            />
            <p v-else class="readonly-note">{{ run.proposal.draft_note }}</p>
          </label>
        </div>
      </div>

      <details class="tech-drawer">
        <summary>
          <span>Quy định sổ tay đã đối chiếu ({{ run.proposal.sources?.length ?? 0 }})</span>
          <AppIcon name="down" :size="15" />
        </summary>
        <div class="source-list">
          <article v-for="source in run.proposal.sources" :key="source.id">
            <div class="source-head">
              <b>{{ source.title }}</b>
              <code>{{ source.id }}</code>
            </div>
            <p>{{ source.text }}</p>
          </article>
        </div>
      </details>

      <div class="proposal-footer">
        <div class="hash-meta">
          <span>SHA-256 gói đề xuất</span>
          <code>{{ run.proposal_hash.slice(0, 18) }}…</code>
        </div>
        <div v-if="run.status === 'awaiting_review'" class="button-row">
          <button
            class="button"
            :disabled="locked"
            @click="$emit('decide', 'reject')"
          >
            <AppIcon name="close" :size="15" />Từ chối
          </button>
          <button
            class="button primary"
            :disabled="
              locked ||
              editedNote.trim().length < 10 ||
              editedReply.trim().length < 10
            "
            @click="approve"
          >
            <AppIcon name="check" :size="15" />Phê duyệt &amp; Thực thi trọn gói
          </button>
        </div>
        <span v-else class="muted-text">Đề xuất này không còn mở để duyệt.</span>
      </div>
    </template>

    <div v-else class="empty-inline">
      <AppIcon name="layers" :size="24" />
      <p>Chưa có đề xuất nào. Xem tab Luồng thực thi để biết các bước Agent đã chạy.</p>
    </div>
  </section>
</template>
