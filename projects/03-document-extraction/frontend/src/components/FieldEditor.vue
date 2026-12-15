<script setup lang="ts">
import type { DocumentDetail, Evidence, FieldEdit, FieldSource } from "../types";
import AppIcon from "./AppIcon.vue";

defineProps<{
  document: DocumentDetail;
  draft: FieldEdit[];
  disabled: boolean;
}>();
const emit = defineEmits<{
  edit: [number, Partial<FieldEdit>];
  source: [Evidence];
}>();

function valueChanged(index: number, event: Event) {
  emit("edit", index, {
    value: (event.target as HTMLInputElement).value || null,
    reviewed: false,
  });
}

const sourceBadge: Record<FieldSource, string> = {
  hybrid_agreed: "Hybrid khớp",
  llm: "AI trích",
  rules: "Quy tắc",
  manual: "Đã chỉnh sửa",
  none: "",
};
</script>
<template>
  <div class="field-list">
    <div
      v-for="(field, index) in document.fields"
      :key="field.key"
      class="field-row"
      :class="{
        'is-reviewed': draft[index]?.reviewed,
        'has-error': document.checks.some(
          (check) =>
            check.severity === 'error' && check.field_keys.includes(field.key),
        ),
      }"
    >
      <div class="field-heading">
        <label :for="'field-' + field.key"
          >{{ field.label
          }}<span v-if="field.required" class="required-dot" title="Bắt buộc"
            >*</span
          ></label
        >
        <div class="field-badges">
          <span
            v-if="field.source && field.source !== 'none' && draft[index]?.value === field.suggested_value"
            class="source-tag"
            :class="field.source"
            >{{ sourceBadge[field.source] }}</span
          >
          <span
            v-if="draft[index]?.value !== field.suggested_value"
            class="manual-label"
            >Đã chỉnh sửa</span
          >
          <AppIcon
            v-else-if="draft[index]?.reviewed"
            name="check"
            :size="15"
            class="review-check"
          />
        </div>
      </div>
      <textarea
        v-if="field.key === 'termination'"
        :id="'field-' + field.key"
        :value="draft[index]?.value ?? ''"
        :disabled="disabled"
        maxlength="2000"
        rows="3"
        placeholder="Chưa có dữ liệu; đối chiếu file gốc"
        @input="valueChanged(index, $event)"
      ></textarea>
      <input
        v-else
        :id="'field-' + field.key"
        :value="draft[index]?.value ?? ''"
        :disabled="disabled"
        maxlength="2000"
        :placeholder="
          field.required
            ? 'Chưa tìm thấy — cần bổ sung'
            : 'Không có trong nguồn (tùy chọn)'
        "
        @input="valueChanged(index, $event)"
      />
      <div class="field-bottom">
        <div class="evidence-links">
          <button
            v-for="(evidence, sourceIndex) in field.evidence"
            :key="sourceIndex"
            class="source-link"
            @click="emit('source', evidence)"
          >
            <AppIcon name="file" :size="11" />Trang {{ evidence.page
            }}<span v-if="field.evidence.length > 1"
              >· {{ sourceIndex + 1 }}</span
            ></button
          ><span v-if="!field.evidence.length" class="no-evidence"
            >Chưa có đoạn nguồn</span
          >
        </div>
        <label class="review-toggle"
          ><input
            type="checkbox"
            :checked="draft[index]?.reviewed"
            :disabled="disabled"
            :aria-label="'Đã đối chiếu ' + field.label"
            @change="
              emit('edit', index, {
                reviewed: ($event.target as HTMLInputElement).checked,
              })
            "
          />Đã đối chiếu</label
        >
      </div>
      <p
        v-if="field.normalized && field.normalized !== field.value"
        class="normalized-value"
      >
        Chuẩn hóa khi lưu: {{ field.normalized }}
      </p>
    </div>
  </div>
</template>
