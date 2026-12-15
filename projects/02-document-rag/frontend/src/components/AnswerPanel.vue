<script setup lang="ts">
import { ref, watch } from "vue";
import type { AnswerResult, Evidence } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{ result: AnswerResult; outdated: boolean }>();
defineEmits<{ source: [evidence: Evidence]; remove: [] }>();
const tab = ref<"answer" | "retrieval">("answer"),
  copied = ref(false);
watch(
  () => props.result.id,
  () => (tab.value = "answer"),
);
async function copy() {
  try {
    await navigator.clipboard.writeText(props.result.answer);
    copied.value = true;
    window.setTimeout(() => (copied.value = false), 1800);
  } catch {
    copied.value = false;
  }
}
</script>
<template>
  <article class="answer-panel">
    <div class="asked-question">
      <span class="eyebrow">CÂU HỎI CỦA BẠN</span>
      <h2>{{ result.question }}</h2>
    </div>
    <div v-if="outdated" class="outdated-note">
      <AppIcon name="info" :size="15" />Kết quả lịch sử dùng revision
      {{ result.corpus_revision }}. Kho hiện tại đã thay đổi.
    </div>
    <div class="result-tabs">
      <button :class="{ active: tab === 'answer' }" @click="tab = 'answer'">
        <AppIcon name="spark" :size="15" />Câu trả lời</button
      ><button
        :class="{ active: tab === 'retrieval' }"
        @click="tab = 'retrieval'"
      >
        <AppIcon name="search" :size="15" />Đoạn tìm thấy<span>{{
          result.retrieved.length
        }}</span></button
      ><span class="result-mode">{{
        result.mode === "cloudflare"
          ? "AI · Có bằng chứng"
          : result.mode === "ollama"
            ? "LLM local"
            : "Trích đoạn · không LLM"
      }}</span>
    </div>
    <section v-if="tab === 'answer'" class="answer-content">
      <div class="answer-label">
        <span class="answer-symbol"
          ><AppIcon
            :name="result.abstained ? 'info' : 'spark'"
            :size="19" /></span
        ><strong>{{
          result.abstained ? "Chưa đủ thông tin" : "Thông tin từ kho tài liệu"
        }}</strong
        ><button
          class="icon-button"
          :aria-label="copied ? 'Đã sao chép' : 'Sao chép câu trả lời'"
          @click="copy"
        >
          <AppIcon :name="copied ? 'check' : 'book'" :size="16" />
        </button>
      </div>
      <div v-if="result.claims?.length" class="answer-claims">
        <div
          v-for="(claim, index) in result.claims"
          :key="index"
          class="answer-claim"
        >
          <p>{{ claim.text }}</p>
          <button
            v-for="item in claim.evidence"
            :key="item.chunk_id + item.quote"
            class="claim-source"
            @click="
              result.citations.find((c) => c.chunk_id === item.chunk_id) &&
              $emit(
                'source',
                result.citations.find((c) => c.chunk_id === item.chunk_id)!,
              )
            "
          >
            <AppIcon name="file" :size="12" />{{
              result.citations.findIndex((c) => c.chunk_id === item.chunk_id) +
              1
            }}<span>{{ item.quote }}</span>
          </button>
        </div>
      </div>
      <p v-else class="answer-text">{{ result.answer }}</p>
      <div v-if="result.citations.length" class="citations">
        <div class="section-heading">
          <h3>Nguồn đối chiếu</h3>
          <span>{{ result.citations.length }} đoạn</span>
        </div>
        <button
          v-for="(source, index) in result.citations"
          :key="source.chunk_id"
          class="citation-card"
          @click="$emit('source', source)"
        >
          <span class="citation-number">{{ index + 1 }}</span>
          <div>
            <strong
              >{{ source.document_title
              }}<small>Trang {{ source.page }}</small></strong
            >
            <p v-if="source.section_path" class="source-section">
              {{ source.section_path }}
            </p>
            <p>{{ source.quote }}</p>
            <span
              >Xem đoạn trong tài liệu<AppIcon name="right" :size="12"
            /></span>
          </div>
        </button>
      </div>
      <p v-else class="abstention-help">
        Thử hỏi cụ thể hơn, chọn thêm tài liệu hoặc bổ sung nguồn chứa thông tin
        cần tìm.
      </p>
    </section>
    <section v-else class="retrieval-content">
      <p class="retrieval-note">
        Hệ thống kết hợp điểm gần nghĩa với từ khóa và có thể bổ sung đoạn liền
        kề. Điểm cosine hiển thị không phải xác suất câu trả lời đúng.
      </p>
      <div v-if="!result.retrieved.length" class="no-hits">
        Không có đoạn tương đồng để hiển thị.
      </div>
      <button
        v-for="(source, index) in result.retrieved"
        :key="source.chunk_id"
        class="retrieved-card"
        @click="$emit('source', source)"
      >
        <div class="retrieved-heading">
          <span>#{{ index + 1 }}</span
          ><strong>{{ source.document_title }}</strong
          ><span class="score">{{ source.score.toFixed(3) }}</span>
        </div>
        <p>{{ source.quote }}</p>
        <div class="retrieved-meta">
          <span>Trang {{ source.page }}</span
          ><span
            :class="{ selected: result.context_ids.includes(source.chunk_id) }"
            >{{
              result.context_ids.includes(source.chunk_id)
                ? "Đã vào context"
                : "Không vào context"
            }}</span
          >
        </div>
      </button>
    </section>
    <footer class="answer-footer">
      <span
        >Revision {{ result.corpus_revision }} ·
        {{
          result.retrieval_backend === "cloudflare"
            ? "BGE-M3"
            : result.retrieval_backend === "tfidf"
              ? "TF-IDF"
              : "E5 embedding"
        }}</span
      ><button @click="$emit('remove')">
        <AppIcon name="trash" :size="13" />Xóa lượt hỏi
      </button>
    </footer>
  </article>
</template>
