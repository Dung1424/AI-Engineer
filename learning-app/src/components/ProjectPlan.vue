<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { ProjectBlueprint } from "../types/project-blueprint";
import { readerPath } from "../services/content";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{ blueprint: ProjectBlueprint }>();
const phaseIndex = ref(0);
const phase = computed(() => props.blueprint.phases[phaseIndex.value]!);
const statuses: Record<string, string> = {
  planned: "CHƯA TRIỂN KHAI",
  in_progress: "ĐANG TRIỂN KHAI",
  blocked: "ĐANG VƯỚNG ĐIỀU KIỆN",
  completed: "ĐÃ NGHIỆM THU",
};
const completed = computed(
  () =>
    props.blueprint.phases.filter((item) => item.status === "completed").length,
);
const blocked = computed(
  () =>
    props.blueprint.phases.filter((item) => item.status === "blocked").length,
);
watch(
  () => props.blueprint.projectId,
  () => {
    phaseIndex.value = 0;
  },
);
</script>

<template>
  <section
    class="explorer-content project-plan"
    aria-label="Kế hoạch triển khai"
  >
    <header class="blueprint-heading">
      <div>
        <span class="explorer-label"
          >TỪ BẢN HIỆN TẠI ĐẾN ỨNG DỤNG DÙNG THẬT</span
        >
        <h2>Làm gì trước, đạt đến đâu mới đi tiếp?</h2>
      </div>
      <RouterLink
        class="blueprint-document"
        :to="readerPath(blueprint.sourcePath)"
      >
        <AppIcon name="BookOpen" :size="17" />Đọc kế hoạch đầy đủ<AppIcon
          name="ArrowUpRight"
          :size="15"
        />
      </RouterLink>
    </header>
    <div class="blueprint-status">
      <span>Bản chỉnh {{ blueprint.revision }}</span
      ><span
        >{{ completed }}/{{ blueprint.phases.length }} mốc đã nghiệm thu<span
          v-if="blocked"
        >
          · {{ blocked }} mốc đang vướng</span
        ></span
      >
    </div>
    <p class="blueprint-goal">{{ blueprint.goal }}</p>
    <div class="plan-deliveries">
      <article v-for="delivery in blueprint.deliveries" :key="delivery.name">
        <h3>{{ delivery.name }}</h3>
        <p>{{ delivery.required }}</p>
        <small><strong>Để sau:</strong> {{ delivery.deferred }}</small>
      </article>
    </div>
    <div class="plan-workspace">
      <nav class="plan-phases" aria-label="Các mốc triển khai">
        <button
          v-for="(item, index) in blueprint.phases"
          :key="item.id"
          :aria-pressed="phaseIndex === index"
          @click="phaseIndex = index"
        >
          <span>{{ item.id }}</span><strong>{{ item.title }}</strong
          ><AppIcon name="ChevronRight" :size="16" />
        </button>
      </nav>
      <article
        class="plan-phase-detail"
        :aria-label="'Chi tiết mốc ' + phase.id"
      >
        <span class="explorer-label"
          >{{ phase.id }} · {{ statuses[phase.status] }}</span
        >
        <h3>{{ phase.title }}</h3>
        <div v-if="phase.statusNote" class="plan-progress-note">
          <p>{{ phase.statusNote }}</p>
          <RouterLink v-if="phase.reportPath" :to="readerPath(phase.reportPath)"
            >Xem báo cáo {{ phase.id }}<AppIcon name="ArrowUpRight" :size="15"
          /></RouterLink>
        </div>
        <p class="plan-phase-hint">
          {{
            phaseIndex === 0
              ? "Bắt đầu ở đây. Kiểm môi trường và khả năng chạy model trước khi chỉnh kiến trúc."
              : "Chỉ bắt đầu khi điều kiện của mốc trước đã đạt."
          }}
        </p>
        <h4>Công việc cần làm</h4>
        <ul class="plan-tasks">
          <li v-for="task in phase.tasks" :key="task">{{ task }}</li>
        </ul>
        <div class="plan-acceptance">
          <AppIcon name="Target" :size="20" />
          <div>
            <h4>Khi nào được coi là xong?</h4>
            <p>{{ phase.acceptance }}</p>
          </div>
        </div>
        <details v-if="phase.commit" class="plan-commit">
          <summary>Tiêu đề commit dự kiến</summary>
          <code>{{ phase.commit }}</code>
        </details>
      </article>
    </div>
    <details class="plan-supplement">
      <summary>Phạm vi bản đầu và phần để sau</summary>
      <div class="blueprint-table-scroll">
        <table>
          <thead>
            <tr>
              <th>Làm trong bản đầu</th>
              <th>Để sau</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in blueprint.scope" :key="item.included">
              <td>{{ item.included }}</td>
              <td>{{ item.later }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
    <details class="plan-supplement">
      <summary>Hành trình dùng để nghiệm thu toàn dự án</summary>
      <ol>
        <li v-for="item in blueprint.journey" :key="item">{{ item }}</li>
      </ol>
    </details>
    <p class="blueprint-source-note">
      Các mốc và điều kiện hoàn thành lấy từ
      <RouterLink :to="readerPath(blueprint.sourcePath)"
        >IMPLEMENTATION_PLAN.md</RouterLink
      >. Đây là kế hoạch phát triển, không phải tiến độ học hoặc xác nhận các
      chức năng đã có.
    </p>
  </section>
</template>
