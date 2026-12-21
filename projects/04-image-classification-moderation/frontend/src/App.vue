<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { api } from "./services/api";
import type {
  PolicyConfig,
  ReviewDraft,
  UserAccount,
  UserRole,
} from "./types";
import { roleLabels, visionModeLabels } from "./types";
import { useImages } from "./composables/useImages";
import AppIcon from "./components/AppIcon.vue";
import AuthPanel from "./components/AuthPanel.vue";
import ImageGallery from "./components/ImageGallery.vue";
import ImageInspector from "./components/ImageInspector.vue";
import UploadDialog from "./components/UploadDialog.vue";

const store = useImages();
const {
  workspace,
  current,
  sortMode,
  draft,
  loading,
  busy,
  error,
  notice,
  conflict,
  dirty,
  canSave,
  canModerate,
  canEditPolicy,
} = store;

const user = ref<UserAccount | null>(null);
const authChecked = ref(false);
const uploadOpen = ref(false);
const teamOpen = ref(false);
const policyOpen = ref(false);
const query = ref("");
const filter = ref("all");
const signalFilter = ref<"all" | "content" | "quality" | "duplicate" | "qr">(
  "all",
);

const teamMembers = ref<UserAccount[]>([]);
const teamName = ref("");
const teamEmail = ref("");
const teamPassword = ref("");
const teamRole = ref<UserRole>("moderator");
const teamBusy = ref(false);
const teamError = ref("");

const policyForm = ref<Omit<PolicyConfig, "version">>({
  min_short_side: 224,
  dark_brightness: 40,
  bright_brightness: 225,
  blur_threshold: 45,
  nsfw_review_threshold: 0.6,
  phash_max_distance: 8,
  vision_mode: "safety_gated",
  auto_approve_low_risk: false,
});

const counts = computed(() => ({
  all: workspace.value?.images.length ?? 0,
  pending:
    workspace.value?.images.filter((image) => image.status === "pending")
      .length ?? 0,
  approved:
    workspace.value?.images.filter((image) => image.status === "approved")
      .length ?? 0,
  rejected:
    workspace.value?.images.filter((image) => image.status === "rejected")
      .length ?? 0,
  critical:
    workspace.value?.images.filter(
      (image) => image.status === "pending" && image.priority === "critical",
    ).length ?? 0,
}));

const images = computed(
  () =>
    workspace.value?.images.filter((image) => {
      if (filter.value !== "all" && image.status !== filter.value) return false;
      const codes = image.signal_codes ?? [];
      if (
        signalFilter.value === "content" &&
        !codes.some((c) =>
          ["content_flag", "blocklist_match", "vision_flag"].includes(c),
        )
      )
        return false;
      if (
        signalFilter.value === "quality" &&
        !codes.some((c) =>
          ["small_image", "dark_image", "bright_image", "low_detail"].includes(
            c,
          ),
        )
      )
        return false;
      if (
        signalFilter.value === "duplicate" &&
        !codes.some((c) => ["near_duplicate", "blocklist_match"].includes(c))
      )
        return false;
      if (
        signalFilter.value === "qr" &&
        !image.qr_found &&
        !codes.includes("qr_detected")
      )
        return false;
      const hay =
        `${image.name} ${image.category} ${image.business_group ?? ""} ${image.summary_vi ?? ""}`.toLocaleLowerCase(
          "vi",
        );
      return hay.includes(query.value.toLocaleLowerCase("vi"));
    }) ?? [],
);

const tabs = [
  { id: "all", title: "Tất cả ảnh", icon: "layers" },
  { id: "pending", title: "Chờ duyệt", icon: "clock" },
  { id: "approved", title: "Đã duyệt", icon: "check" },
  { id: "rejected", title: "Đã từ chối", icon: "close" },
] as const;

function openUpload() {
  error.value = "";
  uploadOpen.value = true;
}

function edit(patch: Partial<ReviewDraft>) {
  Object.assign(draft.value, patch);
}

async function upload(file: File) {
  if (await store.upload(file)) uploadOpen.value = false;
}

async function uploadMany(files: File[]) {
  if (await store.uploadMany(files)) uploadOpen.value = false;
}

async function onAuthenticated(account: UserAccount) {
  user.value = account;
  await store.refresh();
}

async function logout() {
  try {
    await api.logout();
  } finally {
    user.value = null;
    teamOpen.value = false;
    policyOpen.value = false;
    store.reset();
  }
}

async function openTeam() {
  teamOpen.value = true;
  teamError.value = "";
  try {
    const res = await api.listUsers();
    teamMembers.value = res.items;
  } catch (cause) {
    teamError.value =
      cause instanceof Error ? cause.message : "Không tải được danh sách nhóm.";
  }
}

async function createTeamMember() {
  teamBusy.value = true;
  teamError.value = "";
  try {
    const res = await api.createUser(
      teamEmail.value.trim(),
      teamName.value.trim(),
      teamPassword.value,
      teamRole.value,
    );
    teamMembers.value = [...teamMembers.value, res.user];
    teamName.value = "";
    teamEmail.value = "";
    teamPassword.value = "";
  } catch (cause) {
    teamError.value =
      cause instanceof Error ? cause.message : "Không tạo được thành viên.";
  } finally {
    teamBusy.value = false;
  }
}

function openPolicy() {
  const currentPolicy = workspace.value?.policy;
  if (currentPolicy) {
    policyForm.value = {
      min_short_side: currentPolicy.min_short_side,
      dark_brightness: currentPolicy.dark_brightness,
      bright_brightness: currentPolicy.bright_brightness,
      blur_threshold: currentPolicy.blur_threshold,
      nsfw_review_threshold: currentPolicy.nsfw_review_threshold,
      phash_max_distance: currentPolicy.phash_max_distance,
      vision_mode: currentPolicy.vision_mode ?? "safety_gated",
      auto_approve_low_risk: currentPolicy.auto_approve_low_risk ?? false,
    };
  }
  policyOpen.value = true;
}

async function savePolicy() {
  if (await store.updatePolicy(policyForm.value)) {
    policyOpen.value = false;
  }
}

function handleKeydown(event: KeyboardEvent) {
  if (!user.value || uploadOpen.value || teamOpen.value || policyOpen.value)
    return;
  const tag = (event.target as HTMLElement | null)?.tagName ?? "";
  if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
  if (event.metaKey || event.ctrlKey || event.altKey) return;
  const key = event.key.toLowerCase();
  if ((key === "j" || key === "k") && images.value.length > 0) {
    const idx = images.value.findIndex((img) => img.id === current.value?.id);
    const nextIdx =
      key === "j"
        ? Math.min(images.value.length - 1, idx + 1)
        : Math.max(0, idx <= 0 ? 0 : idx - 1);
    const target = images.value[nextIdx];
    if (target) store.select(target.id);
    return;
  }
  if (!current.value || !canModerate.value) return;
  if (key === "a") edit({ decision: "approved" });
  else if (key === "r") edit({ decision: "rejected" });
  else if (key === "p") edit({ decision: "pending" });
}

watch(
  () => current.value?.id,
  async (id) => {
    if (!id) return;
    await nextTick();
    if (window.matchMedia("(max-width: 1100px)").matches) {
      document
        .querySelector(".image-inspector")
        ?.scrollIntoView({ block: "start" });
    }
  },
);

onMounted(async () => {
  window.addEventListener("keydown", handleKeydown);
  try {
    const auth = await api.authMe();
    user.value = auth.user;
    if (auth.user) await store.refresh();
  } finally {
    authChecked.value = true;
  }
});

onBeforeUnmount(() => {
  window.removeEventListener("keydown", handleKeydown);
});
</script>
<template>
  <div v-if="!authChecked" class="auth-stage">
    <p class="muted">Đang kiểm tra phiên đăng nhập…</p>
  </div>
  <AuthPanel v-else-if="!user" @authenticated="onAuthenticated" />
  <div v-else class="app-shell">
    <header class="app-header">
      <a class="brand" href="/"
        ><span class="brand-icon"
          ><svg viewBox="0 0 28 28" fill="none">
            <rect
              x="4"
              y="6"
              width="20"
              height="18"
              rx="5"
              stroke="currentColor"
              stroke-width="1.6"
            />
            <circle
              cx="14"
              cy="15"
              r="4.5"
              stroke="currentColor"
              stroke-width="1.6"
            />
            <path
              d="M10 3h8"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            /></svg></span
        ><span>Mây <b>Lens</b><small>HIỂU ẢNH. DUYỆT RÕ RÀNG.</small></span></a
      >
      <div class="header-path">
        <span>Không gian kiểm duyệt</span
        ><AppIcon name="right" :size="12" /><strong
          >Phân loại &amp; Moderation RBAC</strong
        >
      </div>
      <div class="header-actions">
        <details class="ai-status-menu">
          <summary
            class="topbar-ai-pill"
            :class="{ ready: workspace?.vision?.state === 'configured' }"
          >
            <i />
            <span>{{
              workspace?.vision?.state === "configured"
                ? "Cloudflare Vision sẵn sàng"
                : "Chưa cấu hình Vision AI"
            }}</span>
            <AppIcon name="down" :size="13" />
          </summary>
          <div class="ai-status-popover">
            <div class="sidebar-label">TRẠNG THÁI AI &amp; MODEL</div>
            <div class="engine-status">
              <span
                :class="{ ready: workspace?.vision?.state === 'configured' }"
              ></span>
              <div>
                <strong>Cloudflare Vision</strong
                ><small :title="workspace?.vision?.model">{{
                  workspace?.vision?.state === "configured"
                    ? workspace?.vision?.model || "Đã cấu hình"
                    : "Chưa cấu hình"
                }}</small>
              </div>
            </div>
            <div class="engine-status">
              <span class="ready"></span>
              <div>
                <strong>Kiểm tra nhanh (QR &amp; dHash)</strong
                ><small>Sẵn sàng (offline)</small>
              </div>
            </div>
          </div>
        </details>
        <span class="role-pill" :class="user.role">{{
          roleLabels[user.role]
        }}</span>
        <button
          v-if="canEditPolicy"
          type="button"
          class="text-button"
          @click="openPolicy"
        >
          Policy
        </button>
        <button
          v-if="user.role === 'admin'"
          type="button"
          class="text-button"
          @click="openTeam"
        >
          Nhóm
        </button>
        <a href="/api/docs" target="_blank" rel="noreferrer" class="api-link"
          >API<AppIcon name="external" :size="13" /></a
        >
        <button type="button" class="text-button" @click="logout">
          Đăng xuất
        </button>
        <span class="avatar" :title="`${user.name} (${user.email})`">{{
          user.name.slice(0, 1).toUpperCase()
        }}</span>
      </div>
    </header>
    <div class="app-layout">
      <aside class="sidebar">
        <div class="sidebar-label">KHÔNG GIAN ẢNH</div>
        <nav aria-label="Lọc kho ảnh">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            :class="{ active: filter === tab.id }"
            @click="filter = tab.id"
          >
            <AppIcon :name="tab.icon" :size="18" /><span>{{ tab.title }}</span
            ><b>{{ counts[tab.id] }}</b>
          </button>
        </nav>
        <footer class="sidebar-footer">
          <i></i>MÂY LENS<span>REPO 04</span>
        </footer>
      </aside>
      <main class="main-workspace">
        <div class="compact-workspace-bar">
          <div class="compact-bar-left">
            <h1>
              {{
                filter === "all"
                  ? "Kho ảnh kiểm duyệt"
                  : filter === "pending"
                    ? "Ảnh chờ duyệt"
                    : filter === "approved"
                      ? "Ảnh đã duyệt"
                      : "Ảnh đã từ chối"
              }}
            </h1>
            <div class="compact-stats">
              <span><b>{{ counts.all }}</b>/{{ workspace?.max_images ?? 60 }} ảnh</span>
              <span class="dot">·</span>
              <span><b>{{ counts.pending }}</b> chờ duyệt</span>
              <template v-if="counts.critical > 0">
                <span class="dot">·</span>
                <span class="stat-danger"><b>{{ counts.critical }}</b> khẩn cấp</span>
              </template>
              <template
                v-if="
                  (workspace?.queue_stats?.queued ?? 0) +
                    (workspace?.queue_stats?.running ?? 0) >
                  0
                "
              >
                <span class="dot">·</span>
                <span class="stat-running"
                  >Đang xử lý
                  {{
                    (workspace?.queue_stats?.queued ?? 0) +
                    (workspace?.queue_stats?.running ?? 0)
                  }}</span
                >
              </template>
            </div>
          </div>
          <div class="title-actions">
            <a
              v-if="canModerate && counts.all > 0"
              class="secondary-button"
              :href="`/api/v1/images/export/batch?format=csv&status=${filter}`"
              download
            >
              Xuất CSV
            </a>
            <button
              class="primary-button upload-primary"
              :disabled="busy || loading"
              @click="openUpload"
            >
              <AppIcon name="plus" :size="17" />Thêm ảnh
            </button>
          </div>
        </div>
        <div v-if="error" class="message-banner error" role="alert">
          <AppIcon name="info" :size="18" /><span>{{ error }}</span
          ><button
            v-if="conflict && current"
            class="text-button"
            :disabled="busy || loading"
            @click="store.select(current.id, true)"
          >
            Tải bản mới</button
          ><button
            v-else-if="!workspace"
            class="text-button"
            @click="store.refresh"
          >
            Thử kết nối lại
          </button>
        </div>
        <div v-if="notice" class="message-banner success" role="status">
          <AppIcon name="check" :size="17" />{{ notice }}
        </div>
        <div v-if="busy || loading" class="processing" role="status">
          <span></span
          >{{ busy ? "Đang xử lý…" : "Đang tải dữ liệu…" }}
        </div>
        <div class="content-layout" :class="{ 'has-selection': current }">
          <section class="gallery-area">
            <div class="compact-filter-row">
              <div class="signal-filter-bar" aria-label="Lọc theo cờ tín hiệu">
                <button
                  type="button"
                  :class="{ active: signalFilter === 'all' }"
                  @click="signalFilter = 'all'"
                >
                  Tất cả
                </button>
                <button
                  type="button"
                  :class="{ active: signalFilter === 'content' }"
                  @click="signalFilter = 'content'"
                >
                  Nội dung
                </button>
                <button
                  type="button"
                  :class="{ active: signalFilter === 'quality' }"
                  @click="signalFilter = 'quality'"
                >
                  Chất lượng
                </button>
                <button
                  type="button"
                  :class="{ active: signalFilter === 'duplicate' }"
                  @click="signalFilter = 'duplicate'"
                >
                  Gần trùng
                </button>
                <button
                  type="button"
                  :class="{ active: signalFilter === 'qr' }"
                  @click="signalFilter = 'qr'"
                >
                  Mã QR
                </button>
              </div>
              <div class="toolbar-controls">
                <select
                  class="sort-select"
                  aria-label="Sắp xếp hàng đợi"
                  :value="sortMode"
                  @change="
                    store.setSortMode(
                      ($event.target as HTMLSelectElement).value as
                        | 'priority'
                        | 'recent',
                    )
                  "
                >
                  <option value="priority">Ưu tiên rủi ro</option>
                  <option value="recent">Mới nhất</option>
                </select>
                <label class="search-field"
                  ><AppIcon name="search" :size="15" /><input
                    v-model="query"
                    placeholder="Tìm tên, nhãn…"
                    aria-label="Tìm ảnh"
                /></label>
              </div>
            </div>
            <ImageGallery
              v-if="images.length"
              :images="images"
              :selected-id="current?.id"
              :user-role="user.role"
              :disabled="busy || loading"
              @select="store.select"
              @remove="store.remove"
            />
            <div v-else-if="counts.all" class="filtered-empty">
              <AppIcon name="search" :size="28" />
              <h3>Chưa có ảnh phù hợp.</h3>
              <p>Thử đổi từ khóa hoặc bộ lọc để xem lại kho ảnh.</p>
            </div>
            <div v-else class="empty-hero">
              <div class="empty-lens">
                <span></span
                ><svg viewBox="0 0 90 90" fill="none">
                  <rect
                    x="16"
                    y="22"
                    width="58"
                    height="48"
                    rx="13"
                    stroke="currentColor"
                    stroke-width="2"
                  />
                  <circle
                    cx="45"
                    cy="46"
                    r="13"
                    stroke="currentColor"
                    stroke-width="2"
                  />
                  <circle
                    cx="45"
                    cy="46"
                    r="6"
                    fill="currentColor"
                    opacity=".15"
                  />
                  <path
                    d="M34 15h22"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                  /></svg
                ><i><AppIcon name="spark" :size="20" /></i>
              </div>
              <span class="section-label">MỘT KHÔNG GIAN ĐỂ NHÌN KỸ HƠN</span>
              <h2>Từ hình ảnh đến sự thấu hiểu.</h2>
              <p>
                Thêm ảnh đầu tiên, xem model gợi ý và<br
                  class="desktop-break"
                />
                giữ quyết định cuối cùng trong tay bạn.
              </p>
              <button
                class="primary-button"
                :disabled="busy || loading"
                @click="openUpload"
              >
                <AppIcon name="upload" :size="17" />Thêm ảnh đầu tiên<AppIcon
                  name="right"
                  :size="14"
                />
              </button>
              <div class="simple-flow">
                <span>01<b>Phân tích &amp; dHash</b></span
                ><i></i><span>02<b>Xếp ưu tiên rủi ro</b></span
                ><i></i><span>03<b>Quyết định theo RBAC</b></span>
              </div>
            </div>
            <details class="sample-section sample-drawer" :open="counts.all === 0">
              <summary class="sample-drawer-summary">
                <span>Thử nhanh với ảnh mẫu có sẵn ({{ workspace?.samples.length ?? 4 }})</span>
              </summary>
              <div class="sample-grid">
                <button
                  v-for="sample in workspace?.samples ?? []"
                  :key="sample.id"
                  :disabled="busy || loading"
                  @click="store.sample(sample.id)"
                >
                  <span class="sample-photo"
                    ><img
                      :src="`/api/v1/samples/${sample.id}/preview`"
                      :alt="sample.title"
                      loading="lazy" /><span
                      v-if="sample.id === 'dark' || sample.id === 'blurred'"
                      class="sample-variant"
                      >{{
                        sample.id === "dark" ? "THIẾU SÁNG" : "LÀM MỜ"
                      }}</span
                    ><span class="sample-arrow"
                      ><AppIcon name="right" :size="15" /></span></span
                  ><strong>{{ sample.title }}</strong>
                </button>
              </div>
            </details>
          </section>
          <ImageInspector
            v-if="current"
            :key="current.id"
            :image="current"
            :draft="draft"
            :disabled="busy || loading"
            :dirty="dirty"
            :can-save="canSave"
            :can-moderate="canModerate"
            :can-delete="store.canDelete(current)"
            :vision-configured="workspace?.vision?.state === 'configured'"
            @edit="edit"
            @close="store.close"
            @save="store.save"
            @reanalyze="store.reanalyze"
            @escalate-vision="store.escalateVision"
            @retry-job="store.retryJob"
            @remove="store.remove()"
            @reload="store.select(current.id, true)"
          />
        </div>
        <footer class="workspace-footer">
          <span>Mây Lens<span>·</span>Nhìn rõ hơn, quyết định tốt hơn.</span
          ><span
            >Policy {{ workspace?.policy?.version ?? "local-v2" }} · Phím tắt
            J/K chuyển ảnh, A/R chọn quyết định.</span
          >
        </footer>
      </main>
    </div>
    <UploadDialog
      :open="uploadOpen"
      :busy="busy"
      :server-error="error"
      @close="uploadOpen = false"
      @upload="upload"
      @upload-many="uploadMany"
    />
    <div v-if="teamOpen" class="modal-backdrop" @click.self="teamOpen = false">
      <section class="modal-card" aria-label="Quản lý thành viên kho">
        <div class="modal-head">
          <div>
            <span class="eyebrow">PHÂN QUYỀN RBAC</span>
            <h2>Thành viên kho ảnh</h2>
          </div>
          <button
            type="button"
            class="icon-button"
            aria-label="Đóng"
            @click="teamOpen = false"
          >
            <AppIcon name="close" :size="18" />
          </button>
        </div>
        <ul class="team-list">
          <li v-for="member in teamMembers" :key="member.id">
            <span>{{ member.name }} ({{ member.email }})</span>
            <span class="role-pill" :class="member.role">{{
              roleLabels[member.role]
            }}</span>
          </li>
        </ul>
        <form class="modal-form" @submit.prevent="createTeamMember">
          <h3>Thêm thành viên mới</h3>
          <input v-model="teamName" placeholder="Họ tên" required />
          <input v-model="teamEmail" type="email" placeholder="Email" required />
          <input
            v-model="teamPassword"
            type="password"
            minlength="8"
            placeholder="Mật khẩu (>= 8 ký tự)"
            required
          />
          <select v-model="teamRole">
            <option value="uploader">Tải ảnh (uploader — không được duyệt)</option>
            <option value="moderator">Kiểm duyệt viên (moderator)</option>
            <option value="admin">Quản trị viên (admin)</option>
          </select>
          <p v-if="teamError" class="inline-error">{{ teamError }}</p>
          <button class="primary-button" type="submit" :disabled="teamBusy">
            {{ teamBusy ? "Đang tạo…" : "Thêm vào kho" }}
          </button>
        </form>
      </section>
    </div>
    <div
      v-if="policyOpen"
      class="modal-backdrop"
      @click.self="policyOpen = false"
    >
      <section class="modal-card" aria-label="Cấu hình ngưỡng Policy">
        <div class="modal-head">
          <div>
            <span class="eyebrow">POLICY ĐỘNG · ADMIN</span>
            <h2>Ngưỡng kiểm duyệt của kho</h2>
          </div>
          <button
            type="button"
            class="icon-button"
            aria-label="Đóng"
            @click="policyOpen = false"
          >
            <AppIcon name="close" :size="18" />
          </button>
        </div>
        <form class="modal-form policy-grid" @submit.prevent="savePolicy">
          <label>
            <span>Cạnh ngắn tối thiểu (px)</span>
            <input
              v-model.number="policyForm.min_short_side"
              type="number"
              min="64"
              max="2000"
              required
            />
          </label>
          <label>
            <span>Ngưỡng mờ (Laplacian)</span>
            <input
              v-model.number="policyForm.blur_threshold"
              type="number"
              min="5"
              max="500"
              step="1"
              required
            />
          </label>
          <label>
            <span>Ngưỡng ảnh tối (0–255)</span>
            <input
              v-model.number="policyForm.dark_brightness"
              type="number"
              min="5"
              max="120"
              step="1"
              required
            />
          </label>
          <label>
            <span>Ngưỡng cháy sáng (0–255)</span>
            <input
              v-model.number="policyForm.bright_brightness"
              type="number"
              min="150"
              max="252"
              step="1"
              required
            />
          </label>
          <label>
            <span>Ngưỡng NSFW local (0–1)</span>
            <input
              v-model.number="policyForm.nsfw_review_threshold"
              type="number"
              min="0.1"
              max="0.99"
              step="0.05"
              required
            />
          </label>
          <label>
            <span>Khoảng cách dHash trùng (bit)</span>
            <input
              v-model.number="policyForm.phash_max_distance"
              type="number"
              min="0"
              max="20"
              step="1"
              required
            />
          </label>
          <label class="full-span">
            <span>Chế độ Tầng 2 Vision AI (Gating)</span>
            <select v-model="policyForm.vision_mode">
              <option
                v-for="(label, mode) in visionModeLabels"
                :key="mode"
                :value="mode"
              >
                {{ label }}
              </option>
            </select>
          </label>
          <label class="full-span policy-checkbox">
            <input
              v-model="policyForm.auto_approve_low_risk"
              type="checkbox"
            />
            <span
              >Tự động duyệt <strong>Làn Xanh</strong> (chỉ khi đã xác nhận an
              toàn rõ, không lỗi chất lượng, không QR/trùng lặp; Moderator vẫn
              ghi đè được)</span
            >
          </label>
          <button
            class="primary-button full-span"
            type="submit"
            :disabled="busy"
          >
            {{ busy ? "Đang lưu…" : "Lưu ngưỡng Policy" }}
          </button>
        </form>
      </section>
    </div>
  </div>
</template>
