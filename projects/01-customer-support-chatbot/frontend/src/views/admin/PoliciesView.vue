<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  commerce,
  type ManagedPolicy,
  type Section,
} from "../../services/commerce";
const rows = ref<ManagedPolicy[]>([]);
const editing = ref<ManagedPolicy | null>(null);
const formOpen = ref(false);
const loading = ref(true);
const busy = ref(false);
const error = ref("");
const notice = ref("");
const form = reactive({ code: "", title: "", sections: [] as Section[] });
async function load() {
  loading.value = true;
  error.value = "";
  try {
    rows.value = (await commerce.policies()).items;
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được chính sách.";
  } finally {
    loading.value = false;
  }
}
function edit(row?: ManagedPolicy) {
  editing.value = row ?? null;
  const latest = row?.history[0];
  Object.assign(form, {
    code: row?.code ?? "",
    title: latest?.title ?? "",
    sections: latest
      ? latest.sections.map((section) => ({ ...section }))
      : [{ id: "overview", title: "Nội dung", content: "" }],
  });
  formOpen.value = true;
}
function addSection() {
  form.sections.push({
    id: `section-${crypto.randomUUID().slice(0, 8)}`,
    title: "",
    content: "",
  });
}
async function save() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    const saved = await commerce.savePolicy(
      {
        ...form,
        ...(editing.value ? { revision: editing.value.revision } : {}),
      },
      editing.value?.code,
    );
    formOpen.value = false;
    notice.value = "Đã lưu bản nháp. Chọn công bố khi nội dung sẵn sàng.";
    await load();
    editing.value = saved;
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa lưu được chính sách.";
  } finally {
    busy.value = false;
  }
}
async function publish(row: ManagedPolicy, number: number) {
  if (
    busy.value ||
    !window.confirm(
      `Công bố phiên bản ${number} của ${row.code}? Khách và chatbot sẽ sử dụng nội dung này.`,
    )
  )
    return;
  busy.value = true;
  error.value = "";
  try {
    await commerce.publish(row, number);
    notice.value = "Đã công bố. Nội dung mới đã sẵn sàng cho khách và chatbot.";
    await load();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Chưa công bố được.";
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <div>
    <div class="section-heading admin-heading">
      <div>
        <p class="eyebrow">THÔNG TIN RÕ RÀNG, HỖ TRỢ NHẤT QUÁN</p>
        <h1>Chính sách cửa hàng</h1>
        <p>Soạn bản nháp, kiểm tra nội dung rồi công bố cho khách.</p>
      </div>
      <button class="primary-button" :disabled="busy" @click="edit()">
        + Thêm chính sách
      </button>
    </div>
    <p v-if="error" class="commerce-alert" role="alert">
      {{ error }}
      <button
        :disabled="busy"
        @click="
          formOpen = false;
          load();
        "
      >
        Tải lại
      </button>
    </p>
    <p v-if="notice" class="success-notice" role="status">{{ notice }}</p>
    <div :class="['admin-split', { 'has-editor': formOpen }]">
      <section class="policy-list">
        <p v-if="loading" class="empty-card">Đang tải chính sách…</p>
        <p v-else-if="!rows.length" class="empty-card">
          Chưa có chính sách. Tạo và công bố nội dung đầu tiên.
        </p>
        <article
          v-for="row in rows"
          :key="row.code"
          class="surface-card policy-card"
        >
          <div class="section-heading">
            <div>
              <p class="eyebrow">{{ row.code }}</p>
              <h2>{{ row.history[0]?.title }}</h2>
            </div>
            <span class="status-pill">{{
              row.published_revision
                ? `Đang dùng bản ${row.published_revision}`
                : "Chưa công bố"
            }}</span>
          </div>
          <button class="text-button" :disabled="busy" @click="edit(row)">
            Soạn bản nháp mới →
          </button>
          <details
            v-for="version in row.history"
            :key="version.id"
            class="policy-history"
          >
            <summary>
              Phiên bản {{ version.number }} ·
              {{
                version.number === row.published_revision
                  ? "Đang công bố"
                  : "Bản lưu"
              }}
              <span>{{
                new Date(version.created_at).toLocaleDateString("vi-VN")
              }}</span>
            </summary>
            <h3>{{ version.title }}</h3>
            <section v-for="section in version.sections" :key="section.id">
              <h4>{{ section.title }}</h4>
              <p>{{ section.content }}</p>
            </section>
            <button
              v-if="version.number !== row.published_revision"
              class="outline-button"
              :disabled="busy"
              @click="publish(row, version.number)"
            >
              Công bố phiên bản này
            </button>
          </details>
        </article>
      </section>
      <form
        v-if="formOpen"
        class="surface-card form-stack editor-panel"
        @submit.prevent="save"
      >
        <div class="section-heading">
          <h2>{{ editing ? "Soạn bản nháp mới" : "Chính sách mới" }}</h2>
          <button
            type="button"
            class="text-button"
            :disabled="busy"
            @click="formOpen = false"
          >
            Đóng
          </button>
        </div>
        <fieldset :disabled="busy">
          <label
            >Mã chính sách<input
              v-model="form.code"
              pattern="[a-z][a-z0-9_\-]{0,39}"
              :disabled="!!editing"
              required /></label
          ><label
            >Tiêu đề<input v-model="form.title" maxlength="120" required
          /></label>
          <section
            v-for="(section, index) in form.sections"
            :key="index"
            class="policy-section-editor"
          >
            <label
              >Tiêu đề mục<input
                v-model="section.title"
                maxlength="120"
                required /></label
            ><label
              >Nội dung<textarea
                v-model="section.content"
                rows="6"
                maxlength="3000"
                required
              ></textarea></label
            ><button
              v-if="form.sections.length > 1"
              type="button"
              class="text-button"
              @click="form.sections.splice(index, 1)"
            >
              Xóa mục
            </button>
          </section>
          <button
            v-if="form.sections.length < 4"
            type="button"
            class="text-button"
            @click="addSection"
          >
            + Thêm mục
          </button>
        </fieldset>
        <p class="muted">Lưu bản nháp giữ nguyên chính sách đang công bố.</p>
        <button class="primary-button" :disabled="busy">
          {{ busy ? "Đang lưu…" : "Lưu bản nháp" }}
        </button>
      </form>
    </div>
  </div>
</template>
