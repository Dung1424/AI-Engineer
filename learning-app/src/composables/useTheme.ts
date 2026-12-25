import { ref } from "vue";

export type ThemeMode = "light" | "dark";

const STORAGE_KEY = "ai-path-theme";

function readInitialTheme(): ThemeMode {
  if (typeof window === "undefined") return "light";
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "dark" || saved === "light") return saved;
  } catch {
    /* Không truy cập được localStorage. */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

function applyTheme(mode: ThemeMode) {
  if (typeof document === "undefined") return;
  document.documentElement.dataset.theme = mode;
  document.documentElement.style.colorScheme = mode;
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta)
    meta.setAttribute("content", mode === "dark" ? "#0d1321" : "#f7f8fc");
}

const theme = ref<ThemeMode>(readInitialTheme());
applyTheme(theme.value);

export function useTheme() {
  function setTheme(next: ThemeMode) {
    theme.value = next;
    applyTheme(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* Bỏ qua nếu trình duyệt chặn storage. */
    }
  }

  function toggleTheme() {
    setTheme(theme.value === "dark" ? "light" : "dark");
  }

  return { theme, setTheme, toggleTheme };
}
