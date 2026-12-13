<script setup lang="ts">
import { RouterLink } from "vue-router";
import { money, paymentLabel, type Order } from "../services/commerce";
defineProps<{ order: Order; admin?: boolean }>();
function openSupport() {
  window.dispatchEvent(new Event("support-widget-open"));
}
</script>
<template>
  <section class="surface-card order-detail">
    <div class="section-heading">
      <div>
        <p class="eyebrow">THÔNG TIN ĐƠN HÀNG</p>
        <h2>{{ order.code }}</h2>
      </div>
      <span class="status-pill" :class="order.fulfillment_status">{{
        order.status
      }}</span>
    </div>
    <p v-if="order.is_fixture" class="notice-card">
      Đơn mẫu dùng để thực hành.
    </p>
    <div v-if="order.items.length" class="order-lines">
      <div
        v-for="item in order.items"
        :key="item.product_id"
        class="summary-line"
      >
        <span>{{ item.name }} × {{ item.quantity }}</span
        ><strong>{{ money(item.price_vnd * item.quantity) }}</strong>
      </div>
    </div>
    <p v-else>{{ order.description }}</p>
    <dl>
      <div>
        <dt>Phí giao hàng</dt>
        <dd>{{ money(order.shipping_fee) }}</dd>
      </div>
      <div class="summary-total">
        <dt>Tổng cộng</dt>
        <dd>{{ money(order.total_vnd) }}</dd>
      </div>
      <div>
        <dt>Thanh toán</dt>
        <dd>{{ paymentLabel(order) }}</dd>
      </div>
      <div>
        <dt>Dự kiến giao</dt>
        <dd>{{ order.expected_delivery || "Chờ xác nhận" }}</dd>
      </div>
      <div v-if="order.recipient_name">
        <dt>Người nhận</dt>
        <dd>
          {{ order.recipient_name }} · {{ order.phone }}<br />{{
            order.address
          }}
        </dd>
      </div>
    </dl>
    <RouterLink
      v-if="!admin"
      @click="openSupport"
      :to="{
        path: `/orders/${order.code}`,
        query: { support: 'open', order_code: order.code },
      }"
      class="outline-button"
      >Cần hỗ trợ đơn {{ order.code }}? →</RouterLink
    >
  </section>
</template>
