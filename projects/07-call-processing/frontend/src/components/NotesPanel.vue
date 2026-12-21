<script setup lang="ts">
import { computed, ref } from "vue";
import AppIcon from "./AppIcon.vue";
import { redactPiiText } from "../services/api";
import type { Action, Report, SentimentLabel } from "../types";

const props = defineProps<{
  report: Report | null;
  historical: boolean;
  disabled: boolean;
  reviewNote: string;
  reviewStatus: "reviewed" | "needs_changes";
  reviewScore?: number | null;
  canReview: boolean;
  exportLink: string;
  markdownExportLink?: string;
  maskPii?: boolean;
}>();

defineEmits<{
  seek: [id: number];
  "update:reviewNote": [value: string];
  "update:reviewStatus": [value: "reviewed" | "needs_changes"];
  "update:reviewScore": [value: number | null];
  review: [];
}>();

const view = ref<"qa" | "notes">("qa");

const groups = [
  {
    key: "actions" as const,
    title: "Việc cần làm (Action Items)",
    icon: "check",
    empty: "Chưa phát hiện đầu việc cần theo dõi có nguồn.",
  },
  {
    key: "decisions" as const,
    title: "Điểm đã thống nhất",
    icon: "chat",
    empty: "Chưa phát hiện thỏa thuận/chốt phương án có nguồn.",
  },
  {
    key: "key_points" as const,
    title: "Ý chính cuộc gọi",
    icon: "file",
    empty: "Chưa có ý chính đủ nguồn.",
  },
];

const providerLabels: Record<string, string> = {
  cloudflare_llm: "Cloudflare LLM · Llama 3.1",
};

const statuses: Record<string, string> = {
  draft: "Chờ QA đối chiếu",
  reviewed: "Đã duyệt QA",
  needs_changes: "Cần chỉnh sửa / huấn luyện",
};

const sentimentMeta: Record<SentimentLabel, { label: string; cls: string }> = {
  positive: { label: "Tích cực", cls: "pos" },
  neutral: { label: "Trung tính", cls: "neu" },
  negative: { label: "Tiêu cực", cls: "neg" },
  frustrated: { label: "Bức xúc", cls: "frust" },
};

const riskMeta: Record<string, { label: string; cls: string }> = {
  low: { label: "Rủi ro thấp", cls: "pos" },
  medium: { label: "Rủi ro trung bình", cls: "warn" },
  high: { label: "Nguy cơ leo thang cao", cls: "frust" },
};

const scorecard = computed(() => props.report?.content.agent_scorecard ?? null);
const sentiment = computed(
  () => props.report?.content.customer_sentiment ?? null,
);
const effectiveScore = computed(() => {
  if (!props.report) return null;
  return (
    props.report.final_qa_score ??
    scorecard.value?.total_score ??
    props.report.qa_score ??
    null
  );
});

function scoreTone(score: number | null): string {
  if (score === null) return "neu";
  if (score >= 85) return "pos";
  if (score >= 70) return "warn";
  return "frust";
}

function clean(text: string): string {
  return props.maskPii ? redactPiiText(text) : text;
}
</script>

<template>
  <section class="notes-panel">
    <div class="panel-heading compact-heading">
      <div>
        <h2>Kết quả phân tích &amp; QA</h2>
      </div>
      <div v-if="report" class="inline-actions">
        <a
          v-if="markdownExportLink"
          :href="markdownExportLink"
          class="button"
          download
        >
          <AppIcon name="download" :size="15" />Markdown
        </a>
        <a :href="exportLink" class="button" download>
          <AppIcon name="download" :size="15" />JSON
        </a>
      </div>
    </div>

    <template v-if="report">
      <div class="report-meta">
        <span class="source-pill">{{
          providerLabels[report.provider] ?? report.provider
        }}</span>
        <code v-if="report.engine" class="model-chip" :title="report.engine">{{
          report.engine
        }}</code>
        <span class="status-pill" :class="report.review_status">
          {{ statuses[report.review_status] ?? report.review_status }}
        </span>
        <span class="muted small">Nguồn v{{ report.transcript_version }}</span>
      </div>

      <div class="subtab-bar" role="tablist">
        <button
          type="button"
          :class="{ active: view === 'qa' }"
          @click="view = 'qa'"
        >
          Chấm điểm NV &amp; Cảm xúc KH
        </button>
        <button
          type="button"
          :class="{ active: view === 'notes' }"
          @click="view = 'notes'"
        >
          Tóm tắt &amp; Việc cần làm ({{
            report.content.actions.length + report.content.key_points.length
          }})
        </button>
      </div>

      <!-- TAB 1: QA SCORECARD + CUSTOMER SENTIMENT -->
      <div v-if="view === 'qa'" class="qa-stack">
        <div v-if="report.content.summary" class="summary-callout">
          <p class="eyebrow">TÓM TẮT TỔNG QUAN</p>
          <p>{{ clean(report.content.summary) }}</p>
        </div>

        <!-- AGENT QA SCORECARD -->
        <section v-if="scorecard" class="qa-card">
          <div class="qa-card-head">
            <div>
              <p class="eyebrow">CHẤM ĐIỂM NHÂN VIÊN (QA SCORECARD)</p>
              <h3>
                Xếp loại: <strong>{{ scorecard.grade }}</strong>
              </h3>
              <p v-if="scorecard.rubric_name" class="rubric-tag">
                Bộ tiêu chí: <strong>{{ scorecard.rubric_name }}</strong>
              </p>
            </div>
            <div class="score-badge-group">
              <div class="score-ring" :class="scoreTone(effectiveScore)">
                <strong>{{ effectiveScore ?? scorecard.total_score }}</strong>
                <span>/100</span>
              </div>
              <small
                v-if="
                  report.final_qa_score !== null &&
                  report.final_qa_score !== undefined
                "
                class="override-note"
              >
                AI gợi ý: {{ scorecard.total_score }} · QA đã chốt
              </small>
            </div>
          </div>

          <div
            v-if="scorecard.fatal_violations?.length"
            class="fatal-alert-box"
            role="alert"
          >
            <p class="eyebrow">VI PHẠM ĐIỂM LIỆT (FATAL ERROR · TỔNG ĐIỂM = 0)</p>
            <article
              v-for="viol in scorecard.fatal_violations"
              :key="viol.key"
              class="fatal-item"
            >
              <strong>{{ viol.label }}</strong>
              <p>{{ clean(viol.reason) }}</p>
              <div v-if="viol.citations.length" class="citations compact">
                <button
                  v-for="(cit, idx) in viol.citations"
                  :key="idx"
                  type="button"
                  :title="clean(cit.quote)"
                  @click="$emit('seek', cit.segment_id)"
                >
                  <AppIcon name="play" :size="11" />Đoạn
                  {{ cit.segment_id + 1 }}
                  <span>“{{ clean(cit.quote) }}”</span>
                </button>
              </div>
            </article>
          </div>

          <div class="criteria-list">
            <article
              v-for="crit in scorecard.criteria"
              :key="crit.key"
              class="criterion-row"
            >
              <div class="criterion-top">
                <strong>{{ crit.label }}</strong>
                <span class="criterion-score"
                  >{{ crit.score }} / {{ crit.max_score }}</span
                >
              </div>
              <div class="progress-track">
                <div
                  class="progress-fill"
                  :class="
                    scoreTone(Math.round((crit.score / crit.max_score) * 100))
                  "
                  :style="{
                    width: `${Math.min(100, Math.round((crit.score / crit.max_score) * 100))}%`,
                  }"
                />
              </div>
              <p class="criterion-reason">{{ clean(crit.reason) }}</p>
              <div v-if="crit.citations.length" class="citations compact">
                <button
                  v-for="(cit, idx) in crit.citations"
                  :key="idx"
                  type="button"
                  :title="clean(cit.quote)"
                  @click="$emit('seek', cit.segment_id)"
                >
                  <AppIcon name="play" :size="11" />Đoạn
                  {{ cit.segment_id + 1 }}
                  <span>“{{ clean(cit.quote) }}”</span>
                </button>
              </div>
            </article>
          </div>

          <div
            v-if="scorecard.strengths.length || scorecard.coaching_tips.length"
            class="coaching-grid"
          >
            <div v-if="scorecard.strengths.length" class="coaching-box good">
              <h4>Điểm làm tốt</h4>
              <ul>
                <li v-for="(item, idx) in scorecard.strengths" :key="idx">
                  {{ clean(item) }}
                </li>
              </ul>
            </div>
            <div
              v-if="scorecard.coaching_tips.length"
              class="coaching-box tip"
            >
              <h4>Gợi ý cải thiện (Coaching)</h4>
              <ul>
                <li v-for="(item, idx) in scorecard.coaching_tips" :key="idx">
                  {{ clean(item) }}
                </li>
              </ul>
            </div>
          </div>
        </section>

        <!-- CUSTOMER SENTIMENT -->
        <section v-if="sentiment" class="qa-card">
          <div class="qa-card-head">
            <div>
              <p class="eyebrow">CẢM XÚC KHÁCH HÀNG (CUSTOMER SENTIMENT)</p>
              <div class="sentiment-badges">
                <span
                  class="pill-tone"
                  :class="sentimentMeta[sentiment.label]?.cls ?? 'neu'"
                >
                  {{ sentimentMeta[sentiment.label]?.label ?? sentiment.label }}
                  · {{ sentiment.score }}/100
                </span>
                <span
                  class="pill-tone"
                  :class="riskMeta[sentiment.escalation_risk]?.cls ?? 'neu'"
                >
                  {{
                    riskMeta[sentiment.escalation_risk]?.label ??
                    sentiment.escalation_risk
                  }}
                </span>
              </div>
            </div>
          </div>

          <p class="sentiment-summary">{{ clean(sentiment.summary) }}</p>

          <div class="trajectory-strip">
            <div class="traj-step">
              <small>Đầu cuộc gọi</small>
              <span
                class="pill-tone"
                :class="
                  sentimentMeta[sentiment.trajectory.opening]?.cls ?? 'neu'
                "
              >
                {{
                  sentimentMeta[sentiment.trajectory.opening]?.label ??
                  sentiment.trajectory.opening
                }}
              </span>
            </div>
            <AppIcon name="right" :size="15" />
            <div class="traj-step">
              <small>Giữa cuộc gọi</small>
              <span
                class="pill-tone"
                :class="
                  sentimentMeta[sentiment.trajectory.middle]?.cls ?? 'neu'
                "
              >
                {{
                  sentimentMeta[sentiment.trajectory.middle]?.label ??
                  sentiment.trajectory.middle
                }}
              </span>
            </div>
            <AppIcon name="right" :size="15" />
            <div class="traj-step">
              <small>Cuối cuộc gọi</small>
              <span
                class="pill-tone"
                :class="
                  sentimentMeta[sentiment.trajectory.closing]?.cls ?? 'neu'
                "
              >
                {{
                  sentimentMeta[sentiment.trajectory.closing]?.label ??
                  sentiment.trajectory.closing
                }}
              </span>
            </div>
          </div>

          <div v-if="sentiment.signals.length" class="signal-block">
            <p class="eyebrow">TÍN HIỆU CẢM XÚC THEO THỜI ĐIỂM (BẤM ĐỂ NGHE)</p>
            <div class="citations">
              <button
                v-for="(sig, idx) in sentiment.signals"
                :key="idx"
                type="button"
                @click="$emit('seek', sig.segment_id)"
              >
                <AppIcon name="play" :size="11" />
                Đoạn {{ sig.segment_id + 1 }} ·
                {{ sentimentMeta[sig.sentiment]?.label ?? sig.sentiment }}
                <span>“{{ clean(sig.quote) }}”</span>
              </button>
            </div>
          </div>
        </section>

        <!-- QA REVIEWER CALIBRATION FORM -->
        <form
          v-if="!historical"
          class="review-form"
          @submit.prevent="$emit('review')"
        >
          <h3>Phê duyệt &amp; hiệu chỉnh điểm QA</h3>
          <p class="muted small">
            Điểm AI chỉ mang tính đề xuất. QA Reviewer có thể nghe lại dẫn chứng và chốt điểm cuối cùng vào lịch sử audit.
          </p>
          <div class="review-row-2">
            <label>
              Kết quả đối chiếu
              <select
                :value="reviewStatus"
                :disabled="disabled"
                @change="
                  $emit(
                    'update:reviewStatus',
                    ($event.target as HTMLSelectElement).value as
                      | 'reviewed'
                      | 'needs_changes',
                  )
                "
              >
                <option value="reviewed">Đã duyệt QA</option>
                <option value="needs_changes">Cần cải thiện / phản hồi NV</option>
              </select>
            </label>
            <label>
              Điểm QA chốt (0–100)
              <input
                type="number"
                min="0"
                max="100"
                :value="reviewScore ?? ''"
                :disabled="disabled"
                placeholder="Giữ điểm AI"
                @input="
                  $emit(
                    'update:reviewScore',
                    ($event.target as HTMLInputElement).value === ''
                      ? null
                      : Number(($event.target as HTMLInputElement).value),
                  )
                "
              />
            </label>
          </div>
          <label>
            Nhận xét QA / Coaching
            <textarea
              :value="reviewNote"
              :disabled="disabled"
              rows="3"
              minlength="5"
              maxlength="600"
              required
              placeholder="Ví dụ: Đã nghe lại đoạn 2 và 5, nhân viên hạ hỏa rất tốt, chốt 92/100…"
              @input="
                $emit(
                  'update:reviewNote',
                  ($event.target as HTMLTextAreaElement).value,
                )
              "
            />
          </label>
          <button
            class="button primary"
            type="submit"
            :disabled="!canReview || reviewNote.trim().length < 5"
          >
            <AppIcon name="check" :size="15" />Lưu kết quả QA
          </button>
        </form>

        <div v-else class="historical-note">
          Đang xem bản lịch sử cùng phiên bản bản chép nguồn của nó. Quay về bản hiện hành để phê duyệt QA.
        </div>
      </div>

      <!-- TAB 2: SUMMARY, ACTIONS, DECISIONS, KEY POINTS -->
      <div v-else class="qa-stack">
        <div v-if="report.content.summary" class="summary-callout">
          <p class="eyebrow">TÓM TẮT CUỘC GỌI</p>
          <p>{{ clean(report.content.summary) }}</p>
        </div>

        <section v-for="group in groups" :key="group.key" class="note-group">
          <div class="note-group-heading">
            <h3><AppIcon :name="group.icon" :size="17" />{{ group.title }}</h3>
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
              <p>{{ clean(point.text) }}</p>
            </div>
            <div v-if="group.key === 'actions'" class="action-fields">
              <span>
                Phụ trách:
                <strong>{{
                  (point as Action).assignee ?? "Chưa xác định"
                }}</strong>
              </span>
              <span>
                Thời hạn:
                <strong>{{ (point as Action).due ?? "Chưa xác định" }}</strong>
              </span>
            </div>
            <div class="citations">
              <button
                v-for="(citation, i) in point.citations"
                :key="i"
                type="button"
                :title="clean(citation.quote)"
                @click="$emit('seek', citation.segment_id)"
              >
                <AppIcon name="play" :size="12" />Đoạn
                {{ citation.segment_id + 1 }}
                <span>“{{ clean(citation.quote) }}”</span>
              </button>
            </div>
          </article>
        </section>

        <div v-if="report.content.warnings.length" class="transcript-warnings">
          <p v-for="warning in report.content.warnings" :key="warning">
            <AppIcon name="info" :size="14" />{{ warning }}
          </p>
        </div>
      </div>
    </template>

    <div v-else class="empty-panel">
      <AppIcon name="spark" :size="32" />
      <h3>Chưa có báo cáo QA cho phiên bản này</h3>
      <p>
        Hệ thống tự phân tích ngay sau khi tải lên. Nếu đang chờ hoặc vừa sửa bản chép, hãy đợi giây lát hoặc bấm <strong>Phân tích lại</strong> ở thanh công cụ phía trên.
      </p>
    </div>
  </section>
</template>
