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
  get_ticket: "Đọc tin nhắn khiếu nại & quét bảo mật",
  lookup_order: "Tra cứu đơn hàng thật trong kho DB",
  search_handbook: "Tra sổ tay phân công, hoàn tiền & voucher",
  get_team_capacity: "Kiểm tra số chỗ trống của 3 nhóm",
  check_sla_policy: "Tra cam kết thời hạn xử lý (SLA)",
  list_recent_tickets: "Soi danh sách ticket gần đây",
  propose_assignment: "Lập gói hành động trọn gói & dừng chờ duyệt",
  stop_without_action: "Dừng an toàn (vượt quyền / hết chỗ)",
};

const toolName = (payload: Record<string, unknown>) =>
  String(payload.name ?? "");
</script>

<template>
  <section class="card trace-panel">
    <div class="card-header">
      <div>
        <h3>Nhật ký từng bước Agent thực thi</h3>
        <p class="card-sub">
          Mỗi lượt gọi công cụ đều được kiểm schema và lưu vết vào checkpoint.
        </p>
      </div>
      <span class="mini-pill">{{ calls.length }} / 12 bước</span>
    </div>

    <div v-if="!calls.length" class="empty-inline">
      <AppIcon name="clock" :size="24" />
      <p>Chưa có bước gọi công cụ nào được ghi nhận.</p>
    </div>

    <ol v-else class="timeline">
      <li v-for="(step, index) in calls" :key="step.event.id">
        <span class="step-marker" :class="{ done: step.result }">
          {{ String(index + 1).padStart(2, "0") }}
        </span>
        <div class="step-content">
          <div class="step-title">
            <div>
              <strong>
                {{
                  names[toolName(step.event.payload)] ??
                  toolName(step.event.payload)
                }}
              </strong>
              <code>{{ step.event.payload.name }}</code>
            </div>
            <span class="step-state" :class="{ done: step.result }">
              <AppIcon :name="step.result ? 'check' : 'clock'" :size="13" />
              {{ step.result ? "Hoàn tất" : "Đang chạy" }}
            </span>
          </div>
          <details class="step-details">
            <summary>
              Xem tham số &amp; kết quả
              <span>{{ time(step.event.created_at) }}</span>
            </summary>
            <div class="trace-data">
              <div>
                <p class="mini-label">Tham số gọi tool</p>
                <pre>{{
                  JSON.stringify(step.event.payload.arguments, null, 2)
                }}</pre>
              </div>
              <div v-if="step.result">
                <p class="mini-label">Kết quả trả về</p>
                <pre>{{
                  JSON.stringify(step.result.payload.output, null, 2)
                }}</pre>
              </div>
            </div>
          </details>
        </div>
      </li>
    </ol>
  </section>
</template>
