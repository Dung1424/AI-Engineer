<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { useDocuments } from "./composables/useDocuments";
import type { DocumentKind, Evidence, FieldEdit } from "./types";
import AppIcon from "./components/AppIcon.vue";
import SourcePanel from "./components/SourcePanel.vue";
import ReviewPanel from "./components/ReviewPanel.vue";
import EmptyWorkspace from "./components/EmptyWorkspace.vue";
import DocumentLibrary from "./components/DocumentLibrary.vue";
import UploadDialog from "./components/UploadDialog.vue";
const store = useDocuments();
const {
  workspace,
  current,
  draft,
  busy,
  loading,
  error,
  notice,
  dirty,
  canApprove,
  conflict,
} = store;
const uploadOpen = ref(false),
  evidence = ref<Evidence>();
const approved = computed(
  () =>
    workspace.value?.documents.filter((item) => item.status === "approved")
      .length ?? 0,
);
watch(
  () => current.value?.id,
  () => {
    evidence.value = undefined;
  },
);
function edit(index: number, patch: Partial<FieldEdit>) {
  const field = draft.value[index];
  if (field) Object.assign(field, patch);
}
async function showSource(value: Evidence) {
  evidence.value = value;
  await nextTick();
  if (window.matchMedia("(max-width: 1000px)").matches) {
    document.querySelector(".source-panel")?.scrollIntoView({ block: "start" });
  }
}
async function upload(file: File, kind: DocumentKind) {
  if (await store.upload(file, kind)) uploadOpen.value = false;
}
onMounted(store.refresh);
</script>
<template>
  <div class="app-shell">
    <header class="app-header">
      <a class="brand" href="/"
        ><span class="brand-symbol"><AppIcon name="file" :size="23" /></span
        ><span
          >Mây<span class="brand-product">documents</span
          ><small>ĐỌC RÕ. HIỂU ĐÚNG.</small></span
        ></a
      >
      <div class="header-breadcrumb">
        <span>Không gian làm việc</span
        ><AppIcon name="right" :size="12" /><strong
          >Đọc & đối chiếu tài liệu</strong
        >
      </div>
      <div class="header-right">
        <span class="local-status"><i></i>Lưu trên máy của bạn</span
        ><a
          href="http://127.0.0.1:8012/api/docs"
          target="_blank"
          rel="noreferrer"
          class="api-link"
          >API<AppIcon name="external" :size="13" /></a
        ><span class="avatar">D</span>
      </div>
    </header>
    <div class="workspace-layout">
      <DocumentLibrary
        :workspace="workspace"
        :selected-id="current?.id"
        :busy="busy"
        :loading="loading"
        @upload="uploadOpen = true"
        @select="store.select"
      />
      <main class="main-workspace">
        <div class="workspace-heading">
          <div>
            <div class="eyebrow"><span></span>DOCUMENT INTELLIGENCE</div>
            <h1>Để tài liệu trở thành dữ liệu<span>.</span></h1>
            <p>
              Từ hóa đơn đến hợp đồng — đọc, đối chiếu và giữ lại điều quan
              trọng.
            </p>
          </div>
          <span class="workspace-badge"
            ><AppIcon name="layers" :size="15" />Không gian cá nhân</span
          >
        </div>
        <div class="overview-cards">
          <div>
            <span class="stat-icon violet"><AppIcon name="layers" /></span
            ><span
              ><small>Tổng tài liệu</small
              ><strong
                >{{ workspace?.documents.length ?? 0
                }}<em>tài liệu trong kho</em></strong
              ></span
            >
          </div>
          <div>
            <span class="stat-icon amber"><AppIcon name="clock" /></span
            ><span
              ><small>Cần đối chiếu</small
              ><strong
                >{{ (workspace?.documents.length ?? 0) - approved
                }}<em>chờ bạn kiểm tra</em></strong
              ></span
            >
          </div>
          <div>
            <span class="stat-icon green"><AppIcon name="shield" /></span
            ><span
              ><small>Đã xác nhận</small
              ><strong
                >{{ approved }}<em>sẵn sàng xuất dữ liệu</em></strong
              ></span
            >
          </div>
        </div>
        <div v-if="error" class="message-banner error-banner" role="alert">
          <AppIcon name="info" :size="18" /><span
            >{{ error
            }}<small v-if="uploadOpen"
              >Bạn có thể đóng cửa sổ tải file để xem lại tài liệu hiện
              tại.</small
            ></span
          ><button
            v-if="conflict && current"
            class="text-link"
            :disabled="busy"
            @click="store.select(current.id, true)"
          >
            Tải bản mới</button
          ><button
            v-else-if="!workspace"
            class="text-link"
            @click="store.refresh"
          >
            Thử kết nối lại
          </button>
        </div>
        <div v-if="notice" class="message-banner success-banner" role="status">
          <AppIcon name="check" :size="17" />{{ notice }}
        </div>
        <div v-if="busy" class="processing-line" role="status">
          <span></span>Đang xử lý, vui lòng giữ trang này mở…
        </div>
        <template v-if="current"
          ><div class="document-heading">
            <div>
              <span class="section-eyebrow"
                >{{ current.kind === "invoice" ? "HÓA ĐƠN" : "HỢP ĐỒNG"
                }}<i></i>BẢN {{ current.revision }}</span
              >
              <h2>{{ current.name }}</h2>
              <p>
                {{
                  current.engine.includes("paddleocr")
                    ? "Đọc chữ bằng PaddleOCR"
                    : "Đọc văn bản trực tiếp"
                }}<span>·</span>Trích xuất theo nhãn<span>·</span
                >{{ current.pages.length }} trang
              </p>
            </div>
            <div class="document-actions">
              <button
                class="icon-button"
                aria-label="Tải lại tài liệu"
                title="Tải lại tài liệu"
                :disabled="busy || loading"
                @click="store.select(current.id, true)"
              >
                <AppIcon name="refresh" :size="17" /></button
              ><button
                class="icon-button delete-button"
                aria-label="Xóa tài liệu"
                title="Xóa tài liệu"
                :disabled="busy || loading"
                @click="store.remove"
              >
                <AppIcon name="trash" :size="17" /></button
              ><a
                v-if="current.status === 'approved' && !dirty"
                class="export-button"
                :href="`/api/v1/documents/${current.id}/export`"
                download
                ><AppIcon class="rotate-down" name="upload" :size="15" />Xuất
                JSON</a
              ><span
                v-else
                class="export-button disabled"
                title="Xác nhận dữ liệu trước khi xuất"
                ><AppIcon class="rotate-down" name="upload" :size="15" />Xuất
                JSON</span
              >
            </div>
          </div>
          <div class="review-workspace">
            <SourcePanel :document="current" :evidence="evidence" />
            <ReviewPanel
              :key="current.id"
              :document="current"
              :draft="draft"
              :busy="busy"
              :loading="loading"
              :dirty="dirty"
              :can-approve="canApprove"
              @edit="edit"
              @source="showSource"
              @save="store.save"
              @approve="store.approve"
            /></div
        ></template>
        <EmptyWorkspace
          v-else
          :busy="busy"
          :loading="loading"
          @upload="uploadOpen = true"
          @sample="store.sample"
        />
        <div v-if="current" class="more-samples">
          <span>Đổi bài thực hành</span
          ><button :disabled="busy || loading" @click="store.sample('invoice')">
            Hóa đơn mẫu</button
          ><button
            :disabled="busy || loading"
            @click="store.sample('invoice-error')"
          >
            Hóa đơn sai lệch</button
          ><button
            :disabled="busy || loading"
            @click="store.sample('contract')"
          >
            Hợp đồng mẫu
          </button>
        </div>
        <footer class="workspace-footer">
          <span>Mây Documents<span>·</span>Đọc rõ từng thông tin.</span
          ><span
            >Baseline theo nhãn · OCR
            {{ workspace?.ocr_enabled ? "đã bật" : "chưa bật" }}</span
          >
        </footer>
      </main>
    </div>
    <UploadDialog
      :open="uploadOpen"
      :busy="busy"
      :ocr-enabled="workspace?.ocr_enabled ?? false"
      :server-error="error"
      @close="uploadOpen = false"
      @upload="upload"
    />
  </div>
</template>
