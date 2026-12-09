<script setup lang="ts">
import { ref } from "vue";
import type { Analysis, ImageDetail } from "../types";
import { decisionLabels } from "../types";
import { api } from "../services/api";
import AnalysisPanel from "./AnalysisPanel.vue";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{ image: ImageDetail }>();
const snapshot = ref<Analysis>(),
  snapshotId = ref<number>(),
  loading = ref(false),
  error = ref("");
const actions: Record<string, string> = {
  analyzed: "Phân tích lần đầu",
  reanalyzed: "Phân tích lại ảnh",
  reviewed: "Lưu quyết định",
};
async function loadSnapshot(id: number) {
  if (loading.value) return;
  loading.value = true;
  error.value = "";
  try {
    snapshot.value = await api.snapshot(props.image.id, id);
    snapshotId.value = id;
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được kết quả cũ.";
  } finally {
    loading.value = false;
  }
}
function formatDate(value: string) {
  return new Date(value).toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
</script>
<template>
  <div class="history-panel">
    <template v-if="snapshot"
      ><button class="text-button history-back" @click="snapshot = undefined">
        <AppIcon name="right" class="rotate" :size="14" />Quay về lịch sử
      </button>
      <div class="snapshot-banner">
        Đang xem lần phân tích #{{ snapshotId }}. Quyết định hiện tại của ảnh
        không thay đổi.
      </div>
      <AnalysisPanel :analysis="snapshot" /></template
    ><template v-else
      ><h3>Mỗi quyết định đều có lý do.</h3>
      <p class="history-intro">
        Các lần phân tích được giữ riêng; phân tích lại không xóa kết quả cũ.
      </p>
      <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
      <div
        v-for="event in image.history"
        :key="event.revision"
        class="history-event"
      >
        <span class="history-event-icon"
          ><AppIcon
            :name="event.action === 'reviewed' ? 'user' : 'spark'"
            :size="14"
        /></span>
        <div>
          <strong>{{ actions[event.action] ?? event.action }}</strong><small
            >Bản {{ event.revision }} ·
            {{ formatDate(event.created_at) }}</small
          >
          <p v-if="event.changes.after">
            {{
              event.changes.before
                ? decisionLabels[event.changes.before.status] + " → "
                : ""
            }}<b>{{ decisionLabels[event.changes.after.status] }}</b>
          </p>
          <blockquote v-if="event.changes.after?.reason">
            {{ event.changes.after.reason }}
          </blockquote>
          <button
            class="text-button"
            :disabled="loading"
            @click="loadSnapshot(event.analysis_id)"
          >
            Xem lần phân tích #{{ event.analysis_id
            }}<AppIcon name="right" :size="12" />
          </button>
        </div>
      </div>
      <p class="history-disclaimer">
        Lịch sử thuộc phiên local, chưa có tài khoản người duyệt hay log chống
        chỉnh sửa.
      </p></template
    >
  </div>
</template>
