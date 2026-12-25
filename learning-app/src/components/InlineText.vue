<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ text: string }>();

const parts = computed(() => {
  const segments: { code: boolean; value: string }[] = [];
  const regex = /`([^`]+)`/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  while ((match = regex.exec(props.text)) !== null) {
    if (match.index > lastIndex) {
      segments.push({
        code: false,
        value: props.text.slice(lastIndex, match.index),
      });
    }
    segments.push({ code: true, value: match[1] ?? "" });
    lastIndex = regex.lastIndex;
  }
  if (lastIndex < props.text.length) {
    segments.push({ code: false, value: props.text.slice(lastIndex) });
  }
  return segments;
});
</script>

<template>
  <template v-for="(part, idx) in parts" :key="idx">
    <code v-if="part.code" class="pr-inline-code">{{ part.value }}</code>
    <template v-else>{{ part.value }}</template>
  </template>
</template>
