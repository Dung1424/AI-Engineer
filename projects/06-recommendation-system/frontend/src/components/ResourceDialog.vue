<script setup lang="ts">
import { ref, watch } from "vue";
import type { Item, ItemState } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  item: Item | null;
  state: ItemState | null;
  disabled: boolean;
  busy: boolean;
  error: string;
}>();
const emit = defineEmits<{ close: []; like: [item: Item] }>();
const dialog = ref<HTMLDialogElement>();
watch(
  () => props.item,
  (value) => {
    if (value) dialog.value?.showModal();
    else dialog.value?.close();
  },
);
function close() {
  if (!props.busy) emit("close");
}
</script>
<template>
  <dialog
    ref="dialog"
    class="reader-dialog"
    aria-labelledby="reader-title"
    @cancel.prevent="close"
  >
    <template v-if="item"
      ><header class="reader-header">
        <span class="eyebrow">ĐỌC THỬ · {{ item.category_label }}</span
        ><button
          class="icon-button"
          :disabled="busy"
          aria-label="Đóng bài đọc"
          @click="close"
        >
          <AppIcon name="close" />
        </button>
      </header>
      <h2 id="reader-title">{{ item.title }}</h2>
      <div class="reader-meta">
        <span>{{ item.minutes }} phút</span><span>{{ item.level }}</span
        ><span>Nội dung mẫu</span>
      </div>
      <div v-if="error" class="alert error" role="alert">{{ error }}</div>
      <p class="reader-body">{{ item.body }}</p>
      <p class="reader-note">
        <AppIcon name="info" :size="16" />Mở bài ghi nhận một lượt xem, tối đa 3
        lượt đóng góp vào hồ sơ. Đọc thử không đồng nghĩa đã yêu thích.
      </p>
      <footer class="reader-footer">
        <button class="button" :disabled="busy" @click="close">
          Đóng bài đọc</button
        ><button
          class="button primary"
          :disabled="disabled"
          :aria-pressed="state?.liked"
          @click="emit('like', item)"
        >
          <AppIcon name="heart" :size="17" />{{
            state?.liked ? "Bỏ yêu thích" : "Yêu thích bài này"
          }}
        </button>
      </footer></template
    >
  </dialog>
</template>
