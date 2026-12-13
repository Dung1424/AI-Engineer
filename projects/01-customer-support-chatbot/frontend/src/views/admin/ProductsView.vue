<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { commerce, money, type Product } from "../../services/commerce";
const rows = ref<Product[]>([]);
const total = ref(0);
const offset = ref(0);
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const notice = ref("");
const editing = ref<Product | null>(null);
const formOpen = ref(false);
const form = reactive({
  name: "",
  description: "",
  image_url: "",
  price_vnd: 100000,
  active: true,
});
async function load() {
  loading.value = true;
  error.value = "";
  try {
    const result = await commerce.products(offset.value, true);
    rows.value = result.items;
    total.value = result.total;
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được sản phẩm.";
  } finally {
    loading.value = false;
  }
}
function edit(row?: Product) {
  editing.value = row ?? null;
  Object.assign(
    form,
    row
      ? {
          name: row.name,
          description: row.description,
          image_url: row.image_url,
          price_vnd: row.price_vnd,
          active: row.active,
        }
      : {
          name: "",
          description: "",
          image_url: "",
          price_vnd: 100000,
          active: true,
        },
  );
  formOpen.value = true;
  notice.value = "";
}
async function save() {
  if (saving.value) return;
  saving.value = true;
  error.value = "";
  try {
    await commerce.saveProduct(
      {
        ...form,
        ...(editing.value ? { revision: editing.value.revision } : {}),
      },
      editing.value?.id,
    );
    formOpen.value = false;
    notice.value = "Đã lưu sản phẩm. Cửa hàng đã cập nhật.";
    await load();
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa lưu được sản phẩm.";
  } finally {
    saving.value = false;
  }
}
onMounted(load);
</script>
<template>
  <div>
    <div class="section-heading admin-heading">
      <div>
        <p class="eyebrow">BỘ SƯU TẬP CỦA CỬA HÀNG</p>
        <h1>
          Sản phẩm <small>{{ total }}</small>
        </h1>
        <p>Chăm chút từng món đồ trước khi đến tay khách.</p>
      </div>
      <button class="primary-button" :disabled="saving" @click="edit()">
        + Thêm sản phẩm
      </button>
    </div>
    <p v-if="error" class="commerce-alert" role="alert">
      {{ error }}
      <button
        :disabled="saving"
        @click="
          formOpen = false;
          load();
        "
      >
        Tải lại danh sách
      </button>
    </p>
    <p v-if="notice" class="success-notice" role="status">{{ notice }}</p>
    <div :class="['admin-split', { 'has-editor': formOpen }]">
      <section class="surface-card table-card">
        <p v-if="loading" class="empty-card">Đang tải…</p>
        <p v-if="!loading" class="table-scroll-hint">
          Vuốt ngang để xem đầy đủ thông tin →
        </p>
        <div
          v-if="!loading"
          class="table-scroll"
          tabindex="0"
          aria-label="Bảng sản phẩm"
        >
          <table>
            <thead>
              <tr>
                <th>Sản phẩm</th>
                <th>Giá bán</th>
                <th>Trạng thái</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.id">
                <td>
                  <div class="table-product">
                    <img
                      v-if="row.image_url"
                      :src="row.image_url"
                      alt=""
                      referrerpolicy="no-referrer"
                    /><strong>{{ row.name }}</strong>
                  </div>
                </td>
                <td>{{ money(row.price_vnd) }}</td>
                <td>
                  <span :class="['status-pill', { inactive: !row.active }]">{{
                    row.active ? "Đang bán" : "Ngừng bán"
                  }}</span>
                </td>
                <td>
                  <button
                    class="text-button"
                    :disabled="saving"
                    @click="edit(row)"
                  >
                    Chỉnh sửa
                  </button>
                </td>
              </tr>
              <tr v-if="!rows.length">
                <td colspan="4" class="empty-card">
                  Chưa có sản phẩm. Thêm món đầu tiên cho cửa hàng.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="total > 12" class="pagination">
          <button
            :disabled="!offset || loading"
            @click="
              offset -= 12;
              load();
            "
          >
            ← Trước</button
          ><span
            >{{ offset + 1 }}–{{ Math.min(offset + 12, total) }} /
            {{ total }}</span
          ><button
            :disabled="offset + 12 >= total || loading"
            @click="
              offset += 12;
              load();
            "
          >
            Sau →
          </button>
        </div>
      </section>
      <form
        v-if="formOpen"
        class="surface-card form-stack editor-panel"
        @submit.prevent="save"
      >
        <div class="section-heading">
          <h2>{{ editing ? "Chỉnh sửa sản phẩm" : "Sản phẩm mới" }}</h2>
          <button
            type="button"
            class="text-button"
            :disabled="saving"
            @click="formOpen = false"
          >
            Đóng
          </button>
        </div>
        <fieldset :disabled="saving">
          <label
            >Tên sản phẩm<input
              v-model="form.name"
              maxlength="120"
              required /></label
          ><label
            >Mô tả<textarea
              v-model="form.description"
              rows="4"
              maxlength="3000"
            ></textarea></label
          ><label
            >Giá bán (VND)<input
              v-model.number="form.price_vnd"
              type="number"
              min="1"
              max="100000000"
              required /></label
          ><label
            >Đường dẫn ảnh<input
              v-model="form.image_url"
              maxlength="1000"
              placeholder="https://…" /></label
          ><label class="checkbox-label"
            ><input v-model="form.active" type="checkbox" /> Đang bán trên cửa
            hàng</label
          >
        </fieldset>
        <button class="primary-button" :disabled="saving">
          {{ saving ? "Đang lưu…" : "Lưu sản phẩm" }}
        </button>
      </form>
    </div>
  </div>
</template>
