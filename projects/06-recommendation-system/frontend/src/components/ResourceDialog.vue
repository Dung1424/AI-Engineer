<script setup lang="ts">
import { ref, watch } from "vue";
import { api } from "../services/api";
import type { Item, ItemState, SimilarItem } from "../types";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  item: Item | null;
  state: ItemState | null;
  disabled: boolean;
  busy: boolean;
  error: string;
}>();
const emit = defineEmits<{
  close: [];
  like: [item: Item];
  selectSimilar: [itemId: string];
}>();
const dialog = ref<HTMLDialogElement>();
const similarList = ref<SimilarItem[]>([]);
const loadingSimilar = ref(false);

watch(
  () => props.item,
  async (value) => {
    if (value) {
      dialog.value?.showModal();
      similarList.value = [];
      loadingSimilar.value = true;
      try {
        const res = await api.similar(value.id, 4);
        similarList.value = res.items;
      } catch {
        similarList.value = [];
      } finally {
        loadingSimilar.value = false;
      }
    } else {
      dialog.value?.close();
      similarList.value = [];
    }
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
    <template v-if="item">
      <header class="reader-header">
        <span class="eyebrow">ĐỌC THỬ · {{ item.category_label }}</span>
        <button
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
        <span>{{ item.minutes }} phút</span>
        <span>{{ item.level }}</span>
        <span v-if="item.custom">Bài mới (Admin)</span>
      </div>
      <div v-if="error" class="alert error" role="alert">{{ error }}</div>
      <p class="reader-body">{{ item.body }}</p>
      <p class="reader-note">
        <AppIcon name="info" :size="16" />Mở bài ghi nhận một lượt xem (tối đa
        3). Yêu thích mang trọng số cao hơn và đưa bài ra khỏi hàng chờ gợi ý.
      </p>

      <section v-if="loadingSimilar || similarList.length" class="similar-rail">
        <h3>Tài nguyên tương tự bài này (Item-to-Item)</h3>
        <p v-if="loadingSimilar" class="muted small">Đang tìm bài liên quan…</p>
        <div v-else class="similar-grid">
          <button
            v-for="sim in similarList"
            :key="sim.item_id"
            type="button"
            class="similar-card"
            :disabled="disabled"
            @click="emit('selectSimilar', sim.item_id)"
          >
            <div class="similar-top">
              <span class="muted small">{{ sim.category_label }}</span>
              <span class="muted small">{{ sim.minutes }}p</span>
            </div>
            <strong>{{ sim.title }}</strong>
            <span class="similar-reason">{{ sim.reason }}</span>
          </button>
        </div>
      </section>

      <footer class="reader-footer">
        <button class="button" :disabled="busy" @click="close">
          Đóng bài đọc
        </button>
        <button
          class="button primary"
          :disabled="disabled"
          :aria-pressed="state?.liked"
          @click="emit('like', item)"
        >
          <AppIcon name="heart" :size="17" />{{
            state?.liked ? "Bỏ yêu thích" : "Yêu thích bài này"
          }}
        </button>
      </footer>
    </template>
  </dialog>
</template>
