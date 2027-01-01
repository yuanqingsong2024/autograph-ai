<template>
  <div class="sidebar" :class="{ 'is-collapsed': !appStore.sidebar.opened }">
    <!-- Logo区域 -->
    <div class="sidebar-logo">
      <router-link to="/dashboard" class="sidebar-logo-link">
        <!-- 展开态完整Logo -->
        <svg
          class="logo-svg"
          width="240"
          height="48"
          viewBox="0 0 240 48"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          role="img"
          aria-labelledby="title desc"
        >
          <title id="title">Autograph.ai — Axiom Glyph</title>
          <desc id="desc">由变形 A、内容路径与 AI 节点构成的原创几何标志</desc>
          <defs>
            <linearGradient
              id="g"
              x1="5"
              y1="42"
              x2="42"
              y2="6"
              gradientUnits="userSpaceOnUse"
            >
              <stop stop-color="#4338CA" />
              <stop offset="1" stop-color="#D946EF" />
            </linearGradient>
          </defs>
          <g class="logo-mark">
            <path
              d="M7 37L18.5 9L29 37"
              stroke="url(#g)"
              stroke-width="4.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
            <path
              d="M12 26.5H25.5"
              stroke="white"
              stroke-width="3"
              stroke-linecap="round"
            />
            <path
              d="M29 37L35 29L40.5 32L40.5 17"
              stroke="#A78BFA"
              stroke-width="2.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
            <circle cx="40.5" cy="12" r="3" fill="#FDE68A" />
            <path
              d="M18.5 9L23 14"
              stroke="#FDE68A"
              stroke-width="2.5"
              stroke-linecap="round"
            />
          </g>
          <g class="logo-wordmark" fill="currentColor">
            <text
              x="58"
              y="30"
              font-family="Inter,SF Pro Display,sans-serif"
              font-size="21"
              font-weight="700"
              letter-spacing="-.6"
            >
              Autograph
            </text>
            <text
              x="168"
              y="30"
              font-family="Inter,SF Pro Display,sans-serif"
              font-size="21"
              font-weight="700"
              letter-spacing="-.6"
              fill="#8B5CF6"
            >
              .ai
            </text>
          </g>
        </svg>
        <!-- 收缩态仅显示mark 44x44居中 -->
        <svg
          class="logo-svg logo-svg-collapsed"
          width="44"
          height="44"
          viewBox="0 0 48 48"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          role="img"
          aria-label="Autograph.ai"
        >
          <title>Autograph.ai — Axiom Glyph</title>
          <defs>
            <linearGradient
              id="g-c"
              x1="5"
              y1="42"
              x2="42"
              y2="6"
              gradientUnits="userSpaceOnUse"
            >
              <stop stop-color="#4338CA" />
              <stop offset="1" stop-color="#D946EF" />
            </linearGradient>
          </defs>
          <path
            d="M7 37L18.5 9L29 37"
            stroke="url(#g-c)"
            stroke-width="4.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <path
            d="M12 26.5H25.5"
            stroke="white"
            stroke-width="3"
            stroke-linecap="round"
          />
          <path
            d="M29 37L35 29L40.5 32L40.5 17"
            stroke="#A78BFA"
            stroke-width="2.8"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <circle cx="40.5" cy="12" r="3" fill="#FDE68A" />
          <path
            d="M18.5 9L23 14"
            stroke="#FDE68A"
            stroke-width="2.5"
            stroke-linecap="round"
          />
        </svg>
      </router-link>
    </div>

    <!-- 导航菜单 -->
    <el-scrollbar class="sidebar-scrollbar">
      <nav
        v-if="!classic"
        class="sidebar-nav delivery-nav"
        aria-label="交付导航"
      >
        <div class="nav-section">
          <router-link
            v-for="item in deliveryLinks"
            :key="item.label"
            :to="destination(item)"
            class="nav-item"
            :title="item.label"
            :aria-label="item.label"
            :class="{
              active: item.tab
                ? route.path === '/geo/promotion' &&
                  (route.query.tab || 'knowledge') === item.tab
                : isActive(item.to),
            }"
          >
            <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
            <span class="nav-text">{{ item.label }}</span>
          </router-link>
        </div>
      </nav>
      <nav v-else class="sidebar-nav" aria-label="完整导航">
        <!-- 工作台 -->
        <div class="nav-section">
          <div class="nav-section-title" @click="toggleSection('workspace')">
            <span>工作台</span>
            <el-icon
              class="collapse-icon"
              :class="{ collapsed: collapsedSections.workspace }"
            >
              <ArrowDown />
            </el-icon>
          </div>
          <div
            class="nav-items"
            :class="{ collapsed: collapsedSections.workspace }"
          >
            <router-link
              to="/dashboard"
              class="nav-item"
              :class="{ active: isActive('/dashboard') }"
            >
              <el-icon class="nav-icon"><Odometer /></el-icon>
              <el-tooltip
                content="仪表盘"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">仪表盘</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/creation-center"
              class="nav-item"
              :class="{ active: isActive('/creation-center') }"
            >
              <el-icon class="nav-icon"><EditPen /></el-icon>
              <el-tooltip
                content="创作中心"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">创作中心</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/workspace"
              class="nav-item"
              :class="{ active: isActive('/workspace') }"
            >
              <el-icon class="nav-icon"><Aim /></el-icon>
              <el-tooltip
                content="内容工作台"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">内容工作台</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/content-library"
              class="nav-item"
              :class="{ active: isActive('/content-library') }"
            >
              <el-icon class="nav-icon"><Folder /></el-icon>
              <el-tooltip
                content="内容库"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">内容库</span>
              </el-tooltip>
            </router-link>
          </div>
        </div>

        <!-- SEO 优化 -->
        <div class="nav-section">
          <div class="nav-section-title" @click="toggleSection('seo')">
            <span>SEO 优化</span>
            <el-icon
              class="collapse-icon"
              :class="{ collapsed: collapsedSections.seo }"
            >
              <ArrowDown />
            </el-icon>
          </div>
          <div class="nav-items" :class="{ collapsed: collapsedSections.seo }">
            <router-link
              to="/seo/dashboard"
              class="nav-item"
              :class="{ active: isActive('/seo/dashboard') }"
            >
              <el-icon class="nav-icon"><DataLine /></el-icon>
              <el-tooltip
                :content="'SEO 仪表盘'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">SEO 仪表盘</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/seo/analyze"
              class="nav-item"
              :class="{ active: isActive('/seo/analyze') }"
            >
              <el-icon class="nav-icon"><Search /></el-icon>
              <el-tooltip
                content="SEO 分析"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">SEO 分析</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/seo/optimize"
              class="nav-item"
              :class="{ active: isActive('/seo/optimize') }"
            >
              <el-icon class="nav-icon"><Operation /></el-icon>
              <el-tooltip
                content="内容优化"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">内容优化</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/seo/keywords"
              class="nav-item"
              :class="{ active: isActive('/seo/keywords') }"
            >
              <el-icon class="nav-icon"><Key /></el-icon>
              <el-tooltip
                content="关键词研究"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">关键词研究</span>
              </el-tooltip>
            </router-link>
            <!-- F13：Brief 由关键词研究保存后跳转，归入 SEO 组（QA-1016 BUG-009） -->
            <router-link
              to="/seo/briefs"
              class="nav-item"
              :class="{ active: isActive('/seo/briefs') }"
              data-testid="nav-seo-briefs"
            >
              <el-icon class="nav-icon"><Tickets /></el-icon>
              <el-tooltip
                content="GEO Briefs"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO Briefs</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/seo/competitors"
              class="nav-item"
              :class="{ active: isActive('/seo/competitors') }"
            >
              <el-icon class="nav-icon"><User /></el-icon>
              <el-tooltip
                content="竞品分析"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">竞品分析</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/seo/website-audit"
              class="nav-item"
              :class="{ active: isActive('/seo/website-audit') }"
            >
              <el-icon class="nav-icon"><Document /></el-icon>
              <el-tooltip
                content="网站审计"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">网站审计</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/seo/technical"
              class="nav-item"
              :class="{ active: isActive('/seo/technical') }"
            >
              <el-icon class="nav-icon"><Cpu /></el-icon>
              <el-tooltip
                content="技术 SEO"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">技术 SEO</span>
              </el-tooltip>
            </router-link>
          </div>
        </div>

        <!-- GEO 增长（按使用频率排序，默认折叠） -->
        <div class="nav-section">
          <div class="nav-section-title" @click="toggleSection('geo')">
            <span>GEO 增长</span>
            <el-icon
              class="collapse-icon"
              :class="{ collapsed: collapsedSections.geo }"
            >
              <ArrowDown />
            </el-icon>
          </div>
          <div class="nav-items" :class="{ collapsed: collapsedSections.geo }">
            <!-- 高频 -->
            <router-link
              to="/geo/dashboard"
              class="nav-item"
              :class="{ active: isActive('/geo/dashboard') }"
            >
              <el-icon class="nav-icon"><DataLine /></el-icon>
              <el-tooltip
                :content="'GEO 仪表盘'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO 仪表盘</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/monitor"
              class="nav-item"
              :class="{ active: isActive('/geo/monitor') }"
            >
              <el-icon class="nav-icon"><Monitor /></el-icon>
              <el-tooltip
                :content="'AI 搜索监控'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">AI 搜索监控</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/citation-tracker"
              class="nav-item"
              :class="{ active: isActive('/geo/citation-tracker') }"
            >
              <el-icon class="nav-icon"><ChatLineSquare /></el-icon>
              <el-tooltip
                :content="'AI 引用追踪'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">AI 引用追踪</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/brands"
              class="nav-item"
              :class="{ active: isActive('/geo/brands') }"
            >
              <el-icon class="nav-icon"><TrendCharts /></el-icon>
              <el-tooltip
                :content="'品牌追踪'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">品牌追踪</span>
              </el-tooltip>
            </router-link>
            <!-- 中频 -->
            <router-link
              to="/geo/ai-visibility"
              class="nav-item"
              :class="{ active: isActive('/geo/ai-visibility') }"
              data-testid="nav-geo-ai-visibility"
            >
              <el-icon class="nav-icon"><DataAnalysis /></el-icon>
              <el-tooltip
                :content="'AI 可见度追踪'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">AI 可见度追踪</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/promotion"
              class="nav-item"
              :class="{ active: isActive('/geo/promotion') }"
            >
              <el-icon class="nav-icon"><Promotion /></el-icon>
              <el-tooltip
                :content="'GEO 推广工作台'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO 推广工作台</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/chat"
              class="nav-item"
              :class="{ active: isActive('/geo/chat') }"
            >
              <el-icon class="nav-icon"><ChatDotRound /></el-icon>
              <el-tooltip
                :content="'GEO 智能助手'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO 智能助手</span>
              </el-tooltip>
            </router-link>
            <!-- 低频 -->
            <router-link
              to="/geo/site-audit"
              class="nav-item"
              :class="{ active: isActive('/geo/site-audit') }"
            >
              <el-icon class="nav-icon"><Search /></el-icon>
              <el-tooltip
                :content="'GEO 网站审计'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO 网站审计</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/citability"
              class="nav-item"
              :class="{ active: isActive('/geo/citability') }"
            >
              <el-icon class="nav-icon"><Aim /></el-icon>
              <el-tooltip
                :content="'可引用性评分'"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">可引用性评分</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/eeat"
              class="nav-item"
              :class="{ active: isActive('/geo/eeat') }"
              data-testid="nav-geo-eeat"
            >
              <el-icon class="nav-icon"><Medal /></el-icon>
              <el-tooltip
                content="E-E-A-T 评估"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">E-E-A-T 评估</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/analyze"
              class="nav-item"
              :class="{ active: isActive('/geo/analyze') }"
            >
              <el-icon class="nav-icon"><Operation /></el-icon>
              <el-tooltip
                content="GEO 分析"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO 分析</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/optimize"
              class="nav-item"
              :class="{ active: isActive('/geo/optimize') }"
            >
              <el-icon class="nav-icon"><MagicStick /></el-icon>
              <el-tooltip
                content="GEO 优化"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">GEO 优化</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/geo/schema"
              class="nav-item"
              :class="{ active: isActive('/geo/schema') }"
            >
              <el-icon class="nav-icon"><DocumentChecked /></el-icon>
              <el-tooltip
                content="Schema 生成器"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">Schema 生成器</span>
              </el-tooltip>
            </router-link>
          </div>
        </div>

        <!-- 系统 -->
        <div class="nav-section">
          <div class="nav-section-title" @click="toggleSection('system')">
            <span>系统</span>
            <el-icon
              class="collapse-icon"
              :class="{ collapsed: collapsedSections.system }"
            >
              <ArrowDown />
            </el-icon>
          </div>
          <div
            class="nav-items"
            :class="{ collapsed: collapsedSections.system }"
          >
            <router-link
              to="/settings"
              class="nav-item"
              :class="{ active: isActive('/settings') }"
            >
              <el-icon class="nav-icon"><Setting /></el-icon>
              <el-tooltip
                content="系统设置"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">系统设置</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/messages"
              class="nav-item"
              :class="{ active: isActive('/messages') }"
            >
              <el-icon class="nav-icon"><Bell /></el-icon>
              <el-tooltip
                content="消息中心"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">消息中心</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/brand-profile"
              class="nav-item"
              :class="{ active: isActive('/brand-profile') }"
            >
              <el-icon class="nav-icon"><PriceTag /></el-icon>
              <el-tooltip
                content="品牌档案"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">品牌档案</span>
              </el-tooltip>
            </router-link>
            <router-link
              to="/profile"
              class="nav-item"
              :class="{ active: isActive('/profile') }"
            >
              <el-icon class="nav-icon"><User /></el-icon>
              <el-tooltip
                content="个人资料"
                :disabled="appStore.sidebar.opened"
                placement="right"
              >
                <span class="nav-text">个人资料</span>
              </el-tooltip>
            </router-link>
          </div>
        </div>
      </nav>
      <button
        type="button"
        class="menu-mode"
        data-testid="menu-mode"
        :aria-pressed="classic"
        @click="toggleNavigation"
      >
        {{ classic ? "精简导航" : "完整导航" }}
      </button>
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
import { ref } from "vue";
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
  Document,
  Cpu,
  DataAnalysis,
  DocumentChecked,
  ArrowDown,
  Medal,
  Tickets,
} from "@element-plus/icons-vue";

const route = useRoute();
const appStore = useAppStore();

const deliveryLinks = [
  { label: "生产待办", tab: "", icon: DataLine, path: "/dashboard" },
  { label: "客户项目", tab: "knowledge", icon: Folder },
  { label: "可见度诊断", tab: "diagnosis", icon: Search },
  { label: "内容生产", tab: "generation", icon: EditPen },
  { label: "内容资产", tab: "assets", icon: DocumentChecked },
  { label: "效果监测", tab: "monitoring", icon: DataLine },
  { label: "设置", tab: "", icon: Setting },
].map((item) => ({
  ...item,
  to: item.tab ? "/geo/promotion?tab=" + item.tab : item.path || "/settings",
}));

function destination(item: (typeof deliveryLinks)[number]) {
  const campaign = route.query?.campaign;
  if (
    !item.tab ||
    route.path !== "/geo/promotion" ||
    typeof campaign !== "string" ||
    !/^[1-9]\d*$/.test(campaign)
  )
    return item.to;
  return { path: "/geo/promotion", query: { tab: item.tab, campaign } };
}

const menuKey = "autograph.navigation.classic";
const classic = ref(import.meta.env.VITE_CLASSIC_NAV === "true");
try {
  const preference = localStorage.getItem(menuKey);
  if (preference !== null) classic.value = preference === "true";
} catch {
  /* 允许关闭持久化的浏览器使用会话内切换 */
}

function toggleNavigation() {
  classic.value = !classic.value;
  try {
    localStorage.setItem(menuKey, String(classic.value));
  } catch {
    /* 只保存在当前页面 */
  }
}

// 分组折叠状态
const collapsedSections = ref<Record<string, boolean>>({
  workspace: false,
  seo: false,
  geo: true, // GEO 默认折叠（项目最多）
  system: false,
});

const toggleSection = (section: string) => {
  collapsedSections.value[section] = !collapsedSections.value[section];
};

// 检查路由是否激活
function isActive(path: string): boolean {
  return route.path.startsWith(path);
}
</script>

<style lang="scss" scoped>
.menu-mode {
  background: transparent;
  color: var(--el-color-primary);
  border: 0;
  cursor: pointer;
  width: 100%;
  padding: 14px 4px;
}
.delivery-nav .nav-item {
  margin: 6px 0;
}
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
  margin-bottom: 8px;
}

.nav-section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 10px;
  font-weight: 600;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 8px 12px 6px;
  cursor: pointer;
  transition: color 0.2s;

  &:hover {
    color: var(--text-secondary);
  }

  .dark & {
    color: var(--text-secondary);

    &:hover {
      color: rgba(255, 255, 255, 0.9);
    }
  }
}

.collapse-icon {
  font-size: 12px;
  transition: transform 0.3s ease;
  color: var(--text-tertiary);

  &.collapsed {
    transform: rotate(-90deg);
  }
}

.nav-items {
  overflow: hidden;
  max-height: 1000px;
  transition:
    max-height 0.3s ease,
    opacity 0.3s ease;
  opacity: 1;

  &.collapsed {
    max-height: 0;
    opacity: 0;
  }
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
      content: "";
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
</style>
