<script setup lang="ts">
import type { AnswerResult, SystemInfo, Workspace } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  workspace: Workspace | null;
  system: SystemInfo | null;
  busy: boolean;
  indexing: boolean;
  result: AnswerResult | null;
  open: boolean;
}>();
defineEmits<{ build: []; close: [] }>();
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
        <p class="index-description">
          Mây dùng embedding đa ngôn ngữ để tìm theo ý nghĩa. Thêm, xóa hoặc cập
          nhật tài liệu sẽ cần lập lại chỉ mục.
        </p>
        <button
          class="primary-button full"
          :disabled="busy || indexing || !workspace?.document_count"
          @click="$emit('build')"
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
                Kết hợp gần nghĩa với từ khóa, rồi bổ sung đoạn liền kề trong
                giới hạn ngữ cảnh.
              </p>
            </div>
          </div>
          <div class="pipeline-step">
            <span class="step-number">3</span>
            <div>
              <strong>Trả lời kèm nguồn</strong>
              <p>
                Model viết câu trả lời từ các đoạn được chọn; backend kiểm nguồn
                trước khi lưu.
              </p>
            </div>
          </div></template
        >
      </section>
      <details v-if="result?.diagnostics" class="request-diagnostics">
        <summary>Thời gian và lượng xử lý</summary>
        <dl>
          <template
            v-if="
              result.diagnostics.retrieval?.query_embedding_ms !== undefined
            "
          >
            <dt>Embedding câu hỏi</dt>
            <dd>
              {{ duration(result.diagnostics.retrieval.query_embedding_ms)
              }}<small v-if="result.diagnostics.retrieval.query_cache_hit">
                · dùng cache</small
              >
            </dd>
          </template>
          <template
            v-if="result.diagnostics.retrieval?.ranking_ms !== undefined"
          >
            <dt>Xếp hạng nguồn</dt>
            <dd>{{ duration(result.diagnostics.retrieval.ranking_ms) }}</dd>
          </template>
          <template
            v-if="result.diagnostics.generation?.http_total_ms !== undefined"
          >
            <dt>Gọi AI qua HTTP</dt>
            <dd>{{ duration(result.diagnostics.generation.http_total_ms) }}</dd>
          </template>
          <template
            v-if="result.diagnostics.generation?.headers_ms !== undefined"
          >
            <dt>Đến khi có headers</dt>
            <dd>{{ duration(result.diagnostics.generation.headers_ms) }}</dd>
            <dt>Đọc response body</dt>
            <dd>
              {{ duration(result.diagnostics.generation.body_read_ms ?? 0) }}
            </dd>
          </template>
          <template
            v-if="
              result.diagnostics.generation?.usage?.prompt_tokens !== undefined
            "
          >
            <dt>Token đầu vào</dt>
            <dd>{{ result.diagnostics.generation.usage.prompt_tokens }}</dd>
          </template>
          <template
            v-if="
              result.diagnostics.generation?.usage?.completion_tokens !==
              undefined
            "
          >
            <dt>Token đầu ra</dt>
            <dd>{{ result.diagnostics.generation.usage.completion_tokens }}</dd>
          </template>
        </dl>
        <p>
          Thời gian đến headers gồm mạng và chờ phía AI. Chưa tách được thời
          gian xếp hàng với thời gian model suy luận.
        </p>
      </details>
      <section class="provider-note">
        <div>
          <span
            class="provider-dot"
            :class="{ available: system?.generation.state === 'configured' }"
          ></span
          ><strong>{{
            system?.generation.state === "configured"
              ? "AI đã được cấu hình"
              : "AI chưa được cấu hình"
          }}</strong>
        </div>
        <p>{{ system?.generation.message ?? "Đang đọc cấu hình backend…" }}</p>
        <details class="model-details">
          <summary>Thông tin model</summary>
          <p>Embedding: {{ system?.embedding_model }}</p>
          <p>Trả lời: {{ system?.model }}</p>
          <p>
            Trạng thái cấu hình không đồng nghĩa model đang trực tuyến. Kết nối
            được kiểm tra khi sử dụng.
          </p>
        </details>
      </section>
    </div>
    <footer>
      <AppIcon name="shield" :size="14" /><span
        >Kho riêng theo tài khoản. Đoạn liên quan được gửi đến Workers AI.</span
      >
    </footer>
  </aside>
</template>
