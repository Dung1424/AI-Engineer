<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ value: string; label: string }>();
const status = ref<"idle" | "copying" | "copied" | "error">("idle");
let generation = 0;
let timer: ReturnType<typeof setTimeout> | undefined;

function reset() {
  generation++;
  clearTimeout(timer);
  status.value = "idle";
}

async function copy() {
  reset();
  const current = generation;
  status.value = "copying";
  try {
    await navigator.clipboard.writeText(props.value);
    if (current !== generation) return;
    status.value = "copied";
    timer = setTimeout(reset, 2000);
  } catch {
    if (current === generation) status.value = "error";
  }
}

watch(() => props.value, reset);
onBeforeUnmount(reset);
</script>

<template>
  <div class="copy-value">
    <code>{{ value }}</code>
    <button
      type="button"
      :aria-label="`Sao chép ${label}`"
      :disabled="status === 'copying'"
      @click="copy"
    >
      <AppIcon :name="status === 'copied' ? 'Check' : 'Copy'" :size="15" />
      <span aria-live="polite">{{
        status === "copied" ? "Đã chép" : "Chép"
      }}</span>
    </button>
    <small v-if="status === 'error'" role="alert"
      >Chưa sao chép được; hãy chọn và chép thủ công.</small
    >
  </div>
</template>

<style scoped>
.copy-value {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
code {
  color: #24415b;
  user-select: all;
  overflow-wrap: anywhere;
}
button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 8px;
  border: 1px solid #d6e2ec;
  border-radius: 7px;
  background: #f4f8fb;
  color: #4267ae;
  cursor: pointer;
  font: inherit;
  font-size: 12px;
  white-space: nowrap;
}
button:hover {
  background: #e8f0f7;
}
button:focus-visible {
  outline: 2px solid #4267ae;
  outline-offset: 2px;
}
button:disabled {
  opacity: 0.6;
  cursor: wait;
}
small {
  flex-basis: 100%;
  color: #a33636;
}
</style>
