<script setup lang="ts">
import { ref } from "vue";
import { api } from "../services/api";
import type { UserAccount } from "../types";
import AppIcon from "./AppIcon.vue";

const emit = defineEmits<{ authenticated: [user: UserAccount] }>();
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
    const auth =
      mode.value === "login"
        ? await api.login(email.value.trim(), password.value)
        : await api.register(
            email.value.trim(),
            name.value.trim(),
            password.value,
          );
    if (auth.user) emit("authenticated", auth.user);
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
        <span class="brand-mark"><AppIcon name="spark" :size="24" /></span>
        <div>
          <h1>Mây Picks</h1>
          <p class="muted small">Hệ thống gợi ý cá nhân hóa có giải thích</p>
        </div>
      </div>

      <div class="auth-tabs" role="tablist">
        <button
          type="button"
          :class="{ active: mode === 'login' }"
          @click="
            mode = 'login';
            error = '';
          "
        >
          Đăng nhập
        </button>
        <button
          type="button"
          :class="{ active: mode === 'register' }"
          @click="
            mode = 'register';
            error = '';
          "
        >
          Tạo tài khoản mới
        </button>
      </div>

      <form class="auth-form" @submit.prevent="submit">
        <label v-if="mode === 'register'">
          <span>Họ và tên</span>
          <input
            v-model="name"
            type="text"
            required
            maxlength="120"
            placeholder="Ví dụ: Nguyễn Minh Anh"
          />
        </label>
        <label>
          <span>Email</span>
          <input
            v-model="email"
            type="email"
            required
            autocomplete="email"
            placeholder="admin@may.vn hoặc member@may.vn"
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
            placeholder="Tối thiểu 8 ký tự"
          />
        </label>
        <p v-if="error" class="alert error" role="alert">{{ error }}</p>
        <button type="submit" class="button primary auth-submit" :disabled="busy">
          {{
            busy
              ? "Đang xử lý…"
              : mode === "login"
                ? "Vào Mây Picks"
                : "Đăng ký & bắt đầu"
          }}
        </button>
      </form>

      <p class="muted small auth-hint">
        Mỗi tài khoản có hồ sơ sở thích riêng lưu lâu dài; tài khoản quản trị
        (`admin`) mở thêm tab <strong>Admin Studio</strong> để xem CTR, chỉnh
        Policy, thêm tài nguyên và Retrain model.
      </p>
    </section>
  </main>
</template>
