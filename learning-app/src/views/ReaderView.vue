<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  onBeforeUnmount,
  ref,
  watch,
} from "vue";
import { useRoute } from "vue-router";
import { useCatalog, useLearning } from "../context";
import {
  filePath,
  loadText,
  readerPath,
  projectPath,
} from "../services/content";
import { type Heading } from "../services/markdown";
import { isReferenceDocument, referenceDetails } from "../services/references";
import AppIcon from "../components/AppIcon.vue";
import MarkdownContent from "../components/MarkdownContent.vue";
import MathPlayground from "../components/MathPlayground.vue";
import MlPlayground from "../components/MlPlayground.vue";
import DlPlayground from "../components/DlPlayground.vue";
import LlmRagPlayground from "../components/LlmRagPlayground.vue";
import WorkflowPlayground from "../components/WorkflowPlayground.vue";
import PythonDataPlayground from "../components/PythonDataPlayground.vue";
import DeploymentPlayground from "../components/DeploymentPlayground.vue";
import PracticePanel from "../components/PracticePanel.vue";
import LessonNavigation from "../components/LessonNavigation.vue";
const CodeLab = defineAsyncComponent(
  () => import("../components/code-lab/CodeLab.vue"),
);
const route = useRoute(),
  catalog = useCatalog(),
  learning = useLearning();
const current = computed(() =>
  learning.documentMap.get(String(route.params.path ?? "")),
);
const course = computed(() =>
  catalog.courses.find((course) => course.id === current.value?.courseId),
);
const project = computed(() =>
  catalog.projects.find((item) =>
    current.value?.path.startsWith(`projects/${item.id}/`),
  ),
);
const backLink = computed(() =>
  project.value
    ? { path: projectPath(project.value.id), label: project.value.title }
    : course.value
      ? { path: "/learn/" + course.value.id, label: course.value.title }
      : current.value && isReferenceDocument(current.value.path)
        ? { path: "/knowledge", label: "Kho kiến thức" }
        : { path: "/knowledge?tab=files", label: "Kho kiến thức" },
);
const reference = computed(() =>
  current.value && isReferenceDocument(current.value.path)
    ? referenceDetails(current.value)
    : null,
);
const displayTitle = computed(
  () => reference.value?.title ?? current.value?.title ?? "Tài liệu",
);
const module = computed(() =>
  course.value?.modules.find((module) => module.id === current.value?.moduleId),
);
const lessonOrder = computed(() => course.value?.lessonPaths ?? []),
  position = computed(() =>
    lessonOrder.value.indexOf(current.value?.path ?? ""),
  );
const source = ref(""),
  loading = ref(false),
  error = ref(""),
  tab = ref("read"),
  headings = ref<Heading[]>([]),
  note = ref(""),
  focus = ref(false),
  message = ref("");
let version = 0;
const loadAttempt = ref(0);
watch(
  () => [current.value?.path, loadAttempt.value] as const,
  async ([path], previous) => {
    const currentVersion = ++version;
    source.value = "";
    headings.value = [];
    loading.value = false;
    if (previous?.[0] !== path) tab.value = "read";
    error.value = "";
    message.value = "";
    note.value = path ? (learning.state.value.notes[path] ?? "") : "";
    if (!path) return;
    learning.visit(path);
    document.title = displayTitle.value + " · AI Path";
    if (["image", "download"].includes(current.value!.kind)) return;
    loading.value = true;
    try {
      const value = await loadText(path);
      if (currentVersion === version) source.value = value;
    } catch (cause) {
      if (currentVersion === version)
        error.value =
          cause instanceof Error ? cause.message : "Chưa đọc được bài học.";
    } finally {
      if (currentVersion === version) loading.value = false;
    }
  },
  { immediate: true },
);
watch(focus, (value) => document.body.classList.toggle("reading-focus", value));
watch(
  () => learning.state.value.notes[current.value?.path ?? ""] ?? "",
  (value) => {
    note.value = value;
  },
);
onBeforeUnmount(() => {
  version++;
  document.body.classList.remove("reading-focus");
});
function saveNote() {
  if (current.value) learning.saveNote(current.value.path, note.value);
}
async function copyLink() {
  try {
    await navigator.clipboard.writeText(window.location.href);
    message.value = "Đã sao chép đường dẫn bài học.";
  } catch {
    message.value = "Bạn có thể sao chép đường dẫn trên thanh địa chỉ.";
  }
}
</script>
<template>
  <div
    v-if="current"
    class="reader-page"
    :class="[
      course ? 'tone-' + course.color : 'tone-blue',
      {
        'font-large': learning.state.value.fontSize === 'large',
        'has-lesson-navigation': !!course,
      },
    ]"
  >
    <div class="reader-toolbar">
      <RouterLink class="back-link" :to="backLink.path"
        ><AppIcon name="ArrowLeft" :size="16" />{{ backLink.label }}</RouterLink
      >
      <div>
        <button
          class="icon-button"
          :aria-pressed="learning.bookmarks.value.has(current.path)"
          :aria-label="
            learning.bookmarks.value.has(current.path)
              ? 'Bỏ đánh dấu bài'
              : 'Lưu bài để đọc lại'
          "
          :class="{ saved: learning.bookmarks.value.has(current.path) }"
          @click="learning.toggleBookmark(current.path)"
        >
          <AppIcon name="Bookmark" :size="18" /></button
        ><button
          class="icon-button"
          aria-label="Sao chép đường dẫn"
          @click="copyLink"
        >
          <AppIcon name="Copy" :size="17" /></button
        ><button
          class="icon-button"
          aria-label="Đổi cỡ chữ"
          :aria-pressed="learning.state.value.fontSize === 'large'"
          @click="
            learning.state.value.fontSize =
              learning.state.value.fontSize === 'large' ? 'normal' : 'large'
          "
        >
          <AppIcon name="Type" :size="20" /></button
        ><button
          class="icon-button focus-toggle"
          :aria-label="
            focus ? 'Thoát chế độ tập trung' : 'Bật chế độ tập trung'
          "
          :aria-pressed="focus"
          @click="focus = !focus"
        >
          <AppIcon name="PanelLeftClose" :size="18" />
        </button>
      </div>
    </div>
    <p v-if="message" class="reader-toast" role="status">{{ message }}</p>
    <LessonNavigation :document="current" />
    <div class="reader-layout">
      <article class="reader-main">
        <header class="article-header">
          <div class="article-eyebrow">
            <span v-if="course"
              >CHẶNG {{ String(course.number).padStart(2, "0") }}</span
            ><i v-if="course"></i
            ><span v-if="current.primary">BÀI {{ current.lessonNumber }}</span
            ><span v-else>{{
              reference
                ? "KIẾN THỨC MỞ RỘNG"
                : current.kind === "code"
                  ? "MÃ NGUỒN"
                  : "TÀI LIỆU ĐỒNG HÀNH"
            }}</span>
          </div>
          <h1>{{ displayTitle }}</h1>
          <div class="article-meta">
            <span v-if="current.kind === 'markdown' || current.kind === 'code'"
              ><AppIcon name="Clock" :size="15" />Khoảng
              {{ current.readingMinutes }} phút đọc</span
            ><span v-if="current.primary"
              ><AppIcon name="BookOpen" :size="15" />Bài {{ position + 1 }} /
              {{ lessonOrder.length }} của chặng</span
            ><span
              v-if="learning.completed.value.has(current.path)"
              class="done-label"
              ><AppIcon name="CheckCircle2" :size="15" />Đã hoàn thành</span
            >
          </div>
        </header>
        <div
          v-if="current.kind === 'markdown'"
          class="page-tabs reader-tabs"
          role="tablist"
          aria-label="Các phần của bài học"
        >
          <button
            role="tab"
            :aria-selected="tab === 'read'"
            :class="{ active: tab === 'read' }"
            @click="tab = 'read'"
          >
            <AppIcon name="BookOpen" :size="16" />Nội dung bài</button
          ><button
            v-if="current.moduleId"
            role="tab"
            :aria-selected="tab === 'practice'"
            :class="{ active: tab === 'practice' }"
            @click="tab = 'practice'"
          >
            <AppIcon name="Code2" :size="16" />Thực hành & đáp án</button
          ><button
            role="tab"
            :aria-selected="tab === 'notes'"
            :class="{ active: tab === 'notes' }"
            @click="tab = 'notes'"
          >
            <AppIcon name="NotebookPen" :size="16" />Ghi chú của tôi<span
              v-if="learning.state.value.notes[current.path]"
              class="note-dot"
            ></span>
          </button>
        </div>
        <div v-if="loading" class="content-loading">
          <div class="skeleton-line"></div>
          <div class="skeleton-line"></div>
          <div class="skeleton-line short"></div>
          <p>Đang mở nội dung…</p>
        </div>
        <div v-else-if="error" class="inline-notice" role="alert">
          <p>{{ error }}</p>
          <button class="secondary-button" @click="loadAttempt++">
            Thử tải lại nội dung
          </button>
        </div>
        <template v-else
          ><div v-if="tab === 'read'" class="article-content">
            <PythonDataPlayground
              v-if="current.kind === 'markdown' && current.path.startsWith('01-python-and-data/')"
              :path="current.path"
            />
            <MathPlayground
              v-else-if="current.kind === 'markdown' && current.path.startsWith('02-math-for-ai/')"
              :path="current.path"
            />
            <MlPlayground
              v-else-if="current.kind === 'markdown' && current.path.startsWith('03-machine-learning/')"
              :path="current.path"
            />
            <DlPlayground
              v-else-if="current.kind === 'markdown' && current.path.startsWith('04-deep-learning/')"
              :path="current.path"
            />
            <LlmRagPlayground
              v-else-if="current.kind === 'markdown' && current.path.startsWith('05-llm-and-rag/')"
              :path="current.path"
            />
            <WorkflowPlayground
              v-else-if="current.kind === 'markdown' && current.path.startsWith('06-tools-and-workflows/')"
              :path="current.path"
            />
            <DeploymentPlayground
              v-else-if="current.kind === 'markdown' && current.path.startsWith('07-deployment-and-mlops/')"
              :path="current.path"
            />
            <MarkdownContent
              v-if="current.kind === 'markdown'"
              :key="current.path"
              :source="source"
              :path="current.path"
              @headings="headings = $event"
            />
            <div v-else-if="current.kind === 'code'" class="source-reader">
              <p class="code-path">{{ current.path }}</p>
              <CodeLab
                :key="current.path"
                :path="current.path"
                :source="source"
                :language="current.extension.slice(1)"
              />
            </div>
            <div v-else-if="current.kind === 'image'" class="image-reader">
              <img :src="filePath(current.path)" :alt="current.title" /><a
                class="secondary-button"
                :href="filePath(current.path)"
                download
                ><AppIcon name="Download" :size="17" />Tải hình gốc</a
              >
            </div>
            <div v-else class="download-card">
              <AppIcon name="Files" :size="40" />
              <h2>{{ displayTitle }}</h2>
              <p>Tài liệu này mở bằng ứng dụng trên máy của bạn.</p>
              <a class="primary-button" :href="filePath(current.path)" download
                ><AppIcon name="Download" :size="18" />Tải tài liệu</a
              >
            </div>
          </div>
          <PracticePanel
            v-else-if="tab === 'practice'"
            :key="current.path"
            :document="current" />
          <section v-else class="notes-editor">
            <span class="eyebrow">VIẾT LẠI BẰNG LỜI CỦA BẠN</span>
            <h2>Điều mình vừa hiểu được là…</h2>
            <p>
              Thử ghi một ví dụ của riêng bạn, một câu hỏi còn vướng hoặc lý do
              bạn chọn cách làm này.
            </p>
            <label class="sr-only" for="lesson-note"
              >Ghi chú cho bài {{ current.title }}</label
            ><textarea
              id="lesson-note"
              v-model="note"
              maxlength="8000"
              placeholder="Ví dụ: Mình đã hiểu vì sao phải…"
              @input="saveNote"
            ></textarea>
            <div class="note-status">
              <span
                ><AppIcon name="Check" :size="15" />Lưu tự động trên trình duyệt
                này</span
              ><span>{{ note.length }} / 8000</span>
            </div>
            <RouterLink class="text-button" to="/notebook"
              >Xem tất cả ghi chú & xuất bản sao
              <AppIcon name="ArrowUpRight" :size="15"
            /></RouterLink></section
        ></template>
        <footer v-if="current.primary" class="lesson-completion">
          <div>
            <span class="completion-icon"
              ><AppIcon
                :name="
                  learning.completed.value.has(current.path)
                    ? 'CheckCheck'
                    : 'CheckCircle2'
                "
                :size="24" /></span
            ><span
              ><strong>{{
                learning.completed.value.has(current.path)
                  ? "Bạn đã đánh dấu hoàn thành bài này"
                  : "Đã hiểu và tự làm được ví dụ?"
              }}</strong
              ><small
                >Tiến độ là ghi nhận của bạn, không phải kết quả chấm tự
                động.</small
              ></span
            >
          </div>
          <button
            :class="
              learning.completed.value.has(current.path)
                ? 'secondary-button'
                : 'primary-button'
            "
            @click="learning.toggleCompleted(current.path)"
          >
            <AppIcon name="Check" :size="17" />{{
              learning.completed.value.has(current.path)
                ? "Bỏ hoàn thành"
                : "Đánh dấu hoàn thành"
            }}
          </button>
        </footer>
      </article>
      <aside class="reader-rail">
        <div v-if="project" class="reader-project-return">
          <span>TRONG DỰ ÁN NÀY</span
          ><RouterLink :to="projectPath(project.id)"
            ><AppIcon name="Map" :size="16" />Khám phá dự án</RouterLink
          ><RouterLink :to="projectPath(project.id) + '?section=flow'"
            >Luồng hoạt động<AppIcon
              name="ArrowUpRight"
              :size="14" /></RouterLink
          ><RouterLink :to="projectPath(project.id) + '?section=code'"
            >Kiến trúc & code<AppIcon name="ArrowUpRight" :size="14"
          /></RouterLink>
        </div>
        <div v-if="tab === 'read' && headings.length" class="reader-toc">
          <span class="eyebrow">TRONG BÀI NÀY</span
          ><a
            v-for="heading in headings"
            :key="heading.id"
            :href="'#' + heading.id"
            :class="{ 'toc-sub': heading.level > 2 }"
            >{{ heading.title }}</a
          >
        </div>
        <div v-if="module" class="reader-module">
          <span class="eyebrow">CÙNG PHẦN HỌC</span
          ><RouterLink
            v-for="path in module.lessons"
            :key="path"
            :to="readerPath(path)"
            :class="{ active: path === current.path }"
            ><span
              class="tiny-lesson-dot"
              :class="{ done: learning.completed.value.has(path) }"
            ></span
            >{{ learning.documentMap.get(path)!.title }}</RouterLink
          >
        </div>
        <div class="reader-remember">
          <AppIcon name="Lightbulb" :size="21" /><strong
            >Đọc chậm một chút.</strong
          >
          <p>
            Che kết quả, tự đoán trước rồi đối chiếu. Thay một giá trị để hiểu
            điều gì thay đổi.
          </p>
        </div>
        <a class="source-link" :href="filePath(current.path)" download
          ><AppIcon name="ArrowDownToLine" :size="15" />Tải file gốc</a
        >
      </aside>
    </div>
  </div>
  <div v-else class="empty-state">
    <AppIcon name="Files" :size="36" />
    <h1>Chưa tìm thấy tài liệu này</h1>
    <p>Đường dẫn có thể đã thay đổi. Mở thư viện hoặc tìm theo tên bài học.</p>
    <RouterLink class="primary-button" to="/knowledge?tab=files"
      >Mở thư viện tài liệu</RouterLink
    >
  </div>
</template>
