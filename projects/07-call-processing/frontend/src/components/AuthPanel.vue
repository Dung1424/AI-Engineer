<script setup lang="ts">
import { ref } from "vue";
import AppIcon from "./AppIcon.vue";
import { api } from "../services/api";
import type { AuthUser } from "../types";

const emit = defineEmits<{ authenticated: [user: AuthUser] }>();

const mode = ref<"login" | "register">("login");
const email = ref("qa@may.vn");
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
      mode.value === "login"
        ? await api.login(email.value.trim(), password.value)
        : await api.register(email.value.trim(), name.value.trim(), password.value);
    emit("authenticated", res.user);
  } catch (caught) {
    error.value =
      caught instanceof Error ? caught.message : "Đăng nhập chưa thành công.";
  } finally {
    busy.value = false;
  }
}

function fillQuick(addr: string) {
  mode.value = "login";
  email.value = addr;
  error.value = "";
}
</script>

<template>
  <div class="auth-screen">
    <div class="auth-card">
      <div class="auth-brand">
        <span class="brand-mark"><AppIcon name="audio" :size="24" /></span>
        <div>
          <strong>Mây Notes</strong>
          <small>CALL CENTER QA &amp; SENTIMENT WORKSTATION</small>
        </div>
      </div>

      <h1>{{ mode === "login" ? "Đăng nhập bàn làm việc QA" : "Tạo không gian QA mới" }}</h1>
      <p class="auth-sub">
        Nghe lại cuộc gọi, chép lời chính xác, chấm điểm nhân viên 5 tiêu chí và theo dõi cảm xúc khách hàng có dẫn nguồn.
      </p>

      <div class="auth-tabs" role="tablist">
        <button
          type="button"
          :class="{ active: mode === 'login' }"
          @click="mode = 'login'; error = ''"
        >
          Đăng nhập
        </button>
        <button
          type="button"
          :class="{ active: mode === 'register' }"
          @click="mode = 'register'; error = ''"
        >
          Tạo workspace mới
        </button>
      </div>

      <div v-if="error" class="alert error" role="alert">
        <AppIcon name="info" :size="16" /><span>{{ error }}</span>
      </div>

      <form class="auth-form" @submit.prevent="submit">
        <label v-if="mode === 'register'">
          Họ và tên
          <input
            v-model="name"
            type="text"
            required
            maxlength="120"
            placeholder="Ví dụ: Nguyễn Minh Quân"
            :disabled="busy"
          />
        </label>
        <label>
          Email công việc
          <input
            v-model="email"
            type="email"
            required
            maxlength="160"
            placeholder="qa@may.vn"
            :disabled="busy"
          />
        </label>
        <label>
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
        <button type="submit" class="button primary auth-submit" :disabled="busy">
          {{ busy ? "Đang xác thực…" : mode === "login" ? "Đăng nhập" : "Tạo tài khoản Admin" }}
        </button>
      </form>

      <div v-if="mode === 'login'" class="auth-roles">
        <p class="eyebrow">CHỌN NHANH EMAIL THEO VAI TRÒ</p>
        <div class="role-chips">
          <button type="button" @click="fillQuick('admin@may.vn')">Admin</button>
          <button type="button" @click="fillQuick('qa@may.vn')">QA Reviewer</button>
          <button type="button" @click="fillQuick('agent@may.vn')">Nhân viên</button>
        </div>
      </div>
    </div>
  </div>
</template>
