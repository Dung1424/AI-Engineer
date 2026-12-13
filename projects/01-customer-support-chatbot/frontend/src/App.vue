<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { RouterView, useRouter } from "vue-router";
import {
  authEpoch,
  forgetSession,
  refreshSession,
  user,
} from "./services/auth";
import FloatingSupport from "./components/FloatingSupport.vue";
const router = useRouter();
const customerPage = computed(
  () =>
    /^(\/shop(?:\/|$)|\/cart$|\/checkout$|\/orders(?:\/|$))/.test(
      router.currentRoute.value.path,
    ) &&
    (!user.value || user.value.role === "customer"),
);
const error = ref("");
function expired() {
  forgetSession();
  void router.replace("/login");
}
async function checkSession() {
  try {
    await refreshSession();
    error.value = "";
    const route = router.currentRoute.value;
    const guestRoute = ["/login", "/register"].includes(route.path);
    if (!user.value) {
      if (!guestRoute && !route.meta.public) await router.replace("/login");
      return;
    }
    const home =
      user.value.role === "admin"
        ? "/admin/products"
        : user.value.role === "staff"
          ? "/account"
          : "/shop";
    if (
      guestRoute ||
      (route.meta.role && route.meta.role !== user.value.role) ||
      (route.meta.public && user.value.role !== "customer") ||
      (route.path === "/account" && user.value.role !== "staff")
    )
      await router.replace(home);
  } catch {
    error.value = "Chưa kiểm tra được phiên. Vui lòng thử lại.";
  }
}
onMounted(() => {
  void router.isReady().catch(() => {
    error.value = "Chưa kết nối được backend. Bấm Thử lại để tiếp tục.";
  });
  window.addEventListener("support-session-expired", expired);
  window.addEventListener("focus", checkSession);
});
onUnmounted(() => {
  window.removeEventListener("support-session-expired", expired);
  window.removeEventListener("focus", checkSession);
});
</script>
<template>
  <p v-if="error" role="alert" class="error-banner">
    {{ error }} <button @click="checkSession">Thử lại</button>
  </p>
  <RouterView :key="`${user?.id ?? 'guest'}:${authEpoch}`" />
  <FloatingSupport
    v-if="customerPage"
    :key="`support:${user?.id ?? 'guest'}:${authEpoch}`"
  />
</template>
