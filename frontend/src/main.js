// 绝对最小化版本 - 只保留核心功能
import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
import { createPinia } from "pinia";
import ElementPlus from "element-plus";
import "element-plus/dist/index.css";
import * as ElementPlusIconsVue from "@element-plus/icons-vue";

// 加载错误抑制器 - 处理浏览器扩展错误
import "./utils/extensionErrorHandler";
import "./utils/serviceErrorSuppressor";

// 同步加载样式文件 - 确保在组件渲染前应用
import "./styles/theme-contract.css"; // 主题变量定义（必须在其他样式之前）
import "./styles/tabler-icons-subset.css"; // Tabler 图标子集（PERF-ICON-01：本地 4.2 KB，禁止换回全量 CDN）
import "./styles/index.css";
import "./styles/common.css";
import "./styles/layout/grid.css";
import "./styles/utilities/unified-transitions.css"; // 统一过渡动画系统 - 0.3s ease过渡
import "./styles/unified-large-border-radius.css"; // 统一大圆角系统 - 必须在最后加载以覆盖其他样式

// 初始化过渡系统
import "./utils/theme-transition-manager";
import "./utils/unified-transitions";

// 初始化 Sentry 监控
import { initSentry } from "./plugins/sentry"
initSentry(router)

const app = createApp(App);

// 注册Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component);
}

// 使用插件
app.use(createPinia());
app.use(router);
app.use(ElementPlus, {
  size: "default",
  zIndex: 3000,
  message: {
    offset: 60,
  },
});

// 错误处理
app.config.errorHandler = (err, vm, info) => {
  if (process.env.NODE_ENV === "development") {
    // 安全地处理错误对象，避免对象转换错误
    const errorMessage = err instanceof Error ? err.message : String(err);
    const errorStack = err instanceof Error ? err.stack : "";

    console.error("Vue Error:", errorMessage);
    if (errorStack) {
      console.error("Stack:", errorStack);
    }
    console.error("Component:", vm ? vm.$options.name || "Unknown" : "Unknown");
    console.error("Info:", String(info));
  }
};

// 挂载应用
app.mount("#app");

// 初始化认证 - 不再延迟
import("./stores/auth")
  .then(({ useAuthStore }) => {
    const authStore = useAuthStore();
    authStore.initAuth();
  })
  .catch((err) => console.warn("Auth init failed:", err));

// 预加载热门话题 - 应用启动后 3 秒内触发
// Property 3: Preload completes within timeout
// Requirements: 1.3, 1.4
setTimeout(() => {
  import("./stores/hotTopics")
    .then(({ useHotTopicsStore }) => {
      const hotTopicsStore = useHotTopicsStore();
      hotTopicsStore.preload();
    })
    .catch((err) => console.warn("Hot topics preload failed:", err));
}, 3000);
