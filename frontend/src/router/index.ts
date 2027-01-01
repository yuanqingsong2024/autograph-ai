import {
  createRouter,
  createWebHistory,
  type RouteLocationNormalized,
} from "vue-router";
// @ts-ignore nprogress 无类型声明
import NProgress from "nprogress";
import "nprogress/nprogress.css";
import { useUserStore } from "@/stores/user";
import { createLogger } from "@/utils/logger";
import { defineLazyView } from "@/utils/lazy-view";
const log = createLogger("router");

// 路由组件
const Layout = defineLazyView(() => import("@/layout/Layout.vue"));
const Dashboard = defineLazyView(() => import("@/views/Dashboard/index.vue"));
const CreationCenter = defineLazyView(
  () => import("@/views/CreationCenter/index.vue"),
);
// 数据采集完整页面（创作中心「数据采集 · 高级」入口目标页）
const DataCollection = defineLazyView(
  () => import("@/views/DataCollection/index.vue"),
);
const ContentLibrary = defineLazyView(
  () => import("@/views/ContentLibrary/index.vue"),
);
const Settings = defineLazyView(() => import("@/views/Settings/index.vue"));
const Messages = defineLazyView(() => import("@/views/Messages.vue"));
const UserProfile = defineLazyView(
  () => import("@/views/UserProfile/index.vue"),
);

// SEO 模块
const SeoDashboard = defineLazyView(
  () => import("@/views/SEO/Dashboard/index.vue"),
);
const SeoAnalyze = defineLazyView(() => import("@/views/SEO/Analyze.vue"));
const SeoOptimize = defineLazyView(() => import("@/views/SEO/Optimize.vue"));
const SeoCompetitors = defineLazyView(
  () => import("@/views/SEO/Competitors.vue"),
);
const SeoKeywords = defineLazyView(() => import("@/views/SEO/Keywords.vue"));
const WebsiteAudit = defineLazyView(
  () => import("@/views/WebsiteAudit/WebsiteAudit.vue"),
);
const TechnicalSEO = defineLazyView(
  () => import("@/views/TechnicalSEO/TechnicalSEO.vue"),
);
const GEOSiteAudit = defineLazyView(
  () => import("@/views/GEOSiteAudit/GEOSiteAudit.vue"),
);

// GEO 模块
const GeoDashboard = defineLazyView(
  () => import("@/views/GEO/Dashboard/index.vue"),
);
const GeoAnalyze = defineLazyView(() => import("@/views/GEO/GEOAnalyze.vue"));
const GeoOptimize = defineLazyView(() => import("@/views/GEO/GEOOptimize.vue"));
const GeoMonitor = defineLazyView(() => import("@/views/GEO/Monitor.vue"));
const GeoBrandTracking = defineLazyView(
  () => import("@/views/GEO/BrandTracking.vue"),
);
const GeoPromotion = defineLazyView(
  () => import("@/views/GEO/GeoPromotion.vue"),
);
const GeoChat = defineLazyView(() => import("@/views/GEO/GEOChat.vue"));
const GeoCitationTracker = defineLazyView(
  () => import("@/views/GEO/CitationTracker.vue"),
);
const GeoAIVisibility = defineLazyView(
  () => import("@/views/GEO/AIVisibilityTracker.vue"),
);
const GeoAIVisibilityResults = defineLazyView(
  () => import("@/views/GEO/AIVisibilityResults.vue"),
);
const GeoCitability = defineLazyView(
  () => import("@/views/GEO/GeoCitability.vue"),
);
const GeoEEATChecklist = defineLazyView(
  () => import("@/views/GEO/EEATChecklist.vue"),
);
const GeoSchemaGenerator = defineLazyView(
  () => import("@/views/GEO/SchemaGenerator.vue"),
);
const BrandProfile = defineLazyView(
  () => import("@/views/BrandProfile/index.vue"),
);

// 定价页面
const Pricing = defineLazyView(() => import("@/views/Billing/Pricing.vue"));

// 工作台
const Workspace = defineLazyView(() => import("@/views/Workspace/index.vue"));

// 登录页使用同步导入，避免刷新时的加载延迟
import Login from "@/views/Login.vue";
const AuthSuccess = defineLazyView(() => import("@/views/AuthSuccess.vue"));
// OBS-1：密码重置页（邮件链接 /reset-password?token=xxx 的落地页）
const ResetPassword = defineLazyView(() => import("@/views/ResetPassword.vue"));

// 独立页面组件已整合到创作中心，这些路由现在作为重定向存在

const routes = [
  {
    path: "/diagnosis",
    name: "Diagnosis",
    component: defineLazyView(() => import("@/views/Diagnosis.vue")),
    meta: { title: "预约品牌诊断", requiresAuth: false, hideInMenu: true },
  },
  {
    path: "/login",
    name: "Login",
    component: Login,
    meta: {
      title: "登录",
      requiresAuth: false,
      hideInMenu: true,
    },
  },
  {
    path: "/auth/success",
    name: "AuthSuccess",
    component: AuthSuccess,
    meta: {
      title: "登录成功",
      requiresAuth: false,
      hideInMenu: true,
    },
  },
  {
    // OBS-1：邮件里的重置链接落地页（/reset-password?token=xxx）
    path: "/reset-password",
    name: "ResetPassword",
    component: ResetPassword,
    meta: {
      title: "重置密码",
      requiresAuth: false,
      hideInMenu: true,
    },
  },
  {
    path: "/loading",
    name: "Loading",
    component: defineLazyView(() => import("@/views/LoadingPage.vue")),
    meta: {
      title: "系统加载中",
      requiresAuth: false,
      hideInMenu: true,
    },
  },
  // 法务文档页（LEGAL-PAGE-01）。
  // ⛔ requiresAuth 必须显式为 false：用户**注册前**就要能读到协议正文。
  // 守卫判断的是 `to.meta.requiresAuth !== false`，缺少该字段同样会被拦去登录页，
  // 所以这里既不能省略也不能置 true。
  {
    path: "/terms",
    name: "Terms",
    component: defineLazyView(() => import("@/views/Legal/TermsView.vue")),
    meta: {
      title: "用户协议",
      requiresAuth: false,
      hideInMenu: true,
    },
  },
  {
    path: "/privacy",
    name: "Privacy",
    component: defineLazyView(() => import("@/views/Legal/PrivacyView.vue")),
    meta: {
      title: "隐私政策",
      requiresAuth: false,
      hideInMenu: true,
    },
  },
  {
    path: "/",
    component: Layout,
    redirect: "/dashboard",
    meta: {
      requiresAuth: true,
    },
    children: [
      {
        path: "dashboard",
        name: "Dashboard",
        component: Dashboard,
        meta: {
          title: "仪表盘",
          icon: "DataBoard",
          affix: true,
        },
      },

      // 创作中心 - 合并数据采集、AI生成、内容发布
      {
        path: "creation-center",
        name: "CreationCenter",
        component: CreationCenter,
        meta: {
          title: "创作中心",
          icon: "EditPen",
        },
      },
      // 内容库 - 统一管理所有历史内容
      {
        path: "content-library",
        name: "ContentLibrary",
        component: ContentLibrary,
        meta: {
          title: "内容库",
          icon: "FolderOpened",
        },
      },
      // 内容工作台 - 核心功能入口
      {
        path: "workspace",
        name: "Workspace",
        component: Workspace,
        meta: {
          title: "内容工作台",
          icon: "Target",
        },
      },
      // SEO 分析
      {
        path: "seo/analyze",
        name: "SeoAnalyze",
        component: SeoAnalyze,
        meta: {
          title: "SEO 分析",
          icon: "Search",
        },
      },
      // SEO 仪表盘
      {
        path: "seo/dashboard",
        name: "SeoDashboard",
        component: SeoDashboard,
        meta: {
          title: "SEO 仪表盘",
          icon: "DataLine",
        },
      },
      // SEO 优化
      {
        path: "seo/optimize",
        name: "SeoOptimize",
        component: SeoOptimize,
        meta: {
          title: "SEO 优化",
          icon: "MagicStick",
        },
      },
      // SEO 竞品分析
      {
        path: "seo/competitors",
        name: "SeoCompetitors",
        component: SeoCompetitors,
        meta: {
          title: "竞品分析",
          icon: "User",
        },
      },
      // SEO 关键词研究
      {
        path: "seo/keywords",
        name: "SeoKeywords",
        component: SeoKeywords,
        meta: {
          title: "关键词研究",
          icon: "Key",
        },
      },
      // GEO Brief
      {
        path: "seo/briefs",
        name: "SeoBriefs",
        component: defineLazyView(() => import("@/views/SEO/Briefs.vue")),
        meta: {
          title: "GEO Brief",
          icon: "Document",
        },
      },
      // 网站审计
      {
        path: "seo/website-audit",
        name: "WebsiteAudit",
        component: WebsiteAudit,
        meta: {
          title: "网站审计",
          icon: "Document",
        },
      },
      // 技术 SEO
      {
        path: "seo/technical",
        name: "TechnicalSEO",
        component: TechnicalSEO,
        meta: {
          title: "技术 SEO",
          icon: "Monitor",
        },
      },
      // GEO 分析
      {
        path: "geo/analyze",
        name: "GeoAnalyze",
        component: GeoAnalyze,
        meta: {
          title: "GEO 分析",
          icon: "Monitor",
        },
      },
      // GEO 优化
      {
        path: "geo/optimize",
        name: "GeoOptimize",
        component: GeoOptimize,
        meta: {
          title: "GEO 优化",
          icon: "DataLine",
        },
      },
      // GEO 网站审计
      {
        path: "geo/site-audit",
        name: "GEOSiteAudit",
        component: GEOSiteAudit,
        meta: {
          title: "GEO 网站审计",
          icon: "Search",
        },
      },
      // GEO 仪表盘
      {
        path: "geo/dashboard",
        name: "GeoDashboard",
        component: GeoDashboard,
        meta: {
          title: "GEO 仪表盘",
          icon: "DataBoard",
        },
      },
      // GEO AI 搜索监控
      {
        path: "geo/monitor",
        name: "GeoMonitor",
        component: GeoMonitor,
        meta: {
          title: "AI 搜索监控",
          icon: "Aim",
        },
      },
      // GEO 品牌追踪
      {
        path: "geo/brands",
        name: "GeoBrandTracking",
        component: GeoBrandTracking,
        meta: {
          title: "品牌追踪",
          icon: "TrendCharts",
        },
      },
      // 可信 GEO 推广工作台（五视图）
      {
        path: "geo/promotion",
        name: "GeoPromotion",
        component: GeoPromotion,
        meta: {
          title: "GEO 推广工作台",
          icon: "Promotion",
        },
      },
      // GEO 智能对话
      {
        path: "geo/chat",
        name: "GeoChat",
        component: GeoChat,
        meta: {
          title: "GEO 智能助手",
          icon: "ChatDotRound",
        },
      },
      // AI 引用追踪
      {
        path: "geo/citation-tracker",
        name: "GeoCitationTracker",
        component: GeoCitationTracker,
        meta: {
          title: "AI 引用追踪",
          icon: "Link",
        },
      },
      // AI 可见度追踪 · 追踪器配置页
      {
        path: "geo/ai-visibility",
        name: "GeoAIVisibility",
        component: GeoAIVisibility,
        meta: {
          title: "AI 可见度追踪",
          icon: "DataAnalysis",
        },
      },
      // AI 可见度追踪 · 结果与趋势页
      {
        path: "geo/ai-visibility/:trackerId",
        name: "GeoAIVisibilityResults",
        component: GeoAIVisibilityResults,
        meta: {
          title: "AI 可见度追踪",
          hideInMenu: true,
        },
      },
      // GEO 可引用性评分
      {
        path: "geo/citability",
        name: "GeoCitability",
        component: GeoCitability,
        meta: {
          title: "可引用性评分",
          icon: "Aim",
        },
      },
      // E-E-A-T 评估（C-M1：浏览器标题 = 侧边栏 = 页内标题，去语义不清的「真清单」）
      {
        path: "geo/eeat",
        name: "GeoEEATChecklist",
        component: GeoEEATChecklist,
        meta: {
          title: "E-E-A-T 评估",
          icon: "Checked",
        },
      },
      // Schema 生成器
      {
        path: "geo/schema",
        name: "GeoSchema",
        component: GeoSchemaGenerator,
        meta: {
          title: "Schema 生成器",
          icon: "DocumentChecked",
        },
      },
      // 品牌监控 → 合并到品牌追踪（避免双入口）
      {
        path: "geo/brand-monitor",
        name: "GeoBrandMonitor",
        redirect: "/geo/brands",
        meta: {
          title: "品牌监控",
          hideInMenu: true,
        },
      },
      // 定价套餐
      {
        path: "pricing",
        name: "Pricing",
        component: Pricing,
        meta: {
          title: "定价套餐",
          icon: "Tickets",
        },
      },
      // 数据采集完整页面 - 创作中心「数据采集 · 高级」按钮的目标页
      // 必须注册为真实组件（不能是 redirect 壳），否则点击后无法进入可用页面
      {
        path: "data-collection",
        name: "DataCollection",
        component: DataCollection,
        meta: {
          title: "数据采集",
          icon: "Collection",
          hideInMenu: true,
        },
      },
      // 独立页面路由（提供完整功能，支持直接访问）
      {
        path: "ai-generation",
        name: "AIGeneration",
        redirect: (to: RouteLocationNormalized) => ({
          path: "creation-center",
          query: { tab: "generation", ...to.query },
        }),
        meta: {
          title: "AI生成",
          icon: "MagicStick",
          hideInMenu: true,
        },
      },
      {
        path: "publishing",
        name: "Publishing",
        redirect: (to: RouteLocationNormalized) => ({
          path: "creation-center",
          query: { tab: "publishing", ...to.query },
        }),
        meta: {
          title: "内容发布",
          icon: "Promotion",
          hideInMenu: true,
        },
      },
      {
        path: "messages",
        name: "Messages",
        component: Messages,
        meta: {
          title: "消息中心",
          icon: "Bell",
        },
      },
      {
        path: "brand-profile",
        name: "BrandProfile",
        component: BrandProfile,
        meta: {
          title: "品牌档案",
          icon: "Tag",
        },
      },
      {
        path: "settings",
        name: "Settings",
        component: Settings,
        meta: {
          title: "系统设置",
          icon: "Setting",
        },
      },
      {
        path: "profile",
        name: "UserProfile",
        component: UserProfile,
        meta: {
          title: "个人资料",
          icon: "User",
        },
      },
      // 离线工作流页 → 创作中心
      {
        path: "workflows",
        name: "Workflows",
        redirect: "/creation-center",
        meta: {
          title: "工作流",
          hideInMenu: true,
        },
      },
    ],
  },
  {
    path: "/:pathMatch(.*)*",
    name: "NotFound",
    component: defineLazyView(() => import("@/views/NotFound.vue")),
    meta: {
      title: "页面不存在",
      hideInMenu: true,
    },
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: routes as unknown as readonly import("vue-router").RouteRecordRaw[],
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition;
    } else {
      return { top: 0 };
    }
  },
});

// 路由守卫
// 已对 token 做过一次有效性验证的标记（仅首次导航验证，避免每次跳转都阻塞等待 verify-token）
let tokenVerified = false;

/**
 * C-M3：登记「导航待定」，必须排在**所有其它 beforeEach 之前**。
 *
 * Why 不能排在最后：下面的鉴权守卫里有真实网络 await（`initializeUser()`
 * 校验 token）。若把登记放在它之后，那次网络请求的整段时间里 pending 仍是旧值，
 * 外壳就不会渲染骨架 —— 用户看到的正是「数秒空白」这个原始缺陷。
 * 放在最前 ⇒ 导航一开始（页面 chunk 与守卫都还没走完）骨架就上屏。
 */
router.beforeEach((_to, _from, next) => {
  markRoutePending();
  next();
});

router.beforeEach(async (to, from, next) => {
  // 开始进度条
  NProgress.start();

  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - Autograph.ai`;
  } else {
    document.title = "Autograph.ai - 智能内容生成与发布系统";
  }

  // 检查是否需要认证
  if (to.meta.requiresAuth !== false) {
    const userStore = useUserStore();

    // 先进行同步检查
    const syncLoginStatus = userStore.checkUserStatusSync();

    if (!syncLoginStatus) {
      // 如果同步检查失败，尝试异步恢复
      try {
        const result = await userStore.initializeUser();

        // 异步初始化失败或未获取到token时，跳转登录页
        if ((result && result.success === false) || !userStore.token) {
          // 清除可能残留的状态
          if (userStore.token) {
            userStore.resetUser();
          }
          next({
            path: "/login",
            query: { redirect: to.fullPath },
          });
          return;
        }
      } catch (error) {
        log.error("异步初始化失败:", error);
        next({
          path: "/login",
          query: { redirect: to.fullPath },
        });
        return;
      }
    } else if (!tokenVerified) {
      // 有 token：首次进入应用时异步验证其有效性。
      // 避免过期/无效的残留 token 直接挂载业务页面，触发一堆数据请求
      //（例如未登录时 Dashboard 的 HotTopicsPanel 抢先调用 /trending/topics）。
      tokenVerified = true;
      try {
        const result = await userStore.initializeUser();
        if (result.success === false) {
          // 清除无效 token，防止登录页检测到 token 后又重定向回首页形成死循环
          if (userStore.token) {
            userStore.resetUser();
          }
          next({
            path: "/login",
            query: { redirect: to.fullPath },
          });
          return;
        }
      } catch (error) {
        log.error("Token 有效性验证失败:", error);
        if (userStore.token) {
          userStore.resetUser();
        }
        next({
          path: "/login",
          query: { redirect: to.fullPath },
        });
        return;
      }
    }
  }

  // 如果已登录用户访问登录页，重定向到首页
  if (to.path === "/login") {
    const userStore = useUserStore();
    // 使用同步检查，避免异步状态问题
    if (userStore.token && userStore.checkUserStatusSync()) {
      next({ path: "/" });
      return;
    }
  }

  next();
});

import {
  closeAllErrorNotifications,
  startNotificationSession,
} from "@/utils/error-handler";
import {
  markFirstRendered,
  markRoutePending,
  markRouteSettled,
} from "@/utils/route-pending";

/**
 * A-S4：会话切换检测。
 *
 * 「登录时仪表盘仍弹出上个会话的旧 Toast」——根因是提示的生命周期没有和会话绑定：
 * 旧会话发起的请求在登录完成后才返回/才被重放，于是错误提示挂到了新会话的页面上。
 * 这里以 token 的变化作为「会话已切换」的判定（登录 / 登出 / 换号都会改 token），
 * 一旦检测到切换就作废上一个会话的全部提示。
 *
 * 注意：token 必须在守卫内部惰性读取——模块顶层调用 useUserStore() 时 pinia
 * 可能尚未安装（router 模块先于 app.use(pinia) 求值），会直接抛错。
 */
let lastSessionToken: string | null = null;

function readSessionToken(): string {
  try {
    return useUserStore().token || "";
  } catch (e) {
    return "";
  }
}

router.afterEach((to, _from, failure) => {
  // 结束进度条
  NProgress.done();
  // C-M3：只有**成功落地**的导航才算「首屏已渲染」。
  // 被重定向/中止（failure 非空）时真实页面还没出现，标记完成会让紧随其后的
  // 那次跳转（例如未登录 ⇒ /login）在 chunk 加载期间撤掉骨架，又退回一屏空白。
  if (!failure) {
    markRouteSettled();
    markFirstRendered();
  }
  // A-S4：切换页面时清除仍在的全局错误提示，杜绝「跨页残留 + 文案漂移」。
  // 错误文案绑定的是发起该请求时的操作上下文（如创作中心的采样/审计），
  // 残留到别的页面就成了与当前页无关的突兀报错 ⇒ 统一在路由切换后关闭。
  closeAllErrorNotifications();

  // A-S4：会话切换（登录 / 登出 / 换号）⇒ 旧会话的提示一律作废，只保留当前会话的。
  const currentToken = readSessionToken();
  if (lastSessionToken === null) {
    // 首次导航只记录基线，不把「应用刚启动」误判成会话切换
    lastSessionToken = currentToken;
    return;
  }
  if (currentToken !== lastSessionToken) {
    lastSessionToken = currentToken;
    startNotificationSession();
  }
});

// 导航失败/被中止同样要退出待定态，否则骨架会一直挂着
router.onError(() => {
  markRouteSettled();
});

export default router;
