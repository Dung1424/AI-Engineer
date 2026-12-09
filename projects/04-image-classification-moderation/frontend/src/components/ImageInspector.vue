<script setup lang="ts">
import { ref } from "vue";
import type { ImageDetail, ReviewDraft } from "../types";
import { decisionLabels } from "../types";
import { previewUrl } from "../services/api";
import AnalysisPanel from "./AnalysisPanel.vue";
import ReviewForm from "./ReviewForm.vue";
import HistoryPanel from "./HistoryPanel.vue";
import AppIcon from "./AppIcon.vue";
defineProps<{
  image: ImageDetail;
  draft: ReviewDraft;
  disabled: boolean;
  dirty: boolean;
  canSave: boolean;
}>();
const emit = defineEmits<{
  close: [];
  edit: [Partial<ReviewDraft>];
  save: [];
  reanalyze: [];
  remove: [];
  reload: [];
}>();
const tab = ref("analysis");
</script>
<template>
  <aside class="image-inspector" aria-label="Chi tiết và duyệt ảnh">
    <div class="inspector-heading">
      <div>
        <span class="section-label">GÓC NHÌN CHI TIẾT</span>
        <h2 :title="image.name">{{ image.name }}</h2>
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
      <img :src="previewUrl(image.id)" :alt="image.name" /><span
        class="decision-badge"
        :class="image.status"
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
    <div class="inspector-image-meta">
      <span
        >{{ image.width }} × {{ image.height }} px<span>·</span>Ảnh đã chuẩn
        hóa</span
      ><span>BẢN {{ image.revision }}</span>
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
        Phân tích</button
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
      /><ReviewForm
        v-else-if="tab === 'review'"
        :draft="draft"
        :disabled="disabled"
        :can-save="canSave"
        :dirty="dirty"
        :safety-assessed="image.analysis.safety.status === 'ready'"
        @edit="emit('edit', $event)"
        @save="emit('save')"
      /><HistoryPanel v-else :image="image" />
    </div>
    <div class="inspector-footer">
      <div>
        <button
          class="icon-button"
          aria-label="Tải lại dữ liệu ảnh"
          title="Tải lại dữ liệu ảnh"
          :disabled="disabled"
          @click="emit('reload')"
        >
          <AppIcon name="refresh" :size="16" /></button
        ><button
          class="icon-button danger"
          aria-label="Xóa ảnh"
          title="Xóa ảnh"
          :disabled="disabled"
          @click="emit('remove')"
        >
          <AppIcon name="trash" :size="16" /></button
        ><a
          :href="`/api/v1/images/${image.id}/export`"
          download
          class="icon-button"
          aria-label="Tải kết quả JSON"
          title="Tải kết quả JSON"
          ><AppIcon name="external" :size="16"
        /></a>
      </div>
      <button
        class="secondary-button"
        :disabled="disabled"
        @click="emit('reanalyze')"
      >
        <AppIcon name="spark" :size="14" />Phân tích lại</button
      ><button
        v-if="tab !== 'review'"
        class="primary-button"
        @click="tab = 'review'"
      >
        Đưa ra quyết định<AppIcon name="right" :size="14" />
      </button>
    </div>
  </aside>
</template>
