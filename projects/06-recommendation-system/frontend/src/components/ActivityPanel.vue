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
  hide: "Đã ẩn",
  preset: "Đã thêm kịch bản",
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
        <p class="eyebrow">BẠN CHỦ ĐỘNG VỚI HỒ SƠ</p>
        <h2>Sở thích & hoạt động</h2>
      </div>
      <span class="muted">Phiên bản {{ profile.revision }}</span>
    </div>
    <div class="preference-grid">
      <article>
        <h3>
          <AppIcon name="heart" :size="18" />Đang yêu thích
          <span>{{ liked.length }}</span>
        </h3>
        <div v-if="!liked.length" class="preference-empty">
          Chưa có bài yêu thích.
        </div>
        <div v-for="state in liked" :key="state.item_id" class="preference-row">
          <span
            >{{ title(state.item_id)
            }}<small v-if="state.hidden">Đồng thời đang ẩn</small></span
          ><button :disabled="disabled" @click="$emit('like', item(state))">
            Bỏ thích
          </button>
        </div>
      </article>
      <article>
        <h3>
          <AppIcon name="hide" :size="18" />Đang ẩn
          <span>{{ hidden.length }}</span>
        </h3>
        <div v-if="!hidden.length" class="preference-empty">
          Chưa ẩn tài nguyên nào.
        </div>
        <div
          v-for="state in hidden"
          :key="state.item_id"
          class="preference-row"
        >
          <span>{{ title(state.item_id) }}</span><button
            :disabled="disabled"
            @click="$emit('hide', item(state))"
          >
            Hiện lại
          </button>
        </div>
      </article>
    </div>
    <div class="history-panel">
      <h3>Lịch sử gần đây</h3>
      <p class="muted small">
        40 thao tác gần nhất của phiên này. Đặt lại hồ sơ vẫn giữ nhật ký.
      </p>
      <p v-if="!profile.history.length" class="preference-empty">
        Mở một bài đọc hoặc yêu thích để bắt đầu.
      </p>
      <ol>
        <li v-for="event in profile.history" :key="event.id">
          <span class="history-dot" />
          <div>
            <strong>{{
              event.action === "like" && event.details.value === false
                ? "Đã bỏ yêu thích"
                : event.action === "hide" && event.details.value === false
                  ? "Đã hiện lại"
                  : actionLabels[event.action]
            }}</strong>
            <p>
              {{
                title(event.details.item_id) ||
                (event.details.preset_id
                  ? presetLabels[event.details.preset_id]
                  : "Bắt đầu lại với hồ sơ trống")
              }}
            </p>
            <small
              >{{ new Date(event.created_at).toLocaleString("vi-VN") }} · v{{
                event.revision
              }}</small
            >
          </div>
        </li>
      </ol>
    </div>
  </section>
</template>
