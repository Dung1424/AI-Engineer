<script setup lang="ts">
import { computed } from "vue";
import AppIcon from "./AppIcon.vue";
import type { RunDetail } from "../types";
import { time } from "../services/api";
const props = defineProps<{ run: RunDetail }>();
const calls = computed(() =>
  props.run.events
    .filter((event) => event.kind === "tool_call")
    .map((event) => ({
      event,
      result: props.run.events.find(
        (result) => result.key === event.key.replace("plan:", "tool:"),
      ),
    })),
);
const names: Record<string, string> = {
  get_ticket: "Đọc ticket đã chọn",
  search_handbook: "Tra quy định có nguồn",
  get_team_capacity: "Kiểm tra tải các nhóm",
  propose_assignment: "Tạo đề xuất phân công",
  stop_without_action: "Dừng khi vượt phạm vi",
};
const toolName = (payload: Record<string, unknown>) =>
  String(payload.name ?? "");
</script>
<template>
  <section class="panel trace-panel">
    <div class="section-heading">
      <div>
        <p class="eyebrow">TOOL CALL VÀ KẾT QUẢ THỰC THI</p>
        <h2>Từng bước đều có dấu vết.</h2>
      </div>
      <span class="pill">{{ calls.length }} / 8 lượt chọn tool</span>
    </div>
    <p class="section-copy">
      Nhật ký ghi yêu cầu gọi tool và dữ liệu trả về. Đây là các thao tác quan
      sát được, không phải suy luận riêng tư của model.
    </p>
    <div v-if="!calls.length" class="empty-inline">
      <AppIcon name="clock" />
      <p>
        Chưa có kết quả tool. Tác vụ có thể đang chờ hoặc gặp lỗi trước bước đầu
        tiên.
      </p>
    </div>
    <ol v-else class="timeline">
      <li v-for="(step, index) in calls" :key="step.event.id">
        <span class="step-marker" :class="{ done: step.result }">{{
          String(index + 1).padStart(2, "0")
        }}</span>
        <div class="step-content">
          <div class="step-title">
            <div>
              <h3>
                {{
                  names[toolName(step.event.payload)] ??
                  toolName(step.event.payload)
                }}
              </h3>
              <code>{{ step.event.payload.name }}</code>
            </div>
            <span class="step-state"
              ><AppIcon :name="step.result ? 'check' : 'clock'" :size="13" />{{
                step.result ? "Đã lưu kết quả" : "Chưa có kết quả"
              }}</span
            >
          </div>
          <details>
            <summary>
              Tham số và kết quả <span>{{ time(step.event.created_at) }}</span>
            </summary>
            <div class="trace-data">
              <div>
                <p>THAM SỐ</p>
                <pre>{{
                  JSON.stringify(step.event.payload.arguments, null, 2)
                }}</pre>
              </div>
              <div v-if="step.result">
                <p>KẾT QUẢ TOOL</p>
                <pre>{{
                  JSON.stringify(step.result.payload.output, null, 2)
                }}</pre>
              </div>
            </div>
          </details>
        </div>
      </li>
    </ol>
    <div class="hint-box">
      <AppIcon name="shield" />
      <p>
        Tool đọc nguồn không được cập nhật ticket. Chỉ bước ghi sau phê duyệt
        mới có quyền thay đổi nhóm, ưu tiên và ghi chú nội bộ.
      </p>
    </div>
  </section>
</template>
