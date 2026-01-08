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

        <!-- 内容库 - 统一管理所有历史内容 -->
        <el-menu-item index="/content-library">
          <el-icon><FolderOpened /></el-icon>
          <template #title>内容库</template>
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
} from "@element-plus/icons-vue";

const route = useRoute();
const appStore = useAppStore();

// Logo 根据主题切换
const logoSrc = computed(() => {
  return appStore.isDark ? '/logo2.png' : '/logo3.png';
});

// 当前激活的菜单项
const activeMenu = computed(() => {
  const { path } = route;

  // 处理子路由的情况
  if (path.startsWith("/creation-center")) {
    return "/creation-center";
  }
  if (path.startsWith("/content-library")) {
    return "/content-library";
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
  background: #ffffff;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.05);

  /**
   * 深色主题毛玻璃效果
   * Requirements: 4.5 - 应用 backdrop-filter blur
   */
  .dark & {
    background: linear-gradient(
      135deg,
      rgba(31, 41, 55, 0.92) 0%,
      rgba(17, 24, 39, 0.95) 100%
    );
    box-shadow: 2px 0 20px rgba(0, 0, 0, 0.3);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-right: 1px solid rgba(255, 255, 255, 0.05);
  }
}

.sidebar-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8f9fa;
  border-bottom: 1px solid #e5e7eb;
  padding: 8px 0;
  position: relative;
  z-index: 999;

  .dark & {
    background: linear-gradient(
      135deg,
      rgba(55, 70, 95, 0.95) 0%,
      rgba(40, 50, 70, 0.95) 100%
    );
    border-bottom-color: rgba(102, 126, 234, 0.3);
    box-shadow: 0 2px 20px rgba(102, 126, 234, 0.15);
    backdrop-filter: blur(10px);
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
  border-radius: 8px;
  transition: all 0.3s ease;

  &:hover {
    background: rgba(102, 126, 234, 0.15);
    transform: scale(1.02);

    .dark & {
      background: rgba(102, 126, 234, 0.2);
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
      drop-shadow(0 0 8px rgba(102, 126, 234, 0.3));
  }

  .sidebar-logo-link:hover & {
    filter: brightness(1.2) contrast(1.15);

    .dark & {
      filter: brightness(1.4) contrast(1.25)
        drop-shadow(0 0 12px rgba(102, 126, 234, 0.5));
    }
  }
}

.sidebar-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 0 10px;
  color: #fff;
  white-space: nowrap;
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

  /**
   * 菜单项样式优化
   * 
   * Requirements: 4.2 - 添加平滑的 hover 过渡效果
   * Requirements: 4.3 - 激活状态显示渐变背景和左侧边框指示器
   */
  :deep(.el-menu-item) {
    color: #4b5563;
    background: transparent;
    border: none;
    margin: 4px 8px;
    border-radius: 8px;
    position: relative;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);

    &:hover {
      background: #f3f4f6;
      color: #111827;
      transform: translateX(2px);
    }

    &.is-active {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: #fff;
      box-shadow: 0 4px 12px rgba(102, 126, 234, 0.35);

      /* Requirements: 4.3 - 左侧边框指示器 */
      &::before {
        content: "";
        position: absolute;
        left: 0;
        top: 50%;
        transform: translateY(-50%);
        width: 3px;
        height: 20px;
        background: #fff;
        border-radius: 0 2px 2px 0;
      }
    }

    .el-icon {
      color: inherit;
      transition: transform 0.25s ease;
    }
    
    &:hover .el-icon {
      transform: scale(1.1);
    }

    .dark & {
      color: #bfcbd9;

      &:hover {
        background: rgba(255, 255, 255, 0.1);
        color: #fff;
      }

      &.is-active {
        background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
        color: #fff;
        box-shadow: 0 4px 12px rgba(124, 58, 237, 0.4);
      }
    }
  }

  :deep(.el-sub-menu) {
    .el-sub-menu__title {
      color: #4b5563;
      background: transparent;
      border: none;
      margin: 4px 8px;
      border-radius: 8px;

      &:hover {
        background: #f3f4f6;
        color: #111827;
      }

      .el-icon {
        color: inherit;
      }

      .dark & {
        color: #bfcbd9;

        &:hover {
          background: rgba(255, 255, 255, 0.1);
          color: #fff;
        }
      }
    }

    .el-menu {
      background: #f9fafb;

      .dark & {
        background: #0f172a;
      }

      .el-menu-item {
        padding-left: 50px !important;

        &.is-active {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

          .dark & {
            background: #409eff;
          }
        }
      }
    }
  }

  // 折叠状态样式
  &.el-menu--collapse {
    width: 64px;

    :deep(.el-menu-item) {
      padding: 0 20px !important;
      text-align: center;
      display: flex;
      align-items: center;
      justify-content: center;
      height: 56px;
      margin: 6px 4px;

      .el-tooltip__trigger {
        padding: 0;
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
      }

      .el-icon {
        margin-right: 0 !important;
        font-size: 22px;
      }

      &.is-active {
        width: calc(100% - 8px);
        margin-left: 4px;
        margin-right: 4px;

        .el-icon {
          font-size: 24px;
        }
      }
    }

    :deep(.el-sub-menu) {
      .el-sub-menu__title {
        padding: 0 20px !important;
        text-align: center;
        display: flex;
        align-items: center;
        justify-content: center;
        height: 56px;

        .el-sub-menu__icon-arrow {
          display: none;
        }

        .el-icon {
          margin-right: 0 !important;
          font-size: 22px;
        }
      }
    }
  }
}

.sidebar-footer {
  padding: 12px;
  display: flex;
  justify-content: center;
  align-items: center;
  border-top: 1px solid rgba(226, 232, 240, 0.5);
  background: transparent;

  .dark & {
    border-top-color: rgba(75, 85, 99, 0.3);
  }
}

.version-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 16px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border: 1px solid rgba(102, 126, 234, 0.2);
  border-radius: 20px;
  backdrop-filter: blur(8px);
  transition: all 0.3s ease;
  cursor: default;

  &:hover {
    background: linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%);
    border-color: rgba(102, 126, 234, 0.3);
    transform: translateY(-1px);
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
  }

  .dark & {
    background: linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%);
    border-color: rgba(102, 126, 234, 0.3);

    &:hover {
      background: linear-gradient(135deg, rgba(102, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.2) 100%);
      border-color: rgba(102, 126, 234, 0.4);
      box-shadow: 0 2px 12px rgba(102, 126, 234, 0.3);
    }
  }
}

.version-text {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.5px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  text-transform: uppercase;

  .dark & {
    background: linear-gradient(135deg, #818cf8 0%, #a78bfa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }
}

// 响应式设计
@media (max-width: 768px) {
  .sidebar {
    width: 210px;
  }
}

// 动画效果
.sidebar {
  transition: all 0.3s ease;
}

.sidebar-logo-link {
  transition: background 0.3s ease;
}

:deep(.el-menu-item),
:deep(.el-sub-menu__title) {
  transition: all 0.3s ease;
}
</style>
