<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { ProjectBlueprint } from "../types/project-blueprint";
import { readerPath } from "../services/content";
import ProjectDiagram from "./ProjectDiagram.vue";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ blueprint: ProjectBlueprint }>();
const layerIndex = ref(0);
const layer = computed(() => props.blueprint.layers[layerIndex.value]!);
const existingFiles = computed(() =>
  layer.value.files.filter((file) => file.available),
);
const plannedFiles = computed(() =>
  layer.value.files.filter((file) => !file.available),
);
const relative = (path: string) =>
  path.replace(`projects/${props.blueprint.projectId}/`, "");
watch(
  () => props.blueprint.projectId,
  () => {
    layerIndex.value = 0;
  },
);
</script>

<template>
  <section
    class="explorer-content project-blueprint"
    aria-label="Kiến trúc và code theo kế hoạch"
  >
    <header class="blueprint-heading">
      <div>
        <span class="explorer-label">LỚP NÀO LÀM VIỆC GÌ, MỞ CODE Ở ĐÂU?</span>
        <h2>Kiến trúc dự án theo kế hoạch mới</h2>
      </div>
      <RouterLink
        class="blueprint-document"
        :to="readerPath(blueprint.sourcePath)"
        ><AppIcon name="BookOpen" :size="17" />Kế hoạch bản
        {{ blueprint.revision }}<AppIcon name="ArrowUpRight" :size="15"
      /></RouterLink>
    </header>
    <div class="blueprint-design-note">
      <AppIcon name="Info" :size="20" />
      <p>
        <strong>Đây là kiến trúc đích cần triển khai.</strong> Code hiện tại vẫn
        là bản cơ bản. Bên dưới phân biệt file đang có để mở đọc và file cần tạo
        theo từng mốc; file chưa tạo không có liên kết giả.
      </p>
    </div>
    <ProjectDiagram :definition="blueprint.diagram" />
    <div class="blueprint-class-layout">
      <nav class="blueprint-class-list" aria-label="Các lớp theo kế hoạch">
        <button
          v-for="(item, index) in blueprint.layers"
          :key="item.id"
          :aria-pressed="layerIndex === index"
          @click="layerIndex = index"
        >
          <small>{{ String(index + 1).padStart(2, "0") }}</small><span
            ><strong>{{ item.name }}</strong
            ><small>Triển khai: {{ item.phase }}</small></span
          ><AppIcon name="ChevronRight" :size="16" />
        </button>
      </nav>
      <article class="blueprint-class-detail" :aria-label="'Lớp ' + layer.name">
        <div class="blueprint-class-title">
          <span class="explorer-label">TRÁCH NHIỆM THEO KẾ HOẠCH</span
          ><span class="blueprint-phase-tag">{{ layer.phase }}</span>
        </div>
        <h3>{{ layer.name }}</h3>
        <p class="blueprint-role">{{ layer.role }}</p>
        <div class="blueprint-boundary">
          <AppIcon name="ShieldCheck" :size="18" />
          <p><strong>Ranh giới của lớp</strong>{{ layer.boundary }}</p>
        </div>
        <div v-if="existingFiles.length" class="blueprint-files">
          <h4>
            Code hiện tại để đối chiếu <span>{{ existingFiles.length }}</span>
          </h4>
          <article v-for="file in existingFiles" :key="file.path">
            <RouterLink :to="readerPath(file.path)"
              ><AppIcon name="FileCode2" :size="17" /><code>{{
                relative(file.path)
              }}</code
              ><AppIcon name="ArrowUpRight" :size="16"
            /></RouterLink>
            <p>{{ file.note }}</p>
          </article>
        </div>
        <div
          v-if="plannedFiles.length"
          class="blueprint-files blueprint-files-planned"
        >
          <h4>File đích cần tạo <span>Chưa có trong repo</span></h4>
          <article v-for="file in plannedFiles" :key="file.path">
            <code>{{ relative(file.path) }}</code>
            <p>{{ file.note }}</p>
          </article>
        </div>
        <p class="blueprint-source-note">
          “File đang có” chỉ xác nhận đường dẫn mở được; không có nghĩa trách
          nhiệm theo kế hoạch đã được triển khai xong.
        </p>
      </article>
    </div>
    <div class="blueprint-composition">
      <AppIcon name="Workflow" :size="20" />
      <div>
        <h3>Nơi ghép các lớp: main.py</h3>
        <p>
          Composition root tạo và nối service, repository, tool và provider. Các
          lớp không tự tìm app để lấy dependency.
        </p>
        <RouterLink
          :to="
            readerPath(
              `projects/${blueprint.projectId}/backend/src/support_chat/main.py`,
            )
          "
          >Mở backend/src/support_chat/main.py<AppIcon
            name="ArrowUpRight"
            :size="15"
        /></RouterLink>
      </div>
    </div>
  </section>
</template>
