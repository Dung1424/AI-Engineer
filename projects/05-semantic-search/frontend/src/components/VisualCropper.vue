<script setup lang="ts">
import { computed, ref } from "vue";
import type { RegionBox } from "../types";

const props = defineProps<{
  src: string;
  regions: RegionBox[];
  cropBox: [number, number, number, number] | null;
  palette: string[];
  colorNames: string[];
  disabled: boolean;
}>();

const emit = defineEmits<{
  "update:cropBox": [box: [number, number, number, number] | null];
  apply: [box: [number, number, number, number] | null];
}>();

const stageRef = ref<HTMLDivElement | null>(null);
const dragging = ref(false);
const startPt = ref<{ x: number; y: number } | null>(null);
const draftBox = ref<[number, number, number, number] | null>(null);

const activeBox = computed<[number, number, number, number]>(
  () => draftBox.value ?? props.cropBox ?? [0, 0, 1, 1],
);

const isCropped = computed(() => {
  const b = activeBox.value;
  return b[0] > 0.01 || b[1] > 0.01 || b[2] < 0.98 || b[3] < 0.98;
});

const boxStyle = computed(() => {
  const [x, y, w, h] = activeBox.value;
  return {
    left: `${(x * 100).toFixed(2)}%`,
    top: `${(y * 100).toFixed(2)}%`,
    width: `${(w * 100).toFixed(2)}%`,
    height: `${(h * 100).toFixed(2)}%`,
  };
});

function toNormalized(event: PointerEvent) {
  const el = stageRef.value;
  if (!el) return { x: 0, y: 0 };
  const rect = el.getBoundingClientRect();
  const x = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
  const y = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height));
  return { x, y };
}

function onPointerDown(event: PointerEvent) {
  if (props.disabled) return;
  (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
  const pt = toNormalized(event);
  dragging.value = true;
  startPt.value = pt;
  draftBox.value = [pt.x, pt.y, 0.05, 0.05];
}

function onPointerMove(event: PointerEvent) {
  if (!dragging.value || !startPt.value) return;
  const pt = toNormalized(event);
  const x = Math.min(startPt.value.x, pt.x);
  const y = Math.min(startPt.value.y, pt.y);
  const w = Math.max(0.06, Math.abs(pt.x - startPt.value.x));
  const h = Math.max(0.06, Math.abs(pt.y - startPt.value.y));
  draftBox.value = [
    Number(x.toFixed(3)),
    Number(y.toFixed(3)),
    Number(Math.min(1 - x, w).toFixed(3)),
    Number(Math.min(1 - y, h).toFixed(3)),
  ];
}

function onPointerUp() {
  if (!dragging.value) return;
  dragging.value = false;
  const finalBox = draftBox.value;
  draftBox.value = null;
  startPt.value = null;
  if (!finalBox || finalBox[2] < 0.08 || finalBox[3] < 0.08) {
    return;
  }
  emit("update:cropBox", finalBox);
  emit("apply", finalBox);
}

function selectRegion(reg: RegionBox) {
  const isFull = reg.id === "full";
  const next = isFull ? null : reg.box;
  emit("update:cropBox", next);
  emit("apply", next);
}

function isRegionSelected(reg: RegionBox): boolean {
  if (reg.id === "full") return !props.cropBox;
  if (!props.cropBox) return false;
  return reg.box.every((v, idx) => Math.abs(v - props.cropBox![idx]) < 0.02);
}
</script>

<template>
  <div class="lens-cropper">
    <div
      ref="stageRef"
      class="lens-stage"
      title="Kéo chuột để khoanh vùng vật thể muốn tìm (kiểu Google Lens)"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
    >
      <img :src="src" alt="Ảnh truy vấn" class="lens-image" draggable="false" />
      <div
        class="lens-frame"
        :class="{ active: isCropped, dragging }"
        :style="boxStyle"
      >
        <span class="lens-corner tl" />
        <span class="lens-corner tr" />
        <span class="lens-corner bl" />
        <span class="lens-corner br" />
      </div>
    </div>

    <div class="lens-controls">
      <div class="lens-regions">
        <span class="muted small">Vùng vật thể:</span>
        <button
          v-for="reg in regions.length
            ? regions
            : [{ id: 'full', label: 'Toàn ảnh', box: [0, 0, 1, 1] as [number, number, number, number] }]"
          :key="reg.id"
          type="button"
          class="region-pill"
          :class="{ active: isRegionSelected(reg) }"
          :disabled="disabled"
          @click="selectRegion(reg)"
        >
          {{ reg.label }}
        </button>
        <button
          v-if="cropBox"
          type="button"
          class="tag-clear-btn"
          :disabled="disabled"
          @click="
            emit('update:cropBox', null);
            emit('apply', null);
          "
        >
          Đặt lại toàn ảnh
        </button>
      </div>

      <div v-if="palette.length" class="lens-palette">
        <span class="muted small">Tông màu ảnh truy vấn:</span>
        <span
          v-for="hex in palette"
          :key="hex"
          class="swatch-dot"
          :style="{ backgroundColor: hex }"
          :title="hex"
        />
        <span v-if="colorNames.length" class="muted small">
          ({{ colorNames.slice(0, 3).join(", ") }})
        </span>
      </div>
      <p class="lens-hint">
        Kéo chuột trực tiếp trên ảnh để khoanh đúng vật thể cần tìm — hệ thống tự đối chiếu lại ngay.
      </p>
    </div>
  </div>
</template>
