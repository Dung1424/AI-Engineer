<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useCatalog } from "../context";
import { normalize, readerPath } from "../services/content";
import { isReferenceDocument } from "../services/references";
import AppIcon from "../components/AppIcon.vue";
const catalog = useCatalog(),
  query = ref(""),
  courseFilter = ref("all"),
  kind = ref("all"),
  limit = ref(36);
const libraryDocuments = catalog.documents.filter(
  (document) => !isReferenceDocument(document.path),
);
const documents = computed(() =>
  libraryDocuments.filter((document) => {
    const matchCourse =
      courseFilter.value === "all" ||
      (courseFilter.value === "projects"
        ? document.path.startsWith("projects/")
        : document.courseId === courseFilter.value);
    const matchKind = kind.value === "all" || document.kind === kind.value;
    const text = normalize(
      document.title + " " + document.path + " " + document.excerpt,
    );
    return (
      matchCourse &&
      matchKind &&
      normalize(query.value)
        .split(/\s+/)
        .every((term) => text.includes(term))
    );
  }),
);
watch([query, courseFilter, kind], () => (limit.value = 36));
const kindLabels: Record<string, string> = {
  markdown: "Bài đọc",
  code: "Code & dữ liệu",
  image: "Hình minh họa",
  download: "Tài liệu tải về",
};
</script>
<template>
  <div class="page library-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">MỌI THỨ BẠN CẦN, Ở MỘT NƠI</p>
        <h1>Thư viện kiến thức<span class="heading-dot">.</span></h1>
        <p>
          Toàn bộ bài đọc, ví dụ, đáp án, dữ liệu và mã nguồn trong bộ học hiện
          có.
        </p>
      </div>
      <span class="quiet-badge"
        ><AppIcon name="Files" :size="16" />{{ libraryDocuments.length }} file
        nội dung</span
      >
    </div>
    <RouterLink to="/knowledge" class="library-knowledge-link"
      ><AppIcon name="Compass" :size="18" /><span
        >Bản đồ model, kiến trúc và thuật ngữ nằm ở
        <strong>Kiến thức mở rộng</strong>.</span
      ><AppIcon name="ArrowUpRight" :size="16"
    /></RouterLink>
    <div class="library-tools">
      <div class="library-search">
        <AppIcon name="Search" :size="19" /><label
          class="sr-only"
          for="library-search"
          >Tìm theo tên tài liệu hoặc file</label
        ><input
          id="library-search"
          v-model="query"
          placeholder="Tìm theo tên tài liệu, chủ đề hoặc file…"
        />
      </div>
      <label class="sr-only" for="course-filter">Lọc theo chặng</label
      ><select id="course-filter" v-model="courseFilter">
        <option value="all">Tất cả chặng</option>
        <option
          v-for="course in catalog.courses"
          :key="course.id"
          :value="course.id"
        >
          {{ course.number }}. {{ course.title }}
        </option>
        <option value="projects">Repo ứng dụng</option>
      </select>
    </div>
    <div class="library-filter-tabs">
      <button
        v-for="item in [
          { id: 'all', label: 'Tất cả' },
          { id: 'markdown', label: 'Bài đọc & tài liệu' },
          { id: 'code', label: 'Code & dữ liệu' },
          { id: 'image', label: 'Hình minh họa' },
          { id: 'download', label: 'Tải về' },
        ]"
        :key="item.id"
        :class="{ active: kind === item.id }"
        @click="kind = item.id"
      >
        {{ item.label }}
      </button>
    </div>
    <div class="library-count">
      <span>{{ documents.length }} kết quả</span
      ><span>Nội dung gốc, được sắp theo đường dẫn</span>
    </div>
    <div class="library-list">
      <RouterLink
        v-for="document in documents.slice(0, limit)"
        :key="document.path"
        :to="readerPath(document.path)"
        class="library-row"
        ><span class="library-file-icon" :class="'file-' + document.kind"
          ><AppIcon
            :name="
              document.kind === 'markdown'
                ? 'BookOpen'
                : document.kind === 'code'
                  ? 'FileCode2'
                  : 'Files'
            "
            :size="20" /></span
        ><span class="library-file-info"
          ><strong>{{ document.title }}</strong
          ><small>{{ document.path }}</small></span
        ><span class="file-kind">{{ kindLabels[document.kind] }}</span
        ><AppIcon name="ArrowUpRight" :size="17"
      /></RouterLink>
    </div>
    <div v-if="!documents.length" class="empty-state">
      <AppIcon name="Search" :size="36" />
      <h2>Chưa thấy tài liệu phù hợp</h2>
      <p>Thử từ khóa ngắn hơn hoặc chọn lại bộ lọc.</p>
      <button
        class="secondary-button"
        @click="
          query = '';
          courseFilter = 'all';
          kind = 'all';
        "
      >
        Bỏ bộ lọc
      </button>
    </div>
    <div v-else-if="documents.length > limit" class="load-more">
      <button class="secondary-button" @click="limit += 36">
        Xem thêm {{ Math.min(documents.length - limit, 36) }} tài liệu
        <AppIcon name="ChevronDown" :size="17" /></button
      ><small
        >Đang hiển thị {{ Math.min(limit, documents.length) }} /
        {{ documents.length }}</small
      >
    </div>
  </div>
</template>
