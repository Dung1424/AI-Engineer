<script setup lang="ts">
import { useCatalog } from "../context";
import { readerPath, projectPath } from "../services/content";
import AppIcon from "../components/AppIcon.vue";
import StageArt from "../components/StageArt.vue";
const catalog = useCatalog();
const courseProjects = catalog.documents.filter(
  (document) =>
    document.path.endsWith("/project/README.md") ||
    document.path === "01-python-and-data/07-crud-web-app/README.md",
);
</script>
<template>
  <div class="page projects-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">HỌC ĐỂ TỰ TAY XÂY DỰNG</p>
        <h1>Từ kiến thức đến ứng dụng<span class="heading-dot">.</span></h1>
        <p>
          Chọn một dự án để hiểu mục đích, lần theo luồng và mở đúng code phụ
          trách từng bước.
        </p>
      </div>
    </div>
    <div class="project-section-label">
      <h2>Các repo ứng dụng</h2>
      <span class="count-badge"
        >{{ catalog.projects.length }} repo đã triển khai</span
      >
    </div>
    <div class="project-grid">
      <article
        v-for="(project, index) in catalog.projects"
        :key="project.id"
        class="project-card"
        :class="'tone-' + project.color"
      >
        <div class="project-visual">
          <span class="stage-chip"
            >PROJECT {{ String(index + 1).padStart(2, "0") }}</span
          ><StageArt :variant="index ? 5 : 6" /><span class="project-ready"
            ><span class="status-dot"></span>Bản local</span
          >
        </div>
        <div class="project-body">
          <h2>
            <RouterLink :to="projectPath(project.id)">{{
              project.title
            }}</RouterLink>
          </h2>
          <p>{{ project.description }}</p>
          <div class="course-tags">
            <span v-for="tag in project.tags" :key="tag">{{ tag }}</span>
          </div>
          <div class="project-links">
            <RouterLink :to="projectPath(project.id)" class="primary-button"
              >Khám phá dự án
              <AppIcon name="ArrowRight" :size="16" /></RouterLink
            ><RouterLink
              :to="projectPath(project.id) + '?section=flow'"
              class="text-button"
              >Kiến trúc & luồng <AppIcon name="ArrowUpRight" :size="15"
            /></RouterLink>
          </div>
          <a
            class="project-demo"
            :href="project.demoUrl"
            target="_blank"
            rel="noopener noreferrer"
            ><AppIcon name="ExternalLink" :size="15" />Mở giao diện local<span
              >Cần khởi động project trước</span
            ></a
          >
        </div>
      </article>
    </div>
    <section class="course-projects">
      <div class="section-heading">
        <div>
          <h2>Project trong từng chặng</h2>
          <p>
            Áp dụng ngay phần kiến thức bạn vừa học trước khi làm ứng dụng lớn.
          </p>
        </div>
      </div>
      <div class="resource-list">
        <RouterLink
          v-for="document in courseProjects"
          :key="document.path"
          :to="readerPath(document.path)"
          class="resource-item"
          ><span class="resource-icon"><AppIcon name="FolderOpen" /></span
          ><span
            ><small>{{
              catalog.courses.find((course) => course.id === document.courseId)
                ?.title
            }}</small
            ><strong>{{ document.title }}</strong
            ><small>{{ document.excerpt }}</small></span
          ><AppIcon name="ArrowUpRight" :size="18"
        /></RouterLink>
      </div>
    </section>
  </div>
</template>
