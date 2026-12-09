<script setup lang="ts">
import type { SearchResponse, SearchResult } from "../types";
import { imageUrl } from "../services/api";
import AppIcon from "./AppIcon.vue";
defineProps<{ response: SearchResponse; disabled: boolean }>();
defineEmits<{ open: [result: SearchResult] }>();
</script>
<template>
  <section class="result-section" aria-labelledby="results-title">
    <div class="section-heading">
      <div>
        <p class="eyebrow">XẾP HẠNG THEO ĐỘ TƯƠNG ĐỒNG</p>
        <h2 id="results-title">{{ response.results.length }} kết quả</h2>
      </div>
      <span class="muted small"
        >{{ (response.duration_ms / 1000).toFixed(2) }} giây ·
        {{ response.candidate_assets }} tài nguyên</span
      >
    </div>
    <p class="score-note">
      Cosine trong khoảng −1 đến 1; số lớn hơn nghĩa là vector gần hơn. Điểm này
      không phải xác suất đúng.
    </p>
    <div v-if="!response.results.length" class="empty-results">
      <AppIcon name="search" :size="32" />
      <h3>Chưa có kết quả vượt ngưỡng</h3>
      <p>Thử giảm ngưỡng hoặc dùng một cách diễn đạt khác.</p>
    </div>
    <div
      v-else
      class="results-grid"
      :class="{ 'image-results': response.mode !== 'text' }"
    >
      <button
        v-for="(result, index) in response.results"
        :key="result.asset_id"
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
            ><span>{{ result.kind === "text" ? "VĂN BẢN" : "ẢNH" }}</span
            ><strong class="score">{{ result.score.toFixed(3) }}</strong>
          </div>
          <h3>{{ result.title }}</h3>
          <p v-if="result.snippet" class="snippet">{{ result.snippet }}</p>
          <span class="open-source"
            >Mở nguồn đối chiếu <AppIcon name="right" :size="16"
          /></span>
        </div>
      </button>
    </div>
    <details class="trace-panel">
      <summary>
        <AppIcon name="layers" :size="18" />Xem một lượt tìm đi qua đâu<span
          >Luồng xử lý</span
        >
      </summary>
      <div class="trace-content">
        <ol>
          <li>
            <strong>Nhận truy vấn</strong>
            <p>
              {{
                response.mode === "similar"
                  ? "Lấy vector đã lập chỉ mục của ảnh nguồn; loại chính ảnh đó khỏi kết quả."
                  : "Mã hóa câu tìm bằng đúng model của chỉ mục."
              }}
            </p>
          </li>
          <li>
            <strong>So sánh {{ response.dimension }} chiều</strong>
            <p>
              Chuẩn hóa L2, lấy tích vô hướng với
              {{ response.candidate_vectors }} vector của phiên này.
            </p>
          </li>
          <li>
            <strong>Xếp hạng và lọc</strong>
            <p>
              {{
                response.mode === "text"
                  ? "Lấy điểm đoạn tốt nhất cho mỗi văn bản, rồi lọc ngưỡng và lấy top-k."
                  : "Lọc ngưỡng và lấy top-k ảnh có điểm cao nhất."
              }}
            </p>
          </li>
          <li>
            <strong>Kiểm phiên bản</strong>
            <p>
              Chỉ trả kết quả khi thư viện vẫn ở bản {{ response.revision }}.
            </p>
          </li>
        </ol>
        <code>{{ response.fingerprint }}</code>
      </div>
    </details>
  </section>
</template>
