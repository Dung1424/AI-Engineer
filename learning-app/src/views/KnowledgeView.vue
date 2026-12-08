<script setup lang="ts">
import { useCatalog } from "../context";
import { filePath, readerPath } from "../services/content";
import { referenceDocuments } from "../services/references";
import AppIcon from "../components/AppIcon.vue";

const references = referenceDocuments(useCatalog());
</script>

<template>
  <div class="page knowledge-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">MỞ RỘNG GÓC NHÌN, NỐI LẠI KIẾN THỨC</p>
        <h1>Kiến thức mở rộng<span class="heading-dot">.</span></h1>
        <p>
          Các tài liệu tổng quan để đọc thêm và tra cứu khi học AI Engineer.
        </p>
      </div>
      <span class="quiet-badge"
        ><AppIcon name="BookOpen" :size="16" />{{ references.length }} tài
        liệu</span
      >
    </div>

    <section class="knowledge-guide" aria-label="Cách đọc tài liệu mở rộng">
      <span class="knowledge-guide-icon"
        ><AppIcon name="Compass" :size="25"
      /></span>
      <div>
        <h2>Gặp một câu hỏi mới? Bắt đầu từ đây.</h2>
        <p>
          Chọn tài liệu theo điều bạn đang muốn hiểu. Bài đọc có thể lưu và ghi
          chú; bản Word có nút tải về. Các tài liệu này không cộng vào tiến độ
          của lộ trình chính.
        </p>
      </div>
    </section>

    <div class="knowledge-grid">
      <article
        v-for="reference in references"
        :key="reference.document.path"
        class="knowledge-card"
        :class="'tone-' + reference.color"
      >
        <div class="knowledge-card-top">
          <span class="knowledge-icon"
            ><AppIcon :name="reference.icon" :size="25"
          /></span>
          <span class="knowledge-topic">{{ reference.topic }}</span>
        </div>
        <h2>{{ reference.title }}</h2>
        <p>{{ reference.description }}</p>
        <div class="knowledge-meta">
          <span v-if="reference.document.kind === 'markdown'"
            ><AppIcon name="Clock" :size="14" />Khoảng
            {{ reference.document.readingMinutes }} phút đọc</span
          >
          <span v-else><AppIcon name="Files" :size="14" />Bản Word</span>
          <span v-if="reference.language">{{ reference.language }}</span>
        </div>
        <div class="knowledge-card-footer">
          <RouterLink
            v-if="reference.document.kind === 'markdown'"
            class="knowledge-read-link"
            :to="readerPath(reference.document.path)"
            >Đọc tài liệu <AppIcon name="ArrowRight" :size="17"
          /></RouterLink>
          <a
            v-else
            class="knowledge-read-link"
            :href="filePath(reference.document.path)"
            download
            >Tải bản Word <AppIcon name="ArrowDownToLine" :size="17"
          /></a>
          <span>{{
            reference.document.kind === "markdown"
              ? "Đọc ngay trên web"
              : "Mở bằng ứng dụng trên máy"
          }}</span>
        </div>
      </article>
    </div>

    <RouterLink to="/" class="knowledge-return"
      ><AppIcon name="GraduationCap" :size="20" /><span
        >Muốn học theo từng bước?<strong
          >Trở lại lộ trình sáu chặng</strong
        ></span
      ><AppIcon name="ArrowRight" :size="18"
    /></RouterLink>
  </div>
</template>
