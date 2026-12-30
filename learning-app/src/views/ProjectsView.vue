<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useCatalog } from "../context";
import { readerPath, projectPath } from "../services/content";
import AppIcon from "../components/AppIcon.vue";
import StageArt from "../components/StageArt.vue";

type Category =
  | "all"
  | "LLM & RAG"
  | "Agents & Voice"
  | "Computer Vision"
  | "ML & Dữ liệu";

interface ProjectMeta {
  category: Exclude<Category, "all">;
  afterStage: string;
}

interface ProjectStatus {
  running: boolean;
  managed: boolean;
  starting: boolean;
  port: number;
  url: string;
  command: string;
}

const PROJECT_META: Record<string, ProjectMeta> = {
  "01-customer-support-chatbot": { category: "LLM & RAG", afterStage: "Sau Chặng 5" },
  "02-document-rag": { category: "LLM & RAG", afterStage: "Sau Chặng 5" },
  "03-document-extraction": { category: "LLM & RAG", afterStage: "Sau Chặng 5" },
  "04-image-classification-moderation": { category: "Computer Vision", afterStage: "Sau Chặng 4" },
  "05-semantic-search": { category: "LLM & RAG", afterStage: "Sau Chặng 5" },
  "06-recommendation-system": { category: "ML & Dữ liệu", afterStage: "Sau Chặng 3" },
  "07-call-processing": { category: "Agents & Voice", afterStage: "Sau Chặng 5" },
  "08-csv-reporting": { category: "ML & Dữ liệu", afterStage: "Sau Chặng 1–3" },
  "09-prediction-anomaly": { category: "ML & Dữ liệu", afterStage: "Sau Chặng 3" },
  "10-task-agent": { category: "Agents & Voice", afterStage: "Sau Chặng 6" },
  "11-voice-agent": { category: "Agents & Voice", afterStage: "Sau Chặng 6" },
  "12-video-analytics": { category: "Computer Vision", afterStage: "Sau Chặng 4–6" },
  "13-code-reviewer": { category: "Agents & Voice", afterStage: "Sau Chặng 6–7" },
  "14-multi-agent-research": { category: "Agents & Voice", afterStage: "Sau Chặng 6–7" },
  "15-browser-agent": { category: "Agents & Voice", afterStage: "Sau Chặng 6–7" },
};

const CATEGORIES: Category[] = [
  "all",
  "LLM & RAG",
  "Agents & Voice",
  "Computer Vision",
  "ML & Dữ liệu",
];

const catalog = useCatalog();
const selectedCategory = ref<Category>("all");
const statusMap = ref<Record<string, ProjectStatus>>({});
const managerAvailable = ref(false);
const checking = ref(false);
const busyId = ref<string | null>(null);
const stoppingAll = ref(false);
const copiedId = ref<string | null>(null);
const toast = ref("");

let pollTimer: ReturnType<typeof setInterval> | null = null;

const enrichedProjects = computed(() =>
  catalog.projects.map((project, index) => ({
    ...project,
    index,
    meta: PROJECT_META[project.id] ?? {
      category: "LLM & RAG" as const,
      afterStage: "Thực hành tổng hợp",
    },
    command: `cd projects/${project.id} && python3 scripts/dev.py`,
  })),
);

const filteredProjects = computed(() =>
  selectedCategory.value === "all"
    ? enrichedProjects.value
    : enrichedProjects.value.filter(
        (item) => item.meta.category === selectedCategory.value,
      ),
);

const runningCount = computed(
  () => Object.values(statusMap.value).filter((item) => item.running).length,
);

const courseProjects = catalog.documents.filter(
  (document) =>
    document.path.endsWith("/project/README.md") ||
    document.path === "01-python-and-data/07-crud-web-app/README.md",
);

function categoryCount(category: Category) {
  if (category === "all") return enrichedProjects.value.length;
  return enrichedProjects.value.filter((item) => item.meta.category === category)
    .length;
}

async function fetchStatus(silent = false) {
  if (!silent) checking.value = true;
  try {
    const response = await fetch("/_ai-path/projects/status", {
      cache: "no-store",
    });
    if (!response.ok) return;
    const data = await response.json();
    if (data?.available && data?.projects) {
      managerAvailable.value = true;
      statusMap.value = data.projects;
    }
  } catch {
    managerAvailable.value = false;
  } finally {
    if (!silent) checking.value = false;
  }
}

async function startProject(id: string) {
  busyId.value = id;
  toast.value = "";
  try {
    const response = await fetch(`/_ai-path/projects/${encodeURIComponent(id)}/start`, {
      method: "POST",
    });
    const data = await response.json();
    if (!response.ok || !data?.ok) {
      toast.value = data?.error || "Chưa khởi động được repo.";
    } else if (data.alreadyRunning) {
      toast.value = `Repo ${id} đang chạy sẵn rồi.`;
    } else {
      toast.value = `Đang khởi động ${id}… Chờ 3–8 giây để cổng local sáng xanh.`;
    }
    await fetchStatus(true);
  } catch {
    toast.value = "Không gọi được bộ quản lý local. Hãy chạy lệnh trong terminal.";
  } finally {
    busyId.value = null;
  }
}

async function stopProject(id: string) {
  busyId.value = id;
  toast.value = "";
  try {
    const response = await fetch(`/_ai-path/projects/${encodeURIComponent(id)}/stop`, {
      method: "POST",
    });
    const data = await response.json();
    toast.value = data?.stopped
      ? data?.message || `Đã dừng repo ${id}.`
      : data?.message || `Không dừng được repo ${id}.`;
    await fetchStatus(true);
  } catch {
    toast.value = "Không kết nối được bộ quản lý local.";
  } finally {
    busyId.value = null;
  }
}

async function stopAllProjects() {
  stoppingAll.value = true;
  toast.value = "";
  try {
    const response = await fetch("/_ai-path/projects/stop-all", {
      method: "POST",
    });
    const data = await response.json();
    toast.value =
      data?.stoppedCount > 0
        ? `Đã dừng ${data.stoppedCount} repo đang chạy.`
        : "Hiện không có repo nào đang chạy.";
    await fetchStatus(true);
  } catch {
    toast.value = "Không kết nối được bộ quản lý local.";
  } finally {
    stoppingAll.value = false;
  }
}

async function copyCommand(id: string, command: string) {
  try {
    await navigator.clipboard.writeText(command);
    copiedId.value = id;
    setTimeout(() => {
      if (copiedId.value === id) copiedId.value = null;
    }, 1800);
  } catch {
    toast.value = `Lệnh chạy: ${command}`;
  }
}

onMounted(() => {
  fetchStatus();
  pollTimer = setInterval(() => {
    const hasStarting = Object.values(statusMap.value).some(
      (item) => item.starting,
    );
    if (hasStarting || managerAvailable.value) fetchStatus(true);
  }, 6000);
});

onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer);
});
</script>
<template>
  <div class="page projects-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">HỌC ĐỂ TỰ TAY XÂY DỰNG</p>
        <h1>Từ kiến thức đến ứng dụng<span class="heading-dot">.</span></h1>
        <p>
          Chọn một dự án để hiểu mục đích, lần theo luồng, đọc đúng code hoặc
          bật thẳng bản local để trải nghiệm.
        </p>
      </div>
      <div v-if="managerAvailable" class="projects-live-summary">
        <span class="live-counter"
          ><span class="live-dot" :class="{ on: runningCount > 0 }"></span>Đang
          chạy {{ runningCount }} / {{ catalog.projects.length }} repo</span
        >
        <button
          v-if="runningCount > 0"
          type="button"
          class="runtime-btn stop compact-btn"
          :disabled="stoppingAll"
          @click="stopAllProjects()"
        >
          <AppIcon name="Square" :size="13" />{{
            stoppingAll ? "Đang dừng…" : "Dừng tất cả"
          }}
        </button>
        <button
          type="button"
          class="secondary-button compact-btn"
          :disabled="checking"
          @click="fetchStatus()"
        >
          <AppIcon name="RefreshCw" :size="15" />{{
            checking ? "Đang kiểm tra…" : "Làm mới"
          }}
        </button>
      </div>
    </div>

    <p v-if="toast" class="inline-notice" role="status">
      <span>{{ toast }}</span>
      <button
        type="button"
        class="icon-button"
        aria-label="Đóng thông báo"
        @click="toast = ''"
      >
        <AppIcon name="X" :size="16" />
      </button>
    </p>

    <div class="project-section-label">
      <h2>Các repo ứng dụng</h2>
      <div class="project-filter-pills" role="group" aria-label="Lọc theo nhóm dự án">
        <button
          v-for="cat in CATEGORIES"
          :key="cat"
          type="button"
          class="filter-pill"
          :class="{ active: selectedCategory === cat }"
          @click="selectedCategory = cat"
        >
          {{ cat === "all" ? "Tất cả" : cat }}
          <span>{{ categoryCount(cat) }}</span>
        </button>
      </div>
    </div>

    <div class="project-grid">
      <article
        v-for="project in filteredProjects"
        :key="project.id"
        class="project-card"
        :class="'tone-' + project.color"
      >
        <div class="project-visual">
          <span class="stage-chip"
            >PROJECT {{ String(project.index + 1).padStart(2, "0") }}</span
          >
          <StageArt :variant="(project.index % 7) + 1" />
          <span
            class="project-ready"
            :class="{
              'is-running': statusMap[project.id]?.running,
              'is-starting': statusMap[project.id]?.starting,
            }"
          >
            <span class="status-dot"></span>
            {{
              statusMap[project.id]?.running
                ? "Đang chạy"
                : statusMap[project.id]?.starting
                  ? "Đang khởi động…"
                  : "Chưa bật"
            }}
          </span>
        </div>
        <div class="project-body">
          <div class="project-meta-row">
            <span class="project-stage-badge">{{ project.meta.afterStage }}</span>
            <span class="project-cat-badge">{{ project.meta.category }}</span>
          </div>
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
              ><AppIcon name="Workflow" :size="14" />Luồng trực quan</RouterLink
            >
          </div>

          <div class="project-runtime-bar">
            <button
              v-if="
                managerAvailable &&
                (statusMap[project.id]?.running ||
                  statusMap[project.id]?.starting)
              "
              type="button"
              class="runtime-btn stop"
              :disabled="busyId === project.id || stoppingAll"
              @click="stopProject(project.id)"
            >
              <AppIcon name="Square" :size="13" />{{
                busyId === project.id ? "Đang dừng…" : "Dừng server"
              }}
            </button>
            <button
              v-else-if="managerAvailable"
              type="button"
              class="runtime-btn start"
              :disabled="busyId === project.id || stoppingAll"
              @click="startProject(project.id)"
            >
              <AppIcon name="Play" :size="14" />{{
                busyId === project.id ? "Đang bật…" : "Bật server"
              }}
            </button>

            <button
              type="button"
              class="runtime-btn copy"
              :title="project.command"
              @click="copyCommand(project.id, project.command)"
            >
              <AppIcon
                :name="copiedId === project.id ? 'Check' : 'Terminal'"
                :size="14"
              />{{ copiedId === project.id ? "Đã copy lệnh" : "Copy lệnh" }}
            </button>
          </div>

          <a
            class="project-demo"
            :class="{ live: statusMap[project.id]?.running }"
            :href="project.demoUrl"
            target="_blank"
            rel="noopener noreferrer"
            ><AppIcon name="ExternalLink" :size="15" />Mở giao diện local<span
              >{{
                statusMap[project.id]?.running
                  ? `Sẵn sàng tại :${statusMap[project.id]?.port}`
                  : "Bấm Bật server ở trên trước"
              }}</span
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

<style scoped>
.projects-live-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.live-counter {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 13px;
  border-radius: 999px;
  background: #fff;
  border: 1px solid var(--line);
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}
.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: #94a3b8;
}
.live-dot.on {
  background: #16a34a;
  box-shadow: 0 0 0 4px rgba(22, 163, 74, 0.16);
}
.compact-btn {
  padding: 7px 13px;
  font-size: 13px;
}
.project-filter-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.filter-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: #fff;
  color: var(--muted);
  font-size: 13px;
  font-weight: 500;
  transition: all 0.15s ease;
}
.filter-pill span {
  font-size: 11.5px;
  padding: 1px 6px;
  border-radius: 999px;
  background: #f1f5f9;
  color: #64748b;
}
.filter-pill:hover {
  border-color: #c5d4ee;
  color: var(--text);
}
.filter-pill.active {
  background: #2554c7;
  border-color: #2554c7;
  color: #fff;
}
.filter-pill.active span {
  background: rgba(255, 255, 255, 0.22);
  color: #fff;
}
.project-meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}
.project-stage-badge {
  font-size: 11.5px;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--tint, #eef4ff);
  color: var(--accent, #3568e8);
}
.project-cat-badge {
  font-size: 11.5px;
  font-weight: 500;
  padding: 3px 9px;
  border-radius: 999px;
  background: #f3f5fa;
  color: var(--muted);
}
.project-ready.is-running {
  background: #ecfdf5;
  color: #047857;
  border-color: #a7f3d0;
}
.project-ready.is-running .status-dot {
  background: #10b981;
}
.project-ready.is-starting {
  background: #fffbeb;
  color: #b45309;
  border-color: #fde68a;
}
.project-ready.is-starting .status-dot {
  background: #f59e0b;
}
.project-runtime-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}
.runtime-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 11px;
  border-radius: 10px;
  font-size: 12.5px;
  font-weight: 600;
  border: 1px solid var(--line);
  background: #fff;
  color: var(--text);
}
.runtime-btn.start {
  background: #ecfdf5;
  color: #047857;
  border-color: #a7f3d0;
}
.runtime-btn.start:hover:not(:disabled) {
  background: #d1fae5;
}
.runtime-btn.stop {
  background: #fef2f2;
  color: #b91c1c;
  border-color: #fecaca;
}
.runtime-btn.stop:hover:not(:disabled) {
  background: #fee2e2;
}
.runtime-btn.copy:hover {
  background: #f5f8ff;
  border-color: #c5d4ee;
}
.runtime-external-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
  background: #ecfdf5;
  color: #047857;
  border: 1px solid #a7f3d0;
}
.project-demo.live {
  border-color: #86efac;
  background: #f0fdf4;
  color: #166534;
}
</style>
