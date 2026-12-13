<script setup lang="ts">
import { ref } from "vue";
import { RouterLink } from "vue-router";
import AppIcon from "./AppIcon.vue";
import { user, logout } from "../services/auth";
import { useCart } from "../composables/useCart";
const { count } = useCart();
const error = ref("");
async function signOut() {
  try {
    await logout();
  } catch {
    error.value = "Chưa đăng xuất được. Thử lại nhé.";
  }
}
</script>
<template>
  <header class="store-nav">
    <RouterLink class="store-wordmark" to="/shop" aria-label="Mây — Trang chủ"
      >mây<span>ĐỒ NHỎ, NIỀM VUI LỚN</span></RouterLink
    >
    <nav aria-label="Điều hướng khách hàng">
      <RouterLink to="/shop">Cửa hàng</RouterLink
      ><RouterLink to="/orders">Đơn của tôi</RouterLink>
    </nav>
    <div class="store-nav-end">
      <RouterLink
        class="cart-link"
        to="/cart"
        :aria-label="`Giỏ hàng, ${count} sản phẩm`"
        ><AppIcon name="bag" :size="18" /><span>Giỏ hàng</span>
        <b>{{ count }}</b></RouterLink
      >
      <button v-if="user" class="nav-account" @click="signOut">
        <AppIcon name="logout" :size="17" /><span>Đăng xuất</span></button
      ><RouterLink v-else class="nav-account" to="/login"
        ><AppIcon name="user" :size="17" />Đăng nhập</RouterLink
      >
    </div>
  </header>
  <p v-if="error" class="error-banner" role="alert">{{ error }}</p>
</template>
