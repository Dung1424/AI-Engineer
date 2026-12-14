<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ command: string; label: string }>();
const status = ref<"idle" | "copying" | "copied" | "error">("idle");
let generation = 0;
let resetTimer: ReturnType<typeof setTimeout> | undefined;

function reset() {
  generation++;
  clearTimeout(resetTimer);
  status.value = "idle";
}

async function copy() {
  reset();
  const current = generation;
  status.value = "copying";
  try {
    await navigator.clipboard.writeText(props.command);
    if (current !== generation) return;
    status.value = "copied";
    resetTimer = setTimeout(reset, 2000);
  } catch {
    if (current === generation) status.value = "error";
  }
}

watch(() => props.command, reset);
onBeforeUnmount(reset);
</script>

<template>
  <div class="command-block">
    <div class="command-block-toolbar">
      <span>Terminal</span>
      <button
        type="button"
        :aria-label="`Sao chép lệnh: ${label}`"
        :disabled="status === 'copying'"
        @click="copy"
      >
        <AppIcon :name="status === 'copied' ? 'Check' : 'Copy'" :size="16" />
        <span aria-live="polite">{{
          status === "copied"
            ? "Đã sao chép"
            : status === "copying"
              ? "Đang sao chép…"
              : "Sao chép"
        }}</span>
      </button>
    </div>
    <pre><code>{{ command }}</code></pre>
    <p v-if="status === 'error'" class="command-block-error" role="alert">
      Chưa sao chép được. Bạn có thể chọn lệnh và sao chép thủ công.
    </p>
  </div>
</template>

<style scoped>
.command-block {
  margin: 16px 0;
  overflow: hidden;
  color: #edf5ff;
  background: #18334e;
  border: 1px solid #375875;
  border-radius: 10px;
}
.command-block-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px;
  border-bottom: 1px solid #375875;
}
.command-block-toolbar > span {
  font-size: 12px;
  color: #bed2e5;
}
.command-block-toolbar button {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 10px;
  font: inherit;
  font-size: 12px;
  color: #edf5ff;
  background: #254866;
  border: 1px solid #52718d;
  border-radius: 6px;
  cursor: pointer;
}
.command-block-toolbar button:hover {
  background: #315575;
}
.command-block-toolbar button:focus-visible {
  outline: 2px solid #edf5ff;
  outline-offset: 3px;
}
.command-block-toolbar button:disabled {
  cursor: wait;
  opacity: 0.7;
}
pre {
  margin: 0;
  padding: 18px 20px;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.9;
}
code {
  font-family: ui-monospace, monospace;
}
.command-block-error {
  margin: 0;
  padding: 0 20px 16px;
  color: #ffcfcc;
  font-size: 13px;
  line-height: 1.8;
}
</style>
