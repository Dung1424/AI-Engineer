<script setup lang="ts">
import { previewUrl } from "../services/api";
import { decisionLabels } from "../types";
import type { ImageSummary, UserRole } from "../types";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  images: ImageSummary[];
  selectedId?: string;
  userRole?: UserRole;
  disabled: boolean;
}>();
const emit = defineEmits<{ select: [string]; remove: [ImageSummary] }>();

function canDelete(image: ImageSummary) {
  return !(props.userRole === "uploader" && image.status !== "pending");
}
</script>
<template>
  <div class="image-grid">
    <div
      v-for="image in images"
      :key="image.id"
      class="image-card-wrap"
      :class="{ selected: image.id === selectedId }"
    >
      <button
        class="image-card"
        :class="{ selected: image.id === selectedId }"
        :disabled="disabled"
        @click="emit('select', image.id)"
      >
        <span class="image-card-photo"
          ><img
            :src="previewUrl(image.id)"
            :alt="image.name"
            :class="{ 'is-blurred': image.sensitive_blur }"
            loading="lazy"
          /><span v-if="image.sensitive_blur" class="blur-chip"
            ><AppIcon name="shield" :size="12" />Cần kiểm kỹ</span
          ><span
            v-if="
              image.processing_state === 'queued' ||
              image.processing_state === 'running'
            "
            class="queue-chip"
            >Đang phân tích…</span
          ><span
            v-else-if="image.processing_state === 'failed'"
            class="queue-chip failed"
            >Lỗi</span
          ><span v-else class="decision-badge" :class="image.status"
            ><i></i>{{ decisionLabels[image.status] }}</span
          ><span
            v-if="image.priority === 'critical' || image.qr_found"
            class="priority-badge"
            :class="image.priority === 'critical' ? 'critical' : 'high'"
            >{{ image.qr_found ? "Có mã QR" : "Khẩn cấp" }}</span
          ></span
        ><span class="image-card-body"
          ><span class="image-card-title" :title="image.name">{{
            image.name
          }}</span
          ><span class="image-card-sub"
            ><span class="card-group">{{
              image.category ||
              image.business_group ||
              (image.processing_state === "done"
                ? "Chưa phân nhóm"
                : "Đang phân tích…")
            }}</span
            ><span
              v-if="image.recommendation === 'check_content'"
              class="card-flag content"
              >Kiểm nội dung</span
            ><span
              v-else-if="image.recommendation === 'check_quality'"
              class="card-flag quality"
              >Kiểm chất lượng</span
            ></span
          ></span
        >
      </button>
      <button
        v-if="canDelete(image)"
        type="button"
        class="card-delete-btn"
        :aria-label="`Xóa ${image.name}`"
        :title="`Xóa ${image.name}`"
        :disabled="disabled"
        @click.stop="emit('remove', image)"
      >
        <AppIcon name="trash" :size="14" />
      </button>
    </div>
  </div>
</template>
