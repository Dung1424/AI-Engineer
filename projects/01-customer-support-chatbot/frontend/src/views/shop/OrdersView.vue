<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import StoreNav from "../../components/StoreNav.vue";
import AppIcon from "../../components/AppIcon.vue";
import OrderDetail from "../../components/OrderDetail.vue";
import { commerce, money, type Order } from "../../services/commerce";
const route = useRoute();
const rows = ref<Order[]>([]);
const selected = ref<Order | null>(null);
const offset = ref(0);
const total = ref(0);
const loading = ref(true);
const error = ref("");
let generation = 0;
async function load() {
  const token = ++generation;
  loading.value = true;
  error.value = "";
  selected.value = null;
  try {
    if (route.params.code) {
      const result = await commerce.order(String(route.params.code));
      if (token === generation) selected.value = result;
    } else {
      const result = await commerce.orders(offset.value);
      if (token === generation) {
        rows.value = result.items;
        total.value = result.total;
      }
    }
  } catch (cause) {
    if (token === generation)
      error.value =
        cause instanceof Error ? cause.message : "Chưa tải được đơn hàng.";
  } finally {
    if (token === generation) loading.value = false;
  }
}
watch(() => route.params.code, load);
onMounted(load);
</script>
<template>
  <div class="commerce-page">
    <StoreNav />
    <main class="store-content compact-content">
      <p class="eyebrow">MỌI THỨ Ở ĐÂY, ĐỂ BẠN YÊN TÂM</p>
      <h1>
        {{ route.params.code ? "Chi tiết đơn hàng" : "Đơn hàng của tôi" }}
      </h1>
      <p class="page-description">
        Theo dõi hành trình những món đồ nhỏ của bạn cùng Mây.
      </p>
      <p v-if="error" class="commerce-alert" role="alert">
        {{ error }} <button @click="load">Thử lại</button>
      </p>
      <p v-if="loading" class="empty-card" role="status">Đang tải đơn hàng…</p>
      <OrderDetail v-else-if="selected" :order="selected" />
      <section v-else-if="!error">
        <div v-if="rows.length" class="order-list">
          <RouterLink
            v-for="order in rows"
            :key="order.code"
            :to="`/orders/${order.code}`"
            class="surface-card order-list-row"
            ><span class="order-row-icon"
              ><AppIcon name="box" :size="22"
            /></span>
            <div>
              <strong>{{ order.code }}</strong>
              <p>{{ order.description }}</p>
            </div>
            <span class="status-pill" :class="order.fulfillment_status">{{
              order.status
            }}</span><strong>{{ money(order.total_vnd) }}</strong
            ><span>→</span></RouterLink
          >
        </div>
        <div v-else class="empty-card">
          <span class="empty-state-icon"
            ><AppIcon name="box" :size="29"
          /></span>
          <h2>Bạn chưa có đơn hàng nào</h2>
          <RouterLink to="/shop" class="primary-button"
            >Ghé cửa hàng</RouterLink
          >
        </div>
        <div v-if="total > 12" class="pagination">
          <button
            :disabled="!offset"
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
            :disabled="offset + 12 >= total"
            @click="
              offset += 12;
              load();
            "
          >
            Sau →
          </button>
        </div>
      </section>
      <RouterLink v-if="route.params.code" to="/orders" class="back-link"
        >← Tất cả đơn hàng</RouterLink
      >
    </main>
  </div>
</template>
