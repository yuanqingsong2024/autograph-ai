<template>
  <div class="sidebar">
    <!-- Logo区域 -->
    <div class="sidebar-logo">
      <router-link to="/dashboard" class="sidebar-logo-link">
        <img 
          v-if="!appStore.sidebar.opened" 
          src="/logo-mini.svg" 
          alt="Logo" 
          class="sidebar-logo-img mini"
        >
        <img 
          v-else 
          src="/logo.svg" 
          alt="Autograph.ai" 
          class="sidebar-logo-img"
        >
        <h1 v-if="appStore.sidebar.opened" class="sidebar-title">
          Autograph.ai
        </h1>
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
        
        <!-- 数据采集 -->
        <el-menu-item index="/data-collection">
          <el-icon><Collection /></el-icon>
          <template #title>数据采集</template>
        </el-menu-item>
        
        <!-- AI生成 -->
        <el-menu-item index="/ai-generation">
          <el-icon><MagicStick /></el-icon>
          <template #title>AI生成</template>
        </el-menu-item>
        
        <!-- 内容发布 -->
        <el-menu-item index="/publishing">
          <el-icon><Share /></el-icon>
          <template #title>内容发布</template>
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
      <div class="version-info">
        <span class="version">v{{ appStore.systemInfo.version }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAppStore } from '@/stores/app'
import {
  Odometer,
  Collection,
  MagicStick,
  Share,
  Setting
} from '@element-plus/icons-vue'

const route = useRoute()
const appStore = useAppStore()

// 当前激活的菜单项
const activeMenu = computed(() => {
  const { path } = route
  
  // 处理子路由的情况
  if (path.startsWith('/data-collection')) {
    return path
  }
  if (path.startsWith('/ai-generation')) {
    return path
  }
  if (path.startsWith('/publishing')) {
    return path
  }
  if (path.startsWith('/settings')) {
    return path
  }
  if (path.startsWith('/help')) {
    return path
  }
  
  return path
})
</script>

<style lang="scss" scoped>
.sidebar {
  height: 100vh;
  background: #304156;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  
  .dark & {
    background: #1f2937;
  }
}

.sidebar-logo {
  height: 50px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #2b3a4b;
  border-bottom: 1px solid #1f2d3d;
  
  .dark & {
    background: #111827;
    border-bottom-color: #374151;
  }
}

.sidebar-logo-link {
  display: flex;
  align-items: center;
  text-decoration: none;
  color: #fff;
  padding: 0 15px;
  width: 100%;
  justify-content: center;
  
  &:hover {
    background: rgba(255, 255, 255, 0.1);
  }
}

.sidebar-logo-img {
  height: 32px;
  width: auto;
  
  &.mini {
    height: 28px;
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
  
  :deep(.el-menu-item) {
    color: #bfcbd9;
    background: transparent;
    border: none;
    
    &:hover {
      background: rgba(255, 255, 255, 0.1);
      color: #fff;
    }
    
    &.is-active {
      background: #409eff;
      color: #fff;
      
      &::before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 3px;
        background: #fff;
      }
    }
    
    .el-icon {
      color: inherit;
    }
  }
  
  :deep(.el-sub-menu) {
    .el-sub-menu__title {
      color: #bfcbd9;
      background: transparent;
      border: none;
      
      &:hover {
        background: rgba(255, 255, 255, 0.1);
        color: #fff;
      }
      
      .el-icon {
        color: inherit;
      }
    }
    
    .el-menu {
      background: #263445;
      
      .dark & {
        background: #0f172a;
      }
      
      .el-menu-item {
        padding-left: 50px !important;
        
        &.is-active {
          background: #409eff;
        }
      }
    }
  }
  
  // 折叠状态样式
  &.el-menu--collapse {
    width: 54px;
    
    :deep(.el-menu-item) {
      padding: 0 !important;
      text-align: center;
      
      .el-tooltip__trigger {
        padding: 0 15px;
      }
    }
    
    :deep(.el-sub-menu) {
      .el-sub-menu__title {
        padding: 0 !important;
        text-align: center;
        
        .el-sub-menu__icon-arrow {
          display: none;
        }
      }
    }
  }
}

.sidebar-footer {
  padding: 15px;
  border-top: 1px solid #1f2d3d;
  background: #2b3a4b;
  
  .dark & {
    background: #111827;
    border-top-color: #374151;
  }
}

.version-info {
  text-align: center;
  
  .version {
    color: #8492a6;
    font-size: 12px;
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