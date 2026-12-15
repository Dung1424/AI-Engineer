<script setup lang="ts">
import { computed, ref } from "vue";
import type { DocumentSummary, UserRole, Workspace } from "../types";
import AppIcon from "./AppIcon.vue";

const props = defineProps<{
  workspace?: Workspace;
  selectedId?: string;
  userRole?: UserRole;
  busy: boolean;
  loading: boolean;
}>();
const emit = defineEmits<{
  select: [string];
  upload: [];
  remove: [DocumentSummary];
}>();

const query = ref("");
const filter = ref("all");

const documents = computed(
  () =>
    props.workspace?.documents.filter(
      (item) =>
        item.name
          .toLocaleLowerCase("vi")
          .includes(query.value.toLocaleLowerCase("vi")) &&
        (filter.value === "all" || item.status === filter.value),
    ) ?? [],
);

function canDelete(item: DocumentSummary) {
  return !(props.userRole === "clerk" && item.status === "approved");
}

function statusText(status: DocumentSummary["status"]) {
  if (status === "approved") return "Đã xác nhận";
  if (status === "rejected") return "Đã từ chối";
  return "Chờ đối chiếu";
}
</script>
<template>
  <aside class="library-sidebar">
    <div class="sidebar-title">
      <span>KHÔNG GIAN TÀI LIỆU</span
      ><span>{{ workspace?.documents.length ?? 0 }}/40</span>
    </div>
    <button
      class="primary-button upload-main"
      :disabled="busy || loading"
      @click="emit('upload')"
    >
      <AppIcon name="plus" :size="18" />Thêm tài liệu
    </button>
    <div class="library-search">
      <AppIcon name="search" :size="15" /><input
        v-model="query"
        aria-label="Tìm tài liệu"
        placeholder="Tìm trong tài liệu…"
      />
    </div>
    <nav class="library-filter" aria-label="Lọc tài liệu">
      <button :class="{ active: filter === 'all' }" @click="filter = 'all'">
        Tất cả</button
      ><button
        :class="{ active: filter === 'needs_review' }"
        @click="filter = 'needs_review'"
      >
        Chờ duyệt</button
      ><button
        :class="{ active: filter === 'approved' }"
        @click="filter = 'approved'"
      >
        Đã duyệt</button
      ><button
        :class="{ active: filter === 'rejected' }"
        @click="filter = 'rejected'"
      >
        Từ chối
      </button>
    </nav>
    <div class="library-list">
      <p v-if="loading && !workspace" class="sidebar-empty">
        Đang mở kho tài liệu…
      </p>
      <p v-else-if="!documents.length" class="sidebar-empty">
        {{
          query || filter !== "all"
            ? "Chưa có tài liệu phù hợp."
            : "Những tài liệu bạn thêm sẽ xuất hiện ở đây."
        }}
      </p>
      <div
        v-for="item in documents"
        :key="item.id"
        class="document-row"
        :class="{ selected: selectedId === item.id }"
      >
        <button
          class="document-item"
          :class="{ selected: selectedId === item.id }"
          :disabled="busy || loading"
          @click="emit('select', item.id)"
        >
          <span class="document-icon" :class="item.kind"
            ><AppIcon
              :name="item.kind === 'invoice' ? 'file' : 'book'"
              :size="19" /></span
          ><span class="document-item-copy"
            ><strong>{{ item.name }}</strong
            ><small
              >{{ item.kind === "invoice" ? "Hóa đơn" : "Hợp đồng" }}<i></i
              >{{ item.reviewed_count }}/{{ item.field_count }} đã đối
              chiếu</small
            ><span class="list-status" :class="item.status"
              ><i></i>{{ statusText(item.status) }}</span
            ></span
          >
        </button>
        <button
          v-if="canDelete(item)"
          type="button"
          class="document-row-delete"
          :aria-label="`Xóa ${item.name}`"
          :title="`Xóa ${item.name}`"
          :disabled="busy || loading"
          @click.stop="emit('remove', item)"
        >
          <AppIcon name="trash" :size="15" />
        </button>
      </div>
    </div>
    <div class="sidebar-tip">
      <span><AppIcon name="shield" :size="18" />Nguồn trước, kết quả sau.</span>
      <p>
        Trích xuất là bước đầu. Luôn đọc lại nguồn trước khi xác nhận dữ liệu.
      </p>
    </div>
    <div class="sidebar-footer"><i></i>PHIÊN LOCAL<span>REPO 03</span></div>
  </aside>
</template>
