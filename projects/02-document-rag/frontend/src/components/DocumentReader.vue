<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { api } from "../services/api";
import type { DocumentDetail, Evidence } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  documentId: string | null;
  source: Evidence | null;
}>();
const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>(),
  document = ref<DocumentDetail | null>(null),
  error = ref(""),
  loading = ref(false),
  page = ref(1);
let version = 0;
watch(
  () => props.documentId,
  async (id) => {
    const requestVersion = ++version;
    if (!id) {
      dialog.value?.close();
      document.value = null;
      return;
    }
    await nextTick();
    if (!dialog.value?.open) dialog.value?.showModal();
    loading.value = true;
    error.value = "";
    document.value = null;
    page.value = props.source?.page ?? 1;
    try {
      const value = await api.document(id);
      if (requestVersion === version) document.value = value;
    } catch (cause) {
      if (requestVersion === version)
        error.value =
          cause instanceof Error ? cause.message : "Không đọc được tài liệu.";
    } finally {
      if (requestVersion === version) loading.value = false;
    }
  },
);
watch(
  () => props.source,
  (source) => {
    if (source) page.value = source.page;
  },
);
const text = computed(() => document.value?.pages[page.value - 1] ?? "");
const highlighted = computed(
  () =>
    props.source &&
    props.source.page === page.value &&
    props.source.document_id === document.value?.id,
);
const segments = computed(() => {
  const source = props.source;
  if (!highlighted.value || !source)
    return { before: text.value, quote: "", after: "" };
  // Backend đếm Unicode code point; slice chuỗi JavaScript đếm UTF-16 code unit.
  const characters = Array.from(text.value);
  return {
    before: characters.slice(0, source.start).join(""),
    quote: characters.slice(source.start, source.end).join(""),
    after: characters.slice(source.end).join(""),
  };
});
</script>
<template>
  <dialog ref="dialog" class="document-reader" @cancel.prevent="emit('close')">
    <header>
      <div>
        <span class="eyebrow">VĂN BẢN ĐÃ TRÍCH XUẤT</span>
        <h2>{{ document?.title ?? "Đang mở tài liệu…" }}</h2>
        <p v-if="document">
          {{ document.filename }} · {{ document.chunk_count }} đoạn ·
          {{ document.page_count }} trang · Phiên bản {{ document.version ?? 1
          }}{{ document.is_active === false ? " · Nguồn lịch sử" : "" }}
        </p>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng tài liệu"
        @click="emit('close')"
      >
        <AppIcon name="close" />
      </button>
    </header>
    <div v-if="loading" class="reader-loading">
      <span class="spinner"></span>Đang đọc tài liệu…
    </div>
    <p v-else-if="error" class="inline-error">{{ error }}</p>
    <template v-else-if="document"
      ><div class="reader-toolbar">
        <span>Trang {{ page }} / {{ document.page_count }}</span>
        <div>
          <button
            class="icon-button"
            aria-label="Trang trước"
            :disabled="page <= 1"
            @click="page--"
          >
            <AppIcon name="right" class="flip" :size="16" /></button
          ><button
            class="icon-button"
            aria-label="Trang sau"
            :disabled="page >= document.page_count"
            @click="page++"
          >
            <AppIcon name="right" :size="16" />
          </button>
        </div>
      </div>
      <p v-if="source && highlighted" class="reader-hint">
        <AppIcon name="info" :size="14" />Đoạn tô sáng là chunk được chọn, vị
        trí {{ source.start }}–{{ source.end }} trên trang.
      </p>
      <div class="document-text">
        {{ segments.before
        }}<mark v-if="segments.quote">{{ segments.quote }}</mark
        >{{ segments.after }}
      </div>
      <footer>
        <span>SHA256 {{ document.sha256.slice(0, 16) }}…</span
        ><span>Trích văn bản, không hiển thị bố cục PDF gốc.</span>
      </footer></template
    >
  </dialog>
</template>
