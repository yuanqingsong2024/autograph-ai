// 绝对最小化版本 - 只保留核心功能
import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
import { createPinia } from "pinia";
// Element Plus「按需引入」（PERF-BUNDLE-02）：
// 1) 不再 `app.use(ElementPlus)` —— 那会把 659 KB 的全量组件桶塞进首屏；
//    模板里的 `el-*` 由 unplugin-vue-components 的 ElementPlusResolver 按组件自动引入；
// 2) 不再 `import "element-plus/dist/index.css"` —— 样式随组件按需引入；
// 3) 只补「非模板路径」需要的三样：全局配置、`v-loading` 指令、服务式组件的样式。
import { provideGlobalConfig, ElLoading } from "element-plus";
// A-G8/A-M2：Element Plus 组件内置文案（el-table 空态 "No Data"、el-pagination、
// el-date-picker 等）默认是英文。按需引入后必须显式注入中文 locale，
// 否则全站空态会冒出英文 "No Data"，与「统一中文『暂无…』」要求冲突。
// 注意：locale 走 ES 子路径，不会把全量组件桶带回首屏（仍按需引入）。
import zhCn from "element-plus/es/locale/lang/zh-cn";
// 服务式组件（ElMessage / ElMessageBox / ElNotification / ElLoading）在 113+ 处以
// `import { ElMessage } from "element-plus"` 显式引入，解析器不介入，样式必须显式引。
import "element-plus/es/components/message/style/css";
import "element-plus/es/components/message-box/style/css";
import "element-plus/es/components/notification/style/css";
import "element-plus/es/components/loading/style/css";
// 图标：收敛为「实际用到的 123 个」并按需注册（原全量 293 个约 225 KB）
import { registerElementPlusIcons } from "./plugins/element-plus-icons";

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
import { initSentry } from "./plugins/sentry";
initSentry(router);

const app = createApp(App);

// 注册 Element Plus 图标（按需：仅实际用到的 123 个，见 plugins/element-plus-icons.ts）
registerElementPlusIcons(app);

// 使用插件
app.use(createPinia());
app.use(router);
// v-loading 指令：全仓 15 处使用；去掉全量 app.use(ElementPlus) 后需单独安装
app.use(ElLoading);
// 等价于原 `app.use(ElementPlus, { size, zIndex, message })` 里的全局配置部分
// （Element Plus 官方 makeInstaller 内部就是调用 provideGlobalConfig(options, app, true)）
// A-S3 / A-G5：el-select / el-table 空态默认渲染英文 "No data" ⇒ 全局注入中文 locale，
// 让「暂无数据」成为所有组件空态的统一文案（单一来源，逐页 no-data-text 不再散写）。
// A-G8/A-M2：组件内置文案统一中文（el-table 空态不再显示英文 "No Data"）
provideGlobalConfig(
  {
    size: "default",
    zIndex: 3000,
    locale: zhCn,
    message: {
      offset: 60,
    },
  },
  app,
  true,
);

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

// D-S1：挂载完成后**确定性**隐藏启动遮罩。
// 不再依赖 index.html 里 window.load + requestAnimationFrame 的轮询：
// rAF 在后台标签页/无头环境会被节流甚至停摆，遮罩（z-index:9999 +
// pointer-events:auto）一旦残留就会拦截全屏按钮等所有点击。
if (typeof window !== "undefined" && typeof window.hideLoading === "function") {
  window.hideLoading();
}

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
//
// A4：**必须先确认有登录态**。`/trending/topics` 是需要登录的接口，
// 未登录（例如访客第一次打开带 ?redirect 的登录页）时调用必然 401「请先登录」，
// 旧实现让这次无意义的 401 被拦截器当成「登录已过期」，于是登录页凭空冒出
// 「登录状态已过期」「已退出登录」两条提示。这里从源头不发起该请求。
setTimeout(() => {
  Promise.all([import("./stores/hotTopics"), import("./stores/user")])
    .then(([{ useHotTopicsStore }, { useUserStore }]) => {
      if (!useUserStore().token) return;
      useHotTopicsStore().preload();
    })
    .catch((err) => console.warn("Hot topics preload failed:", err));
}, 3000);
