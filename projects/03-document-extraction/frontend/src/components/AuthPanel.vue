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
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    const state =
      mode.value === "register"
        ? await api.register(email.value.trim(), name.value.trim(), password.value)
        : await api.login(email.value.trim(), password.value);
    if (state.user) emit("authenticated", state.user);
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa thể đăng nhập.";
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div class="auth-stage">
    <section class="auth-card" aria-labelledby="auth-title">
      <div class="auth-brand">
        <span class="brand-symbol"><AppIcon name="file" :size="22" /></span>
        <div>
          <strong>Mây Documents</strong>
          <small>Đọc hóa đơn & hợp đồng · RBAC & đối chiếu nguồn</small>
        </div>
      </div>
      <h1 id="auth-title">
        {{
          mode === "login"
            ? "Đăng nhập vào kho chứng từ"
            : "Tạo không gian chứng từ mới"
        }}
      </h1>
      <p class="auth-subtitle">
        Mỗi tài khoản gắn với một kho riêng. Tài khoản đầu tiên giữ vai trò
        <strong>Admin</strong> và có thể thêm nhân viên nhập liệu hoặc người
        duyệt.
      </p>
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
          Đăng ký mới
        </button>
      </div>
      <form class="auth-form" @submit.prevent="submit">
        <label v-if="mode === 'register'" class="input-label">
          Họ và tên
          <input
            v-model="name"
            type="text"
            required
            maxlength="80"
            placeholder="Nguyễn Minh An"
            :disabled="busy"
          />
        </label>
        <label class="input-label">
          Email
          <input
            v-model="email"
            type="email"
            required
            maxlength="254"
            placeholder="ketoan@may.vn"
            :disabled="busy"
          />
        </label>
        <label class="input-label">
          Mật khẩu
          <input
            v-model="password"
            type="password"
            required
            minlength="8"
            maxlength="128"
            placeholder="Tối thiểu 8 ký tự"
            :disabled="busy"
          />
        </label>
        <p v-if="error" class="form-error" role="alert">{{ error }}</p>
        <button class="primary-button auth-submit" type="submit" :disabled="busy">
          {{
            busy
              ? "Đang xác thực…"
              : mode === "login"
                ? "Đăng nhập"
                : "Tạo tài khoản & mở kho"
          }}
        </button>
      </form>
    </section>
  </div>
</template>
