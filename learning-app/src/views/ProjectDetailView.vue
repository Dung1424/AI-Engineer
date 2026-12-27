<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useCatalog } from "../context";
import { readerPath, projectPath } from "../services/content";
import { guideFor } from "../services/project-guides";
import AppIcon from "../components/AppIcon.vue";
import ProjectDiagram from "../components/ProjectDiagram.vue";
import { diagramsFor } from "../services/project-diagrams";
import { blueprintFor } from "../services/project-blueprints";
import ProjectPlan from "../components/ProjectPlan.vue";
import ProjectBlueprint from "../components/ProjectBlueprint.vue";
import LiveFlowCanvas, {
  type LiveFlowItem,
} from "../components/LiveFlowCanvas.vue";
import CommandBlock from "../components/CommandBlock.vue";
import CopyValue from "../components/CopyValue.vue";

const catalog = useCatalog(),
  route = useRoute(),
  router = useRouter();
const project = computed(() =>
  catalog.projects.find((item) => item.id === route.params.projectId),
);
const guide = computed(() =>
  project.value ? guideFor(project.value.id) : undefined,
);
const relatedProject = computed(() =>
  catalog.projects.find(
    (item) => item.id === guide.value?.intent.comparison.projectId,
  ),
);
const diagrams = computed(() =>
  project.value ? diagramsFor(project.value.id) : undefined,
);
const projectIndex = computed(() =>
  catalog.projects.findIndex((item) => item.id === project.value?.id),
);
const blueprint = computed(() =>
  project.value ? blueprintFor(project.value.id) : undefined,
);
const sections = computed(() => [
  { id: "overview", label: "Mục đích dự án", icon: "Target" },
  { id: "flow", label: "Luồng hoạt động", icon: "Workflow" },
  { id: "code", label: "Kiến trúc & code", icon: "Code2" },
  blueprint.value
    ? { id: "plan", label: "Kế hoạch triển khai", icon: "Map" }
    : { id: "data", label: "Dữ liệu & AI", icon: "BrainCircuit" },
  {
    id: "practice",
    label: guide.value?.runGuide ? "Chạy dự án" : "Chạy thử & tự kiểm",
    icon: "Play",
  },
]);
const section = computed(() => {
  const requested =
    blueprint.value && route.query.section === "data"
      ? "plan"
      : route.query.section;
  return sections.value.some((item) => item.id === requested)
    ? String(requested)
    : "overview";
});
watch(
  [() => route.query.section, blueprint],
  ([requested, value]) => {
    if (requested === "data" && value)
      void router.replace({ query: { ...route.query, section: "plan" } });
  },
  { immediate: true },
);
const flowIndex = ref(0),
  stepIndex = ref(0),
  layerIndex = ref(0);
const highlightedTarget = ref("");
let highlightTimer: ReturnType<typeof setTimeout> | null = null;
const flow = computed(() => guide.value?.flows[flowIndex.value]);
const flowChapters = computed(
  () =>
    guide.value?.flowStory?.chapters.map((chapter) => ({
      ...chapter,
      flow: guide.value!.flows[chapter.flowIndex]!,
      diagram: diagrams.value?.flows[chapter.flowIndex],
    })) ?? [],
);
const liveFlowItems = computed<LiveFlowItem[]>(() => {
  if (flowChapters.value.length) {
    return flowChapters.value.map((ch) => ({
      flowIndex: ch.flowIndex,
      title: ch.title,
      subtitle: ch.introduction,
      flow: ch.flow,
    }));
  }
  return (guide.value?.flows ?? []).map((item, idx) => ({
    flowIndex: idx,
    title: item.title,
    subtitle: item.summary,
    flow: item,
  }));
});
const narrativeFlow = computed(() =>
  Boolean(flow.value?.steps.every((item) => item.narrative?.length)),
);
const step = computed(() => flow.value?.steps[stepIndex.value]);
const layer = computed(() => guide.value?.layers[layerIndex.value]);
const sourceFiles = computed(
  () =>
    new Set(
      guide.value?.layers.flatMap((item) =>
        item.files.map((file) => file.path),
      ) ?? [],
    ).size,
);
const resources = computed(() => {
  if (!project.value) return [];
  const root = `projects/${project.value.id}/`;
  const labels: Record<string, string> = {
    "README.md": "Cài đặt & khởi động",
    "docs/LEARNING_GUIDE.md": "Học repo từ đầu",
    "docs/ARCHITECTURE.md": "Kiến trúc chi tiết",
    "docs/CODE_WALKTHROUGH.md": "Đọc code theo luồng",
    "docs/READING_GUIDE.md": "Hướng dẫn đọc code",
    "docs/MODEL_SETUP.md": "Chuẩn bị model",
    "docs/OCR_SETUP.md": "Chuẩn bị OCR",
    "docs/EVALUATION.md": "Đánh giá & giới hạn",
    "docs/API.md": "Hợp đồng API",
    "docs/IMPLEMENTATION_PLAN.md": "Kế hoạch triển khai mới nhất",
    "docs/IMPLEMENTATION_REPORT.md": "Báo cáo triển khai hiện tại",
    "docs/M0_REPORT.md": "Báo cáo môi trường & cổng khả thi M0",
    "docs/M1_REPORT.md": "Báo cáo tách điều phối & client M1",
    "docs/M2_REPORT.md": "Báo cáo tài khoản, phiên & quyền M2",
    "docs/BENCHMARK.md": "Chạy benchmark Cloudflare M0",
    "docs/INTENT_WORKFLOW.md": "Thử workflow ý định một lần gọi model",
  };
  return Object.entries(labels)
    .filter(([path]) =>
      catalog.documents.some((document) => document.path === root + path),
    )
    .map(([path, label]) => ({ path: root + path, label }));
});
function selectSection(id: string) {
  void router.replace({ query: id === "overview" ? {} : { section: id } });
}
function selectFlow(index: number) {
  flowIndex.value = index;
  stepIndex.value = 0;
}
function selectLiveStep(payload: { flowIndex: number; stepIndex: number }) {
  flowIndex.value = payload.flowIndex;
  stepIndex.value = payload.stepIndex;
}
function spotlightElement(id: string) {
  highlightedTarget.value = id;
  if (highlightTimer) clearTimeout(highlightTimer);
  highlightTimer = setTimeout(() => {
    if (highlightedTarget.value === id) highlightedTarget.value = "";
  }, 2400);
  if (typeof document !== "undefined") {
    const el = document.getElementById(id);
    if (!el) return;
    const pane = el.closest(".flow-workbench-right") as HTMLElement | null;
    if (pane && pane.scrollHeight > pane.clientHeight + 4) {
      const paneRect = pane.getBoundingClientRect();
      const elRect = el.getBoundingClientRect();
      const targetTop = pane.scrollTop + (elRect.top - paneRect.top) - 20;
      if (typeof pane.scrollTo === "function") {
        pane.scrollTo({ top: Math.max(0, targetTop), behavior: "smooth" });
        return;
      }
    }
    if (typeof el.scrollIntoView === "function") {
      el.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }
}
function jumpToFlow(targetFlowIndex: number) {
  selectFlow(targetFlowIndex);
  const run = () => spotlightElement(`flow-chapter-${targetFlowIndex}`);
  if (typeof requestAnimationFrame === "function") requestAnimationFrame(run);
  else run();
}
function jumpToStep(payload: { flowIndex: number; stepIndex: number }) {
  selectLiveStep(payload);
  const run = () =>
    spotlightElement(`flow-step-${payload.flowIndex}-${payload.stepIndex}`);
  if (typeof requestAnimationFrame === "function") requestAnimationFrame(run);
  else run();
}
onBeforeUnmount(() => {
  if (highlightTimer) clearTimeout(highlightTimer);
});
function relative(path: string) {
  return path.replace(`projects/${project.value?.id}/`, "");
}
watch(
  () => project.value?.id,
  () => {
    flowIndex.value = 0;
    stepIndex.value = 0;
    layerIndex.value = 0;
  },
  { immediate: true },
);
watch(
  project,
  (value) => {
    if (value) document.title = `${value.title} · AI Path`;
  },
  { immediate: true },
);
</script>

<template>
  <div
    v-if="project && guide"
    class="project-explorer"
    :class="'tone-' + project.color"
  >
    <div class="explorer-breadcrumb">
      <RouterLink to="/projects"
        ><AppIcon name="ArrowLeft" :size="15" />Các dự án</RouterLink
      ><span>/</span><span>Repo {{ project.id.slice(0, 2) }}</span>
    </div>
    <header class="explorer-hero">
      <div class="explorer-hero-copy">
        <div class="explorer-kicker">
          <span class="explorer-project-icon"
            ><AppIcon :name="project.icon" :size="21" /></span
          >KHÁM PHÁ DỰ ÁN · REPO {{ project.id.slice(0, 2) }}
        </div>
        <h1>{{ project.title }}</h1>
        <p>{{ guide.purpose }}</p>
        <div class="course-tags">
          <span v-for="tag in project.tags" :key="tag">{{ tag }}</span>
        </div>
      </div>
      <div class="explorer-hero-aside">
        <span class="explorer-local-label"><i></i>Dự án chạy trên máy</span
        ><a
          class="primary-button"
          :href="project.demoUrl"
          target="_blank"
          rel="noopener noreferrer"
          ><AppIcon name="ExternalLink" :size="16" />Mở ứng dụng local</a
        ><small
          >Cần khởi động repo trước.<br />Trang này giải thích luồng, không gọi
          model.</small
        >
      </div>
    </header>
    <nav class="explorer-sections" aria-label="Các phần khám phá dự án">
      <button
        v-for="item in sections"
        :key="item.id"
        :aria-pressed="section === item.id"
        :class="{ active: section === item.id }"
        @click="selectSection(item.id)"
      >
        <AppIcon :name="item.icon" :size="16" />{{ item.label }}
      </button>
    </nav>

    <section
      v-if="section === 'overview'"
      class="explorer-content"
      aria-label="Mục đích dự án"
    >
      <article
        v-if="guide.purposeStory"
        class="explorer-purpose purpose-story"
        aria-labelledby="purpose-heading"
      >
        <h2 id="purpose-heading">{{ guide.purposeStory.title }}</h2>
        <p class="purpose-story-intro">{{ guide.purposeStory.introduction }}</p>
        <section v-for="part in guide.purposeStory.sections" :key="part.title">
          <h3>{{ part.title }}</h3>
          <p v-for="paragraph in part.paragraphs" :key="paragraph">
            {{ paragraph }}
          </p>
        </section>
        <aside
          v-if="project.id === '02-document-rag' && relatedProject"
          class="purpose-comparison"
        >
          <p>{{ guide.intent.comparison.difference }}</p>
          <RouterLink :to="projectPath(relatedProject.id)"
            >Xem {{ relatedProject.title
            }}<AppIcon name="ArrowUpRight" :size="15"
          /></RouterLink>
        </aside>
      </article>
      <template v-else>
        <section class="explorer-purpose" aria-labelledby="purpose-heading">
          <span class="explorer-label">BẮT ĐẦU TỪ NHU CẦU THỰC TẾ</span>
          <h2 id="purpose-heading">Vì sao cần dự án này?</h2>
          <p class="purpose-audience">
            <strong>Ai sử dụng?</strong> {{ guide.audience }}
          </p>
          <p class="purpose-problem">{{ guide.intent.problem }}</p>
          <div class="purpose-change">
            <article>
              <h3>Nếu làm thủ công</h3>
              <p>{{ guide.intent.manual }}</p>
            </article>
            <article>
              <h3>Ứng dụng giúp bạn làm gì?</h3>
              <p>{{ guide.intent.assisted }}</p>
            </article>
          </div>
          <div class="purpose-deliverable">
            <AppIcon name="CheckCircle2" :size="20" />
            <p><strong>Sản phẩm bạn xây được</strong>{{ guide.outcome }}</p>
          </div>
        </section>
        <section class="explorer-scenario">
          <div class="explorer-section-title">
            <span class="explorer-number">01</span>
            <div>
              <span class="explorer-label"
                >THỬ ĐẶT MÌNH VÀO VỊ TRÍ NGƯỜI DÙNG</span
              >
              <h2>{{ guide.scenario.title }}</h2>
            </div>
          </div>
          <div class="scenario-journey">
            <article>
              <span class="scenario-marker"
                ><AppIcon name="Upload" :size="17"
              /></span>
              <h3>Đưa gì vào?</h3>
              <p>{{ guide.scenario.input }}</p>
            </article>
            <article>
              <span class="scenario-marker"
                ><AppIcon name="Play" :size="17"
              /></span>
              <h3>Người dùng làm gì?</h3>
              <p>{{ guide.scenario.action }}</p>
            </article>
            <article>
              <span class="scenario-marker"
                ><AppIcon name="CheckCircle2" :size="17"
              /></span>
              <h3>Nhận lại điều gì?</h3>
              <p>{{ guide.scenario.output }}</p>
            </article>
          </div>
          <div class="explorer-verification">
            <AppIcon name="Search" :size="18" />
            <p>
              <strong>Cách tự kiểm kết quả</strong>{{ guide.scenario.verify }}
            </p>
          </div>
        </section>
        <section class="purpose-learning" aria-labelledby="learning-heading">
          <div class="explorer-section-title">
            <span class="explorer-number">02</span>
            <div>
              <span class="explorer-label">TỪ NHU CẦU ĐẾN KIẾN THỨC</span>
              <h2 id="learning-heading">AI làm phần nào, bạn học được gì?</h2>
            </div>
          </div>
          <div class="explorer-intro-grid">
            <article>
              <h3>Vai trò của AI trong bản hiện tại</h3>
              <p>{{ guide.intent.aiRole }}</p>
            </article>
            <article>
              <h3>Sau repo này, bạn hiểu và tự làm được gì?</h3>
              <p>{{ guide.intent.learningGoal }}</p>
            </article>
          </div>
          <aside v-if="relatedProject" class="purpose-comparison">
            <span class="explorer-label">PHÂN BIỆT HAI BÀI TOÁN</span>
            <h3>Khác gì với repo {{ relatedProject.id.slice(0, 2) }}?</h3>
            <p>{{ guide.intent.comparison.difference }}</p>
            <RouterLink :to="projectPath(relatedProject.id)">
              Xem {{ relatedProject.title
              }}<AppIcon name="ArrowUpRight" :size="15" />
            </RouterLink>
          </aside>
        </section>
        <details :key="project.id" class="purpose-terms">
          <summary>
            Giải nghĩa {{ guide.concepts.length }} thuật ngữ sẽ gặp trong code
          </summary>
          <div class="explorer-concepts">
            <article v-for="item in guide.concepts" :key="item.term">
              <h3>{{ item.term }}</h3>
              <p>{{ item.meaning }}</p>
              <small>{{ item.example }}</small>
            </article>
          </div>
        </details>
      </template>
      <button class="explorer-start" @click="selectSection('flow')">
        <span
          ><AppIcon name="Workflow" :size="23" /><span
            ><strong>Xem sơ đồ mô phỏng &amp; luồng hoạt động</strong
            ><small
              >Tương tác trực tiếp trên sơ đồ luồng động để lần theo từng bước
              xử lý</small
            ></span
          ></span
        ><AppIcon name="ArrowRight" :size="21" />
      </button>
    </section>

    <section
      v-else-if="section === 'flow' && guide.flowStory"
      class="explorer-content flow-workbench-shell"
      aria-label="Luồng hoạt động"
    >
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label">MÔ PHỎNG SONG SONG VỚI GIẢI THÍCH</span>
          <h2>{{ guide.flowStory.title }}</h2>
        </div>
        <span class="explorer-hint">
          Bấm mô phỏng hoặc danh sách bước bên trái để nhảy tới đúng phần chữ bên phải
        </span>
      </div>

      <div class="flow-workbench">
        <div class="flow-workbench-left">
          <LiveFlowCanvas
            v-if="liveFlowItems.length"
            :project-id="project.id"
            :items="liveFlowItems"
            :active-flow-index="flowIndex"
            :active-step-index="stepIndex"
            @select-flow="selectFlow"
            @select-step="selectLiveStep"
            @jump-to-flow="jumpToFlow"
            @jump-to-step="jumpToStep"
          />
        </div>

        <article
          class="flow-story flow-story-continuous flow-workbench-right"
          aria-label="Bài giải thích luồng hoạt động"
        >
          <p class="flow-story-lead">{{ guide.flowStory.introduction }}</p>
          <p v-if="guide.flowStory.background" class="flow-story-bg">
            {{ guide.flowStory.background }}
          </p>
          <section
            v-for="(chapter, chIdx) in flowChapters"
            :id="'flow-chapter-' + chapter.flowIndex"
            :key="chapter.flowIndex"
            class="flow-chapter"
            :class="{
              'is-active-chapter': chapter.flowIndex === flowIndex,
              'is-spotlight':
                highlightedTarget === 'flow-chapter-' + chapter.flowIndex,
            }"
          >
            <div class="flow-chapter-head">
              <span class="flow-chapter-pill">
                LUỒNG {{ String(chIdx + 1).padStart(2, "0") }}
              </span>
              <button
                type="button"
                class="flow-sync-btn"
                @click="selectFlow(chapter.flowIndex)"
              >
                <AppIcon name="Sparkles" :size="12" />
                {{
                  chapter.flowIndex === flowIndex
                    ? "Đang chiếu bên trái"
                    : "Chiếu luồng này ←"
                }}
              </button>
            </div>
            <h3>{{ chapter.title }}</h3>
            <p class="flow-chapter-intro">{{ chapter.introduction }}</p>
            <p v-if="chapter.flow.example" class="flow-story-opening">
              {{ chapter.flow.example }}
            </p>
            <ProjectDiagram
              v-if="chapter.diagram && !chapter.diagram.stages?.length"
              :definition="chapter.diagram"
            />
            <section
              v-for="(item, index) in chapter.flow.steps"
              :id="'flow-step-' + chapter.flowIndex + '-' + index"
              :key="item.title"
              class="flow-story-section flow-step-card"
              :class="{
                'is-active-step':
                  chapter.flowIndex === flowIndex && index === stepIndex,
                'is-spotlight':
                  highlightedTarget ===
                  'flow-step-' + chapter.flowIndex + '-' + index,
              }"
            >
              <div class="flow-step-card-top">
                <span class="flow-step-badge">
                  {{ String(index + 1).padStart(2, "0") }}
                </span>
                <span class="flow-step-actor">
                  {{ item.technicalActor || item.actor }}
                </span>
                <button
                  type="button"
                  class="flow-sync-mini"
                  @click="
                    selectLiveStep({
                      flowIndex: chapter.flowIndex,
                      stepIndex: index,
                    })
                  "
                >
                  Chiếu ←
                </button>
              </div>
              <h4>{{ item.title }}</h4>
              <p v-for="paragraph in item.narrative" :key="paragraph">
                {{ paragraph }}
              </p>
              <template
                v-for="stage in chapter.diagram?.stages"
                :key="stage.diagram.title"
              >
                <ProjectDiagram
                  v-if="stage.afterStep === index"
                  :definition="stage.diagram"
                />
              </template>
              <details class="flow-story-code">
                <summary>Đọc code phụ trách phần này</summary>
                <p>{{ item.technicalActor || item.actor }}</p>
                <RouterLink class="explorer-source" :to="readerPath(item.file)">
                  <AppIcon name="FileCode2" :size="17" /><code>{{
                    relative(item.file)
                  }}</code
                  ><AppIcon name="ArrowUpRight" :size="17" />
                </RouterLink>
              </details>
            </section>
          </section>
        </article>
      </div>
    </section>

    <section
      v-else-if="section === 'flow' && flow && step"
      class="explorer-content"
      aria-label="Luồng hoạt động"
    >
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label">TỪ THAO TÁC ĐẾN KẾT QUẢ</span>
          <h2>
            {{ narrativeFlow ? flow.title : "Một yêu cầu thật đi qua đâu?" }}
          </h2>
        </div>
        <span class="explorer-hint">{{
          narrativeFlow
            ? "Theo dõi câu chuyện từ đầu đến cuối"
            : "Bấm một bước để xem bên trong"
        }}</span>
      </div>
      <LiveFlowCanvas
        v-if="liveFlowItems.length"
        :project-id="project.id"
        :items="liveFlowItems"
        :active-flow-index="flowIndex"
        :active-step-index="stepIndex"
        @select-flow="selectFlow"
        @select-step="selectLiveStep"
        @jump-to-flow="jumpToFlow"
        @jump-to-step="jumpToStep"
      />
      <div class="explorer-flow-switch" aria-label="Chọn luồng">
        <button
          v-for="(item, index) in guide.flows"
          :key="item.title"
          :aria-pressed="index === flowIndex"
          :class="{ active: index === flowIndex }"
          @click="selectFlow(index)"
        >
          <span>{{ String(index + 1).padStart(2, "0") }}</span>{{ item.title }}
        </button>
      </div>
      <article
        v-if="narrativeFlow"
        :key="flow.title"
        class="flow-story"
        aria-label="Bài giải thích luồng hoạt động"
      >
        <p class="flow-story-lead">{{ flow.summary }}</p>
        <p v-if="flow.example" class="flow-story-opening">{{ flow.example }}</p>
        <ProjectDiagram
          v-if="
            diagrams?.flows[flowIndex] &&
            !diagrams.flows[flowIndex]!.stages?.length
          "
          :definition="diagrams.flows[flowIndex]!"
        />
        <section
          v-for="(item, stepIndex) in flow.steps"
          :key="item.title"
          class="flow-story-section"
        >
          <h3>{{ item.title }}</h3>
          <p v-for="(paragraph, index) in item.narrative" :key="index">
            {{ paragraph }}
          </p>
          <template
            v-for="stage in diagrams?.flows[flowIndex]?.stages"
            :key="stage.diagram.title"
          >
            <ProjectDiagram
              v-if="stage.afterStep === stepIndex"
              :definition="stage.diagram"
            />
          </template>
          <details class="flow-story-code">
            <summary>Đọc code phụ trách phần này</summary>
            <p>{{ item.technicalActor || item.actor }}</p>
            <RouterLink class="explorer-source" :to="readerPath(item.file)">
              <AppIcon name="FileCode2" :size="17" /><span
                ><code>{{ relative(item.file) }}</code></span
              ><AppIcon name="ArrowUpRight" :size="17" />
            </RouterLink>
          </details>
        </section>
      </article>
      <template v-else>
        <p v-if="!diagrams?.flows[flowIndex]" class="explorer-flow-summary">
          {{ flow.summary }}
        </p>
        <ProjectDiagram
          v-if="diagrams?.flows[flowIndex]"
          :definition="diagrams.flows[flowIndex]!"
        />
        <div class="explorer-flow-layout">
          <ol class="explorer-steps" aria-label="Các bước xử lý">
            <li v-for="(item, index) in flow.steps" :key="item.title">
              <button
                :aria-pressed="stepIndex === index"
                :class="{ active: stepIndex === index }"
                @click="stepIndex = index"
              >
                <span class="step-dot">{{ index + 1 }}</span><span
                  ><strong>{{ item.title }}</strong
                  ><small>{{ item.actor }}</small></span
                ><AppIcon name="ChevronRight" :size="15" />
              </button>
            </li>
          </ol>
          <article class="explorer-step-detail" aria-live="polite">
            <div class="explorer-step-top">
              <span class="explorer-label"
                >BƯỚC {{ stepIndex + 1 }} / {{ flow.steps.length }}</span
              ><span>{{ step.actor }}</span>
            </div>
            <h3>{{ step.title }}</h3>
            <div class="explorer-input-output">
              <div>
                <span class="explorer-label">ĐẦU VÀO</span>
                <p>{{ step.input }}</p>
              </div>
              <AppIcon name="ArrowRight" :size="19" />
              <div>
                <span class="explorer-label">ĐẦU RA</span>
                <p>{{ step.output }}</p>
              </div>
            </div>
            <div class="explorer-step-action">
              <h4>Code thực hiện việc gì?</h4>
              <p>{{ step.action }}</p>
            </div>
            <div class="explorer-step-why">
              <AppIcon name="Lightbulb" :size="19" />
              <div>
                <h4>Vì sao cần bước này?</h4>
                <p>{{ step.why }}</p>
              </div>
            </div>
            <div v-if="step.branch" class="explorer-branch">
              <AppIcon name="Workflow" :size="18" />
              <div>
                <h4>Nhánh lỗi hoặc điều kiện rẽ</h4>
                <p>{{ step.branch }}</p>
              </div>
            </div>
            <RouterLink class="explorer-source" :to="readerPath(step.file)"
              ><AppIcon name="FileCode2" :size="17" /><span
                ><small>MỞ CODE CỦA BƯỚC NÀY</small
                ><code>{{ relative(step.file) }}</code></span
              ><AppIcon name="ArrowUpRight" :size="17"
            /></RouterLink>
            <div class="explorer-step-controls">
              <button :disabled="stepIndex === 0" @click="stepIndex--">
                <AppIcon name="ArrowLeft" :size="15" />Bước trước</button
              ><span>{{ stepIndex + 1 }} / {{ flow.steps.length }}</span
              ><button
                :disabled="stepIndex === flow.steps.length - 1"
                @click="stepIndex++"
              >
                Bước tiếp<AppIcon name="ArrowRight" :size="15" />
              </button>
            </div>
          </article>
        </div>
      </template>
    </section>

    <ProjectBlueprint
      v-else-if="section === 'code' && blueprint"
      :blueprint="blueprint"
    />

    <section
      v-else-if="section === 'code' && layer"
      class="explorer-content"
      aria-label="Kiến trúc và code"
    >
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label">HIỂU TRÁCH NHIỆM TRƯỚC KHI MỞ FILE</span>
          <h2>Các lớp phối hợp thế nào?</h2>
        </div>
        <span class="explorer-hint">{{ sourceFiles }} file bắt đầu đọc</span>
      </div>
      <p class="explorer-flow-summary">
        Giao diện gửi yêu cầu tới API. Lớp điều phối kết nối xử lý nghiệp vụ,
        model và lưu trữ. Chọn một lớp bên dưới để xem vai trò và các file tương
        ứng.
      </p>
      <ProjectDiagram v-if="diagrams" :definition="diagrams.architecture" />
      <div class="explorer-architecture">
        <div class="explorer-layer-map" aria-label="Các lớp của dự án">
          <button
            v-for="(item, index) in guide.layers"
            :key="item.name"
            :class="{
              active: layerIndex === index,
              'layer-branch': index >= 3,
            }"
            :aria-pressed="layerIndex === index"
            @click="layerIndex = index"
          >
            <span>{{ String(index + 1).padStart(2, "0") }}</span><strong>{{
              item.name
            }}</strong
            ><AppIcon
              :name="
                index === 4
                  ? 'Files'
                  : index === 3
                    ? 'BrainCircuit'
                    : index === 0
                      ? 'LayoutDashboard'
                      : index === 1
                        ? 'ArrowRight'
                        : 'Workflow'
              "
              :size="19"
            />
          </button>
          <p>
            Điều phối gọi xử lý và lưu trữ theo use case; model không tự ghi dữ
            liệu nghiệp vụ.
          </p>
        </div>
        <article class="explorer-layer-detail">
          <span class="explorer-label">TRÁCH NHIỆM CỦA LỚP</span>
          <h3>{{ layer.name }}</h3>
          <p>{{ layer.role }}</p>
          <div class="explorer-code-files">
            <article v-for="file in layer.files" :key="file.path">
              <RouterLink :to="readerPath(file.path)"
                ><AppIcon name="FileCode2" :size="17" /><code>{{
                  relative(file.path)
                }}</code
                ><AppIcon name="ArrowUpRight" :size="16"
              /></RouterLink>
              <p><strong>Khi đọc, tìm:</strong> {{ file.lookFor }}</p>
            </article>
          </div>
          <p class="explorer-code-tip">
            Đọc theo thứ tự lớp ở bên trái, rồi đối chiếu lại từng bước trong
            mục Luồng hoạt động.
          </p>
        </article>
      </div>
      <div class="explorer-resources">
        <h3>Tài liệu để đi sâu hơn</h3>
        <div>
          <RouterLink
            v-for="item in resources"
            :key="item.path"
            :to="readerPath(item.path)"
            ><AppIcon name="BookOpen" :size="16" />{{ item.label
            }}<AppIcon name="ArrowUpRight" :size="14"
          /></RouterLink>
        </div>
      </div>
    </section>

    <ProjectPlan
      v-else-if="section === 'plan' && blueprint"
      :blueprint="blueprint"
    />

    <section
      v-else-if="section === 'data'"
      class="explorer-content"
      aria-label="Dữ liệu và AI"
    >
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label">PHÂN BIỆT MODEL VỚI LOGIC ỨNG DỤNG</span>
          <h2>AI làm phần nào của dự án?</h2>
        </div>
      </div>
      <p class="explorer-ai-role">{{ guide.ai.role }}</p>
      <div class="explorer-ai-grid">
        <article>
          <span class="explorer-label">HUẤN LUYỆN / CHUẨN BỊ</span>
          <p>{{ guide.ai.training }}</p>
        </article>
        <article>
          <span class="explorer-label">KHI NHẬN YÊU CẦU</span>
          <p>{{ guide.ai.inference }}</p>
        </article>
      </div>
      <div class="explorer-model-status">
        <AppIcon name="Info" :size="20" />
        <div>
          <h3>Chế độ và phạm vi hiện có</h3>
          <p>{{ guide.ai.available }}</p>
        </div>
      </div>
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label"
            >TRẠNG THÁI KHÔNG CHỈ NẰM Ở FRONTEND</span
          >
          <h2>Dữ liệu được giữ ở đâu?</h2>
        </div>
      </div>
      <div class="explorer-storage">
        <table>
          <thead>
            <tr>
              <th>Nơi lưu</th>
              <th>Chứa điều gì?</th>
              <th>Khi nào thay đổi?</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in guide.storage" :key="item.name">
              <th>{{ item.name }}</th>
              <td>{{ item.content }}</td>
              <td>{{ item.lifecycle }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="explorer-limits">
        <h3>Hiểu đúng giới hạn</h3>
        <ul>
          <li v-for="item in guide.ai.limits" :key="item">{{ item }}</li>
        </ul>
      </div>
    </section>

    <section
      v-else-if="section === 'practice' && guide.runGuide"
      class="explorer-content project-run"
      aria-label="Chạy dự án"
    >
      <div class="explorer-section-heading"><h2>Chạy dự án</h2></div>
      <p class="run-intro">{{ guide.runGuide.introduction }}</p>
      <section class="run-command">
        <h3>Khởi động backend và frontend</h3>
        <p>Mở Terminal và chạy:</p>
        <CommandBlock
          :command="guide.runGuide.command"
          label="Khởi động backend và frontend"
        />
        <p>Giữ Terminal này mở trong lúc sử dụng ứng dụng.</p>
      </section>
      <section
        v-if="guide.runGuide.portReset"
        class="run-command run-port-reset"
      >
        <h3>Khi báo cổng đã được sử dụng</h3>
        <p>
          Chạy lệnh sau để dừng các tiến trình đang giữ hai cổng này. Ứng dụng
          đang dùng các cổng đó sẽ mất kết nối cho tới khi được khởi động lại.
        </p>
        <CommandBlock
          :command="guide.runGuide.portReset.stopCommand"
          label="Dừng tiến trình ở các cổng của dự án"
        />
        <p>Kiểm tra lại hai cổng:</p>
        <CommandBlock
          :command="guide.runGuide.portReset.checkCommand"
          label="Kiểm tra hai cổng"
        />
        <p>
          Khi không còn dòng tiến trình nào được liệt kê, hai cổng đã trống. Nếu
          vẫn còn dòng LISTEN, đợi vài giây rồi kiểm tra lại. Sau đó khởi động
          cả backend và frontend:
        </p>
        <CommandBlock
          :command="guide.runGuide.command"
          label="Khởi động lại sau khi giải phóng cổng"
        />
      </section>
      <section class="run-links">
        <h3>Địa chỉ truy cập</h3>
        <ul>
          <li v-for="link in guide.runGuide.links" :key="link.url">
            <a :href="link.url" target="_blank" rel="noopener noreferrer"
              >{{ link.label }} — {{ link.url }}</a
            >
          </li>
        </ul>
      </section>
      <section v-if="guide.runGuide.accounts" class="run-accounts">
        <h3>Tài khoản kiểm thử đã tạo</h3>
        <p>{{ guide.runGuide.accounts.description }}</p>
        <div class="run-account-table">
          <table>
            <thead>
              <tr>
                <th scope="col">Vai trò</th>
                <th scope="col">Email</th>
                <th scope="col">Mật khẩu</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="account in guide.runGuide.accounts.entries"
                :key="account.email"
              >
                <th scope="row">{{ account.role }}</th>
                <td>
                  <CopyValue
                    :value="account.email"
                    :label="`email ${account.role}`"
                  />
                </td>
                <td>
                  <CopyValue
                    :value="account.password"
                    :label="`mật khẩu ${account.role}`"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="run-stop">
        <h3>Dừng hoặc chạy lại</h3>
        <p>
          Nhấn <kbd>Ctrl</kbd> + <kbd>C</kbd> trong Terminal đang chạy để dừng
          cả hai server do script tạo. Để chạy lại, dùng lại lệnh khởi động ở
          trên.
        </p>
      </section>
      <details class="run-separate">
        <summary>Chạy backend và frontend ở hai Terminal riêng</summary>
        <p>
          Dùng cách này thay cho lệnh chạy chung khi bạn muốn xem log từng phần
          riêng biệt.
        </p>
        <section
          v-for="terminal in guide.runGuide.terminals"
          :key="terminal.title"
          class="run-command"
        >
          <h3>{{ terminal.title }}</h3>
          <CommandBlock :command="terminal.command" :label="terminal.title" />
        </section>
        <p>Nhấn Ctrl+C ở từng Terminal để dừng.</p>
      </details>
      <RouterLink class="run-setup-link" :to="readerPath(project.introPath)"
        ><AppIcon name="BookOpen" :size="17" />Hướng dẫn cài đặt lần đầu<AppIcon
          name="ArrowUpRight"
          :size="15"
      /></RouterLink>
    </section>

    <section
      v-else-if="section === 'practice'"
      class="explorer-content"
      aria-label="Chạy thử và tự kiểm"
    >
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label">TỰ TAY LÀM ĐỂ KIỂM TRA CÁCH HIỂU</span>
          <h2>Chạy một vòng, quan sát từng thay đổi</h2>
        </div>
      </div>
      <div class="explorer-startup">
        <AppIcon name="Terminal" :size="23" />
        <div>
          <h3>Khởi động đúng repo</h3>
          <p>
            Cài môi trường và chuẩn bị model theo README trước. Khi đã sẵn sàng,
            chạy từ thư mục repo:
          </p>
          <pre><code>cd projects/{{ project.id }}
python3 scripts/dev.py</code></pre>
          <RouterLink :to="readerPath(project.introPath)"
            >Mở hướng dẫn cài đặt và lệnh đầy đủ<AppIcon
              name="ArrowUpRight"
              :size="15" /></RouterLink
          ><small
            >Lệnh cd tính từ thư mục AI-Engineer. App học không tự khởi động cả
            {{ catalog.projects.length }} repo.</small
          >
        </div>
      </div>
      <div class="explorer-exercises">
        <article v-for="(item, index) in guide.practice" :key="item.title">
          <span class="explorer-exercise-number">{{
            String(index + 1).padStart(2, "0")
          }}</span>
          <div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.action }}</p>
            <div class="explorer-observe">
              <span class="explorer-label">ĐIỀU CẦN QUAN SÁT</span>
              <p>{{ item.observe }}</p>
            </div>
            <details>
              <summary>Vì sao lại như vậy?</summary>
              <p>{{ item.explanation }}</p>
            </details>
          </div>
        </article>
      </div>
      <div class="explorer-section-heading">
        <div>
          <span class="explorer-label">NẾU KẾT QUẢ KHÁC ĐIỀU BẠN NGHĨ</span>
          <h2>Đọc triệu chứng trước khi sửa code</h2>
        </div>
      </div>
      <div class="explorer-troubleshooting">
        <details v-for="item in guide.troubleshooting" :key="item.symptom">
          <summary>{{ item.symptom }}</summary>
          <p><strong>Nguyên nhân cần xem:</strong> {{ item.cause }}</p>
          <p><strong>Cách đối chiếu:</strong> {{ item.check }}</p>
        </details>
      </div>
    </section>
    <footer class="explorer-footer">
      <RouterLink to="/projects"
        ><AppIcon name="ArrowLeft" :size="16" />Tất cả dự án</RouterLink
      ><RouterLink
        v-if="catalog.projects[projectIndex + 1]"
        :to="projectPath(catalog.projects[projectIndex + 1]!.id)"
        >Khám phá repo {{ String(projectIndex + 2).padStart(2, "0")
        }}<AppIcon name="ArrowRight" :size="16"
      /></RouterLink>
    </footer>
  </div>
  <div v-else class="empty-state">
    <AppIcon name="FolderOpen" :size="38" />
    <h1>Chưa tìm thấy dự án này</h1>
    <p>Chọn một repo từ danh sách dự án để bắt đầu khám phá.</p>
    <RouterLink to="/projects" class="primary-button"
      >Mở danh sách dự án</RouterLink
    >
  </div>
</template>
