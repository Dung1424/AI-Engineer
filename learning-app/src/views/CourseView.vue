<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { useCatalog, useLearning } from "../context";
import { readerPath } from "../services/content";
import AppIcon from "../components/AppIcon.vue";
import StageArt from "../components/StageArt.vue";
const route = useRoute(),
  catalog = useCatalog(),
  learning = useLearning(),
  tab = ref("path"),
  openModules = ref(new Set<string>());
const course = computed(() =>
  catalog.courses.find((course) => course.id === route.params.courseId),
);
const modules = computed(
  () => course.value?.modules.filter((module) => module.lessons.length) ?? [],
);
const resources = computed(
  () =>
    course.value?.resources
      .map((path) => learning.documentMap.get(path)!)
      .filter(Boolean) ?? [],
);
watch(
  () => course.value?.id,
  () => {
    openModules.value = new Set(
      modules.value.slice(0, 1).map((module) => module.id),
    );
    tab.value = "path";
  },
  { immediate: true },
);
function toggle(id: string) {
  const next = new Set(openModules.value);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  openModules.value = next;
}
</script>
<template>
  <div v-if="course" class="page course-page" :class="'tone-' + course.color">
    <RouterLink class="back-link" to="/"
      ><AppIcon name="ArrowLeft" :size="16" /> Tất cả chặng học</RouterLink
    >
    <section class="course-hero">
      <div>
        <span class="course-eyebrow"
          >CHẶNG {{ String(course.number).padStart(2, "0") }} <i></i>
          {{ course.eyebrow }}</span
        >
        <h1>{{ course.title }}</h1>
        <p>{{ course.description }}</p>
        <div class="course-hero-meta">
          <span
            ><AppIcon name="BookOpen" :size="16" />{{
              course.lessonPaths.length
            }}
            bài học chính</span
          ><span><AppIcon name="Clock" :size="16" />{{ course.duration }}</span
          ><span
            ><AppIcon name="GraduationCap" :size="17" />Từ cơ bản đến thực
            hành</span
          >
        </div>
        <div class="hero-buttons">
          <RouterLink
            class="primary-button"
            :to="readerPath(learning.nextLesson(course))"
            >{{
              learning.courseProgress(course).count
                ? "Tiếp tục chặng"
                : "Vào bài học đầu tiên"
            }}<AppIcon name="ArrowRight" :size="17" /></RouterLink
          ><RouterLink class="text-button" :to="readerPath(course.introPath)"
            >Hướng dẫn học chặng này <AppIcon name="ArrowUpRight" :size="15"
          /></RouterLink>
        </div>
      </div>
      <StageArt :variant="course.number" />
    </section>
    <div class="course-layout">
      <section class="course-main">
        <div class="page-tabs" role="tablist" aria-label="Nội dung chặng">
          <button
            :class="{ active: tab === 'path' }"
            role="tab"
            :aria-selected="tab === 'path'"
            @click="tab = 'path'"
          >
            Lộ trình bài học
            <span>{{ course.lessonPaths.length }}</span></button
          ><button
            :class="{ active: tab === 'resources' }"
            role="tab"
            :aria-selected="tab === 'resources'"
            @click="tab = 'resources'"
          >
            Tài liệu đồng hành <span>{{ resources.length }}</span>
          </button>
        </div>
        <template v-if="tab === 'path'"
          ><RouterLink
            v-if="course.setupPath"
            :to="readerPath(course.setupPath)"
            class="setup-card"
            ><span class="setup-icon"
              ><AppIcon name="Terminal" :size="20" /></span
            ><span
              ><strong>Trước khi chạy ví dụ</strong
              ><small>Chuẩn bị môi trường và kiểm tra Python</small></span
            ><AppIcon name="ArrowUpRight" :size="17"
          /></RouterLink>
          <div
            v-for="(module, index) in modules"
            :key="module.id"
            class="module-card"
          >
            <button
              class="module-heading"
              :aria-expanded="openModules.has(module.id)"
              @click="toggle(module.id)"
            >
              <span class="module-number">{{
                String(index + 1).padStart(2, "0")
              }}</span><span
                ><strong>{{ module.title }}</strong
                ><small
                  >{{ module.lessons.length }} bài ·
                  {{
                    module.lessons.filter((path) =>
                      learning.completed.value.has(path),
                    ).length
                  }}
                  hoàn thành</small
                ></span
              ><AppIcon
                name="ChevronDown"
                :size="18"
                :class="{ rotated: openModules.has(module.id) }"
              />
            </button>
            <div v-if="openModules.has(module.id)" class="module-lessons">
              <RouterLink
                v-for="path in module.lessons"
                :key="path"
                :to="readerPath(path)"
                class="lesson-row"
                ><span
                  class="lesson-status"
                  :class="{ done: learning.completed.value.has(path) }"
                  ><AppIcon
                    :name="
                      learning.completed.value.has(path) ? 'Check' : 'Play'
                    "
                    :size="13" /></span
                ><span
                  ><strong>{{ learning.documentMap.get(path)!.title }}</strong
                  ><small
                    >Bài {{ learning.documentMap.get(path)!.lessonNumber }} ·
                    Khoảng
                    {{ learning.documentMap.get(path)!.readingMinutes }} phút
                    đọc</small
                  ></span
                ><AppIcon name="ChevronRight" :size="16" /></RouterLink
              ><RouterLink
                v-if="course.number !== 1"
                :to="readerPath(module.introPath)"
                class="module-intro-link"
                >Hướng dẫn phần & code thực hành
                <AppIcon name="ArrowUpRight" :size="14"
              /></RouterLink>
            </div></div
        ></template>
        <div v-else class="resource-list">
          <RouterLink
            v-for="document in resources"
            :key="document.path"
            :to="readerPath(document.path)"
            class="resource-item"
            ><span class="resource-icon"
              ><AppIcon
                :name="
                  document.path.includes('ANSWERS')
                    ? 'ShieldCheck'
                    : document.path.includes('WORKBOOK')
                      ? 'NotebookPen'
                      : 'BookOpen'
                " /></span
            ><span
              ><strong>{{ document.title }}</strong
              ><small>{{ document.excerpt }}</small></span
            ><AppIcon name="ArrowUpRight" :size="17"
          /></RouterLink>
        </div>
      </section>
      <aside class="course-rail">
        <div class="rail-card">
          <span class="eyebrow">TIẾN ĐỘ CHẶNG {{ course.number }}</span>
          <div class="course-progress-value">
            {{ learning.courseProgress(course).percent }}<span>%</span>
          </div>
          <div class="progress-track">
            <i
              :style="{ width: learning.courseProgress(course).percent + '%' }"
            ></i>
          </div>
          <p>
            {{ learning.courseProgress(course).count }} /
            {{ course.lessonPaths.length }} bài đã tự đánh dấu hoàn thành
          </p>
        </div>
        <div class="rail-card outcome-card">
          <span class="rail-icon"><AppIcon name="Target" :size="21" /></span>
          <h3>Sau chặng này, bạn có thể</h3>
          <p>{{ course.outcome }}</p>
        </div>
        <div class="rail-tip">
          <AppIcon name="Lightbulb" :size="20" />
          <p>
            Chưa hiểu một phần? Cứ quay lại. Tiến độ tốt là khi bạn tự giải
            thích được điều vừa học.
          </p>
        </div>
      </aside>
    </div>
  </div>
  <div v-else class="empty-state">
    <AppIcon name="Compass" :size="38" />
    <h1>Chặng học chưa có trong mục lục</h1>
    <RouterLink to="/" class="primary-button">Về lộ trình</RouterLink>
  </div>
</template>
