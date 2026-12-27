<script setup lang="ts">
import {
  computed,
  onBeforeUnmount,
  onMounted,
  provide,
  ref,
  shallowRef,
  watch,
} from "vue";
import { useRoute } from "vue-router";
import { catalogKey, learningKey } from "./context";
import { createLearning, type LearningStore } from "./composables/useLearning";
import { useTheme } from "./composables/useTheme";
import { loadCatalog, readerPath } from "./services/content";
import { isReferenceDocument } from "./services/references";
import type { Catalog } from "./types";
import AppIcon from "./components/AppIcon.vue";
import SearchDialog from "./components/SearchDialog.vue";
import PageTabs from "./components/PageTabs.vue";
const SIDEBAR_STORAGE_KEY = "ai-path.sidebar.collapsed";
function readSidebarCollapsed(): boolean {
  try {
    return typeof localStorage !== "undefined" && localStorage.getItem(SIDEBAR_STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}
const catalog = shallowRef<Catalog>(),
  learning = shallowRef<LearningStore>(),
  loading = ref(true),
  error = ref(""),
  searchOpen = ref(false),
  sidebarOpen = ref(false),
  sidebarCollapsed = ref(readSidebarCollapsed());
function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value;
  try {
    localStorage.setItem(SIDEBAR_STORAGE_KEY, sidebarCollapsed.value ? "1" : "0");
  } catch {
    // Bỏ qua nếu trình duyệt chặn storage
  }
}
const { theme, toggleTheme } = useTheme();
const route = useRoute();
// Dependencies được provide bằng object ổn định trước khi khởi tạo các trang con.
async function initialize() {
  loading.value = true;
  error.value = "";
  try {
    const value = await loadCatalog();
    catalog.value = value;
    learning.value = createLearning(value);
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được mục lục.";
  } finally {
    loading.value = false;
  }
}
await initialize();
if (catalog.value && learning.value) {
  provide(catalogKey, catalog.value);
  provide(learningKey, learning.value as unknown as LearningStore);
}
const activeCourse = computed(() =>
  catalog.value?.courses.find(
    (course) =>
      route.params.courseId === course.id ||
      String(route.params.path ?? "").startsWith(course.id + "/"),
  ),
);
const inKnowledge = computed(
  () =>
    route.name === "knowledge" ||
    route.name === "library" ||
    (route.name === "reader" &&
      isReferenceDocument(String(route.params.path ?? ""))),
);
const activeProject = computed(() =>
  catalog.value?.projects.find(
    (project) =>
      route.params.projectId === project.id ||
      String(route.params.path ?? "").startsWith(`projects/${project.id}/`),
  ),
);
const breadcrumb = computed(() =>
  route.name === "home"
    ? "Tổng quan lộ trình"
    : route.name === "projects"
      ? "Dự án thực hành"
      : activeProject.value
        ? activeProject.value.title
        : inKnowledge.value
          ? "Kho kiến thức"
          : route.name === "practice"
            ? "Luyện thi & Phỏng vấn"
            : route.name === "notebook"
              ? "Sổ tay của tôi"
              : (activeCourse.value?.title ?? "Tài liệu tham khảo"),
);
function keyboard(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    searchOpen.value = !searchOpen.value;
  } else if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "b") {
    event.preventDefault();
    toggleSidebar();
  }
}
function reload() {
  window.location.reload();
}
watch(
  () => route.fullPath,
  () => {
    sidebarOpen.value = false;
    document.title = breadcrumb.value + " · AI Path";
  },
);
onMounted(() => window.addEventListener("keydown", keyboard));
onBeforeUnmount(() => {
  window.removeEventListener("keydown", keyboard);
  learning.value?.dispose();
});
</script>
<template>
  <div v-if="error || !catalog || !learning" class="boot-screen">
    <AppIcon name="BookOpen" :size="40" />
    <h1>Chưa mở được không gian học</h1>
    <p>{{ error || "Đang chuẩn bị nội dung…" }}</p>
    <button class="primary-button" @click="reload">Tải lại trang</button>
  </div>
  <div v-else class="app-shell" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
    <a class="skip-link" href="#main-content">Đến nội dung chính</a
    ><button
      v-if="sidebarOpen"
      class="sidebar-scrim"
      aria-label="Đóng thanh điều hướng"
      @click="sidebarOpen = false"
    ></button>
    <aside class="app-sidebar" :class="{ open: sidebarOpen }">
      <RouterLink to="/" class="brand" title="AI Path · Tổng quan"
        ><span class="brand-mark"
          ><svg viewBox="0 0 40 40" fill="none">
            <path
              d="m9 29 11-19 5 9H15m10 10 5-9 5 9"
              stroke="currentColor"
              stroke-width="3"
              stroke-linecap="round"
              stroke-linejoin="round"
            /></svg></span
        ><span class="brand-copy"
          ><strong>AI Path<span class="brand-dot">.</span></strong
          ><small>HỌC TỪNG BƯỚC, HIỂU TỪ GỐC</small></span
        ></RouterLink
      >
      <div class="sidebar-section-label">KHÔNG GIAN CỦA BẠN</div>
      <nav aria-label="Điều hướng chính" class="main-nav">
        <RouterLink
          to="/"
          title="Tổng quan"
          :class="{ active: route.name === 'home' }"
          ><AppIcon name="LayoutDashboard" /><span>Tổng quan</span></RouterLink
        ><RouterLink
          to="/projects"
          :title="'Dự án thực hành (' + catalog.projects.length + ')'"
          :class="{ active: route.name === 'projects' || !!activeProject }"
          ><AppIcon name="FolderOpen" /><span>Dự án thực hành</span
          ><span class="nav-count">{{
            catalog.projects.length
          }}</span></RouterLink
        ><RouterLink
          to="/knowledge"
          title="Kho kiến thức"
          :class="{ active: inKnowledge }"
          ><AppIcon name="BookOpen" /><span>Kho kiến thức</span></RouterLink
        ><RouterLink
          to="/practice"
          title="Luyện thi & Phỏng vấn"
          :class="{ active: route.name === 'practice' }"
          ><AppIcon name="ClipboardCheck" /><span>Luyện thi &amp; Phỏng vấn</span></RouterLink
        ><RouterLink
          to="/notebook"
          title="Sổ tay của tôi"
          :class="{ active: route.name === 'notebook' }"
          ><AppIcon name="NotebookPen" /><span>Sổ tay của tôi</span></RouterLink
        >
      </nav>
      <div class="sidebar-section-label path-label">
        LỘ TRÌNH HỌC <span>{{ catalog.courses.length }} CHẶNG</span>
      </div>
      <nav aria-label="Các chặng học" class="stage-nav">
        <RouterLink
          v-for="course in catalog.courses"
          :key="course.id"
          :to="'/learn/' + course.id"
          :title="
            'Chặng ' +
            String(course.number).padStart(2, '0') +
            ' · ' +
            course.shortTitle
          "
          :class="[
            { active: activeCourse?.id === course.id },
            'tone-' + course.color,
          ]"
          ><span class="stage-nav-icon"
            ><AppIcon :name="course.icon" :size="18" /></span
          ><span
            ><small>CHẶNG {{ String(course.number).padStart(2, "0") }}</small
            ><strong>{{ course.shortTitle }}</strong></span
          ><AppIcon
            v-if="learning.courseProgress(course).percent === 100"
            name="CheckCircle2"
            :size="16" /><span v-else class="stage-nav-dot"></span
        ></RouterLink>
      </nav>
      <div class="sidebar-bottom">
        <div class="small-spark"><AppIcon name="Lightbulb" :size="20" /></div>
        <strong>Hiểu một chút, mỗi ngày.</strong>
        <p>Đọc, tự làm rồi mới đối chiếu. Không cần vội để đi xa.</p>
        <RouterLink :to="readerPath(learning.resume.value)"
          >Tiếp tục hành trình <AppIcon name="ArrowRight" :size="15"
        /></RouterLink>
      </div>
      <div class="sidebar-footer">
        <span class="status-dot"></span> Không gian học cá nhân
        <span>v1.0</span>
      </div>
      <div class="sidebar-toggle-dock">
        <button
          type="button"
          class="sidebar-rail-toggle"
          :aria-label="
            sidebarCollapsed ? 'Mở rộng thanh điều hướng' : 'Thu gọn thanh điều hướng'
          "
          :title="
            sidebarCollapsed ? 'Mở rộng thanh bên (⌘B)' : 'Thu gọn thanh bên (⌘B)'
          "
          @click="toggleSidebar"
        >
          <AppIcon
            :name="sidebarCollapsed ? 'PanelLeftOpen' : 'PanelLeftClose'"
            :size="17"
          />
          <span class="sidebar-toggle-text">Thu gọn</span>
          <kbd class="sidebar-toggle-kbd">⌘B</kbd>
        </button>
      </div>
    </aside>
    <div class="workspace">
      <header class="topbar">
        <div class="topbar-left">
          <button
            class="icon-button mobile-menu"
            aria-label="Mở thanh điều hướng"
            @click="sidebarOpen = true"
          >
            <AppIcon name="Menu" /></button
          ><AppIcon class="breadcrumb-home" name="Compass" :size="18" /><span
            class="breadcrumb-root"
            >Không gian học</span
          ><AppIcon
            class="breadcrumb-divider"
            name="ChevronRight"
            :size="14"
          /><strong>{{ breadcrumb }}</strong>
        </div>
        <div class="topbar-actions">
          <button
            class="search-trigger"
            aria-label="Tìm kiếm bài học"
            @click="searchOpen = true"
          >
            <AppIcon name="Search" :size="17" /><span
              >Tìm bài học, kiến thức…</span
            ><kbd>⌘ K</kbd></button
          ><button
            type="button"
            class="icon-button theme-toggle-btn"
            :aria-label="
              theme === 'dark'
                ? 'Chuyển sang giao diện sáng'
                : 'Chuyển sang giao diện tối'
            "
            :title="
              theme === 'dark'
                ? 'Chuyển sang giao diện sáng'
                : 'Chuyển sang giao diện tối'
            "
            @click="toggleTheme"
          >
            <AppIcon :name="theme === 'dark' ? 'Sun' : 'Moon'" :size="18" /></button
          ><span class="topbar-divider"></span
          ><span class="avatar" title="Tiến độ lưu trên trình duyệt này"
            ><AppIcon name="GraduationCap" :size="20"
          /></span>
        </div>
      </header>
      <PageTabs />
      <main id="main-content" tabindex="-1">
        <div v-if="learning.notice.value" class="storage-notice" role="status">
          {{ learning.notice.value
          }}<button
            aria-label="Đóng thông báo"
            @click="learning.notice.value = ''"
          >
            <AppIcon name="X" :size="16" />
          </button>
        </div>
        <RouterView />
      </main>
      <footer class="app-footer">
        <span
          >AI Path <span class="footer-dot">·</span> Kiến thức vững vàng, từng
          bước một.</span
        ><span
          >Nội dung tiếng Việt <span class="footer-dot">·</span> Học theo nhịp
          của bạn</span
        >
      </footer>
    </div>
    <SearchDialog :open="searchOpen" @close="searchOpen = false" />
  </div>
</template>
