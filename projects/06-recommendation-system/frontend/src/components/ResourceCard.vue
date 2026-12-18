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

const channels = [
  { key: "content" as const, label: "Nội dung" },
  { key: "collaborative" as const, label: "Cộng đồng" },
  { key: "popular" as const, label: "Phổ biến" },
];
</script>
<template>
  <article class="resource-card" :class="[`cat-${item.category}`, { 'is-hidden': state.hidden }]">
    <header class="card-top">
      <div class="card-badges">
        <span class="cat-dot" :class="`dot-${item.category}`" />
        <span class="cat-name">{{ item.category_label }}</span>
        <span class="sep">·</span>
        <span class="meta-time">{{ item.minutes }} phút</span>
        <span v-if="result?.is_cold_item" class="pill-new">Mới · COLD-ITEM</span>
        <span v-else-if="state.views > 0" class="pill-seen">Đã xem</span>
      </div>
      <button
        type="button"
        class="hide-button"
        :disabled="disabled"
        :title="state.hidden ? 'Hiện lại bài này' : 'Không quan tâm (ẩn & giảm bài tương tự)'"
        :aria-label="`${state.hidden ? 'Hiện lại' : 'Ẩn'} ${item.title}`"
        @click="$emit('hide', item)"
      >
        <AppIcon :name="state.hidden ? 'refresh' : 'close'" :size="14" />
      </button>
    </header>

    <div class="card-content">
      <h3 class="card-title">{{ item.title }}</h3>
      <p class="card-desc">{{ item.description }}</p>

      <div class="card-tags">
        <span v-for="tag in item.tags.slice(0, 3)" :key="tag">#{{ tag }}</span>
      </div>

      <div v-if="result" class="card-reason">
        <AppIcon name="spark" :size="13" />
        <span>{{ result.reason }}</span>
      </div>
    </div>

    <footer class="card-actions">
      <button
        type="button"
        class="read-button"
        :disabled="disabled"
        @click="$emit('open', item)"
      >
        Đọc bài
        <AppIcon name="right" :size="14" />
      </button>
      <button
        type="button"
        class="like-button"
        :class="{ liked: state.liked }"
        :aria-pressed="state.liked"
        :disabled="disabled"
        :aria-label="`${state.liked ? 'Bỏ thích' : 'Yêu thích'} ${item.title}`"
        @click="$emit('like', item)"
      >
        <AppIcon name="heart" :size="15" />
        {{ state.liked ? "Đã thích" : "Thích" }}
      </button>

      <details v-if="result" class="score-details">
        <summary>Điểm {{ result.score.toFixed(3) }}</summary>
        <div class="reason-detail">
          <p class="formula-hint">
            Điểm xếp hạng <strong>{{ result.score.toFixed(3) }}</strong> (không phải xác suất)
          </p>
          <div v-for="channel in channels" :key="channel.key" class="score-row">
            <span>{{ channel.label }}</span>
            <code>
              {{ result.components[channel.key].toFixed(2) }} ×
              {{ (weights?.[channel.key] ?? 0).toFixed(2) }} =
              {{ result.contributions[channel.key].toFixed(3) }}
            </code>
          </div>
          <p v-if="result.evidence.cold_item_adaptive" class="evidence-note">
            Bài mới: dùng 100% tín hiệu nội dung để không bị bài cũ lấn át.
          </p>
          <p
            v-if="result.evidence.negative_penalty && result.evidence.negative_penalty > 0"
            class="evidence-note"
          >
            Đã giảm {{ result.evidence.negative_penalty.toFixed(3) }} điểm do gần mục bạn ẩn.
          </p>
          <p
            v-if="result.evidence.content?.shared_tags?.length"
            class="evidence-note"
          >
            Nhãn chung: {{ result.evidence.content.shared_tags.join(", ") }}.
          </p>
          <p class="evidence-note">
            Cộng đồng: {{ result.evidence.community_users }} người đã tương tác.
          </p>
        </div>
      </details>
    </footer>
  </article>
</template>
