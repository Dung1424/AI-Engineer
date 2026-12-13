<script setup lang="ts">
import { ref } from "vue";
import { RouterLink, RouterView } from "vue-router";
import { user, logout } from "../../services/auth";
import AppIcon from "../../components/AppIcon.vue";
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
  <div class="admin-layout">
    <aside class="admin-sidebar">
      <RouterLink class="store-wordmark" to="/admin/products"
        >mây<span>KHU QUẢN TRỊ</span></RouterLink
      >
      <p class="sidebar-caption">QUẢN LÝ CỬA HÀNG</p>
      <nav aria-label="Quản trị">
        <RouterLink to="/admin/products"
          ><AppIcon name="box" :size="19" /> Sản phẩm</RouterLink
        ><RouterLink to="/admin/orders"
          ><AppIcon name="bag" :size="19" /> Đơn hàng</RouterLink
        ><RouterLink to="/admin/policies"
          ><AppIcon name="book" :size="19" /> Chính sách</RouterLink
        >
        <RouterLink to="/staff"
          ><AppIcon name="headphones" :size="19" /> Hỗ trợ khách
          hàng</RouterLink
        >
      </nav>
      <div class="admin-sidebar-footer">
        <span class="workspace-avatar"><AppIcon name="user" :size="20" /></span
        ><small>Quản trị viên</small>
        <p>{{ user?.email }}</p>
        <button @click="signOut">
          <AppIcon name="logout" :size="16" />Đăng xuất
        </button>
      </div>
    </aside>
    <main class="admin-main">
      <header class="admin-topbar">
        <span class="workspace-breadcrumb"
          ><AppIcon name="grid" :size="17" /> Mây Store <span>/</span> Quản
          trị</span
        ><span class="workspace-environment"
          ><span></span>Cửa hàng thực hành</span
        >
      </header>
      <p v-if="error" class="commerce-alert" role="alert">{{ error }}</p>
      <div class="admin-content"><RouterView /></div>
    </main>
  </div>
</template>
