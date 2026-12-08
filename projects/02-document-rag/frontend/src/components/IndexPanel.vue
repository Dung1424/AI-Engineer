<script setup lang="ts">
import { ref, watch } from "vue";
import type {
  AnswerResult,
  RetrievalBackend,
  SystemInfo,
  Workspace,
} from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  workspace: Workspace | null;
  system: SystemInfo | null;
  busy: boolean;
  indexing: boolean;
  result: AnswerResult | null;
  open: boolean;
}>();
defineEmits<{ build: [backend: RetrievalBackend]; close: [] }>();
const backend = ref<RetrievalBackend>("tfidf");
watch(
  () => props.workspace?.index?.backend,
  (value) => {
    if (value) backend.value = value;
  },
);
function duration(value: number) {
  return value < 1 ? "<1 ms" : `${value.toFixed(0)} ms`;
}
</script>
<template>
  <aside
    class="index-panel"
    :class="{ open }"
    aria-label="Chỉ mục và quy trình RAG"
  >
    <header>
      <span>QUAN SÁT QUY TRÌNH</span
      ><button
        class="icon-button panel-close"
        aria-label="Đóng bảng chỉ mục"
        @click="$emit('close')"
      >
        <AppIcon name="close" :size="18" />
      </button>
    </header>
    <div class="index-scroll">
      <section class="index-card">
        <div class="card-title">
          <span class="index-icon"><AppIcon name="layers" :size="20" /></span>
          <div>
            <h2>Chỉ mục tài liệu</h2>
            <span>Nối dữ liệu với câu hỏi của bạn</span>
          </div>
        </div>
        <div class="index-status" :class="workspace?.index?.state ?? 'missing'">
          <span></span
          >{{
            workspace?.index?.state === "ready"
              ? "Sẵn sàng truy vấn"
              : workspace?.index?.state === "stale"
                ? "Cần cập nhật chỉ mục"
                : "Chưa có chỉ mục"
          }}
        </div>
        <div class="index-counts">
          <div>
            <strong>{{ workspace?.document_count ?? 0 }}</strong><span
              >Tài liệu</span
            >
          </div>
          <div>
            <strong>{{ workspace?.chunk_count ?? 0 }}</strong><span
              >Đoạn văn bản</span
            >
          </div>
        </div>
        <label class="field-label"
          >Cách biểu diễn văn bản<select
            v-model="backend"
            :disabled="busy || indexing"
          >
            <option value="tfidf">TF-IDF · Baseline từ khóa</option>
            <option value="sentence_transformers">
              E5 · Embedding đa ngôn ngữ
            </option>
          </select></label
        >
        <p class="index-description">
          {{
            backend === "tfidf"
              ? "Chạy ngay, không cần tải model. Tìm theo mức trùng từ và cụm từ."
              : "Cần chuẩn bị Sentence Transformers và model E5 local trước khi lập chỉ mục."
          }}
        </p>
        <button
          class="primary-button full"
          :disabled="busy || indexing || !workspace?.document_count"
          @click="$emit('build', backend)"
        >
          <span v-if="indexing" class="spinner"></span
          ><AppIcon v-else name="refresh" :size="16" />{{
            indexing
              ? "Đang lập chỉ mục…"
              : workspace?.index
                ? "Cập nhật chỉ mục"
                : "Lập chỉ mục"
          }}
        </button>
        <div v-if="workspace?.index" class="index-meta">
          <span
            >Revision {{ workspace.index.corpus_revision }} /
            {{ workspace.corpus_revision }}</span
          ><span>{{ workspace.index.dimension }} chiều</span>
        </div>
      </section>
      <section class="pipeline">
        <div class="section-heading">
          <h2>
            {{ result ? "Luồng của lượt hỏi" : "RAG hoạt động thế nào?" }}
          </h2>
          <span v-if="result">{{ duration(result.duration_ms) }}</span>
        </div>
        <template v-if="result"
          ><div
            v-for="(step, index) in result.trace"
            :key="step.stage"
            class="pipeline-step"
          >
            <span class="step-number done"
              ><AppIcon name="check" :size="13"
            /></span>
            <div>
              <strong
                >{{ step.title
                }}<small>{{ duration(step.duration_ms) }}</small></strong
              >
              <p>{{ step.detail }}</p>
            </div>
          </div>
          <div class="query-fingerprint">
            <span>SNAPSHOT ĐÃ DÙNG</span
            ><code>{{ result.index_id.slice(0, 16) }}</code
            ><small>Corpus revision {{ result.corpus_revision }}</small>
          </div></template
        ><template v-else
          ><div class="pipeline-step">
            <span class="step-number">1</span>
            <div>
              <strong>Chuẩn bị tài liệu</strong>
              <p>Đọc nội dung, chia đoạn và giữ vị trí trên từng trang.</p>
            </div>
          </div>
          <div class="pipeline-step">
            <span class="step-number">2</span>
            <div>
              <strong>Tìm đúng ngữ cảnh</strong>
              <p>
                Biểu diễn câu hỏi và tìm các đoạn tương đồng trong cùng chỉ mục.
              </p>
            </div>
          </div>
          <div class="pipeline-step">
            <span class="step-number">3</span>
            <div>
              <strong>Trả lời kèm nguồn</strong>
              <p>
                Trích đoạn hoặc gọi LLM, rồi kiểm citation trước khi lưu kết
                quả.
              </p>
            </div>
          </div></template
        >
      </section>
      <section class="provider-note">
        <div>
          <span
            :class="{ available: system?.ollama.state === 'available' }"
            class="provider-dot"
          ></span
          ><strong>{{
            system?.ollama.state === "available"
              ? "Ollama đã kết nối"
              : "LLM local chưa sẵn sàng"
          }}</strong>
        </div>
        <p>{{ system?.ollama.message ?? "Đang kiểm tra backend…" }}</p>
        <p class="semantic-state">
          Embedding E5:
          {{
            system?.semantic.state === "prepared"
              ? "đã có bundle local"
              : "chưa chuẩn bị"
          }}.
        </p>
        <a href="http://127.0.0.1:8011/api/docs" target="_blank" rel="noopener"
          >Tài liệu API<AppIcon name="external" :size="12"
        /></a>
      </section>
    </div>
    <footer>
      <AppIcon name="shield" :size="14" /><span
        >Tài liệu nằm trong workspace của phiên trình duyệt này.</span
      >
    </footer>
  </aside>
</template>
