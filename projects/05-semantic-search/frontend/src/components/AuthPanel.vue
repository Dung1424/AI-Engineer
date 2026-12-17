<script setup lang="ts">
import { ref } from "vue";
import { api } from "../services/api";
import type { UserAccount } from "../types";
import AppIcon from "./AppIcon.vue";

const emit = defineEmits<{ authenticated: [UserAccount] }>();
const tab = ref<"login" | "register">("login");
const email = ref("");
const name = ref("");
const password = ref("");
const busy = ref(false);
const error = ref("");

async function submit() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    const res =
      tab.value === "login"
        ? await api.login(email.value.trim(), password.value)
        : await api.register(
            email.value.trim(),
            name.value.trim(),
            password.value,
          );
    if (res.user) emit("authenticated", res.user);
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa xác thực được tài khoản.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="auth-stage">
    <section class="auth-card">
      <div class="auth-brand">
        <span class="brand-mark"><AppIcon name="search" :size="22" /></span>
        <div>
          <strong>Mây Search</strong>
          <small>TÌM KIẾM ĐA PHƯƠNG THỨC · VĂN BẢN &amp; ẢNH</small>
        </div>
      </div>
      <h1>
        {{ tab === "login" ? "Đăng nhập kho tìm kiếm" : "Tạo kho tìm kiếm mới" }}
      </h1>
      <p class="auth-subtitle">
        Hỗ trợ Hybrid BM25 + MiniLM tiếng Việt, OpenCLIP tìm ảnh bằng tiếng Việt
        và kéo thả ảnh trực tiếp.
      </p>
      <div class="auth-tabs" role="tablist">
        <button
          type="button"
          :class="{ active: tab === 'login' }"
          @click="tab = 'login'"
        >
          Đăng nhập
        </button>
        <button
          type="button"
          :class="{ active: tab === 'register' }"
          @click="tab = 'register'"
        >
          Đăng ký kho mới
        </button>
      </div>
      <form class="auth-form" @submit.prevent="submit">
        <label v-if="tab === 'register'">
          <span>Họ tên</span>
          <input
            v-model="name"
            type="text"
            required
            placeholder="Ví dụ: Nguyễn Minh Anh"
          />
        </label>
        <label>
          <span>Email</span>
          <input
            v-model="email"
            type="email"
            required
            placeholder="admin@may.vn"
          />
        </label>
        <label>
          <span>Mật khẩu</span>
          <input
            v-model="password"
            type="password"
            minlength="8"
            required
            placeholder="Tối thiểu 8 ký tự"
          />
        </label>
        <p v-if="error" class="alert error" role="alert">{{ error }}</p>
        <button class="button primary auth-submit" type="submit" :disabled="busy">
          {{
            busy
              ? "Đang xử lý…"
              : tab === "login"
                ? "Đăng nhập"
                : "Tạo tài khoản quản trị"
          }}
        </button>
      </form>
      <p class="auth-hint">
        Tài khoản mẫu cục bộ: <code>admin@may.vn</code> /
        <code>editor@may.vn</code> / <code>viewer@may.vn</code> (mật khẩu:
        <code>MaySearch1234!</code>).
      </p>
    </section>
  </main>
</template>
