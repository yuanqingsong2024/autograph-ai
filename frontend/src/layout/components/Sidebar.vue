<template>
  <div class="sidebar">
    <!-- Logo区域 -->
    <div class="sidebar-logo">
      <router-link to="/dashboard" class="sidebar-logo-link">
        <img :src="logoSrc" alt="Autograph.ai" class="sidebar-logo-img" />
      </router-link>
    </div>

    <!-- 导航菜单 -->
    <el-scrollbar class="sidebar-scrollbar">
      <el-menu
        :default-active="activeMenu"
        :collapse="!appStore.sidebar.opened"
        :unique-opened="true"
        :collapse-transition="false"
        mode="vertical"
        class="sidebar-menu"
        router
      >
        <!-- 仪表盘 -->
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <template #title>仪表盘</template>
        </el-menu-item>

        <!-- 创作中心 - 合并数据采集、AI生成、内容发布 -->
        <el-menu-item index="/creation-center">
          <el-icon><EditPen /></el-icon>
          <template #title>创作中心</template>
        </el-menu-item>

        <!-- 内容工作台 -->
        <el-menu-item index="/workspace">
          <el-icon><Aim /></el-icon>
          <template #title>内容工作台</template>
        </el-menu-item>

        <!-- 内容库 - 统一管理所有历史内容 -->
        <el-menu-item index="/content-library">
          <el-icon><FolderOpened /></el-icon>
          <template #title>内容库</template>
        </el-menu-item>

        <!-- SEO 分析 -->
        <el-menu-item index="/seo/analyze">
          <el-icon><Search /></el-icon>
          <template #title>SEO 分析</template>
        </el-menu-item>

        <!-- SEO 优化 -->
        <el-menu-item index="/seo/optimize">
          <el-icon><MagicStick /></el-icon>
          <template #title>SEO 优化</template>
        </el-menu-item>

        <!-- SEO 竞品 -->
        <el-menu-item index="/seo/competitors">
          <el-icon><User /></el-icon>
          <template #title>竞品分析</template>
        </el-menu-item>

        <!-- SEO 关键词 -->
        <el-menu-item index="/seo/keywords">
          <el-icon><Key /></el-icon>
          <template #title>关键词研究</template>
        </el-menu-item>

        <!-- GEO 仪表盘 -->
        <el-menu-item index="/geo/dashboard">
          <el-icon><DataBoard /></el-icon>
          <template #title>GEO 仪表盘</template>
        </el-menu-item>

        <!-- GEO 分析 -->
        <el-menu-item index="/geo/analyze">
          <el-icon><Monitor /></el-icon>
          <template #title>GEO 分析</template>
        </el-menu-item>

        <!-- GEO AI 监控 -->
        <el-menu-item index="/geo/monitor">
          <el-icon><Aim /></el-icon>
          <template #title>AI 搜索监控</template>
        </el-menu-item>

        <!-- GEO 品牌追踪 -->
        <el-menu-item index="/geo/brands">
          <el-icon><TrendCharts /></el-icon>
          <template #title>品牌追踪</template>
        </el-menu-item>

        <!-- 系统设置 -->
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>
          <template #title>系统设置</template>
        </el-menu-item>
      </el-menu>
    </el-scrollbar>

    <!-- 底部信息 -->
    <div v-if="appStore.sidebar.opened" class="sidebar-footer">
      <div class="version-badge">
        <span class="version-text">v{{ appStore.systemInfo.version }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { useAppStore } from "@/stores/app";
import {
  Odometer,
  Setting,
  EditPen,
  FolderOpened,
  Search,
  MagicStick,
  Monitor,
  DataLine,
  Aim,
  User,
  Key,
  DataBoard,
  TrendCharts,
} from "@element-plus/icons-vue";

const route = useRoute();
const appStore = useAppStore();

// Logo 根据主题切换
const logoSrc = computed(() => {
  return appStore.isDark ? "/logo2.png" : "/logo3.png";
});

// 当前激活的菜单项
const activeMenu = computed(() => {
  const { path } = route;

  // 处理子路由的情况
  if (path.startsWith("/creation-center")) {
    return "/creation-center";
  }
  if (path.startsWith("/workspace")) {
    return "/workspace";
  }
  if (path.startsWith("/content-library")) {
    return "/content-library";
  }
  if (path.startsWith("/seo/analyze")) {
    return "/seo/analyze";
  }
  if (path.startsWith("/seo/optimize")) {
    return "/seo/optimize";
  }
  if (path.startsWith("/seo/competitors")) {
    return "/seo/competitors";
  }
  if (path.startsWith("/seo/keywords")) {
    return "/seo/keywords";
  }
  if (path.startsWith("/geo/dashboard")) {
    return "/geo/dashboard";
  }
  if (path.startsWith("/geo/analyze")) {
    return "/geo/analyze";
  }
  if (path.startsWith("/geo/optimize")) {
    return "/geo/optimize";
  }
  if (path.startsWith("/geo/monitor")) {
    return "/geo/monitor";
  }
  if (path.startsWith("/geo/brands")) {
    return "/geo/brands";
  }
  // 旧路由重定向到创作中心
  if (path.startsWith("/data-collection")) {
    return "/creation-center";
  }
  if (path.startsWith("/ai-generation")) {
    return "/creation-center";
  }
  if (path.startsWith("/publishing")) {
    return "/creation-center";
  }
  if (path.startsWith("/settings")) {
    return path;
  }
  if (path.startsWith("/help")) {
    return path;
  }

  return path;
});
</script>

<style lang="scss" scoped>
.sidebar {
  height: 100vh;
  /* Light mode glassmorphism */
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-right: 1px solid rgba(0, 0, 0, 0.05);
  box-shadow: 4px 0 24px rgba(0, 0, 0, 0.02);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

  /**
   * 深色主题毛玻璃效果
   */
  .dark & {
    background: rgba(15, 23, 42, 0.75);
    box-shadow: 4px 0 24px rgba(0, 0, 0, 0.2);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border-right: 1px solid rgba(255, 255, 255, 0.05);
  }
}

.sidebar-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  /* Logo area also gets glass effect, slightly more opaque */
  background: rgba(255, 255, 255, 0.4);
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
  padding: 8px 0;
  position: relative;
  z-index: 999;
  backdrop-filter: blur(10px);

  .dark & {
    background: rgba(30, 41, 59, 0.4);
    border-bottom-color: rgba(255, 255, 255, 0.05);
  }
}

.sidebar-logo-link {
  display: flex;
  align-items: center;
  text-decoration: none;
  color: #fff;
  padding: 8px 12px;
  width: 100%;
  justify-content: center;
  border-radius: 12px;
  transition: all 0.3s ease;

  &:hover {
    background: rgba(79, 172, 254, 0.1);
    transform: scale(1.02);

    .dark & {
      background: rgba(79, 172, 254, 0.15);
    }
  }
}

.sidebar-logo-img {
  height: 48px;
  width: 100%;
  max-width: 100%;
  object-fit: contain;
  filter: brightness(1.1) contrast(1.1);
  transition: all 0.3s ease;

  .dark & {
    filter: brightness(1.3) contrast(1.2)
      drop-shadow(0 0 8px rgba(79, 172, 254, 0.3));
  }

  .sidebar-logo-link:hover & {
    filter: brightness(1.2) contrast(1.15);

    .dark & {
      filter: brightness(1.4) contrast(1.25)
        drop-shadow(0 0 12px rgba(79, 172, 254, 0.5));
    }
  }
}

.sidebar-scrollbar {
  flex: 1;

  :deep(.el-scrollbar__view) {
    height: 100%;
  }
}

.sidebar-menu {
  border: none;
  background: transparent;
  padding: 8px;

  /**
   * 菜单项样式优化
   */
  :deep(.el-menu-item) {
    color: #4b5563;
    background: transparent;
    border: none;
    margin: 4px 0;
    border-radius: 12px; /* 更圆润的圆角 */
    position: relative;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    height: 50px;
    line-height: 50px;

    &:hover {
      background: rgba(255, 255, 255, 0.6);
      color: #000;
      transform: translateX(4px);
    }

    &.is-active {
      /* 更新为 Cyan-Blue 渐变 (#4facfe -> #00f2fe) */
      background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
      color: #fff;
      box-shadow: 0 8px 16px rgba(79, 172, 254, 0.3);
      font-weight: 600;

      /* 指示器优化 */
      &::before {
        content: "";
        position: absolute;
        left: 0;
        top: 50%;
        transform: translateY(-50%);
        width: 4px;
        height: 24px;
        background: rgba(255, 255, 255, 0.8);
        border-radius: 0 4px 4px 0;
        box-shadow: 2px 0 4px rgba(0, 0, 0, 0.1);
      }
    }

    .el-icon {
      color: inherit;
      transition: transform 0.3s ease;
      font-size: 20px;
    }

    &:hover .el-icon {
      transform: scale(1.1) rotate(5deg);
    }

    .dark & {
      color: #94a3b8;

      &:hover {
        background: rgba(255, 255, 255, 0.05);
        color: #f1f5f9;
      }

      &.is-active {
        /* 深色模式下保持同样的渐变，或者稍微调整 */
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: #fff;
        box-shadow: 0 8px 20px rgba(0, 242, 254, 0.25);
      }
    }
  }

  // 子菜单样式适配
  :deep(.el-sub-menu) {
    .el-sub-menu__title {
      color: #4b5563;
      background: transparent;
      border: none;
      margin: 4px 0;
      border-radius: 12px;
      height: 50px;
      line-height: 50px;

      &:hover {
        background: rgba(255, 255, 255, 0.6);
        color: #000;
      }

      .dark & {
        color: #94a3b8;
        &:hover {
          background: rgba(255, 255, 255, 0.05);
          color: #f1f5f9;
        }
      }
    }
  }

  // 折叠状态样式
  &.el-menu--collapse {
    width: 64px;
    padding: 8px 4px;

    :deep(.el-menu-item) {
      padding: 0 !important;
      justify-content: center;
      margin: 8px 0;
      width: 100%;

      .el-tooltip__trigger {
        justify-content: center;
      }

      .el-icon {
        margin: 0;
      }

      &.is-active {
        box-shadow: 0 8px 16px rgba(79, 172, 254, 0.4);

        &::before {
          display: none; /* 折叠时不显示左侧条 */
        }
      }
    }

    :deep(.el-sub-menu__title) {
      padding: 0 !important;
      justify-content: center;

      .el-icon {
        margin: 0;
      }
      .el-sub-menu__icon-arrow {
        display: none;
      }
    }
  }
}

.sidebar-footer {
  padding: 16px;
  display: flex;
  justify-content: center;
  align-items: center;
  background: transparent;
  border-top: 1px solid rgba(0, 0, 0, 0.05);

  .dark & {
    border-top-color: rgba(255, 255, 255, 0.05);
  }
}

.version-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px 12px;
  background: rgba(79, 172, 254, 0.1);
  border: 1px solid rgba(79, 172, 254, 0.2);
  border-radius: 20px;
  transition: all 0.3s ease;

  &:hover {
    background: rgba(79, 172, 254, 0.2);
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(79, 172, 254, 0.2);
  }

  .dark & {
    background: rgba(79, 172, 254, 0.1);
    border-color: rgba(79, 172, 254, 0.2);
  }
}

.version-text {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.5px;
  color: #4facfe;
}
</style>
