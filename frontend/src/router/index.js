import { createRouter, createWebHistory } from "vue-router";
import NProgress from "nprogress";
import { useUserStore } from "@/stores/user";

// 路由组件
const Layout = () => import("@/layout/Layout.vue");
const Dashboard = () => import("@/views/Dashboard/index.vue");
const CreationCenter = () => import("@/views/CreationCenter/index.vue");
const ContentLibrary = () => import("@/views/ContentLibrary/index.vue");
const Settings = () => import("@/views/Settings/index.vue");
const Messages = () => import("@/views/Messages.vue");
const UserProfile = () => import("@/views/UserProfile/index.vue");
const FileUploadTest = () => import("@/views/FileUploadTest.vue");
// 登录页使用同步导入，避免刷新时的加载延迟
import Login from "@/views/Login.vue";
const AuthSuccess = () => import("@/views/AuthSuccess.vue");

// 独立页面组件（提供完整功能，可直接访问）
const DataCollection = () => import("@/views/DataCollection/index.vue");
const AIGeneration = () => import("@/views/AIGeneration/index.vue");
const Publishing = () => import("@/views/Publishing/index.vue");

const routes = [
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
      // 独立页面路由（提供完整功能，支持直接访问）
      {
        path: "data-collection",
        name: "DataCollection",
        component: DataCollection,
        meta: {
          title: "数据采集",
          icon: "Collection",
          hideInMenu: true, // 在菜单中隐藏，创作中心作为主入口
        },
      },
      {
        path: "ai-generation",
        name: "AIGeneration",
        component: AIGeneration,
        meta: {
          title: "AI生成",
          icon: "MagicStick",
          hideInMenu: true, // 在菜单中隐藏，创作中心作为主入口
        },
      },
      {
        path: "publishing",
        name: "Publishing",
        component: Publishing,
        meta: {
          title: "内容发布",
          icon: "Promotion",
          hideInMenu: true, // 在菜单中隐藏，创作中心作为主入口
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
      {
        path: "file-upload-test",
        name: "FileUploadTest",
        component: FileUploadTest,
        meta: {
          title: "文件上传测试",
          icon: "Upload",
          hideInMenu: true,
        },
      },
    ],
  },
  {
    path: "/:pathMatch(.*)*",
    name: "NotFound",
    component: () => import("@/views/Login.vue"),
    meta: {
      title: "页面不存在",
      hideInMenu: true,
    },
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition;
    } else {
      return { top: 0 };
    }
  },
});

// 路由守卫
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

        // 异步初始化成功后，直接检查是否有token
        if (!userStore.token) {
          next({
            path: "/login",
            query: { redirect: to.fullPath },
          });
          return;
        }
      } catch (error) {
        console.error("异步初始化失败:", error);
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

router.afterEach(() => {
  // 结束进度条
  NProgress.done();
});

export default router;
