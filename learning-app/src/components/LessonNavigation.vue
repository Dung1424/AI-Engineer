<script setup lang="ts">
import { computed } from "vue";
import { useCatalog, useLearning } from "../context";
import type { LearningDocument } from "../types";
import { lessonNavigation } from "../services/lesson-navigation";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ document: LearningDocument }>();
const catalog = useCatalog(),
  learning = useLearning();
const navigation = computed(() =>
  lessonNavigation(catalog, props.document, learning.state.value.lastLesson),
);
</script>

<template>
  <nav
    v-if="navigation"
    class="lesson-navigation is-sticky"
    aria-label="Chuyển bài nhanh"
  >
    <RouterLink
      v-if="navigation.previous"
      class="lesson-step lesson-step-previous"
      :to="navigation.previous.to"
      :title="navigation.previous.title"
    >
      <AppIcon name="ArrowLeft" :size="17" />
      <span
        ><small>{{ navigation.previous.label }}</small
        ><strong>{{ navigation.previous.title }}</strong></span
      >
    </RouterLink>
    <RouterLink
      v-else
      class="lesson-step lesson-step-previous"
      :to="navigation.contents.to"
    >
      <AppIcon name="ArrowLeft" :size="17" /><span
        ><small>Mục lục</small
        ><strong>{{ navigation.contents.title }}</strong></span
      >
    </RouterLink>
    <div class="lesson-navigation-middle">
      <RouterLink
        :to="navigation.contents.to"
        :title="navigation.contents.title"
        aria-label="Mục lục chặng"
      >
        <AppIcon name="List" :size="16" />
        <span>{{
          navigation.position >= 0
            ? `${navigation.position + 1} / ${navigation.total}`
            : "Mục lục"
        }}</span>
      </RouterLink>
      <RouterLink
        v-if="navigation.related"
        :to="navigation.related.to"
        :title="navigation.related.title"
        class="lesson-return"
        >Về bài học</RouterLink
      >
    </div>
    <RouterLink
      class="lesson-step lesson-step-next"
      :to="navigation.next.to"
      :title="navigation.next.title"
    >
      <span
        ><small>{{ navigation.next.label }}</small
        ><strong>{{ navigation.next.title }}</strong></span
      >
      <AppIcon name="ArrowRight" :size="17" />
    </RouterLink>
  </nav>
</template>
