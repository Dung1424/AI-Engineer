<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { DocumentDetail, Evidence } from "../types";
import { sourceParts } from "../services/evidence";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ document: DocumentDetail; evidence?: Evidence }>();
const pageNumber = ref(1);
const viewMode = ref<"text" | "visual">("text");

watch(
  () => props.document.id,
  () => {
    pageNumber.value = 1;
    viewMode.value = "text";
  },
);
watch(
  () => props.evidence,
  (value) => {
    if (value) pageNumber.value = value.page;
  },
);

const page = computed(
  () =>
    props.document.pages.find((p) => p.number === pageNumber.value) ??
    props.document.pages[0]!,
);

const hasVisualPreview = computed(() =>
  /\.(png|jpe?g|pdf)$/i.test(props.document.name),
);

const activeBox = computed(() => {
  if (!props.evidence || props.evidence.page !== page.value.number) return null;
  if (props.evidence.box && props.evidence.box.length === 4) {
    return props.evidence.box;
  }
  const matched = page.value.lines.find(
    (line) =>
      line.box &&
      line.box.length === 4 &&
      line.start <= props.evidence!.start &&
      props.evidence!.start < line.end,
  );
  return matched?.box ?? null;
});

const parts = computed(() =>
  sourceParts(
    page.value.text,
    props.evidence?.page === page.value.number ? props.evidence : undefined,
  ),
);

const methodLabel = computed(() => {
  if (page.value.method === "paddleocr") return "OCR";
  if (page.value.method === "docx") return "DOCX";
  return "Lớp chữ";
});
</script>
<template>
  <section class="source-panel" aria-label="Văn bản nguồn">
    <div class="panel-title">
      <div>
        <AppIcon name="file" :size="18" />
        <h2>Văn bản nguồn</h2>
      </div>
      <div class="source-mode-group">
        <button
          v-if="hasVisualPreview"
          type="button"
          class="mode-chip"
          :class="{ active: viewMode === 'text' }"
          @click="viewMode = 'text'"
        >
          Văn bản
        </button>
        <button
          v-if="hasVisualPreview"
          type="button"
          class="mode-chip"
          :class="{ active: viewMode === 'visual' }"
          @click="viewMode = 'visual'"
        >
          Ảnh & khung
        </button>
        <span class="subtle-badge">{{ methodLabel }}</span>
      </div>
    </div>
    <div class="source-toolbar">
      <span>TRANG {{ page.number }} / {{ document.pages.length }}</span>
      <div>
        <button
          class="icon-button"
          :disabled="page.number <= 1"
          aria-label="Trang trước"
          @click="pageNumber--"
        >
          <AppIcon class="rotate" name="right" :size="15" /></button
        ><button
          class="icon-button"
          :disabled="page.number >= document.pages.length"
          aria-label="Trang sau"
          @click="pageNumber++"
        >
          <AppIcon name="right" :size="15" />
        </button>
      </div>
    </div>
    <div class="paper-stage">
      <div
        v-if="viewMode === 'visual' && hasVisualPreview"
        class="visual-overlay-stage"
      >
        <div class="visual-frame">
          <img
            :src="`/api/v1/documents/${document.id}/preview/${page.number}`"
            :alt="`Trang ${page.number} của ${document.name}`"
            class="visual-image"
          />
          <svg
            v-if="page.width && page.height"
            class="bbox-svg"
            :viewBox="`0 0 ${page.width} ${page.height}`"
            preserveAspectRatio="none"
          >
            <rect
              v-for="(line, idx) in page.lines.filter(
                (l) => l.box && l.box.length === 4,
              )"
              :key="idx"
              class="bbox-line"
              :x="line.box![0]"
              :y="line.box![1]"
              :width="Math.max(1, line.box![2]! - line.box![0]!)"
              :height="Math.max(1, line.box![3]! - line.box![1]!)"
            />
            <rect
              v-if="activeBox"
              class="bbox-active"
              :x="activeBox[0]"
              :y="activeBox[1]"
              :width="Math.max(1, activeBox[2]! - activeBox[0]!)"
              :height="Math.max(1, activeBox[3]! - activeBox[1]!)"
            />
          </svg>
        </div>
      </div>
      <article v-else class="document-paper">
        <div class="paper-corner"></div>
        <div class="paper-kicker">
          BẢN VĂN BẢN ĐÃ ĐỌC
          <span>{{ String(page.number).padStart(2, "0") }}</span>
        </div>
        <pre
          class="source-text"
        ><template v-if="parts.highlight">{{ parts.before }}<mark>{{ parts.highlight }}</mark>{{ parts.after }}</template><template v-else>{{ page.text }}</template></pre>
        <div class="paper-footer">
          MÂY DOCUMENTS <span>NGUỒN ĐỂ ĐỐI CHIẾU</span>
        </div>
      </article>
    </div>
    <div class="source-caption">
      <AppIcon name="info" :size="15" /><span
        >Bấm nguồn bên phải để tô sáng đúng đoạn{{
          hasVisualPreview ? " hoặc chuyển sang Ảnh & khung để xem vị trí OCR." : "."
        }}</span
      >
    </div>
    <a
      class="text-link original-link"
      :href="`/api/v1/documents/${document.id}/original`"
      download
      ><AppIcon name="external" :size="14" />Tải file gốc để đối chiếu bố cục</a
    >
  </section>
</template>
