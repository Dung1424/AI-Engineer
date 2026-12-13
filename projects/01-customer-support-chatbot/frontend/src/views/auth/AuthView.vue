<script setup lang="ts">
import { ref } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import { ApiError, authApi } from "../../services/api";
import { signIn, refreshSession, user } from "../../services/auth";
import AppIcon from "../../components/AppIcon.vue";
const props = defineProps<{ register?: boolean }>();
const router = useRouter();
const route = useRoute();
function destination() {
  const target = route.query.returnTo;
  return user.value?.role === "customer" &&
    typeof target === "string" &&
    /^\/(shop(?:\/|$)|cart$|checkout$|orders(?:\/|$)|chat$)/.test(target)
    ? target
    : "/";
}
const email = ref("");
const password = ref("");
const busy = ref(false);
const error = ref("");
async function submit() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    if (props.register) await authApi.register(email.value, password.value);
    await signIn(email.value, password.value);
    password.value = "";
    await router.replace(destination());
  } catch (cause) {
    if (
      cause instanceof ApiError &&
      ["csrf_invalid", "already_authenticated"].includes(cause.code)
    ) {
      try {
        await refreshSession();
        await router.replace(destination());
      } catch {
        error.value = "Chưa kiểm tra được phiên. Vui lòng thử lại.";
      }
    }

    error.value =
      cause instanceof Error
        ? cause.message
        : "Chưa đăng nhập được. Vui lòng thử lại.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="auth-page">
    <aside class="auth-story">
      <RouterLink class="store-wordmark" to="/shop"
        >mây<span>ĐỒ NHỎ, NIỀM VUI LỚN</span></RouterLink
      >
      <div class="auth-story-copy">
        <span class="eyebrow">CHÀO BẠN, MÂY ĐÂY.</span>
        <h2>Một nơi nhỏ.<br /><em>Thật nhiều an tâm.</em></h2>
        <p>
          Những món đồ bạn thích. Những lời hỗ trợ bạn cần.<br />Mọi thứ ở đây,
          cùng Mây.
        </p>
      </div>
      <div class="auth-still-life" aria-hidden="true">
        <span></span><img src="/products/product-1.svg" alt="" /><img
          src="/products/product-3.svg"
          alt=""
        />
      </div>
      <p class="auth-story-footer">
        <AppIcon name="leaf" :size="17" /> Giản dị từ những điều nhỏ nhất.
      </p>
    </aside>
    <section class="auth-form-panel">
      <RouterLink class="auth-back" to="/shop">← Trở về cửa hàng</RouterLink>
      <form class="auth-card" @submit.prevent="submit">
        <span class="auth-form-icon"
          ><AppIcon :name="register ? 'user' : 'bag'" :size="25"
        /></span>
        <span class="eyebrow">TÀI KHOẢN MÂY</span>
        <h1>{{ register ? "Tạo tài khoản" : "Chào mừng bạn trở lại" }}</h1>
        <p>
          {{
            register
              ? "Bắt đầu những trải nghiệm nhỏ cùng Mây."
              : "Rất vui được gặp lại bạn. Đăng nhập để tiếp tục nhé."
          }}
        </p>
        <label
          >Email<input
            v-model="email"
            type="email"
            autocomplete="username"
            placeholder="ban@example.com"
            maxlength="254"
            required
            :disabled="busy"
        /></label>
        <label
          >Mật khẩu<input
            v-model="password"
            type="password"
            placeholder="Nhập mật khẩu của bạn"
            :autocomplete="register ? 'new-password' : 'current-password'"
            minlength="12"
            maxlength="128"
            required
            :disabled="busy"
        /></label>
        <small>Mật khẩu từ 12 đến 128 ký tự.</small>
        <p v-if="error" role="alert" class="auth-error">{{ error }}</p>
        <button class="primary-button" :disabled="busy">
          <span v-if="busy" class="spinner"></span>
          {{ busy ? "Đang xử lý…" : register ? "Tạo tài khoản" : "Đăng nhập" }}
          <AppIcon v-if="!busy" name="right" :size="17" />
        </button>
        <RouterLink :to="register ? '/login' : '/register'">{{
          register ? "Đã có tài khoản? Đăng nhập" : "Chưa có tài khoản? Đăng ký"
        }}</RouterLink>
      </form>
      <p class="auth-footnote">
        <AppIcon name="shield" :size="14" /> Cửa hàng giả lập phục vụ thực hành.
      </p>
    </section>
  </main>
</template>
