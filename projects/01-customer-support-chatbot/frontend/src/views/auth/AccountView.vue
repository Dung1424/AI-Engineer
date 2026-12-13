<script setup lang="ts">
import { ref } from "vue";
import { logout as logoutSession, user } from "../../services/auth";
const error = ref("");
async function logout() {
  try {
    await logoutSession();
  } catch {
    error.value = "Chưa đăng xuất được. Vui lòng thử lại.";
  }
}
</script>
<template>
  <main class="auth-page">
    <section class="auth-card">
      <p v-if="error" role="alert">{{ error }}</p>
      <h1>Tài khoản của bạn</h1>
      <p>{{ user?.email }}</p>
      <p>{{ user?.role === "admin" ? "Quản trị viên" : "Nhân viên hỗ trợ" }}</p>
      <p>Chức năng dành cho vai trò này sẽ có trong bản tiếp theo.</p>
      <button class="primary-button" @click="logout">Đăng xuất</button>
    </section>
  </main>
</template>
