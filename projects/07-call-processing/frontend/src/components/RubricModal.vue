<script setup lang="ts">
import { computed, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
import { ApiError, api } from "../services/api";
import type { FatalRule, QARubric, RubricCriterion, RubricPreset } from "../types";

const props = defineProps<{
  open: boolean;
  rubric: QARubric | null;
  presets: RubricPreset[];
}>();

const emit = defineEmits<{
  close: [];
  saved: [payload: { rubric: QARubric; presets: RubricPreset[] }];
}>();

const dialog = ref<HTMLDialogElement>();
const name = ref("");
const criteria = ref<RubricCriterion[]>([]);
const fatalRules = ref<FatalRule[]>([]);
const saving = ref(false);
const localError = ref("");

function cloneFrom(source: QARubric) {
  name.value = source.name;
  criteria.value = source.criteria.map((c) => ({ ...c }));
  fatalRules.value = (source.fatal_rules ?? []).map((r) => ({ ...r }));
  localError.value = "";
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      const initial = props.rubric ?? props.presets[0] ?? null;
      if (initial) {
        cloneFrom(initial);
      }
      dialog.value?.showModal();
    } else {
      dialog.value?.close();
    }
  },
);

const totalMaxScore = computed(() =>
  criteria.value.reduce((sum, item) => sum + (Number(item.max_score) || 0), 0),
);

const scoreDelta = computed(() => 100 - totalMaxScore.value);

const canSave = computed(() => {
  if (saving.value) return false;
  if (name.value.trim().length < 2) return false;
  if (criteria.value.length < 2 || criteria.value.length > 8) return false;
  if (totalMaxScore.value !== 100) return false;
  const critOk = criteria.value.every(
    (c) =>
      c.label.trim().length >= 2 &&
      c.scoring_guide.trim().length >= 5 &&
      Number.isInteger(Number(c.max_score)) &&
      Number(c.max_score) >= 5 &&
      Number(c.max_score) <= 60,
  );
  const fatalOk = fatalRules.value.every(
    (r) => r.label.trim().length >= 2 && r.description.trim().length >= 5,
  );
  return critOk && fatalOk;
});

function applyPreset(preset: RubricPreset) {
  cloneFrom(preset);
}

function nextUniqueKey(prefix: string, existing: string[]): string {
  const taken = new Set(existing);
  let idx = existing.length + 1;
  while (taken.has(`${prefix}_${idx}`)) idx += 1;
  return `${prefix}_${idx}`;
}

function addCriterion() {
  if (criteria.value.length >= 8) return;
  const suggested = Math.max(5, Math.min(30, scoreDelta.value > 0 ? scoreDelta.value : 10));
  criteria.value.push({
    key: nextUniqueKey(
      "criterion",
      criteria.value.map((c) => c.key),
    ),
    label: "",
    max_score: suggested,
    scoring_guide: "",
  });
}

function removeCriterion(index: number) {
  if (criteria.value.length <= 2) return;
  criteria.value.splice(index, 1);
}

function addFatalRule() {
  if (fatalRules.value.length >= 5) return;
  fatalRules.value.push({
    key: nextUniqueKey(
      "fatal_rule",
      fatalRules.value.map((r) => r.key),
    ),
    label: "",
    description: "",
  });
}

function removeFatalRule(index: number) {
  fatalRules.value.splice(index, 1);
}

function close() {
  if (saving.value) return;
  emit("close");
}

async function save() {
  localError.value = "";
  if (totalMaxScore.value !== 100) {
    localError.value = "Tổng điểm tối đa của các tiêu chí phải đúng bằng 100.";
    return;
  }
  saving.value = true;
  try {
    const res = await api.saveRubric({
      name: name.value.trim(),
      criteria: criteria.value.map((c) => ({
        key: c.key.trim(),
        label: c.label.trim(),
        max_score: Math.round(Number(c.max_score)),
        scoring_guide: c.scoring_guide.trim(),
      })),
      fatal_rules: fatalRules.value.map((r) => ({
        key: r.key.trim(),
        label: r.label.trim(),
        description: r.description.trim(),
      })),
    });
    emit("saved", res);
    emit("close");
  } catch (err) {
    localError.value =
      err instanceof ApiError ? err.message : "Chưa lưu được bộ tiêu chí QA.";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <dialog
    ref="dialog"
    class="upload-dialog rubric-dialog"
    aria-labelledby="rubric-modal-title"
    @cancel.prevent="close"
  >
    <header class="panel-heading">
      <div>
        <p class="eyebrow">CẤU HÌNH BỘ TIÊU CHÍ CHẤM ĐIỂM ĐỘNG</p>
        <h2 id="rubric-modal-title">Bộ tiêu chí QA &amp; Luật điểm liệt</h2>
      </div>
      <button
        class="icon-button"
        aria-label="Đóng cấu hình tiêu chí QA"
        :disabled="saving"
        @click="close"
      >
        <AppIcon name="close" />
      </button>
    </header>

    <div class="rubric-scroll-body">
      <div v-if="localError" class="alert error" role="alert">
        <AppIcon name="info" :size="16" /><span>{{ localError }}</span>
      </div>

      <!-- PRESETS -->
      <div v-if="presets.length" class="rubric-section">
        <p class="eyebrow">MẪU NGÀNH HÀNG CÓ SẴN (CHỌN NHANH 1 BẤM)</p>
        <div class="preset-strip">
          <button
            v-for="preset in presets"
            :key="preset.id"
            type="button"
            class="preset-chip"
            :class="{ active: name.trim() === preset.name }"
            :title="preset.description"
            :disabled="saving"
            @click="applyPreset(preset)"
          >
            <strong>{{ preset.name }}</strong>
            <span>{{ preset.description }}</span>
          </button>
        </div>
      </div>

      <form id="rubric-form" class="rubric-form" @submit.prevent="save">
        <label class="rubric-name-field">
          Tên bộ tiêu chí đang áp dụng
          <input
            v-model="name"
            type="text"
            minlength="2"
            maxlength="120"
            required
            :disabled="saving"
            placeholder="Ví dụ: CSKH tổng đài (Chuẩn)"
          />
        </label>

        <!-- CRITERIA LIST -->
        <div class="rubric-section">
          <div class="rubric-section-head">
            <div>
              <h3>Tiêu chí chấm điểm ({{ criteria.length }}/8)</h3>
              <p class="muted small">
                AI sẽ bám sát mô tả mốc điểm (Scoring Anchor) của từng tiêu chí khi chấm.
              </p>
            </div>
            <span
              class="total-pill"
              :class="totalMaxScore === 100 ? 'ok' : 'bad'"
            >
              Tổng: {{ totalMaxScore }} / 100đ
              <template v-if="scoreDelta > 0"> (thiếu {{ scoreDelta }}đ)</template>
              <template v-else-if="scoreDelta < 0">
                (dư {{ Math.abs(scoreDelta) }}đ)
              </template>
            </span>
          </div>

          <div class="rubric-items">
            <div
              v-for="(crit, idx) in criteria"
              :key="crit.key"
              class="rubric-row-card"
            >
              <div class="rubric-row-top">
                <label class="grow">
                  Tên tiêu chí {{ idx + 1 }}
                  <input
                    v-model="crit.label"
                    type="text"
                    minlength="2"
                    maxlength="120"
                    required
                    :disabled="saving"
                    placeholder="Ví dụ: Khai thác nhu cầu khách hàng"
                  />
                </label>
                <label class="score-input">
                  Điểm tối đa
                  <input
                    v-model.number="crit.max_score"
                    type="number"
                    min="5"
                    max="60"
                    step="1"
                    required
                    :disabled="saving"
                  />
                </label>
                <button
                  type="button"
                  class="icon-button danger"
                  :disabled="saving || criteria.length <= 2"
                  title="Xóa tiêu chí này"
                  aria-label="Xóa tiêu chí"
                  @click="removeCriterion(idx)"
                >
                  <AppIcon name="trash" :size="15" />
                </button>
              </div>
              <label>
                Mô tả mốc chấm điểm (Scoring Anchor)
                <textarea
                  v-model="crit.scoring_guide"
                  rows="2"
                  minlength="5"
                  maxlength="400"
                  required
                  :disabled="saving"
                  placeholder="Ví dụ: 18-20đ: làm rõ nhu cầu & bối cảnh; 10-15đ: hỏi cơ bản; 0-8đ: bỏ qua nhu cầu."
                />
              </label>
            </div>
          </div>

          <button
            type="button"
            class="button btn-compact"
            :disabled="saving || criteria.length >= 8"
            @click="addCriterion"
          >
            <AppIcon name="plus" :size="14" />Thêm tiêu chí
          </button>
        </div>

        <!-- FATAL ERROR RULES -->
        <div class="rubric-section">
          <div class="rubric-section-head">
            <div>
              <h3>Luật điểm liệt — Fatal Error ({{ fatalRules.length }}/5)</h3>
              <p class="muted small">
                Nếu nhân viên vi phạm và có trích dẫn nguyên văn khớp bản chép lời, tổng điểm QA tự động về 0.
              </p>
            </div>
          </div>

          <div v-if="fatalRules.length" class="rubric-items">
            <div
              v-for="(rule, idx) in fatalRules"
              :key="rule.key"
              class="rubric-row-card fatal-card"
            >
              <div class="rubric-row-top">
                <label class="grow">
                  Tên lỗi điểm liệt {{ idx + 1 }}
                  <input
                    v-model="rule.label"
                    type="text"
                    minlength="2"
                    maxlength="140"
                    required
                    :disabled="saving"
                    placeholder="Ví dụ: Xúc phạm khách hàng hoặc tiết lộ mật khẩu"
                  />
                </label>
                <button
                  type="button"
                  class="icon-button danger"
                  :disabled="saving"
                  title="Xóa luật điểm liệt"
                  aria-label="Xóa luật điểm liệt"
                  @click="removeFatalRule(idx)"
                >
                  <AppIcon name="trash" :size="15" />
                </button>
              </div>
              <label>
                Điều kiện kích hoạt (AI kiểm chứng kèm trích dẫn)
                <textarea
                  v-model="rule.description"
                  rows="2"
                  minlength="5"
                  maxlength="400"
                  required
                  :disabled="saving"
                  placeholder="Mô tả rõ hành vi bị xem là vi phạm điểm liệt…"
                />
              </label>
            </div>
          </div>
          <p v-else class="muted small">
            Chưa bật luật điểm liệt nào — cuộc gọi chỉ tính tổng điểm các tiêu chí phía trên.
          </p>

          <button
            type="button"
            class="button btn-compact"
            :disabled="saving || fatalRules.length >= 5"
            @click="addFatalRule"
          >
            <AppIcon name="plus" :size="14" />Thêm luật điểm liệt
          </button>
        </div>
      </form>
    </div>

    <footer class="dialog-footer rubric-footer">
      <button
        v-if="presets[0]"
        type="button"
        class="text-button"
        :disabled="saving"
        @click="applyPreset(presets[0]!)"
      >
        Khôi phục mặc định
      </button>
      <div class="inline-actions">
        <button type="button" class="button" :disabled="saving" @click="close">
          Hủy
        </button>
        <button
          type="submit"
          form="rubric-form"
          class="button primary"
          :disabled="!canSave"
        >
          <AppIcon name="check" :size="15" />
          {{ saving ? "Đang lưu…" : "Lưu bộ tiêu chí" }}
        </button>
      </div>
    </footer>
  </dialog>
</template>
