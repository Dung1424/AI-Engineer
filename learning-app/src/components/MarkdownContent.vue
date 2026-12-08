<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useCatalog } from "../context";
import { renderMarkdown, type Heading } from "../services/markdown";
const props = defineProps<{ source: string; path: string }>();
const emit = defineEmits<{ headings: [Heading[]] }>();
const catalog = useCatalog(),
  router = useRouter(),
  container = ref<HTMLElement>(),
  message = ref("");
const rendered = computed(() =>
  renderMarkdown(props.source, props.path, catalog),
);
let version = 0,
  diagramNumber = 0;
watch(
  rendered,
  async (value) => {
    const current = ++version;
    emit("headings", value.headings);
    await nextTick();
    const diagrams = [
      ...(container.value?.querySelectorAll<HTMLElement>(".mermaid-source") ??
        []),
    ];
    if (!diagrams.length) return;
    try {
      const { default: mermaid } = await import("mermaid");
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        theme: "base",
        fontFamily: "system-ui, sans-serif",
        flowchart: { htmlLabels: false },
        themeVariables: {
          primaryColor: "#eef3ff",
          primaryTextColor: "#253454",
          primaryBorderColor: "#9cb3ed",
          lineColor: "#98a8c0",
          fontSize: "14px",
        },
      });
      for (const element of diagrams) {
        if (current !== version) return;
        try {
          const result = await mermaid.render(
            `learning-diagram-${Date.now()}-${diagramNumber++}`,
            element.textContent ?? "",
          );
          if (current === version && element.isConnected) {
            const target = element.parentElement!;
            target.innerHTML = result.svg;
          }
        } catch {
          element.insertAdjacentHTML(
            "beforebegin",
            '<p class="diagram-error">Sơ đồ chưa hiển thị được; mã gốc vẫn ở dưới để bạn đối chiếu.</p>',
          );
        }
      }
    } catch {
      message.value =
        "Chưa tải được bộ vẽ sơ đồ. Bạn vẫn có thể đọc mã sơ đồ gốc.";
    }
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  version++;
});
async function onClick(event: MouseEvent) {
  const target = event.target as HTMLElement;
  const link = target.closest<HTMLAnchorElement>("a[data-content-link]");
  if (link && !event.metaKey && !event.ctrlKey && !event.shiftKey) {
    event.preventDefault();
    await router.push(link.getAttribute("href")!);
    return;
  }
  const button = target.closest<HTMLButtonElement>("button[data-copy-code]");
  if (button) {
    try {
      await navigator.clipboard.writeText(
        button.closest(".code-block")?.querySelector("code")?.textContent ?? "",
      );
      button.textContent = "Đã sao chép";
    } catch {
      message.value =
        "Trình duyệt chưa cho phép sao chép. Bạn có thể chọn và sao chép code trực tiếp.";
    }
  }
}
</script>
<template>
  <div v-if="message" class="inline-notice" role="status">{{ message }}</div>
  <div
    ref="container"
    class="prose"
    v-html="rendered.html"
    @click="onClick"
  ></div>
</template>
