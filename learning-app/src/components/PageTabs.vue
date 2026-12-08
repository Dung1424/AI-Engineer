<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useCatalog } from "../context";
import { createPageTabs, sessionTabStorage } from "../composables/usePageTabs";
import AppIcon from "./AppIcon.vue";

const store = createPageTabs(useCatalog(), useRouter(), sessionTabStorage());
const { tabs, activePath } = store;
const strip = ref<HTMLElement>();
function revealActive() {
  const container = strip.value;
  const active = container?.querySelector<HTMLElement>(".is-active");
  if (!container || !active) return;
  const bounds = container.getBoundingClientRect();
  const tabBounds = active.getBoundingClientRect();
  if (tabBounds.left < bounds.left)
    container.scrollLeft -= bounds.left - tabBounds.left;
  else if (tabBounds.right > bounds.right)
    container.scrollLeft += tabBounds.right - bounds.right;
}
watch(
  [activePath, () => tabs.value.length],
  async () => {
    await nextTick();
    revealActive();
  },
  { immediate: true },
);
async function closeTab(path: string) {
  await store.close(path);
  await nextTick();
  strip.value
    ?.querySelector<HTMLAnchorElement>(".is-active .page-tab-link")
    ?.focus({ preventScroll: true });
}
let resizeObserver: ResizeObserver | undefined;
onMounted(() => {
  resizeObserver = new ResizeObserver(revealActive);
  if (strip.value) resizeObserver.observe(strip.value);
});
onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  store.dispose();
});
</script>

<template>
  <nav class="open-pages" aria-label="Các trang đã mở">
    <span class="open-pages-label"
      ><AppIcon name="Files" :size="15" />ĐANG MỞ</span
    >
    <div ref="strip" class="open-pages-strip">
      <div
        v-for="tab in tabs"
        :key="tab.path"
        class="open-page-tab"
        :class="{ 'is-active': tab.path === activePath }"
      >
        <RouterLink
          :to="tab.path"
          class="page-tab-link"
          :aria-current="tab.path === activePath ? 'page' : undefined"
          :title="tab.title"
        >
          <AppIcon :name="tab.icon" :size="15" /><span>{{ tab.title }}</span>
        </RouterLink>
        <button
          v-if="tabs.length > 1 || tab.path !== '/'"
          class="page-tab-close"
          :aria-label="'Đóng tab ' + tab.title"
          :title="'Đóng tab ' + tab.title"
          @click="closeTab(tab.path)"
        >
          <AppIcon name="X" :size="14" />
        </button>
      </div>
    </div>
    <button
      class="close-other-tabs"
      :disabled="tabs.length < 2"
      aria-label="Chỉ giữ tab hiện tại"
      title="Chỉ giữ tab hiện tại"
      @click="store.closeOthers"
    >
      <AppIcon name="PanelLeftClose" :size="17" />
    </button>
  </nav>
</template>
