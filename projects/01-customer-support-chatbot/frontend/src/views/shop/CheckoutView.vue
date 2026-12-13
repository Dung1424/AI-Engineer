<script setup lang="ts">
import { computed, reactive, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import StoreNav from "../../components/StoreNav.vue";
import PurchaseProgress from "../../components/PurchaseProgress.vue";
import { user } from "../../services/auth";
import { ApiError } from "../../services/api";
import { commerce, money } from "../../services/commerce";
import { useCart } from "../../composables/useCart";
const cart = useCart();
const router = useRouter();
const form = reactive({
  recipient_name: cart.pending.value?.recipient_name ?? "",
  phone: cart.pending.value?.phone ?? "",
  address: cart.pending.value?.address ?? "",
  payment_method:
    cart.pending.value?.payment_method ?? ("cod" as "cod" | "demo"),
});
const busy = ref(false);
const error = ref("");
const priceChanged = ref(false);
const locked = computed(() => busy.value || !!cart.pending.value);
async function submit() {
  if (busy.value || !cart.count.value) return;
  const account = user.value?.id;
  busy.value = true;
  error.value = "";
  cart.pending.value ??= {
    ...form,
    request_id: crypto.randomUUID(),
    items: cart.lines.value.map((row) => ({
      product_id: row.product.id,
      quantity: row.quantity,
      price_vnd: row.product.price_vnd,
    })),
  };
  try {
    const order = await commerce.checkout(cart.pending.value);
    if (account !== user.value?.id) return;
    cart.clear();
    await router.replace(`/orders/${order.code}`);
  } catch (cause) {
    if (account !== user.value?.id) return;
    error.value =
      cause instanceof Error
        ? cause.message
        : "Chưa đặt được hàng. Vui lòng thử lại.";
    if (
      cause instanceof ApiError &&
      cause.code !== "network_error" &&
      !["internal_error", "http_error"].includes(cause.code)
    ) {
      cart.pending.value = null;
      priceChanged.value =
        cause.code === "price_changed" || cause.code === "product_unavailable";
    } else error.value += " Hãy thử lại cùng đơn này để tránh đặt trùng.";
  } finally {
    busy.value = false;
  }
}
async function refresh() {
  busy.value = true;
  try {
    await cart.refresh();
    priceChanged.value = false;
    error.value = "Giỏ hàng đã cập nhật. Kiểm tra giá rồi xác nhận lại nhé.";
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa cập nhật được giá.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="commerce-page">
    <StoreNav />
    <main class="store-content compact-content">
      <PurchaseProgress step="checkout" />
      <p class="eyebrow">CHỈ CÒN MỘT BƯỚC NHỎ</p>
      <h1>Hoàn tất đơn hàng</h1>
      <p class="page-description">
        Kiểm tra thông tin để Mây gửi những món đồ đến đúng nơi nhé.
      </p>
      <div v-if="error" class="commerce-alert" role="alert">
        {{ error
        }}<button v-if="priceChanged" :disabled="busy" @click="refresh">
          Cập nhật giỏ hàng
        </button>
      </div>
      <p v-if="cart.pending.value && !busy" class="notice-card">
        Đang chờ xác nhận đơn vừa gửi. Thử lại sẽ dùng cùng mã yêu cầu và không
        tạo đơn trùng.
      </p>
      <form
        v-if="cart.count.value"
        class="checkout-layout"
        @submit.prevent="submit"
      >
        <section class="surface-card form-stack">
          <h2>Thông tin nhận hàng</h2>
          <fieldset :disabled="locked">
            <label
              >Họ và tên<input
                v-model="form.recipient_name"
                autocomplete="name"
                minlength="2"
                maxlength="100"
                required /></label
            ><label
              >Số điện thoại<input
                v-model="form.phone"
                autocomplete="tel"
                type="tel"
                pattern="[+0-9 \(\)\-]{8,30}"
                required /></label
            ><label
              >Địa chỉ nhận hàng<textarea
                v-model="form.address"
                autocomplete="street-address"
                rows="3"
                minlength="8"
                maxlength="500"
                required
              ></textarea>
            </label>
            <h2>Phương thức thanh toán</h2>
            <label class="payment-option"
              ><input
                v-model="form.payment_method"
                type="radio"
                value="cod"
              /><span
                ><strong>Thanh toán khi nhận hàng</strong
                ><small>Chưa thanh toán khi đặt đơn.</small></span
              ></label
            ><label class="payment-option"
              ><input
                v-model="form.payment_method"
                type="radio"
                value="demo"
              /><span
                ><strong>Thanh toán mô phỏng</strong
                ><small>Chỉ thực hành, không thu tiền thật.</small></span
              ></label
            >
          </fieldset>
        </section>
        <aside class="surface-card order-summary">
          <h2>Đơn hàng của bạn</h2>
          <div
            v-for="row in cart.lines.value"
            :key="row.product.id"
            class="summary-line"
          >
            <span
              >{{ row.product.name }} × {{ row.quantity }}
              <small v-if="!row.product.active">(đã ngừng bán)</small></span
            ><strong>{{ money(row.product.price_vnd * row.quantity) }}</strong>
          </div>
          <dl>
            <div>
              <dt>Giao hàng</dt>
              <dd>
                {{
                  cart.shipping.value ? money(cart.shipping.value) : "Miễn phí"
                }}
              </dd>
            </div>
            <div class="summary-total">
              <dt>Tổng cộng</dt>
              <dd>{{ money(cart.total.value) }}</dd>
            </div>
          </dl>
          <button
            class="primary-button"
            :disabled="
              busy ||
              priceChanged ||
              cart.lines.value.some((row) => !row.product.active)
            "
          >
            {{
              busy
                ? "Đang xác nhận…"
                : cart.pending.value
                  ? "Thử lại đơn vừa gửi"
                  : "Xác nhận đặt hàng"
            }}
          </button>
          <p class="muted">
            Cửa hàng thực hành. Không nhập thông tin thẻ, mật khẩu hoặc OTP.
          </p>
        </aside>
      </form>
      <section v-else class="empty-card">
        <p>Chưa có sản phẩm trong giỏ.</p>
        <RouterLink to="/shop" class="primary-button">Chọn sản phẩm</RouterLink>
      </section>
      <RouterLink class="back-link" to="/cart">← Trở lại giỏ hàng</RouterLink>
    </main>
  </div>
</template>
