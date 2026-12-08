<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useCatalog, useLearning } from "../context";
import { loadText, readerPath } from "../services/content";
import { highlight } from "../services/markdown";
import type { LearningDocument } from "../types";
import AppIcon from "./AppIcon.vue";
import MarkdownContent from "./MarkdownContent.vue";
const props = defineProps<{ document: LearningDocument }>();
const catalog = useCatalog(),
  learning = useLearning();
const module = computed(() =>
  catalog.courses
    .find((course) => course.id === props.document.courseId)
    ?.modules.find((module) => module.id === props.document.moduleId),
);
const files = computed(() => module.value?.practice ?? []),
  selected = ref(""),
  source = ref(""),
  error = ref(""),
  revealed = ref(false),
  solution = ref(""),
  loading = ref(false);
let version = 0;
watch(
  () => props.document.path,
  () => {
    selected.value =
      files.value.find((path) => path.endsWith("/example.py")) ??
      files.value[0] ??
      "";
    revealed.value = false;
    solution.value = "";
  },
  { immediate: true },
);
watch(
  selected,
  async (path) => {
    const current = ++version;
    source.value = "";
    error.value = "";
    if (!path) return;
    loading.value = true;
    try {
      const text = await loadText(path);
      if (current === version) source.value = text;
    } catch (cause) {
      if (current === version)
        error.value =
          cause instanceof Error ? cause.message : "Chưa đọc được code.";
    } finally {
      if (current === version) loading.value = false;
    }
  },
  { immediate: true },
);
const answerPath = computed(
  () => props.document.courseId + "/WORKBOOK_ANSWERS.md",
);
const hasAnswers = computed(
  () => props.document.primary && learning.documentMap.has(answerPath.value),
);
const safeToShow = computed(
  () => !selected.value.includes("solutions.py") || revealed.value,
);
async function showAnswer() {
  revealed.value = true;
  if (hasAnswers.value) {
    try {
      const text = await loadText(answerPath.value);
      const code = props.document.lessonNumber;
      const blocks = text.split(/(?=^##\s)/m);
      solution.value =
        blocks.find((block) =>
          new RegExp("^##\\s+" + code?.replace(".", "\\.") + "\\s").test(block),
        ) ?? "Lời giải cho bài này nằm trong tài liệu đáp án đầy đủ.";
    } catch (cause) {
      error.value =
        cause instanceof Error ? cause.message : "Chưa tải được đáp án.";
    }
  }
}
async function copyCode() {
  try {
    await navigator.clipboard.writeText(source.value);
  } catch {
    error.value = "Bạn có thể chọn và sao chép trực tiếp trong khung code.";
  }
}
</script>
<template>
  <section class="practice-panel">
    <div class="practice-intro">
      <span class="practice-icon"><AppIcon name="Terminal" :size="23" /></span>
      <div>
        <h2>Biến điều vừa đọc thành thứ bạn tự làm</h2>
        <p>
          Đọc yêu cầu trong bài, đoán kết quả rồi chạy ví dụ trên Terminal. Code
          dưới đây lấy từ chính thư mục bài học.
        </p>
      </div>
    </div>
    <template v-if="files.length"
      ><div class="practice-file-tabs">
        <button
          v-for="path in files"
          :key="path"
          :class="{ active: selected === path }"
          @click="
            selected = path;
            revealed = false;
          "
        >
          <AppIcon name="FileCode2" :size="15" />{{ path.split("/").pop() }}
        </button>
      </div>
      <p class="code-path">{{ selected }}</p>
      <p v-if="error" class="inline-notice">{{ error }}</p>
      <p v-if="loading" class="empty-copy">Đang tải code…</p>
      <div v-else-if="!safeToShow" class="answer-gate">
        <AppIcon name="ShieldCheck" :size="30" />
        <h3>Thử tự làm trước khi mở đáp án nhé</h3>
        <p>
          So sánh cách làm và giải thích sự khác biệt sẽ giúp bạn nhớ lâu hơn.
        </p>
        <button class="secondary-button" @click="showAnswer">
          Mở code đáp án tham khảo
        </button>
      </div>
      <div v-else class="code-block practice-code">
        <div class="code-toolbar">
          <span>Python · chỉ đọc</span
          ><button @click="copyCode">Sao chép</button>
        </div>
        <pre><code class="hljs" v-html="highlight(source,'python')"></code></pre>
      </div>
      <div class="terminal-tip">
        <AppIcon name="Info" :size="17" />
        <p>
          Để chạy, mở Terminal tại <code>{{ document.courseId }}</code>, kích
          hoạt venv rồi làm theo
          <RouterLink :to="readerPath(module!.introPath)"
            >hướng dẫn của phần này</RouterLink
          >. Trang web hiển thị code; không thực thi Python trên trình duyệt.
        </p>
      </div></template
    >
    <div v-else class="inline-notice">
      Phần này có hướng dẫn thực hành trong nội dung và các file được liên kết.
      Mở file từ bài đọc hoặc thư viện để xem mã nguồn đầy đủ.
    </div>
    <section v-if="hasAnswers" class="lesson-answer">
      <h3><AppIcon name="NotebookPen" :size="19" /> Đối chiếu bài tự làm</h3>
      <p>
        Đáp án tính tay tương ứng bài {{ document.lessonNumber }} được mở riêng
        để bạn có thời gian tự suy nghĩ.
      </p>
      <button v-if="!solution" class="secondary-button" @click="showAnswer">
        Tôi đã thử — xem lời giải</button
      ><MarkdownContent
        v-else
        :source="solution"
        :path="answerPath"
      /><RouterLink :to="readerPath(answerPath)" class="text-button"
        >Mở toàn bộ đáp án của chặng <AppIcon name="ArrowUpRight" :size="15"
      /></RouterLink>
    </section>
  </section>
</template>
