<script setup lang="ts">
import AppIcon from "./AppIcon.vue";
import type { Action, Report } from "../types";
defineProps<{
  report: Report | null;
  historical: boolean;
  disabled: boolean;
  reviewNote: string;
  reviewStatus: "reviewed" | "needs_changes";
  canReview: boolean;
  exportLink: string;
}>();
defineEmits<{
  seek: [id: number];
  "update:reviewNote": [value: string];
  "update:reviewStatus": [value: "reviewed" | "needs_changes"];
  review: [];
}>();
const groups = [
  {
    key: "key_points" as const,
    title: "Nội dung chính",
    icon: "file",
    empty: "Chưa có ý chính đủ nguồn.",
  },
  {
    key: "actions" as const,
    title: "Việc cần theo dõi",
    icon: "check",
    empty: "Chưa tìm thấy việc cần làm có nguồn.",
  },
  {
    key: "decisions" as const,
    title: "Điểm đã thống nhất",
    icon: "chat",
    empty: "Chưa tìm thấy đoạn thống nhất có nguồn.",
  },
];
const statuses: Record<string, string> = {
  draft: "Bản nháp · chưa đối chiếu",
  reviewed: "Người dùng đã đối chiếu",
  needs_changes: "Cần chỉnh sửa thêm",
};
</script>
<template>
  <section class="notes-panel">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">MỖI Ý ĐỀU CÓ ĐOẠN NGUỒN</p>
        <h2>Ghi chú cuộc gọi</h2>
      </div>
      <a v-if="report" :href="exportLink" class="button" download
        ><AppIcon name="download" :size="16" />Xuất JSON</a
      >
    </div>
    <template v-if="report"
      ><div class="report-meta">
        <span class="source-pill">{{
          report.provider === "ollama"
            ? "Ollama · bản nháp sinh bằng LLM"
            : "Baseline · trích đoạn nguyên văn"
        }}</span><span>Nguồn: bản chép v{{ report.transcript_version }}</span>
      </div>
      <div class="draft-note">
        <AppIcon name="shield" :size="18" />
        <p>
          {{ statuses[report.review_status] }}. Dẫn nguồn khớp câu chữ chưa bảo
          đảm diễn giải đúng; hãy nghe lại trước khi dùng kết quả.
        </p>
      </div>
      <section v-for="group in groups" :key="group.key" class="note-group">
        <div class="note-group-heading">
          <h3><AppIcon :name="group.icon" :size="18" />{{ group.title }}</h3>
          <span>{{ report.content[group.key].length }}</span>
        </div>
        <p
          v-if="!report.content[group.key].length"
          class="muted small empty-note"
        >
          {{ group.empty }}
        </p>
        <article
          v-for="(point, index) in report.content[group.key]"
          :key="index"
          class="note-card"
        >
          <div class="note-text">
            <span>{{ String(index + 1).padStart(2, "0") }}</span>
            <p>{{ point.text }}</p>
          </div>
          <div v-if="group.key === 'actions'" class="action-fields">
            <span
              >Phụ trách:
              <strong>{{
                (point as Action).assignee ?? "Chưa xác định"
              }}</strong></span
            ><span
              >Thời hạn:
              <strong>{{
                (point as Action).due ?? "Chưa xác định"
              }}</strong></span
            >
          </div>
          <div class="citations">
            <button
              v-for="(citation, i) in point.citations"
              :key="i"
              :title="citation.quote"
              @click="$emit('seek', citation.segment_id)"
            >
              <AppIcon name="play" :size="12" />Đoạn {{ citation.segment_id + 1
              }}<span>“{{ citation.quote }}”</span>
            </button>
          </div>
        </article>
      </section>
      <div class="transcript-warnings">
        <p v-for="warning in report.content.warnings" :key="warning">
          <AppIcon name="info" :size="14" />{{ warning }}
        </p>
      </div>
      <form
        v-if="!historical"
        class="review-form"
        @submit.prevent="$emit('review')"
      >
        <h3>Ghi nhận sau khi nghe lại</h3>
        <p>
          Trạng thái này là xác nhận đối chiếu của bạn, không phải điểm chất
          lượng do model tự chấm.
        </p>
        <label
          >Kết quả đối chiếu<select
            :value="reviewStatus"
            :disabled="disabled"
            @change="
              $emit(
                'update:reviewStatus',
                ($event.target as HTMLSelectElement).value as
                  'reviewed' | 'needs_changes',
              )
            "
          >
            <option value="reviewed">Đã đối chiếu</option>
            <option value="needs_changes">Cần chỉnh sửa thêm</option>
          </select></label
        ><label
          >Ghi chú đối chiếu<textarea
            :value="reviewNote"
            :disabled="disabled"
            rows="3"
            minlength="5"
            maxlength="600"
            required
            placeholder="Ví dụ: Đã nghe lại phần hẹn gọi, cần sửa từ nhận dạng sai…"
            @input="
              $emit(
                'update:reviewNote',
                ($event.target as HTMLTextAreaElement).value,
              )
            "
          /></label
        ><button
          class="button primary"
          type="submit"
          :disabled="!canReview || reviewNote.trim().length < 5"
        >
          <AppIcon name="check" :size="16" />Lưu đối chiếu
        </button>
      </form>
      <div v-else class="historical-note">
        Đang xem bản lịch sử cùng phiên bản bản chép nguồn của nó. Quay về hiện
        hành để đối chiếu bản mới nhất.
      </div></template
    >
    <div v-else class="empty-panel">
      <AppIcon name="book" :size="34" />
      <h3>Chưa có ghi chú cho bản chép này</h3>
      <p>
        Tạo ghi chú sau khi kiểm tra câu chữ. Nếu vừa hiệu chỉnh bản chép, bản
        cũ vẫn nằm trong lịch sử và cần tạo lại ghi chú từ nguồn mới.
      </p>
    </div>
  </section>
</template>
