<script setup lang="ts">
import type { Decision, ReviewDraft } from "../types";
import AppIcon from "./AppIcon.vue";

withDefaults(
  defineProps<{
    draft: ReviewDraft;
    disabled: boolean;
    canSave: boolean;
    canModerate?: boolean;
    dirty: boolean;
    safetyAssessed: boolean;
  }>(),
  { canModerate: true },
);
const emit = defineEmits<{ edit: [Partial<ReviewDraft>]; save: [] }>();
const choices: {
  value: Decision;
  title: string;
  description: string;
  icon: string;
  shortcut: string;
}[] = [
  {
    value: "approved",
    title: "Duyệt ảnh",
    description: "Cho phép ảnh trong phạm vi đã tự kiểm tra.",
    icon: "check",
    shortcut: "A",
  },
  {
    value: "rejected",
    title: "Từ chối",
    description: "Ghi rõ lý do; tự đưa dHash vào danh sách cảnh báo blocklist.",
    icon: "close",
    shortcut: "R",
  },
  {
    value: "pending",
    title: "Cần xem thêm",
    description: "Giữ ảnh trong danh sách chờ duyệt.",
    icon: "clock",
    shortcut: "P",
  },
];
</script>
<template>
  <form class="review-form" @submit.prevent="emit('save')">
    <div class="review-form-heading">
      <span class="section-label">QUYẾT ĐỊNH CỦA BẠN</span>
      <h3>Model gợi ý. Bạn quyết định.</h3>
      <p>
        Xem ảnh và các tín hiệu trước khi đưa ra kết luận. Phím tắt:
        <kbd>A</kbd> Duyệt · <kbd>R</kbd> Từ chối · <kbd>J</kbd>/<kbd>K</kbd>
        Chuyển ảnh.
      </p>
    </div>
    <div v-if="canModerate === false" class="review-scope rbac-readonly">
      <AppIcon name="shield" :size="16" />
      <p>
        Tài khoản của bạn mang vai trò <strong>Tải ảnh (uploader)</strong> nên
        chỉ xem được trạng thái. Chỉ <strong>Kiểm duyệt viên</strong> hoặc
        <strong>Quản trị viên</strong> mới được lưu quyết định.
      </p>
    </div>
    <div v-if="!safetyAssessed" class="review-scope">
      <AppIcon name="info" :size="16" />
      <p>
        Nội dung nhạy cảm chưa được model đánh giá. Nếu duyệt, bạn đang dựa trên
        việc tự kiểm tra ảnh.
      </p>
    </div>
    <fieldset
      :disabled="disabled || canModerate === false"
      class="decision-choices"
    >
      <legend class="sr-only">Chọn quyết định</legend>
      <label
        v-for="choice in choices"
        :key="choice.value"
        :class="{ selected: draft.decision === choice.value }"
        ><input
          type="radio"
          name="decision"
          :value="choice.value"
          :checked="draft.decision === choice.value"
          @change="emit('edit', { decision: choice.value })" /><span
          class="choice-icon"
          ><AppIcon :name="choice.icon" :size="17" /></span
        ><span
          ><strong>{{ choice.title }} <kbd>{{ choice.shortcut }}</kbd></strong
          ><small>{{ choice.description }}</small></span
        ><span class="radio-indicator"></span
      ></label>
    </fieldset>
    <label class="input-label" for="image-category"
      >Nhãn bạn xác nhận <span>TÙY CHỌN</span></label
    ><input
      id="image-category"
      class="text-input"
      :disabled="disabled || canModerate === false"
      maxlength="100"
      placeholder="Ví dụ: Hoa, kiến trúc, sản phẩm…"
      :value="draft.category"
      @input="
        emit('edit', { category: ($event.target as HTMLInputElement).value })
      "
    /><label class="input-label" for="review-reason"
      >Lý do quyết định <span>BẮT BUỘC</span></label
    ><textarea
      id="review-reason"
      :disabled="disabled || canModerate === false"
      maxlength="1000"
      rows="4"
      placeholder="Ghi điều bạn đã quan sát, lý do duyệt hoặc cần xem lại…"
      :value="draft.reason"
      @input="
        emit('edit', { reason: ($event.target as HTMLTextAreaElement).value })
      "
    ></textarea
    ><label class="inspection-check"
      ><input
        type="checkbox"
        :disabled="disabled || canModerate === false"
        :checked="draft.inspected"
        @change="
          emit('edit', {
            inspected: ($event.target as HTMLInputElement).checked,
          })
        "
      /><span
        >Tôi đã xem ảnh, các tín hiệu và phạm vi model trước khi quyết
        định.</span
      ></label
    >
    <div class="review-submit">
      <span
        ><i v-if="dirty"></i
        >{{
          dirty ? "Có thay đổi chưa lưu" : "Quyết định sẽ được lưu vào lịch sử"
        }}</span
      ><button
        class="primary-button"
        :disabled="!canSave || disabled || canModerate === false"
        type="submit"
      >
        <AppIcon name="check" :size="16" />Lưu quyết định
      </button>
    </div>
  </form>
</template>
