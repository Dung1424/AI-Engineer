<script setup lang="ts">
import { computed, ref } from "vue";
import type { LibraryDocument, QuestionSummary } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  documents: LibraryDocument[];
  selectedIds: string[];
  history: QuestionSummary[];
  historyTotal: number;
  activeQuestionId: string | null;
  busy: boolean;
  open: boolean;
}>();
defineEmits<{
  upload: [];
  toggle: [id: string];
  all: [];
  read: [id: string];
  remove: [id: string];
  replace: [id: string];
  question: [id: string];
  more: [];
  newQuestion: [];
}>();
const tab = ref<"documents" | "history">("documents"),
  search = ref("");
const visible = computed(() =>
  props.documents.filter((row) =>
    (row.title + " " + row.filename)
      .toLocaleLowerCase("vi")
      .includes(search.value.toLocaleLowerCase("vi")),
  ),
);
</script>
<template>
  <aside
    class="library-sidebar"
    :class="{ open }"
    aria-label="Kho tài liệu và lịch sử"
  >
    <a class="brand" href="/"
      ><span class="brand-icon"><AppIcon name="layers" :size="23" /></span>
      <div>Mây<span>KHO TRI THỨC CỦA BẠN</span></div></a
    >
    <button class="add-document" :disabled="busy" @click="$emit('upload')">
      <AppIcon name="plus" :size="18" />Thêm tài liệu
    </button>
    <div class="sidebar-tabs">
      <button
        :class="{ selected: tab === 'documents' }"
        @click="tab = 'documents'"
      >
        Tài liệu<span>{{ documents.length }}</span></button
      ><button
        :class="{ selected: tab === 'history' }"
        @click="tab = 'history'"
      >
        Lịch sử<span>{{ historyTotal }}</span>
      </button>
    </div>
    <template v-if="tab === 'documents'">
      <label class="sidebar-search"
        ><AppIcon name="search" :size="15" /><input
          v-model="search"
          placeholder="Tìm tài liệu…"
          aria-label="Tìm tài liệu"
      /></label>
      <label v-if="documents.length" class="select-all"
        ><input
          type="checkbox"
          :checked="selectedIds.length === documents.length"
          :indeterminate="
            selectedIds.length > 0 && selectedIds.length < documents.length
          "
          @change="$emit('all')"
        /><span>{{ selectedIds.length }} tài liệu dùng để hỏi</span></label
      >
      <div class="sidebar-list">
        <div v-if="!documents.length" class="sidebar-empty">
          <AppIcon name="book" :size="28" />
          <p>Tri thức bắt đầu từ<br />tài liệu đầu tiên của bạn.</p>
        </div>
        <div v-else-if="!visible.length" class="sidebar-empty">
          Không tìm thấy tài liệu.
        </div>
        <div
          v-for="document in visible"
          :key="document.id"
          class="document-row"
        >
          <input
            type="checkbox"
            :aria-label="`Dùng ${document.title} để hỏi`"
            :checked="selectedIds.includes(document.id)"
            @change="$emit('toggle', document.id)"
          /><button class="document-main" @click="$emit('read', document.id)">
            <span class="file-type" :class="document.format">{{
              document.format
            }}</span><span
              ><strong>{{ document.title }}</strong
              ><small
                >{{ document.page_count }} trang ·
                {{ document.chunk_count }} đoạn · v{{
                  document.version ?? 1
                }}</small
              ></span
            ></button
          ><button
            class="document-remove"
            :disabled="busy"
            :aria-label="`Cập nhật ${document.title}`"
            @click="$emit('replace', document.id)"
          >
            <AppIcon name="refresh" :size="14" /></button
          ><button
            class="document-remove"
            :disabled="busy"
            :aria-label="`Xóa ${document.title}`"
            @click="$emit('remove', document.id)"
          >
            <AppIcon name="trash" :size="14" />
          </button>
        </div>
      </div>
    </template>
    <template v-else
      ><button class="new-question" @click="$emit('newQuestion')">
        <AppIcon name="plus" :size="15" />Câu hỏi mới
      </button>
      <div class="sidebar-list">
        <div v-if="!history.length" class="sidebar-empty">
          Các câu hỏi đã xử lý<br />sẽ được lưu tại đây.
        </div>
        <button
          v-for="item in history"
          :key="item.id"
          class="history-row"
          :class="{ active: activeQuestionId === item.id }"
          @click="$emit('question', item.id)"
        >
          <AppIcon
            :name="
              item.status === 'failed'
                ? 'info'
                : item.status === 'running'
                  ? 'clock'
                  : 'chat'
            "
            :size="15"
          /><span
            >{{ item.question
            }}<small
              >{{
                item.mode === "cloudflare"
                  ? "AI có nguồn"
                  : item.mode === "ollama"
                    ? "LLM local"
                    : "Trích đoạn"
              }}
              ·
              {{
                item.status === "failed"
                  ? "Có lỗi"
                  : item.status === "running"
                    ? "Đang xử lý"
                    : "Đã lưu"
              }}</small
            ></span
          ></button
        ><button
          v-if="history.length < historyTotal"
          class="sidebar-more"
          @click="$emit('more')"
        >
          Tải thêm lịch sử
        </button>
      </div></template
    >
    <div class="sidebar-bottom">
      <span class="local-dot"></span><span>Kho cá nhân · Chỉ bạn truy cập</span
      ><AppIcon name="shield" :size="14" />
    </div>
  </aside>
</template>
