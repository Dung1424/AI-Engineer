<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
import { renderDiagram } from "../services/diagrams";
import type { DiagramDefinition } from "../services/project-diagrams";

const props = defineProps<{ definition: DiagramDefinition }>();
const inlineHost = ref<HTMLElement>(),
  dialogHost = ref<HTMLElement>(),
  dialog = ref<HTMLDialogElement>(),
  viewport = ref<HTMLElement>();
const svg = ref(""),
  loading = ref(true),
  error = ref(""),
  expanded = ref(false),
  zoom = ref(1),
  width = ref(900),
  height = ref(600);
let generation = 0,
  disposed = false;
let drag: { x: number; y: number; pointer: number } | null = null;

function fit() {
  const box = viewport.value;
  if (!box || !svg.value) return;
  zoom.value = Math.max(
    0.1,
    Math.min(
      (box.clientWidth - 36) / width.value,
      (box.clientHeight - 36) / height.value,
      1,
    ),
  );
  box.scrollLeft = 0;
  box.scrollTop = 0;
}
function fitReadable() {
  const box = viewport.value;
  if (!box || !svg.value) return;
  // Luồng dài vẫn đọc được chữ; nút Vừa khung dành cho xem toàn cảnh.
  zoom.value = Math.max(
    0.65,
    Math.min((box.clientWidth - 36) / width.value, 1),
  );
  box.scrollLeft = 0;
  box.scrollTop = 0;
}
async function changeZoom(delta: number) {
  const box = viewport.value;
  if (!box) return;
  const previous = zoom.value;
  const x = (box.scrollLeft + box.clientWidth / 2) / previous;
  const y = (box.scrollTop + box.clientHeight / 2) / previous;
  zoom.value = Math.max(0.1, Math.min(3, previous + delta));
  await nextTick();
  box.scrollLeft = x * zoom.value - box.clientWidth / 2;
  box.scrollTop = y * zoom.value - box.clientHeight / 2;
}
async function toggleExpanded() {
  if (expanded.value) {
    dialog.value?.close();
    expanded.value = false;
  } else {
    dialog.value?.showModal();
    expanded.value = true;
  }
  await nextTick();
  fitReadable();
}
function startDrag(event: PointerEvent) {
  if (event.pointerType !== "mouse" || event.button !== 0 || !viewport.value)
    return;
  drag = { x: event.clientX, y: event.clientY, pointer: event.pointerId };
  viewport.value.setPointerCapture(event.pointerId);
  event.preventDefault();
}
function moveDrag(event: PointerEvent) {
  if (!drag || !viewport.value) return;
  viewport.value.scrollLeft -= event.clientX - drag.x;
  viewport.value.scrollTop -= event.clientY - drag.y;
  drag.x = event.clientX;
  drag.y = event.clientY;
}
function endDrag() {
  drag = null;
}
async function render() {
  const current = ++generation;
  svg.value = "";
  error.value = "";
  loading.value = true;
  try {
    const value = await renderDiagram(props.definition.source);
    if (disposed || current !== generation) return;
    const parsed = new DOMParser().parseFromString(value, "image/svg+xml");
    const root = parsed.documentElement;
    const dimensions = (root.getAttribute("viewBox") ?? "")
      .trim()
      .split(/\s+/)
      .map(Number);
    if (
      root.tagName.toLowerCase() !== "svg" ||
      dimensions.length !== 4 ||
      !dimensions.every(Number.isFinite) ||
      dimensions[2]! <= 0 ||
      dimensions[3]! <= 0
    )
      throw new Error("invalid_svg");
    width.value = dimensions[2]!;
    height.value = dimensions[3]!;
    root.setAttribute(
      "style",
      "display:block;width:100%;height:100%;max-width:none",
    );
    root.setAttribute("role", "img");
    root.setAttribute("aria-label", props.definition.title);
    svg.value = new XMLSerializer().serializeToString(root);
  } catch {
    if (!disposed && current === generation)
      error.value =
        "Chưa hiển thị được sơ đồ. Bấm thử lại; phần giải thích từng bước vẫn có bên dưới.";
  } finally {
    if (!disposed && current === generation) {
      loading.value = false;
      await nextTick();
      fitReadable();
    }
  }
}
watch(
  () => props.definition.source,
  () => {
    endDrag();
    void render();
  },
  { immediate: true },
);
onMounted(() => window.addEventListener("resize", fitReadable));
onBeforeUnmount(() => {
  disposed = true;
  generation++;
  endDrag();
  dialog.value?.close();
  window.removeEventListener("resize", fitReadable);
});
</script>

<template>
  <div class="project-diagram-root">
    <div ref="inlineHost"></div>
    <dialog
      ref="dialog"
      class="project-diagram-dialog"
      :aria-label="definition.title"
      @cancel.prevent="toggleExpanded"
    >
      <div ref="dialogHost"></div>
    </dialog>
    <Teleport
      v-if="inlineHost && dialogHost"
      :to="expanded ? dialogHost : inlineHost"
    >
      <figure class="project-diagram" :aria-label="definition.title">
        <figcaption class="project-diagram-heading">
          <div>
            <span>SƠ ĐỒ KIẾN TRÚC & LUỒNG</span>
            <h3>{{ definition.title }}</h3>
          </div>
          <div class="project-diagram-controls" aria-label="Điều khiển sơ đồ">
            <button
              aria-label="Thu nhỏ sơ đồ"
              :disabled="loading || !svg || zoom <= 0.1"
              @click="changeZoom(-0.15)"
            >
              <AppIcon name="ZoomOut" :size="17" /></button
            ><output
              :aria-label="`Mức phóng ${Math.round(zoom * 100)} phần trăm`"
              >{{ Math.round(zoom * 100) }}%</output
            ><button
              aria-label="Phóng lớn sơ đồ"
              :disabled="loading || !svg || zoom >= 3"
              @click="changeZoom(0.15)"
            >
              <AppIcon name="ZoomIn" :size="17" /></button
            ><button :disabled="loading || !svg" @click="fit()">
              Vừa khung</button
            ><button
              :aria-label="
                expanded ? 'Đóng chế độ phóng to' : 'Mở sơ đồ phóng to'
              "
              :disabled="!expanded && (loading || !svg)"
              @click="toggleExpanded"
            >
              <AppIcon
                :name="expanded ? 'X' : 'Maximize2'"
                :size="17"
              /><span>{{ expanded ? "Đóng" : "Phóng to" }}</span>
            </button>
          </div>
        </figcaption>
        <p class="project-diagram-description">{{ definition.description }}</p>
        <div v-if="loading" class="project-diagram-loading" role="status">
          Đang vẽ sơ đồ…
        </div>
        <div v-else-if="error" class="project-diagram-error" role="alert">
          <p>{{ error }}</p>
          <button class="secondary-button" @click="render">Thử vẽ lại</button>
        </div>
        <div
          v-else
          ref="viewport"
          class="project-diagram-viewport"
          tabindex="0"
          role="region"
          :aria-label="`Khung sơ đồ: ${definition.title}`"
          @pointerdown="startDrag"
          @pointermove="moveDrag"
          @pointerup="endDrag"
          @pointercancel="endDrag"
          @lostpointercapture="endDrag"
        >
          <div
            class="project-diagram-stage"
            :style="{
              width: width * zoom + 'px',
              height: height * zoom + 'px',
            }"
            v-html="svg"
          ></div>
        </div>
        <p class="project-diagram-help">
          <AppIcon name="Info" :size="14" />Theo chiều mũi tên để đọc luồng. Có
          thể phóng lớn rồi kéo hoặc cuộn để xem các nhánh.
        </p>
      </figure>
    </Teleport>
  </div>
</template>
