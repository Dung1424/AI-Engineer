<script setup lang="ts">
import { computed, ref } from "vue";
import type {
  DocumentDetail,
  Evidence,
  FieldEdit,
  LineItemEdit,
} from "../types";
import AppIcon from "./AppIcon.vue";
import FieldEditor from "./FieldEditor.vue";

const props = defineProps<{
  document: DocumentDetail;
  draft: FieldEdit[];
  draftLineItems: LineItemEdit[];
  busy: boolean;
  loading: boolean;
  dirty: boolean;
  canApprove: boolean;
  canReviewDecision: boolean;
}>();
const emit = defineEmits<{
  edit: [number, Partial<FieldEdit>];
  editLineItem: [number, Partial<LineItemEdit>];
  addLineItem: [];
  removeLineItem: [number];
  source: [Evidence];
  save: [];
  approve: [];
  reject: [string];
}>();

const activePanel = ref<"fields" | "items" | "checks" | "history">("fields");
const rejectOpen = ref(false);
const rejectReason = ref("");

const reviewed = computed(
  () => props.draft.filter((field) => field.reviewed).length,
);
const errors = computed(() =>
  props.document.checks.filter((check) => check.severity === "error"),
);
const warnings = computed(() =>
  props.document.checks.filter(
    (check) => check.severity === "warning" && check.code !== "unreviewed",
  ),
);

function edit(index: number, patch: Partial<FieldEdit>) {
  emit("edit", index, patch);
}

function submitReject() {
  const reason = rejectReason.value.trim();
  if (reason.length < 3) return;
  emit("reject", reason);
  rejectReason.value = "";
  rejectOpen.value = false;
}

const statusLabels: Record<string, string> = {
  approved: "Đã phê duyệt",
  rejected: "Đã từ chối",
  needs_review: "Cần đối chiếu",
};

const actionLabels: Record<string, string> = {
  extracted: "Đọc và trích xuất",
  review_saved: "Lưu bản đối chiếu",
  approved: "Phê duyệt dữ liệu",
  rejected: "Từ chối chứng từ",
};

function dateLabel(value: string) {
  return new Date(value).toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
</script>
<template>
  <section class="review-panel">
    <div class="panel-title">
      <div>
        <AppIcon name="spark" :size="18" />
        <h2>Kết quả trích xuất</h2>
      </div>
      <span class="status-badge" :class="document.status"
        ><i></i>{{ statusLabels[document.status] ?? document.status }}</span
      >
    </div>
    <div v-if="document.status === 'rejected' && document.rejection_reason" class="reject-banner">
      <AppIcon name="info" :size="15" />
      <span><strong>Lý do từ chối:</strong> {{ document.rejection_reason }}</span>
    </div>
    <div class="review-progress">
      <div>
        <strong
          >{{ reviewed
          }}<span>/ {{ draft.length }} trường đã đối chiếu</span></strong
        ><span>{{ Math.round((reviewed / Math.max(1, draft.length)) * 100) }}%</span>
      </div>
      <div class="progress-track">
        <span
          :style="{
            width: (reviewed / Math.max(1, draft.length)) * 100 + '%',
          }"
        ></span>
      </div>
    </div>
    <div class="review-tabs" role="tablist" aria-label="Kết quả tài liệu">
      <button
        role="tab"
        :aria-selected="activePanel === 'fields'"
        :class="{ active: activePanel === 'fields' }"
        @click="activePanel = 'fields'"
      >
        Trường chính</button
      ><button
        v-if="document.kind === 'invoice'"
        role="tab"
        :aria-selected="activePanel === 'items'"
        :class="{ active: activePanel === 'items' }"
        @click="activePanel = 'items'"
      >
        Dòng hàng<span>{{ draftLineItems.length }}</span></button
      ><button
        role="tab"
        :aria-selected="activePanel === 'checks'"
        :class="{ active: activePanel === 'checks' }"
        @click="activePanel = 'checks'"
      >
        Kiểm tra<span>{{ errors.length + warnings.length }}</span></button
      ><button
        role="tab"
        :aria-selected="activePanel === 'history'"
        :class="{ active: activePanel === 'history' }"
        @click="activePanel = 'history'"
      >
        Lịch sử
      </button>
    </div>
    <div v-if="activePanel === 'fields'" class="review-content">
      <div class="review-hint">
        <AppIcon name="info" :size="14" />Đọc nguồn, sửa nếu cần và đánh dấu
        từng trường.
      </div>
      <FieldEditor
        :document="document"
        :draft="draft"
        :disabled="busy || loading"
        @edit="edit"
        @source="emit('source', $event)"
      />
    </div>
    <div v-else-if="activePanel === 'items'" class="review-content">
      <div class="line-items-header">
        <span>Bảng dòng hàng hóa / dịch vụ</span>
        <button
          type="button"
          class="secondary-button small-btn"
          :disabled="busy || loading"
          @click="emit('addLineItem')"
        >
          + Thêm dòng
        </button>
      </div>
      <p v-if="!draftLineItems.length" class="muted">
        Chưa có dòng hàng hóa được trích xuất. Bấm "+ Thêm dòng" nếu cần đối chiếu từng mục.
      </p>
      <div
        v-for="(item, idx) in draftLineItems"
        :key="idx"
        class="line-item-card"
      >
        <div class="line-item-top">
          <strong>Dòng #{{ idx + 1 }}</strong>
          <div>
            <button
              v-for="(ev, evIdx) in document.line_items?.[idx]?.evidence ?? []"
              :key="evIdx"
              type="button"
              class="source-link"
              @click="emit('source', ev)"
            >
              <AppIcon name="file" :size="11" />Trang {{ ev.page }}
            </button>
            <button
              type="button"
              class="text-link danger-link"
              :disabled="busy || loading"
              @click="emit('removeLineItem', idx)"
            >
              Xóa
            </button>
          </div>
        </div>
        <input
          :value="item.description"
          :disabled="busy || loading"
          placeholder="Tên hàng hóa / dịch vụ"
          @input="
            emit('editLineItem', idx, {
              description: ($event.target as HTMLInputElement).value,
            })
          "
        />
        <div class="line-item-grid">
          <input
            :value="item.quantity ?? ''"
            :disabled="busy || loading"
            placeholder="SL"
            @input="
              emit('editLineItem', idx, {
                quantity: ($event.target as HTMLInputElement).value || null,
              })
            "
          />
          <input
            :value="item.unit_price ?? ''"
            :disabled="busy || loading"
            placeholder="Đơn giá"
            @input="
              emit('editLineItem', idx, {
                unit_price: ($event.target as HTMLInputElement).value || null,
              })
            "
          />
          <input
            :value="item.amount ?? ''"
            :disabled="busy || loading"
            placeholder="Thành tiền"
            @input="
              emit('editLineItem', idx, {
                amount: ($event.target as HTMLInputElement).value || null,
              })
            "
          />
        </div>
      </div>
    </div>
    <div v-else-if="activePanel === 'checks'" class="checks-content">
      <div class="checks-intro">
        <AppIcon name="shield" :size="23" />
        <h3>
          {{
            errors.length
              ? "Có dữ liệu cần kiểm tra lại"
              : "Chưa thấy lỗi theo quy tắc hiện có"
          }}
        </h3>
        <p>
          Kiểm tra định dạng ngày/tiền/MST, trường bắt buộc, dòng hàng hóa, tổng
          tiền, VAT và trùng hóa đơn trong kho.
        </p>
      </div>
      <div
        v-for="(check, index) in document.checks"
        :key="index"
        class="check-item"
        :class="check.severity"
      >
        <AppIcon
          :name="
            check.severity === 'error'
              ? 'info'
              : check.severity === 'info'
                ? 'edit'
                : 'shield'
          "
          :size="16"
        /><span>{{ check.message }}</span>
      </div>
      <p class="scope-note">
        Các kiểm tra này không xác minh tính thật giả của hóa đơn, chữ ký hay
        hiệu lực pháp lý của hợp đồng.
      </p>
    </div>
    <div v-else class="history-content">
      <h3>Mỗi lần lưu, duyệt hoặc từ chối đều có dấu vết.</h3>
      <div
        v-for="event in document.events"
        :key="event.revision"
        class="history-event"
      >
        <span class="event-dot"></span>
        <div>
          <strong>{{ actionLabels[event.action] ?? event.action }}</strong>
          <small
            >Bản {{ event.revision }} · {{ dateLabel(event.created_at)
            }}<template v-if="event.actor_email">
              · {{ event.actor_email }} ({{ event.actor_role }})</template
            ></small
          >
          <p v-if="event.note" class="event-note">Ghi chú: {{ event.note }}</p>
          <ul v-if="event.changes.length">
            <li v-for="change in event.changes" :key="change.key">
              {{
                document.fields.find((field) => field.key === change.key)
                  ?.label ?? change.key
              }}: <span>{{ change.before ?? "(trống)" }}</span> →
              <strong>{{ change.after ?? "(trống)" }}</strong>
              <em v-if="change.reviewed_before !== change.reviewed_after">
                ·
                {{
                  change.reviewed_after ? "đã đối chiếu" : "chưa đối chiếu"
                }}</em
              >
            </li>
          </ul>
        </div>
      </div>
    </div>
    <div v-if="rejectOpen" class="reject-box">
      <input
        v-model="rejectReason"
        type="text"
        placeholder="Nhập lý do từ chối (ví dụ: thiếu MST hoặc ảnh mờ)..."
        maxlength="500"
        @keyup.enter="submitReject"
      />
      <button
        type="button"
        class="secondary-button small-btn"
        @click="rejectOpen = false"
      >
        Hủy
      </button>
      <button
        type="button"
        class="danger-button small-btn"
        :disabled="rejectReason.trim().length < 3 || busy"
        @click="submitReject"
      >
        Xác nhận từ chối
      </button>
    </div>
    <div class="review-footer">
      <div>
        <span v-if="dirty" class="dirty-state"><i></i>Có thay đổi chưa lưu</span
        ><span v-else-if="document.status === 'approved'" class="approved-state"
          ><AppIcon name="check" :size="14" />Đã duyệt<template
            v-if="document.approved_by"
          >
            bởi {{ document.approved_by }}</template
          ></span
        ><span v-else-if="!canReviewDecision" class="muted"
          >Vai trò nhập liệu: lưu bản nháp để người duyệt phê duyệt</span
        ><span v-else class="muted">{{
          errors.length
            ? errors.length + " lỗi cần sửa"
            : "Lưu sau khi đối chiếu từng trường"
        }}</span
        ><small v-if="dirty">Lưu để tính lại các kiểm tra.</small>
      </div>
      <div class="footer-buttons">
        <button
          class="secondary-button"
          :disabled="!dirty || busy || loading"
          @click="emit('save')"
        >
          <AppIcon name="edit" :size="14" />Lưu đối chiếu</button
        ><button
          v-if="canReviewDecision"
          class="secondary-button danger-outline"
          :disabled="dirty || busy || loading"
          @click="rejectOpen = !rejectOpen"
        >
          Từ chối</button
        ><button
          v-if="canReviewDecision"
          class="primary-button"
          :disabled="!canApprove || loading"
          @click="emit('approve')"
        >
          <AppIcon name="check" :size="15" />Phê duyệt
        </button>
      </div>
    </div>
  </section>
</template>
