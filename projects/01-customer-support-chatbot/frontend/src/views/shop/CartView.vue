<script setup lang="ts">
import { ref } from "vue";
import { RouterLink } from "vue-router";
import StoreNav from "../../components/StoreNav.vue";
import PurchaseProgress from "../../components/PurchaseProgress.vue";
import AppIcon from "../../components/AppIcon.vue";
import { money } from "../../services/commerce";
import { useCart } from "../../composables/useCart";
const cart = useCart();
const error = ref("");
const busy = ref(false);
async function refresh() {
  busy.value = true;
  try {
    await cart.refresh();
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa cập nhật được giỏ.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="commerce-page">
    <StoreNav />
    <main class="store-content compact-content">
      <PurchaseProgress step="cart" />
      <p class="eyebrow">GIỮ LẠI NHỮNG ĐIỀU BẠN THÍCH</p>
      <h1>Giỏ hàng của bạn</h1>
      <p class="page-description">
        Những món nhỏ bạn đã chọn, sẵn sàng cho một ngày vui hơn.
      </p>
      <p v-if="error" class="commerce-alert" role="alert">{{ error }}</p>
      <div v-if="cart.count.value" class="checkout-layout">
        <section class="surface-card">
          <article
            v-for="row in cart.lines.value"
            :key="row.product.id"
            class="cart-row"
          >
            <img
              v-if="row.product.image_url"
              :src="row.product.image_url"
              :alt="row.product.name"
              referrerpolicy="no-referrer"
            />
            <div class="cart-row-info">
              <h2>{{ row.product.name }}</h2>
              <p>{{ money(row.product.price_vnd) }}</p>
              <p v-if="!row.product.active" class="field-error">
                Sản phẩm đã ngừng bán. Vui lòng xóa khỏi giỏ.
              </p>
            </div>
            <label class="quantity-label"
              >Số lượng<input
                type="number"
                min="1"
                max="99"
                :disabled="!!cart.pending.value"
                :value="row.quantity"
                @change="
                  cart.quantity(
                    row.product.id,
                    Number(($event.target as HTMLInputElement).value),
                  )
                " /></label
            ><button
              class="text-button"
              :disabled="!!cart.pending.value"
              @click="cart.remove(row.product.id)"
            >
              Xóa
            </button>
          </article>
          <button
            class="text-button"
            :disabled="busy || !!cart.pending.value"
            @click="refresh"
          >
            Cập nhật giá và tình trạng sản phẩm
          </button>
        </section>
        <aside class="surface-card order-summary">
          <h2>Tóm tắt đơn hàng</h2>
          <dl>
            <div>
              <dt>Tạm tính</dt>
              <dd>{{ money(cart.subtotal.value) }}</dd>
            </div>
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
          <RouterLink
            v-if="cart.lines.value.every((row) => row.product.active)"
            class="primary-button"
            to="/checkout"
            >{{
              cart.pending.value ? "Kiểm tra đơn vừa gửi" : "Tiến hành đặt hàng"
            }}
            →</RouterLink
          >
          <p class="muted">Miễn phí giao hàng cho đơn từ 500.000đ.</p>
        </aside>
      </div>
      <section v-else class="empty-card">
        <span class="empty-state-icon"><AppIcon name="bag" :size="29" /></span>
        <h2>Giỏ hàng đang trống</h2>
        <p>Chọn một món nhỏ làm ngày của bạn vui hơn.</p>
        <RouterLink class="primary-button" to="/shop"
          >Khám phá cửa hàng</RouterLink
        >
      </section>
      <RouterLink class="back-link" to="/shop">← Tiếp tục mua sắm</RouterLink>
    </main>
  </div>
</template>
