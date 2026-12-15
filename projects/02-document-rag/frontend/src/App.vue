<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import KnowledgeWorkspace from "./KnowledgeWorkspace.vue";
import AppIcon from "./components/AppIcon.vue";
import { api } from "./services/api";
import type { User } from "./types";

const user = ref<User | null>(null),
  loading = ref(true),
  busy = ref(false);
const registering = ref(false),
  email = ref(""),
  password = ref(""),
  name = ref("");
const error = ref(""),
  connectionError = ref(false);
async function bootstrap() {
  loading.value = true;
  error.value = "";
  connectionError.value = false;
  try {
    user.value = (await api.me()).user;
  } catch (cause) {
    connectionError.value = true;
    error.value = cause instanceof Error ? cause.message : "Chưa kết nối được.";
  } finally {
    loading.value = false;
  }
}
async function submit() {
  busy.value = true;
  error.value = "";
  try {
    user.value = (
      await (registering.value
        ? api.register(email.value, password.value, name.value)
        : api.login(email.value, password.value))
    ).user;
    password.value = "";
  } catch (cause) {
    error.value =
      cause instanceof Error ? cause.message : "Chưa đăng nhập được.";
  } finally {
    busy.value = false;
  }
}
async function logout() {
  try {
    await api.logout();
    user.value = null;
    password.value = "";
  } catch (cause) {
    window.alert(
      cause instanceof Error ? cause.message : "Chưa đăng xuất được.",
    );
  }
}
function expired() {
  user.value = null;
  password.value = "";
  void bootstrap();
}
onMounted(() => {
  void bootstrap();
  window.addEventListener("rag-session-expired", expired);
});
onUnmounted(() => window.removeEventListener("rag-session-expired", expired));
</script>
<template>
  <div v-if="loading" class="boot-screen">
    <span class="spinner"></span>
    <p>Đang mở không gian tri thức…</p>
  </div>
  <KnowledgeWorkspace
    v-else-if="user"
    :key="user.id"
    :user="user"
    @logout="logout"
  />
  <main v-else class="auth-layout">
    <section class="auth-story">
      <a href="/" class="auth-brand"
        ><span><AppIcon name="layers" :size="24" /></span>Mây
        <small>KNOWLEDGE</small></a
      >
      <div class="auth-story-copy">
        <span class="auth-kicker">TỪ TÀI LIỆU ĐẾN ĐIỀU BẠN CẦN BIẾT</span>
        <h1>Kiến thức của bạn.<br /><em>Câu trả lời rõ ràng.</em></h1>
        <p>
          Đưa tài liệu vào một nơi. Đặt câu hỏi bằng lời của bạn. Mở lại đúng
          đoạn nguồn để kiểm tra từng câu trả lời.
        </p>
      </div>
      <div class="auth-illustration" aria-hidden="true">
        <div class="paper-back"></div>
        <div class="paper-front">
          <span class="paper-label"
            ><AppIcon name="file" :size="19" />TÀI LIỆU CỦA BẠN</span
          ><i></i><i></i><i class="highlight-line"></i><i></i
          ><i class="short-line"></i
          ><span class="paper-source"
            ><AppIcon name="check" :size="16" />Luôn có nguồn để đối chiếu</span
          >
        </div>
        <span class="paper-orbit"><AppIcon name="spark" :size="24" /></span>
      </div>
      <footer>
        <AppIcon name="shield" :size="16" />Kho tài liệu riêng cho từng tài
        khoản
      </footer>
    </section>
    <section class="auth-form-panel">
      <div class="auth-form-wrap">
        <span class="eyebrow">KHÔNG GIAN LÀM VIỆC CỦA BẠN</span>
        <h2>{{ registering ? "Bắt đầu cùng Mây" : "Chào mừng trở lại" }}</h2>
        <p>
          {{
            registering
              ? "Tạo tài khoản để xây kho tài liệu của riêng bạn."
              : "Đăng nhập để tiếp tục khám phá tài liệu."
          }}
        </p>
        <div class="auth-switch">
          <button
            :class="{ active: !registering }"
            @click="
              registering = false;
              error = '';
            "
            :disabled="busy"
          >
            Đăng nhập</button
          ><button
            :class="{ active: registering }"
            @click="
              registering = true;
              error = '';
            "
            :disabled="busy"
          >
            Tạo tài khoản
          </button>
        </div>
        <form @submit.prevent="submit">
          <label v-if="registering"
            >Tên của bạn<input
              v-model="name"
              autocomplete="name"
              placeholder="Bạn muốn Mây gọi là gì?"
              maxlength="80"
              required
              :disabled="busy"
          /></label>
          <label
            >Email<input
              v-model="email"
              type="email"
              autocomplete="email"
              placeholder="ban@congty.vn"
              maxlength="254"
              required
              :disabled="busy"
          /></label>
          <label
            >Mật khẩu<input
              v-model="password"
              type="password"
              :autocomplete="registering ? 'new-password' : 'current-password'"
              placeholder="Ít nhất 8 ký tự"
              minlength="8"
              maxlength="128"
              required
              :disabled="busy"
          /></label>
          <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
          <button
            v-if="connectionError"
            type="button"
            class="primary-button full"
            @click="bootstrap"
          >
            Kết nối lại
          </button>
          <button
            v-else
            class="primary-button full auth-submit"
            :disabled="busy"
          >
            <span v-if="busy" class="spinner"></span
            >{{
              busy
                ? "Đang xử lý…"
                : registering
                  ? "Tạo không gian của tôi"
                  : "Vào kho tài liệu"
            }}<AppIcon v-if="!busy" name="right" :size="17" />
          </button>
        </form>
        <p class="auth-fineprint">
          <AppIcon name="shield" :size="15" />Tài liệu được lưu trong kho riêng.
          Các đoạn liên quan được gửi đến Cloudflare Workers AI khi lập chỉ mục
          và hỏi đáp.
        </p>
      </div>
      <span class="auth-footer"
        >Mây Knowledge · Hỏi từ nguồn. Hiểu rõ hơn.</span
      >
    </section>
  </main>
</template>
