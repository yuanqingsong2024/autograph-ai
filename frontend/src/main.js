// 绝对最小化版本 - 只保留核心功能
import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
import { createPinia } from "pinia";
import ElementPlus from "element-plus";
import "element-plus/dist/index.css";
import * as ElementPlusIconsVue from "@element-plus/icons-vue";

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

// 延迟加载样式和初始化
setTimeout(() => {
  // 加载样式
  import("./styles/critical.css");
  import("./styles/index.css");
  import("./styles/common.css");
  import("./styles/dark-theme-global.css");
  import("./styles/integrated-components-dark-theme.css");
  import("./styles/page-header-compact.css");

  // 初始化认证
  import("./stores/auth")
    .then(({ useAuthStore }) => {
      const authStore = useAuthStore();
      authStore.initAuth();
    })
    .catch((err) => console.warn("Auth init failed:", err));
}, 100);

console.log("Autograph.ai v1.0.0 - Minimal Edition");
