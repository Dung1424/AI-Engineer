import { ref } from "vue";
import { ApiError, authApi, bootstrapCsrf, clearCsrf } from "./api";
import type { User } from "../types";

export const user = ref<User | null>(null);
export const authEpoch = ref(0);
let initialized: Promise<void> | null = null;
let generation = 0;

export function forgetSession() {
  ++generation;
  user.value = null;
  ++authEpoch.value;
  clearCsrf();
  window.localStorage.removeItem("may-support-active");
}
export function initializeAuth() {
  if (!initialized)
    initialized = refreshSession().catch((error) => {
      initialized = null;
      throw error;
    });
  return initialized;
}
export async function refreshSession() {
  const current = ++generation;
  try {
    await bootstrapCsrf();
    const next = await authApi.me();
    if (current !== generation) return;
    if (user.value?.id !== next.id) ++authEpoch.value;
    user.value = next;
  } catch (error) {
    if (current !== generation) return;
    if (error instanceof ApiError && error.code === "authentication_required") {
      // Chỉ hủy view khi phiên đã đăng nhập thực sự mất; khách vẫn đang nhập form.
      if (user.value) forgetSession();
    } else throw error;
  }
}
export async function signIn(email: string, password: string) {
  const next = await authApi.login(email, password);
  ++generation;
  user.value = next;
  ++authEpoch.value;
}
export async function logout() {
  try {
    await authApi.logout();
  } catch (error) {
    if (!(
      error instanceof ApiError && error.code === "authentication_required"
    ))
      throw error;
  }
  forgetSession();
  window.dispatchEvent(new Event("support-session-expired"));
}
