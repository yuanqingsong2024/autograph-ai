<template>
  <div class="sidebar" :class="{ 'is-collapsed': !appStore.sidebar.opened }">
    <!-- Logo区域 -->
    <div class="sidebar-logo">
      <router-link to="/dashboard" class="sidebar-logo-link">
        <!-- 展开态完整Logo -->
        <svg class="logo-svg" width="240" height="48" viewBox="0 0 240 48" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc">
          <title id="title">Autograph.ai</title>
          <desc id="desc">Autograph.ai 原创内容流印记标志</desc>
          <defs>
            <linearGradient id="ink" x1="5" y1="8" x2="40" y2="40" gradientUnits="userSpaceOnUse"><stop stop-color="#5B5FEF"/><stop offset="1" stop-color="#B14AED"/></linearGradient>
            <linearGradient id="spark" x1="30" y1="8" x2="39" y2="17" gradientUnits="userSpaceOnUse"><stop stop-color="#FDE68A"/><stop offset="1" stop-color="#F59E0B"/></linearGradient>
          </defs>
          <g class="logo-mark">
            <path d="M24 3.5C13.23 3.5 4.5 12.23 4.5 23S13.23 42.5 24 42.5c6.86 0 12.93-3.54 16.44-8.89" stroke="url(#ink)" stroke-width="5" stroke-linecap="round"/>
            <path d="M24 10.5v16.25c0 2.9 2.35 5.25 5.25 5.25h6.25" stroke="white" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M24 10.5l11.5 11.5" stroke="white" stroke-width="3.1" stroke-linecap="round"/>
            <path d="M13 31.5c3.4-2.45 6.18-3.65 9.1-3.65" stroke="#DDD6FE" stroke-width="2" stroke-linecap="round"/>
            <path d="M35.5 7.5l1.35 3.65 3.65 1.35-3.65 1.35-1.35 3.65-1.35-3.65-3.65-1.35 3.65-1.35 1.35-3.65Z" fill="url(#spark)"/>
          </g>
          <g class="logo-wordmark" fill="currentColor">
            <text x="58" y="30" font-family="Inter, SF Pro Display, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="21" font-weight="700" letter-spacing="-0.6">Autograph</text>
            <text x="168" y="30" font-family="Inter, SF Pro Display, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="21" font-weight="700" letter-spacing="-0.6" fill="#8B5CF6">.ai</text>
          </g>
        </svg>
        <!-- 收缩态仅显示mark -->
        <svg class="logo-svg logo-svg-collapsed" width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Autograph.ai">
          <title>Autograph.ai</title>
          <defs>
            <linearGradient id="ink-c" x1="5" y1="8" x2="40" y2="40" gradientUnits="userSpaceOnUse"><stop stop-color="#5B5FEF"/><stop offset="1" stop-color="#B14AED"/></linearGradient>
            <linearGradient id="spark-c" x1="30" y1="8" x2="39" y2="17" gradientUnits="userSpaceOnUse"><stop stop-color="#FDE68A"/><stop offset="1" stop-color="#F59E0B"/></linearGradient>
          </defs>
          <path d="M24 3.5C13.23 3.5 4.5 12.23 4.5 23S13.23 42.5 24 42.5c6.86 0 12.93-3.54 16.44-8.89" stroke="url(#ink-c)" stroke-width="5" stroke-linecap="round"/>
          <path d="M24 10.5v16.25c0 2.9 2.35 5.25 5.25 5.25h6.25" stroke="white" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M24 10.5l11.5 11.5" stroke="white" stroke-width="3.1" stroke-linecap="round"/>
          <path d="M13 31.5c3.4-2.45 6.18-3.65 9.1-3.65" stroke="#DDD6FE" stroke-width="2" stroke-linecap="round"/>
          <path d="M35.5 7.5l1.35 3.65 3.65 1.35-3.65 1.35-1.35 3.65-1.35-3.65-3.65-1.35 3.65-1.35 1.35-3.65Z" fill="url(#spark-c)"/>
        </svg>
      </router-link>
    </div>

    <!-- 导航菜单 -->
    <el-scrollbar class="sidebar-scrollbar">
      <nav class="sidebar-nav">

        <!-- 工作台 -->
        <div class="nav-section">
          <div class="nav-section-title">工作台</div>
          <router-link to="/dashboard" class="nav-item" :class="{ active: isActive('/dashboard') }">
            <el-icon class="nav-icon"><Odometer /></el-icon>
            <span class="nav-text">仪表盘</span>
          </router-link>
          <router-link to="/creation-center" class="nav-item" :class="{ active: isActive('/creation-center') }">
            <el-icon class="nav-icon"><EditPen /></el-icon>
            <span class="nav-text">创作中心</span>
          </router-link>
          <router-link to="/workspace" class="nav-item" :class="{ active: isActive('/workspace') }">
            <el-icon class="nav-icon"><Aim /></el-icon>
            <span class="nav-text">内容工作台</span>
          </router-link>
          <router-link to="/content-library" class="nav-item" :class="{ active: isActive('/content-library') }">
            <el-icon class="nav-icon"><Folder /></el-icon>
            <span class="nav-text">内容库</span>
          </router-link>
        </div>

        <!-- SEO 优化 -->
        <div class="nav-section">
          <div class="nav-section-title">SEO 优化</div>
          <router-link to="/seo/dashboard" class="nav-item" :class="{ active: isActive('/seo/dashboard') }">
            <el-icon class="nav-icon"><DataLine /></el-icon>
            <el-tooltip :content="'SEO 仪表盘'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">SEO 仪表盘</span>
            </el-tooltip>
          </router-link>
          <router-link to="/seo/analyze" class="nav-item" :class="{ active: isActive('/seo/analyze') }">
            <el-icon class="nav-icon"><Search /></el-icon>
            <span class="nav-text">SEO 分析</span>
          </router-link>
          <router-link to="/seo/optimize" class="nav-item" :class="{ active: isActive('/seo/optimize') }">
            <el-icon class="nav-icon"><Operation /></el-icon>
            <span class="nav-text">SEO 优化</span>
          </router-link>
          <router-link to="/seo/keywords" class="nav-item" :class="{ active: isActive('/seo/keywords') }">
            <el-icon class="nav-icon"><Key /></el-icon>
            <span class="nav-text">关键词研究</span>
          </router-link>
          <router-link to="/seo/competitors" class="nav-item" :class="{ active: isActive('/seo/competitors') }">
            <el-icon class="nav-icon"><User /></el-icon>
            <span class="nav-text">竞品分析</span>
          </router-link>
        </div>

        <!-- GEO 增长（按使用频率排序） -->
        <div class="nav-section">
          <div class="nav-section-title">GEO 增长</div>
          <!-- 高频 -->
          <router-link to="/geo/dashboard" class="nav-item" :class="{ active: isActive('/geo/dashboard') }">
            <el-icon class="nav-icon"><DataLine /></el-icon>
            <el-tooltip :content="'GEO 仪表盘'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">GEO 仪表盘</span>
            </el-tooltip>
          </router-link>
          <router-link to="/geo/monitor" class="nav-item" :class="{ active: isActive('/geo/monitor') }">
            <el-icon class="nav-icon"><Monitor /></el-icon>
            <el-tooltip :content="'AI 搜索监控'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">AI 搜索监控</span>
            </el-tooltip>
          </router-link>
          <router-link to="/geo/citation-tracker" class="nav-item" :class="{ active: isActive('/geo/citation-tracker') }">
            <el-icon class="nav-icon"><ChatLineSquare /></el-icon>
            <el-tooltip :content="'AI 引用追踪'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">AI 引用追踪</span>
            </el-tooltip>
          </router-link>
          <router-link to="/geo/brands" class="nav-item" :class="{ active: isActive('/geo/brands') }">
            <el-icon class="nav-icon"><TrendCharts /></el-icon>
            <el-tooltip :content="'品牌追踪'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">品牌追踪</span>
            </el-tooltip>
          </router-link>
          <!-- 中频 -->
          <router-link to="/geo/promotion" class="nav-item" :class="{ active: isActive('/geo/promotion') }">
            <el-icon class="nav-icon"><Promotion /></el-icon>
            <el-tooltip :content="'GEO 推广工作台'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">GEO 推广工作台</span>
            </el-tooltip>
          </router-link>
          <router-link to="/geo/chat" class="nav-item" :class="{ active: isActive('/geo/chat') }">
            <el-icon class="nav-icon"><ChatDotRound /></el-icon>
            <el-tooltip :content="'GEO 智能助手'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">GEO 智能助手</span>
            </el-tooltip>
          </router-link>
          <!-- 低频 -->
          <router-link to="/geo/brand-monitor" class="nav-item" :class="{ active: isActive('/geo/brand-monitor') }">
            <el-icon class="nav-icon"><Bell /></el-icon>
            <el-tooltip :content="'品牌监控'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">品牌监控</span>
            </el-tooltip>
          </router-link>
          <router-link to="/geo/analyze" class="nav-item" :class="{ active: isActive('/geo/analyze') }">
            <el-icon class="nav-icon"><Operation /></el-icon>
            <el-tooltip :content="'GEO 分析'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">GEO 分析</span>
            </el-tooltip>
          </router-link>
          <router-link to="/geo/optimize" class="nav-item" :class="{ active: isActive('/geo/optimize') }">
            <el-icon class="nav-icon"><MagicStick /></el-icon>
            <el-tooltip :content="'GEO 优化'" :disabled="appStore.sidebar.opened" placement="right">
              <span class="nav-text">GEO 优化</span>
            </el-tooltip>
          </router-link>
        </div>

        <!-- 系统 -->
        <div class="nav-section">
          <div class="nav-section-title">系统</div>
          <router-link to="/settings" class="nav-item" :class="{ active: isActive('/settings') }">
            <el-icon class="nav-icon"><Setting /></el-icon>
            <span class="nav-text">系统设置</span>
          </router-link>
          <router-link to="/settings/messages" class="nav-item" :class="{ active: isActive('/settings/messages') }">
            <el-icon class="nav-icon"><Bell /></el-icon>
            <span class="nav-text">消息中心</span>
          </router-link>
          <router-link to="/settings/brand-profile" class="nav-item" :class="{ active: isActive('/settings/brand-profile') }">
            <el-icon class="nav-icon"><PriceTag /></el-icon>
            <span class="nav-text">品牌档案</span>
          </router-link>
          <router-link to="/settings/profile" class="nav-item" :class="{ active: isActive('/settings/profile') }">
            <el-icon class="nav-icon"><User /></el-icon>
            <span class="nav-text">个人资料</span>
          </router-link>
        </div>

      </nav>
    </el-scrollbar>

    <!-- 底部信息 -->
    <div v-if="appStore.sidebar.opened" class="sidebar-footer">
      <div class="version-badge">
        <el-icon><Monitor /></el-icon>
        <span class="version-text">Autograph.ai</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from "vue-router";
import { useAppStore } from "@/stores/app";
import { ElTooltip, ElIcon } from "element-plus";
import {
  Odometer,
  EditPen,
  Aim,
  Folder,
  DataLine,
  Search,
  Operation,
  Key,
  User,
  Monitor,
  ChatLineSquare,
  TrendCharts,
  Promotion,
  ChatDotRound,
  Bell,
  MagicStick,
  Setting,
  PriceTag,
} from "@element-plus/icons-vue";

const route = useRoute();
const appStore = useAppStore();

// 检查路由是否激活
function isActive(path: string): boolean {
  return route.path.startsWith(path);
}
</script>

<style lang="scss" scoped>
.sidebar {
  height: 100vh;
  width: 100%;
  max-width: none;
  background: var(--bg-white, #ffffff);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-right: 1px solid var(--border, #e2e6ea);
  box-shadow: 1px 0 4px rgba(0, 0, 0, 0.05);
  overflow: hidden;
  min-width: 0;

  &.is-collapsed {
    .sidebar-logo,
    .sidebar-nav {
      padding-left: 8px;
      padding-right: 8px;
    }

    .sidebar-logo {
      padding: 8px 0;
      width: 100%;
      display: flex;
      justify-content: center;
    }

    .sidebar-logo-link {
      justify-content: center;
    }

    .logo-svg {
      display: none;
    }

    .logo-mark {
      display: block;
    }

    .logo-wordmark {
      display: none;
    }

    .logo-svg-collapsed {
      display: block !important;
      width: 44px;
      height: 44px;
    }

    .nav-section-title,
    .nav-text {
      display: none;
    }

    .nav-item {
      width: 48px;
      height: 40px;
      justify-content: center;
      gap: 0;
      padding: 10px;
      margin-left: 0;
      margin-right: 0;
    }

    .nav-icon {
      margin: 0;
    }
  }
  .dark & {
    background: var(--bg-dark, #1a1a2e);
    border-right-color: rgba(255, 255, 255, 0.08);
  }
}

// Logo 区域
.sidebar-logo {
  padding: 16px 16px 14px;
  border-bottom: 1px solid var(--border, #e2e6ea);
  display: flex;
  align-items: center;

  .dark & {
    border-bottom-color: rgba(255, 255, 255, 0.08);
  }
}

.sidebar-logo-link {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  width: 100%;
}

.logo-svg {
  height: 48px;
  width: auto;
  display: block;
}

.logo-mark {
  display: none;
}

.logo-wordmark {
  display: block;
}

// 导航区域
.sidebar-nav {
  flex: 1;
  padding: 12px;
  overflow-y: auto;
}

.nav-section {
  margin-bottom: 16px;
}

.nav-section-title {
  font-size: 10px;
  font-weight: 600;
  color: var(--text-muted, #8a97a8);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 8px 12px 6px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  color: var(--text-secondary, #5a6778);
  text-decoration: none;
  transition: all 0.2s ease;
  margin-bottom: 2px;
  font-size: 13px;

  &:hover {
    background: var(--bg-hover, #f5f6f8);
    color: var(--text-primary, #2d3748);
  }

  &.active {
    background: rgba(102, 126, 234, 0.1);
    color: var(--action-primary);
    font-weight: 600;
    position: relative;

    /* 左侧活动指示条 */
    &::before {
      content: '';
      position: absolute;
      left: 0;
      top: 50%;
      transform: translateY(-50%);
      width: 3px;
      height: 60%;
      background: var(--action-primary);
      border-radius: 0 2px 2px 0;
    }
  }

  .dark & {
    color: rgba(255, 255, 255, 0.65);

    &:hover {
      background: rgba(255, 255, 255, 0.05);
      color: rgba(255, 255, 255, 0.9);
    }

    &.active {
      background: rgba(102, 126, 234, 0.2);
      color: var(--color-primary-400, #818cf8);
    }
  }
}

.nav-icon {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

// 底部
.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border, #e2e6ea);
  display: flex;
  justify-content: center;

  .dark & {
    border-top-color: rgba(255, 255, 255, 0.08);
  }
}

.version-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  background: rgba(102, 126, 234, 0.1);
  border: 1px solid rgba(102, 126, 234, 0.15);
  border-radius: 16px;
  font-size: 11px;
  color: var(--color-primary-500, #667eea);

  .dark & {
    background: rgba(102, 126, 234, 0.15);
    border-color: rgba(102, 126, 234, 0.25);
    color: #6ba5e7;
  }
}

.version-text {
  font-weight: 600;
}

// Themify Icons CDN
@import url('https://unpkg.com/@icon/themify-icons/themify-icons.css');
</style>
