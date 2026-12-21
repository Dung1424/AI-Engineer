<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { useDocuments } from "./composables/useDocuments";
import type {
  Evidence,
  FieldEdit,
  LineItemEdit,
  UploadKind,
} from "./types";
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
  draftLineItems,
  busy,
  loading,
  error,
  notice,
  dirty,
  canApprove,
  conflict,
} = store;

const uploadOpen = ref(false);
const evidence = ref<Evidence>();

const approved = computed(
  () =>
    workspace.value?.documents.filter((item) => item.status === "approved")
      .length ?? 0,
);
const rejectedCount = computed(
  () =>
    workspace.value?.documents.filter((item) => item.status === "rejected")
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

function editLineItem(index: number, patch: Partial<LineItemEdit>) {
  const item = draftLineItems.value[index];
  if (item) Object.assign(item, patch);
}

function addLineItem() {
  draftLineItems.value.push({
    description: "",
    quantity: "1",
    unit_price: null,
    amount: null,
    tax_rate: null,
  });
}

function removeLineItem(index: number) {
  draftLineItems.value.splice(index, 1);
}

async function showSource(value: Evidence) {
  evidence.value = value;
  await nextTick();
  if (window.matchMedia("(max-width: 1000px)").matches) {
    document.querySelector(".source-panel")?.scrollIntoView({ block: "start" });
  }
}

async function upload(file: File, kind: UploadKind) {
  if (await store.upload(file, kind)) uploadOpen.value = false;
}

onMounted(() => {
  void store.refresh();
});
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
          >Đọc, trích xuất & duyệt chứng từ</strong
        >
      </div>
      <div class="header-right">
        <span class="local-status">Không gian local</span>
        <a
          href="http://127.0.0.1:8012/api/docs"
          target="_blank"
          rel="noreferrer"
          class="api-link"
          >API<AppIcon name="external" :size="13" /></a
        >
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
        @remove="store.remove"
      />
      <main class="main-workspace">
        <div class="workspace-heading">
          <div>
            <div class="eyebrow"><span></span>DOCUMENT INTELLIGENCE · IDP</div>
            <h1>Để tài liệu trở thành dữ liệu<span>.</span></h1>
            <p>
              Từ hóa đơn đến hợp đồng — đọc, đối chiếu nguồn và phê duyệt dữ
              liệu ngay trên máy.
            </p>
          </div>
          <div class="workspace-heading-actions">
            <a
              v-if="approved > 0"
              class="secondary-button small-btn"
              href="/api/v1/documents/export/batch?format=csv"
              download
            >
              Xuất {{ approved }} bản duyệt (CSV)
            </a>
            <span class="workspace-badge"
              ><AppIcon name="layers" :size="15" />{{
                workspace?.ai?.state === "configured"
                  ? "Hybrid AI + Quy tắc"
                  : "Quy tắc local"
              }}</span
            >
          </div>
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
              ><small>Chờ xử lý</small
              ><strong
                >{{
                  (workspace?.documents.length ?? 0) - approved - rejectedCount
                }}<em>cần đối chiếu ({{ rejectedCount }} từ chối)</em></strong
              ></span
            >
          </div>
          <div>
            <span class="stat-icon green"><AppIcon name="shield" /></span
            ><span
              ><small>Đã phê duyệt</small
              ><strong
                >{{ approved }}<em>sẵn sàng xuất JSON / CSV</em></strong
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
                }}<i></i>BẢN {{ current.revision
                }}<template v-if="current.classified_kind">
                  <i></i>NHẬN DIỆN:
                  {{
                    current.classified_kind === "invoice"
                      ? "HÓA ĐƠN"
                      : "HỢP ĐỒNG"
                  }}
                  ({{ current.classification_confidence }})</template
                ></span
              >
              <h2>{{ current.name }}</h2>
              <p>
                {{ current.engine }}<span>·</span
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
                class="delete-action-button"
                aria-label="Xóa tài liệu"
                title="Xóa tài liệu này khỏi kho"
                :disabled="busy || loading"
                @click="store.remove()"
              >
                <AppIcon name="trash" :size="15" /><span>Xóa</span></button
              ><a
                v-if="current.status === 'approved' && !dirty"
                class="export-button"
                :href="`/api/v1/documents/${current.id}/export?format=json`"
                download
                ><AppIcon class="rotate-down" name="upload" :size="15" />JSON</a
              ><a
                v-if="current.status === 'approved' && !dirty"
                class="export-button csv-button"
                :href="`/api/v1/documents/${current.id}/export?format=csv`"
                download
                ><AppIcon class="rotate-down" name="upload" :size="15" />CSV</a
              ><span
                v-else
                class="export-button disabled"
                title="Phê duyệt dữ liệu trước khi xuất"
                ><AppIcon class="rotate-down" name="upload" :size="15" />Xuất
                dữ liệu</span
              >
            </div>
          </div>
          <div class="review-workspace">
            <SourcePanel :document="current" :evidence="evidence" />
            <ReviewPanel
              :key="current.id"
              :document="current"
              :draft="draft"
              :draft-line-items="draftLineItems"
              :busy="busy"
              :loading="loading"
              :dirty="dirty"
              :can-approve="canApprove"
              @edit="edit"
              @edit-line-item="editLineItem"
              @add-line-item="addLineItem"
              @remove-line-item="removeLineItem"
              @source="showSource"
              @save="store.save"
              @approve="store.approve"
              @reject="store.reject"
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
          <span>Thử nhanh tài liệu mẫu</span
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
            >{{ workspace?.extraction_mode === "hybrid" ? "Hybrid AI + Quy tắc" : "Quy tắc local" }}
            · OCR {{ workspace?.ocr_enabled ? "đã bật" : "chưa bật" }}</span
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
