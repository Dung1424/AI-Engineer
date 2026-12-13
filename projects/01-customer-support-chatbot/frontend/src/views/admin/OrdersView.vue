<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import OrderDetail from "../../components/OrderDetail.vue";
import {
  commerce,
  money,
  type Order,
  type Product,
} from "../../services/commerce";
const rows = ref<Order[]>([]);
const selected = ref<Order | null>(null);
const total = ref(0);
const offset = ref(0);
const loading = ref(false);
const busy = ref(false);
const error = ref("");
const notice = ref("");
const createOpen = ref(false);
const editForm = reactive({
  fulfillment_status: "pending",
  expected_delivery: "",
  customer_id: "",
});
const statusLabels: Record<string, string> = {
  pending: "Đang chuẩn bị",
  confirmed: "Đã xác nhận",
  shipping: "Đang giao hàng",
  delivered: "Đã giao hàng",
  cancelled: "Đã hủy",
};
const transitions: Record<string, string[]> = {
  pending: ["pending", "confirmed", "cancelled"],
  confirmed: ["confirmed", "shipping", "cancelled"],
  shipping: ["shipping", "delivered"],
  delivered: ["delivered"],
  cancelled: ["cancelled"],
};
const customers = ref<{ id: string; email: string }[]>([]);
const customerQuery = ref("");
const customerOffset = ref(0);
const customerTotal = ref(0);
const customerBusy = ref(false);
const productOptions = ref<Product[]>([]);
const productOffset = ref(0);
const productTotal = ref(0);
const draft = reactive({
  customer_id: "",
  recipient_name: "",
  phone: "",
  address: "",
  payment_method: "cod" as "cod" | "demo",
  items: [] as { product_id: string; quantity: number; price_vnd: number }[],
});
const pendingCreate = ref<(typeof draft & { request_id: string }) | null>(null);
async function load() {
  loading.value = true;
  error.value = "";
  try {
    const result = await commerce.orders(offset.value, true);
    rows.value = result.items;
    total.value = result.total;
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được đơn hàng.";
  } finally {
    loading.value = false;
  }
}
function select(row: Order) {
  if (busy.value || pendingCreate.value) return;
  selected.value = row;
  createOpen.value = false;
  Object.assign(editForm, {
    fulfillment_status: row.fulfillment_status,
    expected_delivery: row.expected_delivery,
    customer_id: row.customer_id ?? "",
  });
}
async function findCustomers(reset = true) {
  customerBusy.value = true;
  try {
    if (reset) customerOffset.value = 0;
    const result = await commerce.customers(
      customerQuery.value,
      customerOffset.value,
    );
    customerTotal.value = result.total;
    customers.value = result.items;
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tìm được khách hàng.";
  } finally {
    customerBusy.value = false;
  }
}
async function loadProducts() {
  try {
    const result = await commerce.products(productOffset.value, true);
    productTotal.value = result.total;
    productOptions.value = result.items.filter((row) => row.active);
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa tải được sản phẩm.";
  }
}
async function openCreate() {
  if (busy.value) return;
  selected.value = null;
  createOpen.value = true;
  await Promise.all([findCustomers(), loadProducts()]);
}
function addProduct(product: Product) {
  const row = draft.items.find((row) => row.product_id === product.id);
  if (!row)
    draft.items.push({
      product_id: product.id,
      price_vnd: product.price_vnd,
      quantity: 1,
    });
}
async function create() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  pendingCreate.value ??= JSON.parse(
    JSON.stringify({ ...draft, request_id: crypto.randomUUID() }),
  );
  try {
    const result = await commerce.createOrder(pendingCreate.value!);
    pendingCreate.value = null;
    draft.items = [];
    createOpen.value = false;
    notice.value = `Đã tạo đơn ${result.code}.`;
    await load();
    selected.value = result;
    Object.assign(editForm, {
      fulfillment_status: result.fulfillment_status,
      expected_delivery: result.expected_delivery,
      customer_id: result.customer_id ?? "",
    });
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Chưa tạo được đơn.";
    if (
      cause &&
      typeof cause === "object" &&
      "code" in cause &&
      !["network_error", "internal_error", "http_error"].includes(
        String(cause.code),
      )
    )
      pendingCreate.value = null;
  } finally {
    busy.value = false;
  }
}
async function save() {
  if (!selected.value || busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    const result = await commerce.updateOrder(selected.value, {
      fulfillment_status: editForm.fulfillment_status,
      expected_delivery: editForm.expected_delivery,
      ...(editForm.customer_id &&
      editForm.customer_id !== selected.value.customer_id
        ? { customer_id: editForm.customer_id }
        : {}),
    });
    selected.value = result;
    notice.value = "Đã cập nhật đơn hàng.";
    await load();
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa cập nhật được đơn.";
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
        <p class="eyebrow">THEO DÕI TỪ LÚC ĐẶT ĐẾN LÚC NHẬN</p>
        <h1>
          Đơn hàng <small>{{ total }}</small>
        </h1>
        <p>Đơn khách đặt và dữ liệu chatbot tra cứu dùng chung một nguồn.</p>
      </div>
      <button class="primary-button" :disabled="busy" @click="openCreate">
        + Tạo đơn cho khách
      </button>
    </div>
    <p v-if="error" class="commerce-alert" role="alert">
      {{ error }}
      <button
        :disabled="busy || !!pendingCreate"
        @click="
          selected = null;
          load();
        "
      >
        Tải lại
      </button>
    </p>
    <p v-if="notice" class="success-notice" role="status">{{ notice }}</p>
    <div :class="['admin-split', { 'has-editor': selected || createOpen }]">
      <section class="surface-card table-card">
        <p v-if="loading" class="empty-card">Đang tải đơn…</p>
        <p v-if="!loading" class="table-scroll-hint">
          Vuốt ngang để xem đầy đủ thông tin →
        </p>
        <div
          v-if="!loading"
          class="table-scroll"
          tabindex="0"
          aria-label="Bảng đơn hàng"
        >
          <table>
            <thead>
              <tr>
                <th>Mã đơn</th>
                <th>Khách hàng</th>
                <th>Tổng tiền</th>
                <th>Trạng thái</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.code">
                <td>
                  <strong>{{ row.code }}</strong><small
                    v-if="row.is_fixture"
                    class="table-subtext"
                    >Dữ liệu mẫu</small
                  >
                </td>
                <td>{{ row.recipient_name || "Chưa có người nhận" }}</td>
                <td>{{ money(row.total_vnd) }}</td>
                <td>
                  <span class="status-pill" :class="row.fulfillment_status">{{
                    row.status
                  }}</span>
                </td>
                <td>
                  <button
                    class="text-button"
                    :disabled="busy || !!pendingCreate"
                    @click="select(row)"
                  >
                    Xem đơn
                  </button>
                </td>
              </tr>
              <tr v-if="!rows.length">
                <td colspan="5" class="empty-card">Chưa có đơn hàng.</td>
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
      <div v-if="selected" class="editor-panel">
        <OrderDetail :order="selected" admin />
        <form class="surface-card form-stack" @submit.prevent="save">
          <h2>Cập nhật đơn</h2>
          <fieldset :disabled="busy">
            <label
              >Trạng thái<select v-model="editForm.fulfillment_status">
                <option
                  v-for="status in transitions[selected.fulfillment_status]"
                  :key="status"
                  :value="status"
                >
                  {{ statusLabels[status] }}
                </option>
              </select></label
            ><label
              >Dự kiến giao<input
                v-model="editForm.expected_delivery"
                maxlength="80"
            /></label>
            <details v-if="selected.is_fixture">
              <summary>Gán đơn mẫu cho khách</summary>
              <div class="inline-search">
                <input
                  v-model="customerQuery"
                  placeholder="Tìm email khách"
                  aria-label="Tìm khách gán đơn"
                /><button
                  type="button"
                  :disabled="customerBusy"
                  @click="findCustomers()"
                >
                  Tìm
                </button>
              </div>
              <select
                v-model="editForm.customer_id"
                aria-label="Khách sở hữu đơn"
              >
                <option value="">Chưa gán</option>
                <option
                  v-for="customer in customers"
                  :key="customer.id"
                  :value="customer.id"
                >
                  {{ customer.email }}
                </option>
              </select>
            </details>
          </fieldset>
          <button class="primary-button" :disabled="busy">
            {{ busy ? "Đang lưu…" : "Lưu thay đổi" }}
          </button>
        </form>
      </div>
      <form
        v-if="createOpen"
        class="surface-card form-stack editor-panel"
        @submit.prevent="create"
      >
        <div class="section-heading">
          <h2>Tạo đơn cho khách</h2>
          <button
            type="button"
            class="text-button"
            :disabled="busy || !!pendingCreate"
            @click="createOpen = false"
          >
            Đóng
          </button>
        </div>
        <p v-if="pendingCreate" class="notice-card">
          Thử lại cùng nội dung để kiểm tra kết quả, tránh tạo đơn trùng.
        </p>
        <fieldset :disabled="busy || !!pendingCreate">
          <label
            >Tìm khách theo email
            <div class="inline-search">
              <input v-model="customerQuery" type="search" /><button
                type="button"
                :disabled="customerBusy"
                @click="findCustomers()"
              >
                Tìm
              </button>
            </div></label
          ><label
            >Khách hàng<select v-model="draft.customer_id" required>
              <option value="">Chọn khách</option>
              <option
                v-for="customer in customers"
                :key="customer.id"
                :value="customer.id"
              >
                {{ customer.email }}
              </option>
            </select></label
          >
          <div v-if="customerTotal > 20" class="pagination">
            <button
              type="button"
              :disabled="!customerOffset || customerBusy"
              @click="
                customerOffset -= 20;
                findCustomers(false);
              "
            >
              Trước</button
            ><span>{{ customerOffset + 1 }} / {{ customerTotal }}</span
            ><button
              type="button"
              :disabled="customerOffset + 20 >= customerTotal || customerBusy"
              @click="
                customerOffset += 20;
                findCustomers(false);
              "
            >
              Sau
            </button>
          </div>
          <label
            >Người nhận<input
              v-model="draft.recipient_name"
              minlength="2"
              maxlength="100"
              required /></label
          ><label
            >Điện thoại<input
              v-model="draft.phone"
              type="tel"
              pattern="[+0-9 \(\)\-]{8,30}"
              required /></label
          ><label
            >Địa chỉ<textarea
              v-model="draft.address"
              minlength="8"
              maxlength="500"
              required
            ></textarea></label
          ><label
            >Sản phẩm<select
              aria-label="Thêm sản phẩm vào đơn"
              @change="
                productOptions.find(
                  (p) => p.id === ($event.target as HTMLSelectElement).value,
                ) &&
                addProduct(
                  productOptions.find(
                    (p) => p.id === ($event.target as HTMLSelectElement).value,
                  )!,
                )
              "
            >
              <option value="">Chọn món cần thêm</option>
              <option
                v-for="product in productOptions"
                :key="product.id"
                :value="product.id"
              >
                {{ product.name }} · {{ money(product.price_vnd) }}
              </option>
            </select></label
          >
          <div v-if="productTotal > 12" class="pagination">
            <button
              type="button"
              :disabled="!productOffset"
              @click="
                productOffset -= 12;
                loadProducts();
              "
            >
              Trước</button
            ><span>{{ productOffset + 1 }} / {{ productTotal }}</span
            ><button
              type="button"
              :disabled="productOffset + 12 >= productTotal"
              @click="
                productOffset += 12;
                loadProducts();
              "
            >
              Sau
            </button>
          </div>
          <div
            v-for="(item, index) in draft.items"
            :key="item.product_id"
            class="admin-order-item"
          >
            <span>{{
              productOptions.find((p) => p.id === item.product_id)?.name ??
              item.product_id
            }}</span><input
              v-model.number="item.quantity"
              type="number"
              min="1"
              max="99"
              aria-label="Số lượng sản phẩm"
              required
            /><button
              type="button"
              class="text-button"
              @click="draft.items.splice(index, 1)"
            >
              Xóa
            </button>
          </div>
          <label
            >Thanh toán<select v-model="draft.payment_method">
              <option value="cod">COD · Chưa thanh toán</option>
              <option value="demo">Mô phỏng · Không thu tiền thật</option>
            </select></label
          >
        </fieldset>
        <button class="primary-button" :disabled="busy || !draft.items.length">
          {{
            busy
              ? "Đang tạo…"
              : pendingCreate
                ? "Thử lại cùng đơn"
                : "Tạo đơn hàng"
          }}
        </button>
      </form>
    </div>
  </div>
</template>
