<script setup lang="ts">
import { previewUrl } from "../services/api";
import { decisionLabels } from "../types";
import type { ImageSummary } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  images: ImageSummary[];
  selectedId?: string;
  disabled: boolean;
}>();
const emit = defineEmits<{ select: [string] }>();
</script>
<template>
  <div class="image-grid">
    <button
      v-for="image in images"
      :key="image.id"
      class="image-card"
      :class="{ selected: image.id === selectedId }"
      :disabled="disabled"
      @click="emit('select', image.id)"
    >
      <span class="image-card-photo"
        ><img
          :src="previewUrl(image.id)"
          :alt="image.name"
          loading="lazy" /><span class="decision-badge" :class="image.status"
          ><i></i>{{ decisionLabels[image.status] }}</span
        ><span class="image-open"
          ><AppIcon name="external" :size="17" /></span></span
      ><span class="image-card-body"
        ><span class="image-card-title">{{ image.name }}</span
        ><span class="image-card-meta"
          >{{ image.width }} × {{ image.height }}<span></span
          >{{
            image.category || image.top_label || "Chưa có nhãn phân loại"
          }}</span
        ><span class="image-card-bottom"
          ><span
            :class="{
              'quality-flag': image.recommendation === 'check_quality',
              'content-flag': image.recommendation === 'check_content',
            }"
            ><AppIcon
              :name="image.recommendation === 'review' ? 'user' : 'info'"
              :size="12"
            />{{
              image.recommendation === "check_quality"
                ? "Xem lại chất lượng"
                : image.recommendation === "check_content"
                  ? "Cần kiểm tra nội dung"
                  : "Người duyệt quyết định"
            }}</span
          ><span>BẢN {{ image.revision }}</span></span
        ></span
      >
    </button>
  </div>
</template>
