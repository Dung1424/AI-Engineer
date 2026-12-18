<script setup lang="ts">
import { computed } from "vue";
import type { Item, ItemState, Profile } from "../types";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  profile: Profile;
  catalog: Map<string, Item>;
  disabled: boolean;
}>();
defineEmits<{ like: [item: Item]; hide: [item: Item] }>();

const liked = computed(() => props.profile.states.filter((item) => item.liked));
const hidden = computed(() =>
  props.profile.states.filter((item) => item.hidden),
);

function title(id?: string) {
  return id ? (props.catalog.get(id)?.title ?? id) : "";
}
function item(state: ItemState) {
  return props.catalog.get(state.item_id)!;
}

const actionLabels: Record<string, string> = {
  view: "Đã mở bài đọc",
  like: "Đã yêu thích",
  hide: "Đã ẩn (không quan tâm)",
  preset: "Đã áp dụng hồ sơ mẫu",
  onboarding: "Đã chọn chủ đề quan tâm",
  reset: "Đã đặt lại hồ sơ",
};
const presetLabels: Record<string, string> = {
  foundation: "Học nền tảng",
  backend: "Xây backend",
  vision: "Khám phá thị giác máy tính",
};
</script>
<template>
  <section class="activity-panel">
    <div class="section-heading">
      <div>
        <h2>Sở thích &amp; hoạt động của bạn</h2>
        <p class="muted small">
          Mọi lượt thích, ẩn hoặc đọc bài đều được lưu vào tài khoản của bạn (v{{
            profile.revision
          }}).
        </p>
      </div>
    </div>

    <div class="preference-grid">
      <article class="panel-box">
        <h3>
          <AppIcon name="heart" :size="16" />Bài đã thích ({{ liked.length }})
        </h3>
        <p v-if="!liked.length" class="muted small">Chưa có bài yêu thích nào.</p>
        <div v-for="state in liked" :key="state.item_id" class="preference-row">
          <span>{{ title(state.item_id) }}</span>
          <button
            type="button"
            class="button subtle"
            :disabled="disabled"
            @click="$emit('like', item(state))"
          >
            Bỏ thích
          </button>
        </div>
      </article>

      <article class="panel-box">
        <h3>
          <AppIcon name="hide" :size="16" />Bài đã ẩn ({{ hidden.length }})
        </h3>
        <p v-if="!hidden.length" class="muted small">Chưa ẩn bài nào.</p>
        <div v-for="state in hidden" :key="state.item_id" class="preference-row">
          <span>{{ title(state.item_id) }}</span>
          <button
            type="button"
            class="button subtle"
            :disabled="disabled"
            @click="$emit('hide', item(state))"
          >
            Hiện lại
          </button>
        </div>
      </article>
    </div>

    <div class="panel-box history-panel">
      <h3>Lịch sử tương tác gần đây</h3>
      <p v-if="!profile.history.length" class="muted small">
        Hãy mở đọc hoặc bấm Thích vài bài ở mục Dành cho bạn để bắt đầu.
      </p>
      <ol class="history-list">
        <li v-for="event in profile.history" :key="event.id">
          <span class="history-dot" />
          <div>
            <strong>
              {{
                event.action === "like" && event.details.value === false
                  ? "Đã bỏ thích"
                  : event.action === "hide" && event.details.value === false
                    ? "Đã hiện lại"
                    : (actionLabels[event.action] ?? event.action)
              }}
            </strong>
            <p class="muted small">
              {{
                title(event.details.item_id) ||
                (event.details.categories?.length
                  ? `Chủ đề: ${event.details.categories.join(", ")}`
                  : event.details.preset_id
                    ? presetLabels[event.details.preset_id]
                    : "Bắt đầu lại với hồ sơ trống")
              }}
            </p>
            <small class="muted">
              {{ new Date(event.created_at).toLocaleString("vi-VN") }}
            </small>
          </div>
        </li>
      </ol>
    </div>
  </section>
</template>
