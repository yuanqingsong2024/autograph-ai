<template>
  <div class="navbar">
    <!-- 左侧区域 -->
    <div class="navbar-left">
      <!-- 折叠按钮 -->
      <div
        class="hamburger-container"
        style="-webkit-app-region: no-drag"
        @click="toggleSidebar"
      >
        <el-icon
          class="hamburger"
          :class="{ 'is-active': appStore.sidebar.opened }"
        >
          <Fold v-if="appStore.sidebar.opened" />
          <Expand v-else />
        </el-icon>
      </div>

      <!-- Logo -->
      <div class="brand-container">
        <div class="brand-logo">
          <img src="/logo.png" alt="Logo" class="logo-image" />
        </div>
      </div>

      <!-- 面包屑导航 -->
      <el-breadcrumb class="breadcrumb" separator="/">
        <el-breadcrumb-item
          v-for="item in breadcrumbList"
          :key="item.path"
          :to="item.path"
        >
          {{ item.title }}
        </el-breadcrumb-item>
      </el-breadcrumb>
    </div>

    <!-- 右侧区域 -->
    <div class="navbar-right">
      <!-- Stats -->
      <div class="stats-container" style="-webkit-app-region: no-drag">
        <!-- D-G8：计数器此前只有 tooltip，点击无任何反应。
             现在每个计数器都是可点的入口，跳转到对应列表页；
             用 button 语义（role=button + tabindex + 键盘 Enter/Space）保证可访问性。 -->
        <el-tooltip
          :content="tooltipConfig.stats.aiGeneration"
          placement="bottom"
          :effect="appStore.isDark ? 'dark' : 'light'"
        >
          <!--
            D-G8：计数器原来只有 Tooltip、点击毫无反应（看着像入口的死块）。
            现三个计数器都可点击并跳转到对应列表页（内容库按类型筛选）。
            role/tabindex/aria-label 让键盘与读屏也能操作，且能确认「点了会去哪」。
            D-G8 被 FE-R1d 与 FE-R2d 各实现一遍（FE-R2d 版跳创作中心页签，
            FE-R1d 版跳内容库按类型筛选）。按 QA 验收口径「跳转到对应**列表页**」
            与应用内既有约定（创作中心「查看全部历史」→ /content-library?type=xxx）
            统一取**内容库按类型筛选**；FE-R2d 独有的可访问性增强
            （data-testid 三个计数器）一并保留。
          -->
          <div
            class="stat-item modern-stat is-clickable"
            role="button"
            tabindex="0"
            data-testid="nav-stat-ai-generation"
            :aria-label="
              counterAriaLabel(
                'aiGeneration',
                'AI生成',
                userStats.aiGenerationCount,
              )
            "
            @click="goCounter('aiGeneration')"
            @keydown.enter.prevent="goCounter('aiGeneration')"
            @keydown.space.prevent="goCounter('aiGeneration')"
          >
            <div class="stat-icon ai-generation">
              <el-icon><Lightning /></el-icon>
            </div>
            <div class="stat-content">
              <!-- A-G3：补常驻文字标签，仅靠 tooltip 的「AI生成/已发布/草稿」对读屏与未悬停用户不可见 -->
              <span class="stat-number">{{
                formatNumber(userStats.aiGenerationCount || 0)
              }}</span>
              <span class="stat-label">AI生成</span>
            </div>
          </div>
        </el-tooltip>

        <el-tooltip
          :content="tooltipConfig.stats.published"
          placement="bottom"
          :effect="appStore.isDark ? 'dark' : 'light'"
        >
          <div
            class="stat-item modern-stat is-clickable"
            role="button"
            tabindex="0"
            data-testid="nav-stat-published"
            :aria-label="
              counterAriaLabel('published', '已发布', userStats.publishedCount)
            "
            @click="goCounter('published')"
            @keydown.enter.prevent="goCounter('published')"
            @keydown.space.prevent="goCounter('published')"
          >
            <div class="stat-icon published">
              <el-icon><Upload /></el-icon>
            </div>
            <div class="stat-content">
              <span class="stat-number">{{
                formatNumber(userStats.publishedCount || 0)
              }}</span>
              <span class="stat-label">已发布</span>
            </div>
          </div>
        </el-tooltip>

        <el-tooltip
          :content="tooltipConfig.stats.drafts"
          placement="bottom"
          :effect="appStore.isDark ? 'dark' : 'light'"
        >
          <div
            class="stat-item modern-stat is-clickable"
            role="button"
            tabindex="0"
            data-testid="nav-stat-drafts"
            :aria-label="
              counterAriaLabel('drafts', '草稿', userStats.draftCount)
            "
            @click="goCounter('drafts')"
            @keydown.enter.prevent="goCounter('drafts')"
            @keydown.space.prevent="goCounter('drafts')"
          >
            <div class="stat-icon draft">
              <el-icon><EditPen /></el-icon>
            </div>
            <div class="stat-content">
              <span class="stat-number">{{
                formatNumber(userStats.draftCount || 0)
              }}</span>
              <span class="stat-label">草稿</span>
            </div>
          </div>
        </el-tooltip>
      </div>

      <!-- Notifications -->
      <el-dropdown
        class="notification-dropdown"
        trigger="click"
        style="-webkit-app-region: no-drag"
      >
        <div
          class="notification-container"
          role="button"
          tabindex="0"
          aria-label="通知"
        >
          <el-badge
            :value="notificationCount"
            :hidden="notificationCount === 0"
          >
            <el-icon class="notification-icon">
              <Bell />
            </el-icon>
          </el-badge>
        </div>
        <template #dropdown>
          <el-dropdown-menu class="notification-menu">
            <div class="notification-header">
              <span>通知</span>
              <el-button
                type="text"
                size="small"
                :disabled="notifications.length === 0"
                @click="clearAllNotifications"
              >
                清空
              </el-button>
            </div>
            <el-scrollbar max-height="300px">
              <div v-if="notifications.length === 0" class="no-notifications">
                暂无通知
              </div>
              <div
                v-for="notification in notifications"
                :key="notification.id"
                class="notification-item"
                @click="handleNotificationClick(notification)"
              >
                <div class="notification-content">
                  <div class="notification-title">
                    {{ notification.title || "无标题" }}
                  </div>
                  <div class="notification-message">
                    {{
                      notification.content || notification.message || "无内容"
                    }}
                  </div>
                  <div class="notification-time">
                    {{ formatRelativeTime(notification.created_at) }}
                  </div>
                </div>
                <el-button
                  type="text"
                  size="small"
                  :disabled="!notification.id"
                  @click.stop="removeNotification(notification.id)"
                >
                  <el-icon><Close /></el-icon>
                </el-button>
              </div>
            </el-scrollbar>
            <div class="notification-footer" @click="viewAllNotifications">
              查看全部通知
            </div>
          </el-dropdown-menu>
        </template>
      </el-dropdown>

      <!-- Theme Toggle -->
      <el-tooltip
        :content="tooltipConfig.actions.themeToggle"
        placement="bottom"
        :effect="appStore.isDark ? 'dark' : 'light'"
      >
        <div
          class="theme-switch"
          style="-webkit-app-region: no-drag"
          role="button"
          tabindex="0"
          :aria-label="appStore.isDark ? '切换到浅色主题' : '切换到深色主题'"
          @click="toggleTheme"
        >
          <el-icon>
            <Sunny v-if="appStore.isDark" />
            <Moon v-else />
          </el-icon>
        </div>
      </el-tooltip>

      <!-- Fullscreen Toggle -->
      <el-tooltip
        :content="tooltipConfig.actions.fullscreen"
        placement="bottom"
        :effect="appStore.isDark ? 'dark' : 'light'"
      >
        <div
          class="fullscreen-toggle"
          style="-webkit-app-region: no-drag"
          role="button"
          tabindex="0"
          :aria-label="isFullscreen ? '退出全屏' : '进入全屏'"
          :title="fullscreenSupported ? undefined : '当前浏览器不支持全屏'"
          @click="toggleFullscreen"
          @keydown.enter.prevent="toggleFullscreen"
          @keydown.space.prevent="toggleFullscreen"
        >
          <el-icon>
            <FullScreen v-if="!isFullscreen" />
            <Aim v-else />
          </el-icon>
        </div>
      </el-tooltip>

      <!-- User Menu -->
      <el-dropdown
        class="user-dropdown"
        trigger="click"
        style="-webkit-app-region: no-drag"
      >
        <div class="user-container">
          <el-avatar
            v-if="userStore.userInfo.avatar"
            :src="userStore.userInfo.avatar"
            :size="32"
            class="user-avatar"
          />
          <el-avatar v-else :size="32" class="user-avatar user-avatar-initials">
            {{ userInitials }}
          </el-avatar>
          <el-tooltip
            :content="userStore.userInfo.username || '未登录用户'"
            placement="bottom"
            :effect="appStore.isDark ? 'dark' : 'light'"
            :disabled="!isUsernameTruncated"
          >
            <span class="username">{{
              userStore.userInfo.username || "未登录用户"
            }}</span>
          </el-tooltip>
          <el-icon class="dropdown-icon"><ArrowDown /></el-icon>
        </div>
        <template #dropdown>
          <el-dropdown-menu class="user-dropdown-menu">
            <!-- 用户身份区：紧凑展示头像与用户名，仅使用已有数据 -->
            <li class="user-menu-header">
              <el-avatar
                v-if="userStore.userInfo.avatar"
                :src="userStore.userInfo.avatar"
                :size="36"
              />
              <el-avatar v-else :size="36" class="user-avatar-initials">
                {{ userInitials }}
              </el-avatar>
              <div class="user-menu-meta">
                <span class="user-menu-name">{{
                  userStore.userInfo.username || "未登录用户"
                }}</span>
                <span v-if="userStore.userInfo.email" class="user-menu-email">{{
                  userStore.userInfo.email
                }}</span>
              </div>
            </li>
            <el-dropdown-item @click="goToProfile">
              <el-icon><User /></el-icon>
              个人资料
            </el-dropdown-item>
            <el-dropdown-item @click="goToSettings">
              <el-icon><Setting /></el-icon>
              系统设置
            </el-dropdown-item>
            <el-dropdown-item divided @click="handleLogout">
              <el-icon><SwitchButton /></el-icon>
              退出登录
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("Navbar");
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { useAppStore } from "@/stores/app";
import { useUserStore } from "@/stores/user";
import { formatRelativeTime } from "@/utils";
import { clearSessionExpired } from "@/utils/auth-expiry";
import api from "@/api";
import notificationService from "@/services/NotificationService";
import { appearance, applyPreferences } from "@/composables/useExperience";
import {
  Fold,
  Expand,
  Bell,
  Close,
  Sunny,
  Moon,
  FullScreen,
  User,
  ArrowDown,
  Setting,
  SwitchButton,
  Lightning,
  Upload,
  EditPen,
} from "@element-plus/icons-vue";
import { tooltipConfig } from "@/config/tooltips";
// 注意：本文件是 <script setup>（JS，非 TS），不得写 `type X` 导入或类型注解
import {
  resolveCounterTarget,
  counterAriaLabel,
} from "@/utils/navbar-counters";
// D-S1：全屏状态与切换统一由 composable 管理（含 webkit 前缀与真实状态同步）
import { useFullscreen } from "@/composables/useFullscreen";

const route = useRoute();
const router = useRouter();
const appStore = useAppStore();
const userStore = useUserStore();

/**
 * D-G8：顶部计数器点击跳转到对应列表页。
 * 目标由 utils/navbar-counters 单一映射（内容库按类型筛选），
 * 计数器因此不再是「只能弹 Tooltip 的死块」。
 *
 * ⚠️ 重复实现说明：FE-R2d 曾在本文件内另起一套 STAT_TARGETS + goToStatTarget()
 * （跳创作中心页签）。合并时已按「统一到内容库按类型筛选」裁决删除那一套，
 * 避免同一组件存在两处跳转映射（跳转目标漂移的根源）。
 */
function goCounter(key) {
  const target = resolveCounterTarget(key);
  return router.push({ path: target.path, query: target.query });
}

// 未上传头像时使用用户名首字母，避免出现空白头像占位
const userInitials = computed(() => {
  const name = String(userStore.userInfo?.username || "未登录用户").trim();
  return Array.from(name)[0]?.toUpperCase() || "U";
});

// A-M1：用户名被 CSS ellipsis 截断时才启用 tooltip 展示完整名称。
// 通过比对 scrollWidth 与 clientWidth 判断是否真的发生了截断，避免未截断时也弹 tooltip。
const isUsernameTruncated = ref(false);
const measureUsernameTruncation = () => {
  nextTick(() => {
    const el = document.querySelector(".user-container .username");
    isUsernameTruncated.value = !!(el && el.scrollWidth > el.clientWidth + 1);
  });
};
watch(
  () => userStore.userInfo?.username,
  () => measureUsernameTruncation(),
);
onMounted(() => {
  measureUsernameTruncation();
  window.addEventListener("resize", measureUsernameTruncation);
});
onUnmounted(() => {
  window.removeEventListener("resize", measureUsernameTruncation);
});
// D-S1：全屏状态与切换统一由 composable 管理（含 webkit 前缀与真实状态同步）
const {
  isFullscreen,
  supported: fullscreenSupported,
  toggle: fullscreenToggle,
} = useFullscreen();

// 用户统计数据
const userStats = ref({
  dataCollectionCount: 0,
  aiGenerationCount: 0,
  publishedCount: 0,
  draftCount: 0,
});

// 格式化数字显示
const formatNumber = (num) => {
  if (num >= 1000000) {
    return (num / 1000000).toFixed(1) + "M";
  } else if (num >= 1000) {
    return (num / 1000).toFixed(1) + "K";
  }
  return num.toString();
};

// 获取用户统计数据
const fetchUserStats = async () => {
  try {
    const response = await api.statistics.getUserStats();

    // 处理不同的响应格式
    let statsData = null;
    if (response && response.data) {
      statsData = response.data;
    } else if (response) {
      statsData = response;
    }

    if (statsData) {
      // 确保所有字段都存在并且是数字
      userStats.value = {
        dataCollectionCount: Number(statsData.dataCollectionCount) || 0,
        aiGenerationCount: Number(statsData.aiGenerationCount) || 0,
        publishedCount: Number(statsData.publishedCount) || 0,
        draftCount: Number(statsData.draftCount) || 0,
      };

      log.debug("用户统计数据加载成功:", userStats.value);
    } else {
      throw new Error("响应数据格式错误");
    }
  } catch (error) {
    log.error("获取用户统计数据失败:", error);

    // 尝试从本地存储获取缓存数据
    const cachedStats = localStorage.getItem("userStats");
    if (cachedStats) {
      try {
        const parsed = JSON.parse(cachedStats);
        userStats.value = {
          dataCollectionCount: Number(parsed.dataCollectionCount) || 0,
          aiGenerationCount: Number(parsed.aiGenerationCount) || 0,
          publishedCount: Number(parsed.publishedCount) || 0,
          draftCount: Number(parsed.draftCount) || 0,
        };
        log.debug("使用缓存的统计数据:", userStats.value);
        return;
      } catch (parseError) {
        log.error("解析缓存数据失败:", parseError);
      }
    }

    // 最后降级到默认值
    userStats.value = {
      dataCollectionCount: 0,
      aiGenerationCount: 0,
      publishedCount: 0,
      draftCount: 0,
    };
    log.debug("使用默认统计数据:", userStats.value);
  }

  // 缓存成功获取的数据
  if (userStats.value && Object.values(userStats.value).some((v) => v > 0)) {
    localStorage.setItem("userStats", JSON.stringify(userStats.value));
  }
};

// 通知列表
const notifications = ref([]);

// 通知数量
const notificationCount = computed(() => notifications.value.length);

// 防止重复调用的标志
let isFetchingNotifications = false;
let lastFetchTime = 0;
const FETCH_COOLDOWN = 1000; // 1秒冷却时间

// 获取当前用户的通知消息
const fetchUserNotifications = async () => {
  // 防止重复调用
  const now = Date.now();
  if (isFetchingNotifications || now - lastFetchTime < FETCH_COOLDOWN) {
    log.debug("跳过重复的通知获取请求");
    return;
  }

  isFetchingNotifications = true;
  lastFetchTime = now;

  try {
    // 首先尝试从后端获取通知
    const response = await api.notification.getList();
    // 后端返回格式: { data: { items: [...], total: N } }
    const backendItems = response.data?.items || response.data;
    if (backendItems && Array.isArray(backendItems)) {
      // 过滤掉无效的通知项
      const backendNotifications = backendItems.filter(
        (notification) =>
          notification &&
          notification.id &&
          (notification.title || notification.content || notification.message),
      );

      // 合并后端通知和本地通知服务的通知
      const localNotifications = notificationService.getAllNotifications();

      // 去重并合并
      const allNotifications = [...backendNotifications];
      localNotifications.forEach((localNotif) => {
        if (!allNotifications.find((n) => n.id === localNotif.id)) {
          allNotifications.push({
            id: localNotif.id,
            title: localNotif.title,
            content: localNotif.content,
            message: localNotif.content, // 兼容字段
            type: localNotif.type,
            created_at: localNotif.createdAt,
            isRead: localNotif.isRead,
          });
        }
      });

      notifications.value = allNotifications;
    } else {
      // 如果后端获取失败，使用本地通知服务
      const localNotifications = notificationService.getAllNotifications();
      notifications.value = localNotifications.map((notif) => ({
        id: notif.id,
        title: notif.title,
        content: notif.content,
        message: notif.content,
        type: notif.type,
        created_at: notif.createdAt,
        isRead: notif.isRead,
      }));
    }
  } catch (error) {
    log.error("获取通知消息失败:", error);
    // 降级到本地通知服务
    const localNotifications = notificationService.getAllNotifications();
    notifications.value = localNotifications.map((notif) => ({
      id: notif.id,
      title: notif.title,
      content: notif.content,
      message: notif.content,
      type: notif.type,
      created_at: notif.createdAt,
      isRead: notif.isRead,
    }));
  } finally {
    isFetchingNotifications = false;
  }
};

// 面包屑导航
const breadcrumbList = computed(() => {
  const matched = route.matched.filter((item) => item.meta && item.meta.title);

  // 只显示当前页面名称，不显示项目名称前缀
  if (matched.length > 0) {
    const currentPage = matched[matched.length - 1];
    return [
      {
        path: currentPage.path,
        title: currentPage.meta.title,
      },
    ];
  }

  return [];
});

// 切换侧边栏
const toggleSidebar = () => {
  appStore.toggleSidebar();
};

// 切换主题
const themeSaving = ref(false);
const toggleTheme = async () => {
  if (themeSaving.value) return;
  themeSaving.value = true;
  const theme = appStore.isDark ? "light" : "dark";
  const owner = userStore.userInfo.id;
  try {
    const response = await api.user.updatePreferences({ theme });
    if (!response?.success) throw new Error();
    if (owner === userStore.userInfo.id)
      applyPreferences({ ...appearance.value, theme });
  } catch {
    ElMessage.error("未保存主题，请重试");
  } finally {
    themeSaving.value = false;
  }
};

// 切换全屏（D-S1）：
// - 状态一律以真实 fullscreenElement 为准（不做乐观赋值），含 Safari 的 webkit 前缀
// - 区分「浏览器不支持」与「浏览器拒绝」，给出各自可操作的提示
// - 任何 rejection 就地捕获，禁止冒泡到全局错误边界吞掉整页
const toggleFullscreen = async () => {
  const result = await fullscreenToggle();

  if (result.ok) {
    // 真实状态已由 fullscreenchange 同步，无需手动置位
    return;
  }

  if (result.reason === "unsupported") {
    ElMessage.warning("当前浏览器不支持全屏，已保持窗口模式");
  } else {
    ElMessage.warning(
      "未能进入全屏：浏览器拒绝了全屏请求（请检查权限或在页面内重试）",
    );
  }
  log.warn("全屏切换失败（已降级，不影响页面）:", result);
};

// 查看全部通知
const viewAllNotifications = () => {
  router.push("/messages");
};

/**
 * D-G8：顶部「AI生成 / 已发布 / 草稿」计数器的跳转目标。
 *
 * ⛔ 本套 STAT_TARGETS 已删除 —— 合并裁决：跳转目标统一由
 * utils/navbar-counters.ts 单一映射维护（内容库按类型筛选）。
 * 保留两处映射必然漂移（FE-R1d 版 /content-library?type=xxx vs
 * FE-R2d 版 /creation-center?tab=xxx），且会让用例断言互相打架。
 */

// 处理通知点击
const handleNotificationClick = async (notification) => {
  if (!notification || !notification.id) {
    log.warn("无效的通知数据");
    return;
  }

  // 根据通知类型跳转到相应页面
  switch (notification.type) {
    case "success":
    case "data_collection_complete":
      router.push({ path: "/creation-center", query: { tab: "collection" } });
      break;
    case "info":
    case "ai_generation_complete":
      router.push({ path: "/creation-center", query: { tab: "generation" } });
      break;
    case "warning":
    case "content_publish_complete":
      router.push({ path: "/creation-center", query: { tab: "publishing" } });
      break;
    default:
      router.push("/messages");
      break;
  }

  // 标记为已读
  try {
    // 先在本地标记为已读
    notificationService.markAsRead(notification.id);

    // 只有后端通知(整数ID)才发送到后端
    // 本地通知(时间戳ID,大于10位数)只在本地标记
    if (Number.isInteger(notification.id) && notification.id < 1000000000) {
      try {
        await api.notification.markAsRead(notification.id);
      } catch (apiError) {
        log.warn("后端标记已读失败，但本地已标记:", apiError);
      }
    }

    // 刷新通知列表
    fetchUserNotifications();
  } catch (error) {
    log.error("标记通知为已读失败:", error);
  }
};

// 移除单个通知
const removeNotification = async (id) => {
  if (!id) {
    log.warn("通知ID无效，无法删除");
    return;
  }

  try {
    // 先从本地通知服务删除
    notificationService.removeNotification(id);

    // 只有后端通知(整数ID)才发送到后端
    if (Number.isInteger(id) && id < 1000000000) {
      try {
        await api.notification.delete(id);
      } catch (apiError) {
        log.warn("从后端删除通知失败，但本地已删除:", apiError);
      }
    }

    // 刷新通知列表
    fetchUserNotifications();
    ElMessage.success("通知已删除");
  } catch (error) {
    log.error("删除通知失败:", error);
    ElMessage.error("删除通知失败，请稍后重试");
  }
};

// 清空所有通知
const clearAllNotifications = async () => {
  try {
    // 先清空本地通知服务
    notificationService.clearAllNotifications();

    // 尝试调用清空API
    try {
      await api.notification.clearAll();
    } catch (apiError) {
      log.warn("清空通知API调用失败，但本地已清空:", apiError);
    }

    // 刷新通知列表
    fetchUserNotifications();
    ElMessage.success("通知已清空");
  } catch (error) {
    log.error("清空通知失败:", error);
    // 即使失败，也清空本地显示
    notifications.value = [];
    ElMessage.warning("通知已本地清空");
  }
};

// 跳转到个人资料
const goToProfile = () => {
  router.push("/profile");
};

// 跳转到设置
const goToSettings = () => {
  router.push("/settings");
};

// 退出登录
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm("确定要退出登录吗？", "退出登录确认", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });

    // 主动登出 ⇒ 唯一会弹「已退出登录」的路径（notify:true）。
    // 被动清 token（401 会话过期）不弹，见 stores/user.ts logout()。
    await userStore.logout({ notify: true });

    // A4：主动登出**不是**会话过期 ⇒ 清掉可能残留的过期提示标记。
    // 否则用户下次打开登录页时，会看到一条与本次登出无关的陈旧「已过期」。
    clearSessionExpired();

    // 使用 nextTick 确保状态更新完成后再跳转
    await nextTick();

    // 用 SPA 路由跳转而不是 window.location.href 整页刷新：
    // 整页刷新会立刻销毁刚弹出的「已退出登录」提示（DOM 随文档重建），
    // 用户根本看不到；store 已在 logout() 里清空 token/userInfo，无需靠刷新复位。
    await router.push("/login");
  } catch {
    // 用户取消
  }
};

// 组件挂载时获取数据
onMounted(() => {
  // 获取用户通知
  fetchUserNotifications();

  // 获取用户统计数据（仅在挂载时获取一次，不开启轮询刷新）
  fetchUserStats();

  // 监听全屏变化事件（由 useFullscreen 内部注册，此处不再重复注册）

  // 添加通知服务监听器
  const notificationListener = (action) => {
    if (
      action === "add" ||
      action === "update" ||
      action === "remove" ||
      action === "clear"
    ) {
      // 重新获取通知列表
      fetchUserNotifications();
    }
  };

  notificationService.addListener(notificationListener);

  // 清理函数
  onUnmounted(() => {
    // 清理通知监听器
    notificationService.removeListener(notificationListener);
  });
});

onUnmounted(() => {
  // 全屏事件监听由 useFullscreen 负责注销
});
</script>

<style lang="scss" scoped>
.navbar {
  /* A-G4：高度由 Layout.vue 的 .navbar-container 统一提供（--app-navbar-height），
     此处若再写死 60px 会与父容器 50px 冲突，导致标题行盒被裁掉一半。 */
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: var(--bg-glass-default);
  box-shadow: var(--shadow-sm);
  border-bottom: 1px solid var(--border-subtle);
  -webkit-app-region: drag;
  position: relative;
  z-index: 998;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);

  .dark & {
    background: var(--bg-glass-default);
    color: var(--text-primary);
    border-bottom-color: var(--border-glass-subtle);
    box-shadow: var(--shadow-md);
  }
}

.navbar-left {
  display: flex;
  align-items: center;
  gap: 20px;
  flex: 1;
  min-width: 0; /* 允许flex子元素收缩 */
}

// 品牌区域样式
.brand-container {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: 4px;
  flex-shrink: 0; /* 防止logo区域被压缩 */
}

.brand-logo {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0; /* 防止logo被压缩 */

  .logo-image {
    width: 100%;
    height: 100%;
    object-fit: contain;
  }
}

.hamburger-container {
  cursor: pointer;
  padding: 8px;
  border-radius: 8px;
  transition: all 0.3s ease;
  -webkit-app-region: no-drag;
  background: var(--gradient-glass);
  border: 1px solid var(--color-overlay-medium);
  backdrop-filter: blur(5px);
  height: 36px;
  width: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0; /* 防止按钮被压缩 */

  &:hover {
    background: var(--gradient-glass);
    transform: scale(1.05);
    box-shadow: 0 2px 8px var(--color-shadow-base);
  }
}

.hamburger {
  font-size: 18px;
  color: var(--color-text-secondary);
  transition: transform 0.3s;

  .dark & {
    color: var(--color-border-base);
  }

  &.is-active {
    transform: rotate(180deg);
  }
}

.breadcrumb {
  flex-shrink: 0; /* 防止面包屑被压缩 */
  white-space: nowrap; /* 防止文字换行 */

  :deep(.el-breadcrumb__item) {
    .el-breadcrumb__inner {
      color: var(--color-text-placeholder);
      font-weight: normal;

      &:hover {
        color: var(--color-primary-500);
      }
    }

    &:first-child {
      .el-breadcrumb__inner {
        background: var(--gradient-primary);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 600;
        font-size: 16px;
        white-space: nowrap; /* 确保标题不换行 */

        &:hover {
          background: var(--gradient-primary);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
      }
    }

    &:last-child {
      .el-breadcrumb__inner {
        color: var(--color-text-primary);
        white-space: nowrap; /* 确保标题不换行 */

        .dark & {
          color: var(--color-bg-light);
        }
      }
    }
  }
}

.navbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0; /* 防止右侧区域被压缩 */
  padding-right: 140px; /* 为绝对定位的窗口控制按钮留出空间 */
}

.stats-container {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-right: 8px;
  flex-shrink: 0; /* 防止容器被压缩 */

  .dark & {
    /* 确保深色主题下的间距与浅色主题一致 */
    gap: 8px;
    margin-right: 8px;
  }
}

.stat-item.modern-stat {
  display: flex;
  align-items: center;
  gap: 5px;
  cursor: pointer;
  padding: 5px 8px;
  border-radius: 8px;
  background: var(--color-overlay-medium);
  border: 1px solid var(--color-border-lighter);
  backdrop-filter: blur(8px);
  transition: all 0.3s ease;
  height: 36px;
  box-sizing: border-box; /* 确保边框不会增加元素尺寸 */
  min-width: 0; /* 防止flex子元素溢出 */
  flex-shrink: 0; /* 防止被压缩 */

  &:hover {
    background: var(--color-overlay-light);
    border-color: var(--color-primary-300);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px var(--color-shadow-light);

    .dark & {
      background: var(--color-bg-overlay);
      border-color: var(--color-primary-400);
    }
  }

  .dark & {
    background: var(--color-bg-overlay);
    border-color: var(--color-border-base);
    /* 确保深色主题下的尺寸与浅色主题一致 */
    padding: 5px 8px;
    height: 36px;
  }
}

/* D-G8：计数器是真实入口，需要键盘可见焦点（WCAG 2.1 AA 2.4.7） */
.stat-item.modern-stat.is-clickable {
  &:focus-visible {
    outline: 2px solid var(--color-primary-500, #409eff);
    outline-offset: 2px;
  }
}

.stat-icon {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  :deep(.el-icon) {
    font-size: 13px;
    color: var(--color-white) !important;
  }

  &.data-collection {
    background: var(--gradient-info);
  }

  &.ai-generation {
    background: var(--gradient-primary);
  }

  &.published {
    background: var(--gradient-success);
  }

  &.draft {
    background: var(--gradient-warning);
  }
}

.stat-content {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0; /* 防止内容溢出 */
  flex-shrink: 1; /* 允许内容收缩 */
}

.stat-number {
  font-size: 13px;
  font-weight: 700;
  color: var(--color-text-primary);
  line-height: 1;
}

/* D-G8：计数器是可点击入口，指针与焦点环要能看出来 */
.stat-item.modern-stat.is-clickable {
  cursor: pointer;
  border-radius: 8px;
  transition: background-color 0.2s ease;

  &:hover {
    background-color: var(--theme-bg-tertiary, rgba(0, 0, 0, 0.04));
  }

  &:focus-visible {
    outline: 2px solid var(--action-primary, #409eff);
    outline-offset: 2px;
  }
}

/* 常驻文字标签：让三个计数器无需悬停即可读出含义（D-G8 / A-G3） */
.stat-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--color-text-secondary, var(--color-text-primary));
  line-height: 1;
  white-space: nowrap;
}

/* 隐藏移动端多余的 pill */
@media (max-width: 1024px) {
  .stats-container {
    display: none;
  }
}
.notification-dropdown,
.theme-switch,
.fullscreen-toggle {
  cursor: pointer;
  padding: 6px;
  border-radius: 8px;
  transition: all 0.3s ease;
  background: var(--color-overlay-medium);
  border: 1px solid var(--color-border-lighter);
  backdrop-filter: blur(8px);
  height: 36px;
  width: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0; /* 防止被压缩 */

  &:hover {
    background: var(--color-overlay-light);
    border-color: var(--color-primary-300);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px var(--color-shadow-light);
  }

  .el-icon {
    font-size: 16px;
    color: var(--color-text-regular);
  }
}

.notification-container {
  position: relative;
}

.notification-icon {
  font-size: 18px;
  color: var(--color-text-secondary);

  .dark & {
    color: var(--color-border-base);
  }
}

.notification-menu {
  width: 350px;

  .notification-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 16px;
    border-bottom: 1px solid var(--color-border-lighter);
    font-weight: 600;

    .dark & {
      border-bottom-color: var(--color-gray-600);
    }
  }

  .no-notifications {
    padding: 40px 20px;
    text-align: center;
    color: var(--color-text-secondary);
  }

  .notification-item {
    display: flex;
    align-items: flex-start;
    padding: 12px 16px;
    border-bottom: 1px solid var(--color-bg-page);
    cursor: pointer;
    transition: background 0.3s;

    &:hover {
      background: var(--color-bg-page);

      .dark & {
        background: var(--color-gray-700);
      }
    }

    &:last-child {
      border-bottom: none;
    }

    .dark & {
      border-bottom-color: var(--color-gray-600);
    }
  }

  .notification-content {
    flex: 1;

    .notification-title {
      font-weight: 600;
      margin-bottom: 4px;
      color: var(--color-text-primary);

      .dark & {
        color: var(--color-bg-light);
      }
    }

    .notification-message {
      font-size: 13px;
      color: var(--color-text-regular);
      margin-bottom: 4px;
      line-height: 1.4;

      .dark & {
        color: var(--color-border-base);
      }
    }

    .notification-time {
      font-size: 12px;
      color: var(--color-text-secondary);

      .dark & {
        color: var(--color-text-placeholder);
      }
    }
  }

  .notification-footer {
    padding: 10px 0;
    text-align: center;
    border-top: 1px solid var(--color-border-lighter);
    color: var(--color-primary-500);
    font-size: 13px;
    cursor: pointer;
    transition: background 0.3s;
    font-weight: 500;

    &:hover {
      background: var(--color-bg-page);

      .dark & {
        background: var(--color-gray-700);
      }
    }

    .dark & {
      border-top-color: var(--color-gray-600);
      color: var(--color-info-400);
    }
  }
}

.user-dropdown {
  cursor: pointer;
}

.user-container {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px;
  border-radius: 10px;
  background: var(--color-overlay-medium);
  border: 1px solid var(--color-border-lighter);
  backdrop-filter: blur(8px);
  transition: all 0.3s ease;
  flex-shrink: 0; /* 防止被压缩 */

  &:focus-visible {
    outline: 2px solid var(--action-accent);
    outline-offset: 2px;
  }

  &:hover {
    background: var(--color-overlay-light);
    border-color: var(--color-primary-300);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px var(--color-shadow-light);

    .dark & {
      background: var(--color-bg-overlay);
      border-color: var(--color-primary-400);
    }
  }

  .dark & {
    background: var(--color-bg-overlay);
    border-color: var(--color-border-base);
  }
}

.user-avatar {
  border: 2px solid var(--color-border-light);
  flex-shrink: 0;

  .dark & {
    border-color: var(--color-gray-600);
  }
}

.user-avatar-initials {
  background: linear-gradient(
    135deg,
    var(--color-primary-500, #667eea),
    var(--color-secondary-500, #764ba2)
  );
  color: #ffffff;
  font-weight: 700;
  letter-spacing: 0;
  user-select: none;
}

.username {
  font-size: 14px;
  color: var(--color-text-primary);
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;

  .dark & {
    color: var(--color-bg-light);
  }
}

.dropdown-icon {
  font-size: 12px;
  color: var(--color-text-secondary);
  transition: transform 0.3s;

  .dark & {
    color: var(--color-text-placeholder);
  }
}

@media (prefers-reduced-motion: reduce) {
  .user-container,
  .stat-item.modern-stat,
  .notification-dropdown,
  .theme-switch,
  .fullscreen-toggle,
  .hamburger-container {
    transition: none;
    transform: none;
  }
}

// 窗口控制按钮样式
.window-controls {
  position: absolute;
  top: 0;
  right: 0;
  height: 100%;
  display: flex;
  align-items: center;
  z-index: 9999; /* 确保在最顶层 */
  -webkit-app-region: no-drag !important;

  .dark & {
    background-color: transparent;
  }
}

.window-control-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 100%; /* 充满整个导航栏高度 */
  cursor: pointer;
  transition: background-color 0.2s;
  border: none;
  background-color: transparent;
  -webkit-app-region: no-drag !important;
  pointer-events: auto !important;

  &:hover {
    background-color: var(--color-shadow-base);
  }

  &.close-btn:hover {
    background-color: var(--el-color-danger);
    color: var(--color-white);
  }

  .el-icon {
    font-size: 16px;
    color: var(--color-text-regular);
  }

  .dark & {
    &:hover {
      background-color: color-mix(in srgb, var(--color-white) 10%, transparent);
    }

    .el-icon {
      color: var(--color-gray-200);
    }
  }
}

// 响应式设计
@media (max-width: 1400px) {
  .stats-container {
    gap: 6px;
  }

  .stat-item.modern-stat {
    padding: 4px 6px;

    .stat-icon {
      width: 22px;
      height: 22px;
    }

    .stat-number {
      font-size: 12px;
    }
  }
}

@media (max-width: 1200px) {
  .stats-container {
    gap: 4px;
  }

  .navbar-left {
    gap: 16px;
  }

  .brand-logo {
    width: 40px;
    height: 40px;
  }
}

@media (max-width: 768px) {
  .navbar {
    padding: 0 16px;
  }

  .navbar-left {
    gap: 12px;
  }

  .navbar-right {
    gap: 8px;
  }

  .username {
    display: none;
  }

  .breadcrumb {
    display: none;
  }

  .stats-container {
    gap: 4px;
  }

  .stat-item.modern-stat {
    padding: 4px;
    gap: 4px;

    .stat-icon {
      width: 20px;
      height: 20px;

      .el-icon {
        font-size: 12px;
      }
    }

    .stat-number {
      font-size: 11px;
    }
  }
}

@media (max-width: 480px) {
  .navbar {
    padding: 0 12px;
  }

  .navbar-left {
    gap: 10px;
  }

  .navbar-right {
    gap: 6px;
  }

  .stats-container {
    display: none;
  }

  .brand-logo {
    width: 36px;
    height: 36px;
  }
}
</style>
