<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { DocumentDetail, Evidence } from "../types";
import { sourceParts } from "../services/evidence";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{ document: DocumentDetail; evidence?: Evidence }>();
const pageNumber = ref(1);
watch(
  () => props.document.id,
  () => {
    pageNumber.value = 1;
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
    props.document.pages.find((page) => page.number === pageNumber.value) ??
    props.document.pages[0]!,
);
const parts = computed(() =>
  sourceParts(
    page.value.text,
    props.evidence?.page === page.value.number ? props.evidence : undefined,
  ),
);
</script>
<template>
  <section class="source-panel" aria-label="Văn bản nguồn">
    <div class="panel-title">
      <div>
        <AppIcon name="file" :size="18" />
        <h2>Văn bản nguồn</h2>
      </div>
      <span class="subtle-badge">{{
        page.method === "paddleocr" ? "OCR" : "Lớp chữ"
      }}</span>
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
      <article class="document-paper">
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
        >Đây là văn bản đã trích, không giữ bố cục PDF gốc. Bấm nguồn bên phải
        để tô sáng đúng đoạn.</span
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
