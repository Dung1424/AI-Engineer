<script setup lang="ts">
import type {
  Item,
  ItemState,
  Recommendation,
  RecommendationResponse,
} from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  item: Item;
  state: ItemState;
  result?: Recommendation;
  weights?: RecommendationResponse["active_weights"];
  disabled: boolean;
}>();
defineEmits<{ open: [item: Item]; like: [item: Item]; hide: [item: Item] }>();
const icons: Record<string, string> = {
  python: "code",
  math: "chart",
  "machine-learning": "layers",
  vision: "image",
  llm: "spark",
  workflow: "box",
};
const channels = [
  { key: "content" as const, label: "Nội dung" },
  { key: "collaborative" as const, label: "Cộng đồng" },
  { key: "popular" as const, label: "Phổ biến" },
];
</script>
<template>
  <article class="resource-card" :class="`tone-${item.category}`">
    <div class="resource-art">
      <div class="art-grid" />
      <span class="art-shape shape-one" /><span
        class="art-shape shape-two"
      /><span class="topic-symbol"
        ><AppIcon :name="icons[item.category] ?? 'book'" :size="35" /></span
      ><span class="resource-type">BÀI ĐỌC MẪU</span
      ><span class="duration"
        ><AppIcon name="clock" :size="12" />{{ item.minutes }} phút</span
      ><button
        class="hide-button"
        :disabled="disabled"
        :aria-label="`${state.hidden ? 'Hiện lại' : 'Ẩn'} ${item.title}`"
        @click="$emit('hide', item)"
      >
        <AppIcon :name="state.hidden ? 'refresh' : 'close'" :size="15" />
      </button>
    </div>
    <div class="resource-body">
      <div class="resource-category">
        <span>{{ item.category_label }}</span><span v-if="state.views"
          >Đã xem</span
        ><span v-else>{{ item.level }}</span>
      </div>
      <h3>{{ item.title }}</h3>
      <p class="resource-description">{{ item.description }}</p>
      <div class="tags">
        <span v-for="tag in item.tags.slice(0, 3)" :key="tag">{{ tag }}</span>
      </div>
      <details v-if="result" class="reason-panel">
        <summary>
          <AppIcon name="spark" :size="14" /><span>{{ result.reason }}</span
          ><AppIcon name="down" :size="14" />
        </summary>
        <div class="reason-detail">
          <p class="score-label">
            Điểm xếp hạng <strong>{{ result.score.toFixed(3) }}</strong>
          </p>
          <p class="formula-hint">Điểm thô × trọng số = đóng góp</p>
          <div v-for="channel in channels" :key="channel.key" class="score-row">
            <span>{{ channel.label }}</span><code
              >{{ result.components[channel.key].toFixed(3) }} ×
              {{ (weights?.[channel.key] ?? 0).toFixed(2) }} =
              {{ result.contributions[channel.key].toFixed(3) }}</code
            >
          </div>
          <p
            v-if="result.evidence.content?.shared_tags?.length"
            class="evidence-note"
          >
            Nhãn chung với nguồn nội dung:
            {{ result.evidence.content.shared_tags.join(", ") }}.
          </p>
          <p class="evidence-note">
            Cộng đồng mẫu: {{ result.evidence.community_users }} hồ sơ đã tương
            tác. Điểm không phải xác suất bạn sẽ thích.
          </p>
        </div>
      </details>
    </div>
    <footer class="resource-footer">
      <button
        class="read-button"
        :disabled="disabled"
        @click="$emit('open', item)"
      >
        Đọc thử<AppIcon name="right" :size="16" /></button
      ><button
        class="like-button"
        :class="{ liked: state.liked }"
        :aria-pressed="state.liked"
        :disabled="disabled"
        :aria-label="`${state.liked ? 'Bỏ thích' : 'Yêu thích'} ${item.title}`"
        @click="$emit('like', item)"
      >
        <AppIcon name="heart" :size="17" />{{
          state.liked ? "Đã thích" : "Yêu thích"
        }}
      </button>
    </footer>
  </article>
</template>
