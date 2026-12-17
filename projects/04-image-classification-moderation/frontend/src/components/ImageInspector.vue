<script setup lang="ts">
import { ref, watch } from "vue";
import type { ImageDetail, ReviewDraft } from "../types";
import { decisionLabels, priorityLabels } from "../types";
import { previewUrl } from "../services/api";
import AnalysisPanel from "./AnalysisPanel.vue";
import ReviewForm from "./ReviewForm.vue";
import HistoryPanel from "./HistoryPanel.vue";
import AppIcon from "./AppIcon.vue";

const props = withDefaults(
  defineProps<{
    image: ImageDetail;
    draft: ReviewDraft;
    disabled: boolean;
    dirty: boolean;
    canSave: boolean;
    canModerate?: boolean;
    canDelete?: boolean;
    visionConfigured?: boolean;
  }>(),
  { canModerate: true, canDelete: true, visionConfigured: false },
);
const emit = defineEmits<{
  close: [];
  edit: [Partial<ReviewDraft>];
  save: [];
  reanalyze: [];
  escalateVision: [];
  retryJob: [];
  remove: [];
  reload: [];
}>();

const tab = ref("analysis");
const revealed = ref(false);

watch(
  () => props.image.id,
  () => {
    revealed.value = false;
  },
);
</script>
<template>
  <aside class="image-inspector" aria-label="Chi tiết và duyệt ảnh">
    <div class="inspector-heading">
      <div class="inspector-title-wrap">
        <h2 :title="image.name">{{ image.name }}</h2>
        <span class="inspector-subline"
          >{{ image.width }} × {{ image.height }} px
          <template v-if="image.priority && image.priority !== 'normal'">
            ·
            <em class="inline-priority" :class="image.priority">{{
              priorityLabels[image.priority]
            }}</em>
          </template></span
        >
      </div>
      <button
        class="icon-button"
        aria-label="Đóng chi tiết ảnh"
        :disabled="disabled"
        @click="emit('close')"
      >
        <AppIcon name="close" :size="18" />
      </button>
    </div>

    <div class="inspector-image">
      <img
        :src="previewUrl(image.id)"
        :alt="image.name"
        :class="{ 'is-blurred': image.sensitive_blur && !revealed }"
      />
      <div v-if="image.sensitive_blur && !revealed" class="blur-guard-overlay">
        <AppIcon name="shield" :size="22" />
        <strong>Ảnh có cờ nhạy cảm / trùng Blocklist</strong>
        <p>Đã làm mờ tự động để bảo vệ kiểm duyệt viên.</p>
        <button
          type="button"
          class="primary-button reveal-btn"
          @click="revealed = true"
        >
          Hiện ảnh để đối chiếu
        </button>
      </div>
      <button
        v-else-if="image.sensitive_blur && revealed"
        type="button"
        class="reblur-btn"
        @click="revealed = false"
      >
        Làm mờ lại
      </button>
      <span class="decision-badge" :class="image.status"
        ><i></i>{{ decisionLabels[image.status] }}</span
      ><a
        :href="previewUrl(image.id)"
        target="_blank"
        rel="noreferrer"
        class="preview-full"
        aria-label="Mở ảnh chuẩn hóa ở tab mới"
        ><AppIcon name="external" :size="15"
      /></a>
    </div>

    <div
      v-if="
        image.processing_state === 'queued' ||
        image.processing_state === 'running'
      "
      class="job-status-banner running"
      role="status"
    >
      <span class="job-dot"></span>
      <span>Đang phân tích ảnh ở nền (sẽ tự cập nhật)…</span>
    </div>
    <div
      v-else-if="image.processing_state === 'failed'"
      class="job-status-banner failed"
      role="alert"
    >
      <span>Lỗi phân tích: {{ image.processing_error || "Chưa rõ" }}</span>
      <button
        v-if="canModerate !== false"
        type="button"
        class="text-button"
        :disabled="disabled"
        @click="emit('retryJob')"
      >
        Thử lại
      </button>
    </div>

    <nav
      class="inspector-tabs"
      role="tablist"
      aria-label="Các phần chi tiết ảnh"
    >
      <button
        role="tab"
        :aria-selected="tab === 'analysis'"
        :class="{ active: tab === 'analysis' }"
        @click="tab = 'analysis'"
      >
        Kết quả</button
      ><button
        role="tab"
        :aria-selected="tab === 'review'"
        :class="{ active: tab === 'review' }"
        @click="tab = 'review'"
      >
        Quyết định<span v-if="dirty" class="draft-dot"></span></button
      ><button
        role="tab"
        :aria-selected="tab === 'history'"
        :class="{ active: tab === 'history' }"
        @click="tab = 'history'"
      >
        Lịch sử<span class="history-count">{{ image.history.length }}</span>
      </button>
    </nav>

    <div class="inspector-content">
      <AnalysisPanel
        v-if="tab === 'analysis'"
        :analysis="image.analysis"
        :can-moderate="canModerate ?? true"
        :vision-configured="visionConfigured"
        :disabled="disabled"
        @escalate-vision="emit('escalateVision')"
      /><ReviewForm
        v-else-if="tab === 'review'"
        :draft="draft"
        :disabled="disabled"
        :can-save="canSave"
        :can-moderate="canModerate ?? true"
        :dirty="dirty"
        :safety-assessed="image.analysis.safety.status === 'ready'"
        @edit="emit('edit', $event)"
        @save="emit('save')"
      /><HistoryPanel v-else :image="image" />
    </div>

    <div class="inspector-footer">
      <div class="footer-left-actions">
        <button
          class="icon-button"
          aria-label="Tải lại"
          title="Tải lại"
          :disabled="disabled"
          @click="emit('reload')"
        >
          <AppIcon name="refresh" :size="15" /></button
        ><button
          v-if="canModerate !== false"
          class="icon-button"
          aria-label="Phân tích lại"
          title="Phân tích lại ảnh"
          :disabled="disabled"
          @click="emit('reanalyze')"
        >
          <AppIcon name="spark" :size="15" /></button
        ><a
          :href="`/api/v1/images/${image.id}/export?format=csv`"
          download
          class="export-chip"
          title="Xuất CSV"
          >CSV</a
        ><button
          class="delete-label-btn"
          aria-label="Xóa ảnh"
          :title="
            canDelete === false
              ? 'Vai trò tải ảnh không được xóa ảnh đã kiểm duyệt'
              : 'Xóa ảnh'
          "
          :disabled="disabled || canDelete === false"
          @click="emit('remove')"
        >
          <AppIcon name="trash" :size="14" />Xóa
        </button>
      </div>
      <button
        v-if="tab !== 'review'"
        class="primary-button"
        @click="tab = 'review'"
      >
        Duyệt ảnh<AppIcon name="right" :size="14" />
      </button>
    </div>
  </aside>
</template>
