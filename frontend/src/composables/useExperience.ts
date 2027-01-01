import { computed, ref, watch, onUnmounted } from "vue";
import { useUserStore } from "@/stores/user";
import { useAppStore } from "@/stores/app";

export const destinations = {
  "/dashboard": "增长工作台",
  "/creation-center": "创作中心",
  "/geo/promotion": "GEO 项目",
  "/content-library": "内容库",
};
export const defaults = {
  density: "default",
  landing: "/dashboard",
  library_view: "grid",
  library_sort: "recent",
};
export function normalizeExperience(data: Record<string, any> = {}) {
  return {
    density: ["compact", "comfortable"].includes(data.density)
      ? data.density
      : defaults.density,
    landing: Object.keys(destinations).includes(data.landing)
      ? data.landing
      : defaults.landing,
    library_view: data.library_view === "table" ? "table" : "grid",
    library_sort: ["oldest", "title"].includes(data.library_sort)
      ? data.library_sort
      : defaults.library_sort,
  };
}

export const appearance = ref({ ...defaults, theme: "light" });
let version = 0;
export function applyPreferences(data: Record<string, any>) {
  version++;
  appearance.value = {
    ...normalizeExperience(data),
    theme: data.theme || "light",
  };
}

export async function loadPreferences() {
  const current = ++version;
  try {
    const { default: api } = await import("@/api");
    const response: any = await api.user.getPreferences();
    if (version === current && response?.success && response.data)
      applyPreferences(response.data);
    return normalizeExperience(response?.data).landing;
  } catch {
    return defaults.landing;
  }
}

export function useExperience() {
  const user = useUserStore();
  const app = useAppStore();
  const media = window.matchMedia?.("(prefers-color-scheme: dark)");
  const sync = () => {
    const { theme, density } = appearance.value;
    const resolved =
      theme === "auto" ? (media?.matches ? "dark" : "light") : theme;
    app.setTheme(resolved === "dark" ? "dark" : "light");
    document.documentElement.dataset.theme =
      resolved === "dark" ? "dark" : "light";
    document.documentElement.dataset.density = density;
  };
  watch(appearance, sync);
  watch(
    () => user.userInfo?.id,
    (id) => {
      applyPreferences({});
      if (id) void loadPreferences();
    },
    { immediate: true },
  );
  media?.addEventListener?.("change", sync);
  onUnmounted(() => {
    media?.removeEventListener?.("change", sync);
    version++;
    delete document.documentElement.dataset.density;
  });
}

// Progress is deliberately per user and device, separate from account-wide preferences.
export function useDismissal(name: string) {
  const user = useUserStore();
  const key = computed(() =>
    user.userInfo?.id ? `experience:${user.userInfo.id}:${name}` : "",
  );
  const seen = ref(true);
  watch(
    key,
    (value) => {
      try {
        seen.value = !value || localStorage.getItem(value) === "1";
      } catch {
        seen.value = !value;
      }
    },
    { immediate: true },
  );
  function dismiss() {
    seen.value = true;
    try {
      if (key.value) localStorage.setItem(key.value, "1");
    } catch {
      /* session only */
    }
  }
  return { seen, dismiss };
}
