<script setup lang="ts">
import { ref } from "vue";
import { api } from "../services/api";
import type { UserAccount } from "../types";
import AppIcon from "./AppIcon.vue";

const emit = defineEmits<{ authenticated: [UserAccount] }>();

const mode = ref<"login" | "register">("login");
const email = ref("");
const name = ref("");
const password = ref("");
const busy = ref(false);
const error = ref("");

async function submit() {
  error.value = "";
  busy.value = true;
  try {
    const state =
      mode.value === "login"
        ? await api.login(email.value.trim(), password.value)
        : await api.register(
            email.value.trim(),
            name.value.trim(),
            password.value,
          );
    if (state.user) emit("authenticated", state.user);
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Không thể xác thực lúc này.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="auth-stage">
    <section class="auth-card" aria-label="Đăng nhập Mây Lens">
      <div class="auth-brand">
        <span class="brand-icon"><AppIcon name="shield" :size="22" /></span>
        <div>
          <strong>Mây Lens</strong>
          <small>PHÂN LOẠI & KIỂM DUYỆT ẢNH · RBAC</small>
        </div>
      </div>
      <div class="auth-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'login'"
          :class="{ active: mode === 'login' }"
          @click="mode = 'login'"
        >
          Đăng nhập
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'register'"
          :class="{ active: mode === 'register' }"
          @click="mode = 'register'"
        >
          Tạo kho Admin mới
        </button>
      </div>
      <form class="auth-form" @submit.prevent="submit">
        <label v-if="mode === 'register'">
          <span>Họ tên</span>
          <input
            v-model="name"
            type="text"
            required
            maxlength="80"
            placeholder="Ví dụ: Quản trị kiểm duyệt"
          />
        </label>
        <label>
          <span>Email</span>
          <input
            v-model="email"
            type="email"
            required
            autocomplete="username"
            placeholder="admin@may.vn"
          />
        </label>
        <label>
          <span>Mật khẩu</span>
          <input
            v-model="password"
            type="password"
            required
            minlength="8"
            autocomplete="current-password"
            placeholder="Ít nhất 8 ký tự"
          />
        </label>
        <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
        <button class="primary-button auth-submit" type="submit" :disabled="busy">
          {{
            busy
              ? "Đang xác thực…"
              : mode === "login"
                ? "Đăng nhập vào kho ảnh"
                : "Đăng ký & mở kho ảnh"
          }}
        </button>
      </form>
      <p class="auth-hint">
        Tài khoản đăng ký đầu tiên nhận vai trò <strong>Quản trị (admin)</strong>
        và có thể thêm thành viên <code>moderator</code> hoặc
        <code>uploader</code> trong mục <strong>Nhóm</strong>.
      </p>
    </section>
  </main>
</template>
