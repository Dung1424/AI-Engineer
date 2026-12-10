<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useCatalog } from "../context";
import { loadSearch, readerPath, searchEntries } from "../services/content";
import { isReferenceDocument } from "../services/references";
import type { SearchEntry } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{ open: boolean }>(),
  emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>(),
  input = ref<HTMLInputElement>(),
  query = ref(""),
  entries = ref<SearchEntry[]>([]),
  loading = ref(false),
  error = ref("");
const catalog = useCatalog(),
  router = useRouter();
const results = computed(() => searchEntries(entries.value, query.value));
const suggestions = computed(() =>
  catalog.courses.map((course) => ({
    title: course.title,
    path: course.lessonPaths[0]!,
    courseId: course.id,
    snippet: course.description,
  })),
);
watch(
  () => props.open,
  async (open) => {
    await nextTick();
    if (open) {
      if (!dialog.value?.open) dialog.value?.showModal();
      input.value?.focus();
      if (!entries.value.length) await retrySearch();
    } else dialog.value?.close();
  },
  { immediate: true },
);
async function retrySearch() {
  if (loading.value) return;
  loading.value = true;
  error.value = "";
  try {
    entries.value = await loadSearch();
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được tìm kiếm.";
  } finally {
    loading.value = false;
  }
}
function courseTitle(id: string | null, path: string) {
  if (isReferenceDocument(path)) return "Kiến thức mở rộng";
  return (
    catalog.courses.find((course) => course.id === id)?.title ??
    "Tài nguyên & project"
  );
}
async function navigate(path: string) {
  emit("close");
  query.value = "";
  await router.push(readerPath(path));
}
function openFirstResult() {
  const first = (query.value.trim() ? results.value : suggestions.value)[0];
  if (first) void navigate(first.path);
}
</script>
<template>
  <dialog
    ref="dialog"
    class="search-dialog"
    aria-labelledby="search-title"
    @cancel.prevent="emit('close')"
    @click="
      (event) => {
        if (event.target === dialog) emit('close');
      }
    "
  >
    <div class="search-input-row">
      <AppIcon name="Search" :size="22" /><label
        id="search-title"
        class="sr-only"
        for="global-search"
        >Tìm bài học và tài liệu</label
      ><input
        id="global-search"
        ref="input"
        v-model="query"
        placeholder="Bạn muốn học điều gì?"
        autocomplete="off"
        @keydown.enter.prevent="openFirstResult"
      /><button
        class="key-button"
        aria-label="Đóng tìm kiếm"
        @click="emit('close')"
      >
        ESC
      </button>
    </div>
    <div class="search-results">
      <p class="eyebrow">
        {{ query.trim() ? "KẾT QUẢ TRONG NỘI DUNG" : "BẮT ĐẦU KHÁM PHÁ" }}
      </p>
      <div v-if="error" class="inline-notice" role="alert">
        <p>{{ error }}</p>
        <button class="secondary-button" @click="retrySearch">
          Thử tải lại tìm kiếm
        </button>
      </div>
      <p v-else-if="loading" class="empty-copy">Đang tải chỉ mục tìm kiếm…</p>
      <p v-else-if="query.trim() && !results.length" class="empty-copy">
        Chưa tìm thấy nội dung phù hợp. Thử từ khóa ngắn hơn, ví dụ “gradient”,
        “ma trận” hoặc “RAG”.
      </p>
      <button
        v-for="item in query.trim() ? results : suggestions"
        :key="item.path"
        class="search-result"
        @click="navigate(item.path)"
      >
        <span class="search-result-icon"
          ><AppIcon name="FileCode2" :size="19" /></span
        ><span
          ><small>{{ courseTitle(item.courseId, item.path) }}</small
          ><strong>{{ item.title }}</strong
          ><span>{{ item.snippet }}</span></span
        ><AppIcon name="ArrowUpRight" :size="16" />
      </button>
    </div>
    <footer>
      <span><kbd>↵</kbd> mở kết quả đầu tiên</span
      ><span>Tìm cả tiêu đề và nội dung · có hỗ trợ không dấu</span>
    </footer>
  </dialog>
</template>
