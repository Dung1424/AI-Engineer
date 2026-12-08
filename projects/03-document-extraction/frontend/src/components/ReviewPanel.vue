<script setup lang="ts">
import { computed, ref } from "vue";
import type { DocumentDetail, FieldEdit, Evidence } from "../types";
import AppIcon from "./AppIcon.vue";
import FieldEditor from "./FieldEditor.vue";
const props = defineProps<{
  document: DocumentDetail;
  draft: FieldEdit[];
  busy: boolean;
  loading: boolean;
  dirty: boolean;
  canApprove: boolean;
}>();
const emit = defineEmits<{
  edit: [number, Partial<FieldEdit>];
  source: [Evidence];
  save: [];
  approve: [];
}>();
const activePanel = ref("fields");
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
const actionLabels: Record<string, string> = {
  extracted: "Đọc và trích xuất",
  review_saved: "Lưu bản đối chiếu",
  approved: "Xác nhận dữ liệu",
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
        ><i></i
        >{{
          document.status === "approved" ? "Đã xác nhận" : "Cần đối chiếu"
        }}</span
      >
    </div>
    <div class="review-progress">
      <div>
        <strong
          >{{ reviewed
          }}<span>/ {{ draft.length }} trường đã đối chiếu</span></strong
        ><span>{{ Math.round((reviewed / draft.length) * 100) }}%</span>
      </div>
      <div class="progress-track">
        <span :style="{ width: (reviewed / draft.length) * 100 + '%' }"></span>
      </div>
    </div>
    <div class="review-tabs" role="tablist" aria-label="Kết quả tài liệu">
      <button
        role="tab"
        :aria-selected="activePanel === 'fields'"
        :class="{ active: activePanel === 'fields' }"
        @click="activePanel = 'fields'"
      >
        Thông tin trích xuất</button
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
          Kiểm tra định dạng, trường bắt buộc, tổng tiền và thứ tự ngày. Kết quả
          được tính lại khi lưu.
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
      <h3>Mỗi lần lưu đều có dấu vết.</h3>
      <p class="muted">
        Lịch sử gắn với phiên local, không phải danh tính người dùng đã đăng
        nhập.
      </p>
      <div
        v-for="event in document.events"
        :key="event.revision"
        class="history-event"
      >
        <span class="event-dot"></span>
        <div>
          <strong>{{
            actionLabels[event.action] ?? event.action
          }}</strong><small
            >Bản {{ event.revision }} · {{ dateLabel(event.created_at) }}</small
          >
          <ul v-if="event.changes.length">
            <li v-for="change in event.changes" :key="change.key">
              {{
                document.fields.find((field) => field.key === change.key)
                  ?.label ?? change.key
              }}: <span>{{ change.before ?? "(trống)" }}</span> →
              <strong>{{ change.after ?? "(trống)" }}</strong><em
                v-if="change.reviewed_before !== change.reviewed_after"
              >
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
    <div class="review-footer">
      <div>
        <span v-if="dirty" class="dirty-state"><i></i>Có thay đổi chưa lưu</span
        ><span v-else-if="document.status === 'approved'" class="approved-state"
          ><AppIcon name="check" :size="14" />Bản này đã được xác nhận</span
        ><span v-else class="muted">{{
          errors.length
            ? errors.length + " lỗi cần sửa"
            : "Lưu sau khi đối chiếu từng trường"
        }}</span
        ><small v-if="dirty">Lưu để tính lại các kiểm tra.</small>
      </div>
      <button
        class="secondary-button"
        :disabled="!dirty || busy || loading"
        @click="emit('save')"
      >
        <AppIcon name="edit" :size="14" />Lưu đối chiếu</button
      ><button
        class="primary-button"
        :disabled="!canApprove || loading"
        @click="emit('approve')"
      >
        <AppIcon name="check" :size="15" />Xác nhận
      </button>
    </div>
  </section>
</template>
