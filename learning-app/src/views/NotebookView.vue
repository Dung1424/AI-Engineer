<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useCatalog, useLearning } from "../context";
import { readerPath } from "../services/content";
import AppIcon from "../components/AppIcon.vue";
const catalog = useCatalog(),
  learning = useLearning(),
  route = useRoute(),
  router = useRouter(),
  tab = ref(route.query.tab === "bookmarks" ? "bookmarks" : "notes"),
  message = ref(""),
  fileInput = ref<HTMLInputElement>();
if (route.query.tab === "flashcards") {
  router.replace("/practice?tab=drills");
}
function selectTab(next: "notes" | "bookmarks") {
  tab.value = next;
  router.replace({
    path: "/notebook",
    query: next === "notes" ? {} : { tab: next },
  });
}
const notes = computed(() =>
  Object.entries(learning.state.value.notes)
    .filter(([, text]) => text.trim())
    .map(([path, text]) => ({
      document: learning.documentMap.get(path)!,
      text,
    }))
    .filter((note) => note.document),
);
const bookmarks = computed(() =>
  learning.state.value.bookmarks
    .map((path) => learning.documentMap.get(path)!)
    .filter(Boolean),
);
function exportProgress() {
  const blob = new Blob([JSON.stringify(learning.state.value, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "ai-path-progress.json";
  link.click();
  URL.revokeObjectURL(url);
  message.value = "Đã tạo bản sao tiến độ, ghi chú và bài đã lưu.";
}
async function importProgress(event: Event) {
  const input = event.target as HTMLInputElement,
    file = input.files?.[0];
  if (!file) return;
  try {
    if (file.size > 1024 * 1024)
      throw new Error("Bản sao tiến độ cần nhỏ hơn 1 MB.");
    learning.importState(JSON.parse(await file.text()));
    message.value =
      "Đã ghép tiến độ và bài đã lưu. Ghi chú đang có được giữ nếu trùng bài.";
  } catch (cause) {
    message.value =
      cause instanceof Error ? cause.message : "Chưa đọc được file tiến độ.";
  } finally {
    input.value = "";
  }
}
function stageName(id: string | null) {
  return (
    catalog.courses.find((course) => course.id === id)?.title ??
    "Tài liệu & project"
  );
}
</script>
<template>
  <div class="page notebook-page">
    <div class="page-intro">
      <div>
        <p class="eyebrow">GÓC NHỎ ĐỂ KIẾN THỨC Ở LẠI</p>
        <h1>Sổ tay của tôi<span class="heading-dot">.</span></h1>
        <p>
          Ghi lại điều vừa hiểu, lưu những bài cần đọc lại và mang theo tiến độ.
        </p>
      </div>
      <button class="secondary-button" @click="exportProgress">
        <AppIcon name="ArrowDownToLine" :size="17" />Xuất bản sao
      </button>
    </div>
    <div v-if="message" class="inline-notice" role="status">
      {{ message
      }}<button
        class="icon-button"
        aria-label="Đóng thông báo"
        @click="message = ''"
      >
        <AppIcon name="X" :size="16" />
      </button>
    </div>
    <div class="notebook-banner">
      <div class="notebook-banner-icon">
        <AppIcon name="NotebookPen" :size="27" />
      </div>
      <div>
        <strong>Viết một câu của riêng bạn cũng là đang học.</strong>
        <p>
          Ghi chú và tiến độ lưu trên trình duyệt này. Xuất bản sao để giữ lại
          hoặc chuyển sang máy khác.
        </p>
      </div>
      <button class="text-button" @click="fileInput?.click()">
        <AppIcon name="Upload" :size="16" />Nhập bản sao</button
      ><input
        ref="fileInput"
        type="file"
        accept="application/json,.json"
        class="sr-only"
        aria-label="Nhập bản sao tiến độ"
        @change="importProgress"
      />
    </div>
    <div class="page-tabs" role="tablist" aria-label="Sổ tay">
      <button
        role="tab"
        :aria-selected="tab === 'notes'"
        :class="{ active: tab === 'notes' }"
        @click="selectTab('notes')"
      >
        <AppIcon name="NotebookPen" :size="17" />Ghi chú<span>{{
          notes.length
        }}</span></button
      ><button
        role="tab"
        :aria-selected="tab === 'bookmarks'"
        :class="{ active: tab === 'bookmarks' }"
        @click="selectTab('bookmarks')"
      >
        <AppIcon name="Bookmark" :size="17" />Bài đã lưu<span>{{
          bookmarks.length
        }}</span>
      </button>
    </div>
    <div v-if="tab === 'notes' && notes.length" class="notes-grid">
      <article
        v-for="note in notes"
        :key="note.document.path"
        class="note-card"
      >
        <span class="eyebrow">{{
          stageName(note.document.courseId)
        }}</span><RouterLink :to="readerPath(note.document.path)"
          ><h2>{{ note.document.title }}</h2>
          <AppIcon name="ArrowUpRight" :size="18"
        /></RouterLink>
        <p>{{ note.text }}</p>
        <RouterLink :to="readerPath(note.document.path)" class="text-button"
          >Mở bài & chỉnh ghi chú <AppIcon name="ArrowRight" :size="15"
        /></RouterLink>
      </article>
    </div>
    <div
      v-else-if="tab === 'bookmarks' && bookmarks.length"
      class="resource-list"
    >
      <div
        v-for="document in bookmarks"
        :key="document.path"
        class="resource-item"
      >
        <span class="resource-icon"><AppIcon name="Bookmark" /></span
        ><RouterLink :to="readerPath(document.path)"
          ><small>{{ stageName(document.courseId) }}</small
          ><strong>{{ document.title }}</strong
          ><small>{{ document.excerpt }}</small></RouterLink
        ><button
          class="icon-button"
          :aria-label="'Bỏ lưu ' + document.title"
          @click="learning.toggleBookmark(document.path)"
        >
          <AppIcon name="X" :size="18" />
        </button>
      </div>
    </div>
    <div v-else class="empty-state notebook-empty">
      <span class="empty-illustration"
        ><AppIcon
          :name="tab === 'notes' ? 'NotebookPen' : 'Bookmark'"
          :size="38"
      /></span>
      <h2>
        {{
          tab === "notes"
            ? "Trang giấy đầu tiên đang chờ bạn"
            : "Giữ lại một bài để đọc sâu hơn"
        }}
      </h2>
      <p>
        {{
          tab === "notes"
            ? "Trong mỗi bài học, mở “Ghi chú của tôi” và viết lại điều bạn vừa hiểu."
            : "Bấm biểu tượng đánh dấu ở đầu bài học. Bài đã lưu sẽ xuất hiện ở đây."
        }}
      </p>
      <RouterLink :to="readerPath(learning.resume.value)" class="primary-button"
        >Mở bài học của bạn <AppIcon name="ArrowRight" :size="17"
      /></RouterLink>
    </div>
  </div>
</template>
