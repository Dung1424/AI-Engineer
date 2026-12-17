<script setup lang="ts">
import { computed, ref } from "vue";
import type { Analysis, ImageDetail } from "../types";
import { decisionLabels, priorityLabels, roleLabels } from "../types";
import { api } from "../services/api";
import AnalysisPanel from "./AnalysisPanel.vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ image: ImageDetail }>();
const snapshot = ref<Analysis>();
const snapshotId = ref<number>();
const loading = ref(false);
const error = ref("");

const actions: Record<string, string> = {
  queued: "Tiếp nhận vào hàng đợi",
  analyzed: "Phân tích đa tầng",
  reanalyzed: "Phân tích lại ảnh",
  vision_escalated: "Leo thang gọi Vision AI",
  auto_approved: "Tự động duyệt (Làn Xanh Policy)",
  reviewed: "Lưu quyết định",
};

const snapshotDiff = computed(() => {
  if (!snapshot.value) return null;
  const oldA = snapshot.value;
  const curA = props.image.analysis;
  const oldCodes = new Set(oldA.signals.map((s) => s.code));
  const curCodes = new Set(curA.signals.map((s) => s.code));
  return {
    riskDelta: (curA.risk_score ?? 0) - (oldA.risk_score ?? 0),
    oldRisk: oldA.risk_score ?? 0,
    curRisk: curA.risk_score ?? 0,
    oldPriority: oldA.priority ?? "normal",
    curPriority: curA.priority ?? "normal",
    addedSignals: curA.signals.filter((s) => !oldCodes.has(s.code)),
    removedSignals: oldA.signals.filter((s) => !curCodes.has(s.code)),
    blurChanged: oldA.policy.blur_threshold !== curA.policy.blur_threshold,
    oldBlur: oldA.policy.blur_threshold,
    curBlur: curA.policy.blur_threshold,
  };
});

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
        Đang xem lần phân tích #{{ snapshotId }} và đối chiếu khác biệt với lần
        phân tích mới nhất.
      </div>
      <div v-if="snapshotDiff" class="snapshot-diff">
        <strong>So sánh Diff (#{{ snapshotId }} → hiện tại)</strong>
        <ul>
          <li>
            Điểm rủi ro: <b>{{ snapshotDiff.oldRisk }}</b> →
            <b>{{ snapshotDiff.curRisk }}</b>
            <span v-if="snapshotDiff.riskDelta !== 0">
              ({{ snapshotDiff.riskDelta > 0 ? "+" : ""
              }}{{ snapshotDiff.riskDelta }})
            </span>
          </li>
          <li>
            Ưu tiên: <b>{{ priorityLabels[snapshotDiff.oldPriority] }}</b> →
            <b>{{ priorityLabels[snapshotDiff.curPriority] }}</b>
          </li>
          <li v-if="snapshotDiff.blurChanged">
            Ngưỡng mờ Policy: {{ snapshotDiff.oldBlur }} →
            {{ snapshotDiff.curBlur }}
          </li>
          <li v-if="snapshotDiff.addedSignals.length">
            Cờ mới thêm:
            {{ snapshotDiff.addedSignals.map((s) => s.label).join(", ") }}
          </li>
          <li v-if="snapshotDiff.removedSignals.length">
            Cờ đã gỡ:
            {{ snapshotDiff.removedSignals.map((s) => s.label).join(", ") }}
          </li>
        </ul>
      </div>
      <AnalysisPanel :analysis="snapshot" /></template
    ><template v-else
      ><h3>Mỗi quyết định đều có lý do và người thực hiện.</h3>
      <p class="history-intro">
        Các lần phân tích được giữ riêng bất biến; phân tích lại không xóa kết
        quả cũ.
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
          <strong>{{ actions[event.action] ?? event.action }}</strong
          ><small
            >Bản {{ event.revision }} · {{ formatDate(event.created_at) }}
            <template v-if="event.actor_email">
              · {{ event.actor_email }} ({{
                event.actor_role ? roleLabels[event.actor_role] : ""
              }})
            </template></small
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
            Xem &amp; so sánh lần phân tích #{{ event.analysis_id
            }}<AppIcon name="right" :size="12" />
          </button>
        </div>
      </div>
      <p class="history-disclaimer">
        Mọi sự kiện đều ghi nhận email, vai trò RBAC và mã snapshot phân tích
        tương ứng.
      </p></template
    >
  </div>
</template>
