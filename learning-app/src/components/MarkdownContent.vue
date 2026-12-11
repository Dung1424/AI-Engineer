<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  nextTick,
  onBeforeUnmount,
  ref,
  watch,
} from "vue";
import { useRouter } from "vue-router";
import { useCatalog } from "../context";
import { renderMarkdown, type Heading } from "../services/markdown";
import { renderDiagram } from "../services/diagrams";
const CodeLab = defineAsyncComponent(() => import("./code-lab/CodeLab.vue"));
const labDialog = ref<HTMLDialogElement>();
const activeSnippet = ref<{
  source: string;
  language: string;
  id: number;
} | null>(null);
function closeLab() {
  labDialog.value?.close();
  activeSnippet.value = null;
}
const props = defineProps<{ source: string; path: string }>();
const emit = defineEmits<{ headings: [Heading[]] }>();
const catalog = useCatalog(),
  router = useRouter(),
  container = ref<HTMLElement>(),
  message = ref("");
const rendered = computed(() =>
  renderMarkdown(props.source, props.path, catalog),
);
let version = 0;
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
      for (const element of diagrams) {
        if (current !== version) return;
        try {
          const svg = await renderDiagram(element.textContent ?? "", "lesson");
          if (current === version && element.isConnected) {
            const target = element.parentElement!;
            target.innerHTML = svg;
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
watch(() => props.path, closeLab);
onBeforeUnmount(() => {
  closeLab();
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
  const runButton = target.closest<HTMLButtonElement>("button[data-run-code]");
  if (runButton) {
    activeSnippet.value = {
      source:
        runButton.closest(".code-block")?.querySelector("code")?.textContent ??
        "",
      language: runButton.dataset.runLanguage ?? "python",
      id: Number(runButton.dataset.runCode),
    };
    await nextTick();
    labDialog.value?.showModal();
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
  <dialog
    v-if="activeSnippet"
    ref="labDialog"
    class="lab-dialog"
    aria-label="Viết và chạy ví dụ"
    @cancel.prevent="closeLab"
  >
    <div class="lab-dialog-header">
      <span>Thử thay đổi ví dụ để hiểu cách hoạt động</span
      ><button
        class="icon-button"
        aria-label="Đóng phần chạy thử"
        @click="closeLab"
      >
        ×
      </button>
    </div>
    <CodeLab
      :key="path + ':' + activeSnippet.id"
      :path="path"
      :source="activeSnippet.source"
      :language="activeSnippet.language"
      :snippet-id="activeSnippet.id"
    />
  </dialog>
</template>
