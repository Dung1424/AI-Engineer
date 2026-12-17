<script setup lang="ts">
import type { SearchResponse, SearchResult } from "../types";
import { imageUrl } from "../services/api";
import AppIcon from "./AppIcon.vue";

defineProps<{ response: SearchResponse; disabled: boolean }>();
defineEmits<{ open: [result: SearchResult]; showAll: [] }>();

function splitHighlight(
  text: string,
  terms?: string[],
): { text: string; hit: boolean }[] {
  if (!text || !terms || !terms.length) return [{ text, hit: false }];
  const escaped = terms
    .filter((t) => t.length >= 2)
    .map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!escaped.length) return [{ text, hit: false }];
  const regex = new RegExp(`(${escaped.join("|")})`, "gi");
  return text
    .split(regex)
    .filter((part) => part.length > 0)
    .map((part) => ({
      text: part,
      hit: escaped.some((e) => new RegExp(`^${e}$`, "i").test(part)),
    }));
}
</script>
<template>
  <section class="result-section" aria-labelledby="results-title">
    <div class="section-heading">
      <div>
        <h2 id="results-title">{{ response.results.length }} kết quả phù hợp</h2>
      </div>
      <span class="muted small"
        >{{ response.duration_ms }} ms · {{ response.candidate_assets }} tài
        nguyên</span
      >
    </div>

    <div
      v-if="response.translation && response.translation.used"
      class="translation-note"
    >
      <AppIcon name="spark" :size="14" />
      <span
        >Đã chuyển sang mô tả ảnh CLIP:
        <strong>{{ response.translation.translated }}</strong></span
      >
    </div>

    <div v-if="!response.results.length" class="empty-results">
      <AppIcon name="search" :size="28" />
      <h3>Không tìm thấy kết quả đủ liên quan</h3>
      <p v-if="response.auto_filtered && response.applied_min_score !== undefined">
        Hệ thống đã tự động lọc bỏ các kết quả điểm quá thấp (ngưỡng tự động ≥
        {{ Math.round(response.applied_min_score * 100) }}%). Thử diễn đạt lại,
        chọn ảnh khác hoặc tắt lọc ngưỡng để xem tất cả ứng viên.
      </p>
      <p v-else>Thử đổi từ khóa, bỏ bớt bộ lọc thẻ hoặc giảm ngưỡng lọc.</p>
      <button
        v-if="response.auto_filtered"
        type="button"
        class="button subtle"
        :disabled="disabled"
        @click="$emit('showAll')"
      >
        Xem tất cả ứng viên (tắt lọc ngưỡng)
      </button>
    </div>

    <div
      v-else
      class="results-grid"
      :class="{
        'image-results':
          response.mode === 'description' ||
          response.mode === 'similar' ||
          response.mode === 'visual',
      }"
    >
      <button
        v-for="(result, index) in response.results"
        :key="`${result.kind}-${result.asset_id}`"
        class="result-card"
        :disabled="disabled"
        @click="$emit('open', result)"
      >
        <div v-if="result.kind === 'image'" class="result-image">
          <img
            :src="imageUrl(result.asset_id)"
            :alt="result.title"
            loading="lazy"
          /><span class="rank-badge">{{
            String(index + 1).padStart(2, "0")
          }}</span>
        </div>
        <div class="result-card-body">
          <div class="result-meta">
            <span v-if="result.kind === 'text'" class="rank-number">{{
              String(index + 1).padStart(2, "0")
            }}</span
            ><span class="kind-chip" :class="result.kind">{{
              result.kind === "text" ? "VĂN BẢN" : "ẢNH"
            }}</span
            ><strong class="score">{{ (result.score * 100).toFixed(0) }}%</strong>
          </div>
          <h3>{{ result.title }}</h3>
          <p v-if="result.snippet" class="snippet">
            <template
              v-for="(seg, i) in splitHighlight(
                result.snippet,
                result.matched_terms,
              )"
              :key="i"
            >
              <mark v-if="seg.hit">{{ seg.text }}</mark>
              <template v-else>{{ seg.text }}</template>
            </template>
          </p>
          <div v-if="result.tags && result.tags.length" class="card-tags">
            <span v-for="tag in result.tags" :key="tag">#{{ tag }}</span>
          </div>
          <span class="open-source"
            >Mở nguồn <AppIcon name="right" :size="15"
          /></span>
        </div>
      </button>
    </div>

    <details class="trace-panel">
      <summary>
        <AppIcon name="layers" :size="16" />Chi tiết kỹ thuật ({{
          response.metric
        }}
        · {{ response.duration_ms }} ms)
      </summary>
      <div class="trace-content">
        <p class="score-note">
          Điểm xếp hạng phản ánh mức độ tương đồng vector/từ khóa (không phải xác
          suất đúng tuyệt đối).
        </p>
        <dl class="tech-kv">
          <dt>Chiến lược</dt>
          <dd>{{ response.strategy || "hybrid" }} ({{ response.metric }})</dd>
          <dt>Số vector đối chiếu</dt>
          <dd>
            {{ response.candidate_vectors }} vector
            <template v-if="response.dimension"
              >({{ response.dimension }} chiều)</template
            >
          </dd>
          <dt>Phiên bản thư viện</dt>
          <dd>Revision {{ response.revision }}</dd>
          <dt v-if="response.applied_min_score !== undefined">Ngưỡng lọc</dt>
          <dd v-if="response.applied_min_score !== undefined">
            {{
              response.auto_filtered
                ? `Tự động (≥ ${Math.round(response.applied_min_score * 100)}%)`
                : response.applied_min_score < 0
                  ? "Tắt lọc (hiện tất cả)"
                  : `Thủ công (≥ ${Math.round(response.applied_min_score * 100)}%)`
            }}
          </dd>
          <dt v-if="response.translation && response.translation.used">
            Dịch truy vấn CLIP
          </dt>
          <dd v-if="response.translation && response.translation.used">
            {{ response.translation.translated }} ({{
              response.translation.provider
            }})
          </dd>
        </dl>
        <code>{{ response.fingerprint }}</code>
      </div>
    </details>
  </section>
</template>
