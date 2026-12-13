<template>
  <div class="guide-panel">
    <!-- 紧凑标题区域 -->
    <div class="guide-header">
      <div class="header-icon">📖</div>
      <div class="header-content">
        <h3 class="header-title">
          数据采集服务配置指南
          <span class="header-subtitle"
            >· 本系统支持多种数据采集方式，包括付费API服务和免费爬虫</span
          >
        </h3>
      </div>
    </div>

    <!-- 标签栏 -->
    <div class="guide-tab-bar">
      <div
        v-for="tab in guideData"
        :key="tab.id"
        v-memo="[activeTab === tab.id]"
        class="guide-tab"
        :class="{ active: activeTab === tab.id }"
        @click="switchTab(tab.id)"
      >
        <span class="tab-icon">{{ tab.icon }}</span>
        <span class="tab-name">{{ tab.name }}</span>
        <span class="tab-badge" :class="`badge-${tab.badgeType}`">{{
          tab.badge
        }}</span>
      </div>
    </div>

    <!-- 内容面板 -->
    <transition name="fade" mode="out-in">
      <div :key="activeTab" class="guide-content">
        <!-- 服务简介 -->
        <div class="service-description">
          <p>{{ currentService.description }}</p>
        </div>

        <!-- 配置步骤 -->
        <div class="guide-steps">
          <h4>📋 配置步骤</h4>
          <ol class="steps-list">
            <li
              v-for="(step, index) in currentService.steps"
              :key="index"
              class="step-item"
            >
              <template v-if="step.link">
                访问
                <a
                  :href="step.link.url"
                  target="_blank"
                  class="step-link"
                  rel="noopener noreferrer"
                >
                  {{ step.link.text }}
                  <span class="external-icon">↗</span>
                </a>
                <template v-if="step.text !== '注册账号'">{{
                  step.text
                }}</template>
              </template>
              <template v-else>
                {{ step.text }}
              </template>
            </li>
          </ol>
        </div>

        <!-- 使用提示 -->
        <div class="guide-tips" :class="{ warning: currentService.warnings }">
          <h4>{{ currentService.warnings ? "⚠️ 注意事项" : "💡 使用提示" }}</h4>
          <ul>
            <li
              v-for="(tip, index) in currentService.warnings ||
              currentService.tips"
              :key="index"
            >
              {{ typeof tip === "string" ? tip : tip.text }}
            </li>
          </ul>
        </div>

        <!-- 免费爬虫特性网格 -->
        <div v-if="currentService.features" class="features-grid">
          <div
            v-for="(feature, index) in currentService.features"
            :key="index"
            class="feature-item"
          >
            <span class="feature-icon">{{ feature.icon }}</span>
            <div class="feature-content">
              <h5>{{ feature.title }}</h5>
              <p>{{ feature.description }}</p>
            </div>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";

/**
 * GuidePanel 组件 - 数据采集服务配置指南
 *
 * 功能：
 * - 顶部标签页切换布局，展示4个服务的配置指南
 * - 支持明暗主题切换
 * - 平滑的内容切换动画
 *
 * 性能优化：
 * - 使用 v-memo 优化标签渲染
 * - GPU 加速的过渡动画（translate3d）
 * - 精确的 transition 属性（避免 all）
 * - will-change 提示浏览器优化
 */

// 标签页数据结构
const guideData = [
  {
    id: "juhe",
    name: "聚合数据",
    icon: "📊",
    badge: "付费API",
    badgeType: "paid",
    description:
      "聚合数据是国内领先的基础数据服务商，提供微博、知乎、百度等多个平台的热搜数据API接口。数据更新及时，接口稳定可靠，适合对数据质量要求较高的场景。",
    steps: [
      {
        text: "注册账号",
        link: { url: "https://www.juhe.cn/", text: "聚合数据官网" },
      },
      { text: "在控制台申请相应的数据接口（如微博热搜、知乎热榜等）" },
      { text: "获取API Key并复制" },
      { text: '在"API服务"标签页中找到聚合数据卡片，填入API Key' },
      { text: '点击卡片上的"测试"按钮（展开后为"测试连接"）验证配置是否正确' },
      { text: '测试成功后点击"保存配置"' },
    ],
    tips: [
      { text: "新注册用户通常有免费试用额度" },
      { text: "注意查看API调用次数限制，避免超额" },
      { text: "建议定期检查账户余额，确保服务正常" },
    ],
  },
  {
    id: "jina",
    name: "Jina Reader",
    icon: "🤖",
    badge: "免费可用",
    badgeType: "free",
    description:
      "Jina Reader是一款AI驱动的网页内容提取服务，能够智能解析任意URL的网页内容，提取正文、标题、图片等关键信息。支持免费版和付费版两种模式。",
    steps: [
      { text: '在"API服务"标签页中找到Jina Reader卡片' },
      { text: "API密钥字段留空（不填写）" },
      { text: '点击"保存配置"即可使用免费版' },
      { text: "免费版每天可使用20次，适合个人用户" },
    ],
    tips: [
      { text: "免费版适合测试和小规模使用" },
      { text: "付费版提供更高的配额和更快的响应速度" },
      { text: "支持解析各种复杂网页结构" },
    ],
  },
  {
    id: "dify",
    name: "Dify智能体",
    icon: "✨",
    badge: "AI增强",
    badgeType: "ai",
    description:
      "Dify是一个开源的LLM应用开发平台，支持创建各种AI智能体。在本系统中，可用于内容优化、关键词提取、摘要生成等AI增强功能。",
    steps: [
      { text: "注册账号", link: { url: "https://dify.ai/", text: "Dify官网" } },
      { text: "创建一个新的智能体应用" },
      { text: "在应用设置中获取API Key" },
      { text: "（可选）复制智能体ID，用于指定特定智能体" },
      { text: '在"API服务"标签页中填入API Key和智能体ID' },
      { text: '点击卡片上的"测试"按钮（展开后为"测试连接"）验证配置' },
    ],
    tips: [
      { text: "智能体ID为可选项，不填写则使用默认智能体" },
      { text: "可以创建多个智能体用于不同的内容处理场景" },
      { text: "注意查看API调用费用，合理控制使用量" },
    ],
  },
  {
    id: "crawlers",
    name: "免费爬虫服务",
    icon: "🕷️",
    badge: "完全免费",
    badgeType: "crawler",
    description:
      "免费爬虫是本系统内置的数据采集功能，无需任何API密钥即可使用。当前已接入微博热搜、知乎热榜两个平台，可直接采集热搜数据；抖音热点暂未接入后端采集适配器。",
    steps: [
      { text: "微博、知乎无需配置，保存后即可直接测试与采集" },
      { text: '在数据采集页面选择"免费爬虫"作为数据源' },
      { text: "选择已接入的目标平台（微博、知乎）" },
      { text: '点击"开始采集"即可获取数据' },
    ],
    features: [
      {
        icon: "🆓",
        title: "完全免费",
        description: "无需注册账号或申请API密钥",
      },
      {
        icon: "⚡",
        title: "实时数据",
        description: "直接采集平台数据 · 5 分钟内复用缓存",
      },
      {
        icon: "🛡️",
        title: "智能限流",
        description: "自动控制请求频率",
      },
      {
        icon: "💾",
        title: "自动缓存",
        description: "5分钟缓存机制",
      },
    ],
    warnings: [
      "爬虫可能受目标网站反爬虫机制影响",
      "建议将爬虫作为付费API的备用方案",
      "请遵守目标网站的使用条款",
    ],
  },
];

// 当前选中的标签，默认为第一个
const activeTab = ref("juhe");

// 当前服务数据 - 使用缓存优化性能
const currentService = computed(() => {
  const service = guideData.find((item) => item.id === activeTab.value);
  // 防御性编程：确保始终返回有效服务
  return service || guideData[0];
});

// 切换标签方法 - 添加验证确保tabId有效
const switchTab = (tabId) => {
  // 验证tabId是否存在于guideData中
  if (guideData.some((item) => item.id === tabId)) {
    activeTab.value = tabId;
  }
};
</script>

<style scoped>
.guide-panel {
  max-width: 1200px;
  margin: 0 auto;
}

/* 紧凑标题区域 */
.guide-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 20px;
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f0ff 100%);
  border-radius: 12px;
  border: 1px solid rgba(102, 126, 234, 0.15);
  margin-bottom: 16px;
}

.header-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}

.header-content {
  flex: 1;
}

.header-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary, #2c3e50);
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-subtitle {
  font-size: 13px;
  color: var(--text-secondary, #7f8c8d);
  font-weight: 400;
}

/* 标签栏 */
.guide-tab-bar {
  display: flex;
  gap: 8px;
  padding: 8px;
  background: var(--card-bg, #ffffff);
  border-radius: 12px;
  border: 1px solid var(--border-color, #e4e7ed);
  margin-bottom: 16px;
  overflow-x: auto;
  overflow-y: hidden;
}

.guide-tab {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 12px;
  background: transparent;
  border-radius: 8px;
  cursor: pointer;
  transition:
    background-color 0.3s ease,
    border-color 0.3s ease;
  border-bottom: 2px solid transparent;
  will-change: background-color, border-color;
}

.guide-tab:hover {
  background: var(--bg-hover, #f5f7fa);
}

.guide-tab.active {
  background: var(--bg-light, #f0f2f5);
  border-bottom-color: #667eea;
}

.tab-icon {
  font-size: 18px;
  flex-shrink: 0;
}

.tab-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary, #303133);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex-shrink: 1;
  min-width: 0;
}

.tab-badge {
  padding: 2px 6px;
  font-size: 10px;
  font-weight: 500;
  border-radius: 4px;
  white-space: nowrap;
  flex-shrink: 0;
}

.tab-badge.badge-paid {
  background: #667eea;
  color: white;
}

.tab-badge.badge-free {
  background: #10b981;
  color: white;
}

.tab-badge.badge-ai {
  background: #f59e0b;
  color: white;
}

.tab-badge.badge-crawler {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
}

/* 内容面板 */
.guide-content {
  background: var(--card-bg, #ffffff);
  border-radius: 12px;
  border: 1px solid var(--border-color, #e4e7ed);
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-height: 600px;
  overflow-y: auto;
}

/* 过渡动画 - 增强的淡入淡出效果，使用GPU加速 */
.fade-enter-active,
.fade-leave-active {
  will-change: opacity, transform;
}

.fade-enter-active {
  transition:
    opacity 0.4s cubic-bezier(0.4, 0, 0.2, 1),
    transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.fade-leave-active {
  transition:
    opacity 0.3s cubic-bezier(0.4, 0, 1, 1),
    transform 0.3s cubic-bezier(0.4, 0, 1, 1);
}

.fade-enter-from {
  opacity: 0;
  transform: translate3d(0, 10px, 0);
}

.fade-leave-to {
  opacity: 0;
  transform: translate3d(0, -10px, 0);
}

.fade-enter-to,
.fade-leave-from {
  opacity: 1;
  transform: translate3d(0, 0, 0);
}

.service-description {
  padding: 16px;
  background: var(--bg-light, #f5f7fa);
  border-radius: 10px;
  border-left: 4px solid #667eea;
}

.service-description p {
  margin: 0;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-regular, #606266);
}

.guide-steps h4,
.guide-tips h4 {
  margin: 0 0 12px 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.guide-steps .steps-list,
.guide-tips ul {
  margin: 0;
  padding-left: 24px;
  counter-reset: step-counter;
}

.guide-steps .step-item {
  margin-bottom: 12px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-regular, #606266);
  position: relative;
  padding-left: 4px;
}

.guide-steps .step-item::marker {
  font-weight: 600;
  color: #667eea;
}

.guide-steps .step-link {
  color: #667eea;
  text-decoration: none;
  font-weight: 500;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.guide-steps .step-link:hover {
  color: #66b1ff;
  text-decoration: underline;
}

.guide-steps .external-icon {
  font-size: 12px;
  opacity: 0.8;
  transition: transform 0.2s ease;
}

.guide-steps .step-link:hover .external-icon {
  transform: translate(2px, -2px);
}

.guide-tips li {
  margin-bottom: 8px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-regular, #606266);
}

.guide-tips {
  padding: 16px;
  background: #fff9e6;
  border-radius: 10px;
  border-left: 4px solid #f59e0b;
}

.guide-tips.warning {
  background: #fef0f0;
  border-left-color: #ef4444;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.feature-item {
  display: flex;
  gap: 12px;
  padding: 16px;
  background: var(--bg-light, #f5f7fa);
  border-radius: 10px;
  transition:
    background-color 0.3s ease,
    transform 0.3s ease;
  will-change: transform;
}

.feature-item:hover {
  background: var(--bg-hover, #e4e7ed);
  transform: translate3d(0, -2px, 0);
}

.feature-icon {
  font-size: 24px;
  flex-shrink: 0;
}

.feature-content h5 {
  margin: 0 0 4px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.feature-content p {
  margin: 0;
  font-size: 13px;
  color: var(--text-secondary, #909399);
}

/* 暗色主题优化 - 提升对比度和可读性 */
html.dark .guide-header,
.dark .guide-header,
[data-theme="dark"] .guide-header {
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.2) 0%,
    rgba(118, 75, 162, 0.15) 100%
  );
  border-color: rgba(102, 126, 234, 0.3);
}

html.dark .header-icon,
.dark .header-icon,
[data-theme="dark"] .header-icon {
  background: linear-gradient(135deg, #818cf8 0%, #a78bfa 100%);
  box-shadow: 0 2px 8px rgba(129, 140, 248, 0.3);
}

html.dark .header-title,
.dark .header-title,
[data-theme="dark"] .header-title {
  color: #f9fafb;
}

html.dark .header-subtitle,
.dark .header-subtitle,
[data-theme="dark"] .header-subtitle {
  color: #d1d5db;
}

html.dark .guide-tab-bar,
.dark .guide-tab-bar,
[data-theme="dark"] .guide-tab-bar {
  background: #111827;
  border-color: #374151;
}

html.dark .guide-tab:hover,
.dark .guide-tab:hover,
[data-theme="dark"] .guide-tab:hover {
  background: rgba(55, 65, 81, 0.6);
}

html.dark .guide-tab.active,
.dark .guide-tab.active,
[data-theme="dark"] .guide-tab.active {
  background: rgba(102, 126, 234, 0.15);
  border-bottom-color: #818cf8;
}

html.dark .tab-name,
.dark .tab-name,
[data-theme="dark"] .tab-name {
  color: #f9fafb;
}

html.dark .guide-content,
.dark .guide-content,
[data-theme="dark"] .guide-content {
  background: #111827;
  border-color: #374151;
}

html.dark .service-description,
.dark .service-description,
[data-theme="dark"] .service-description {
  background: rgba(55, 65, 81, 0.5);
  border-left-color: #818cf8;
}

html.dark .service-description p,
.dark .service-description p,
[data-theme="dark"] .service-description p {
  color: #f3f4f6;
}

html.dark .guide-steps h4,
html.dark .guide-tips h4,
.dark .guide-steps h4,
.dark .guide-tips h4,
[data-theme="dark"] .guide-steps h4,
[data-theme="dark"] .guide-tips h4 {
  color: #f9fafb;
}

html.dark .guide-steps .step-item,
html.dark .guide-tips li,
.dark .guide-steps .step-item,
.dark .guide-tips li,
[data-theme="dark"] .guide-steps .step-item,
[data-theme="dark"] .guide-tips li {
  color: #f3f4f6;
}

html.dark .guide-steps .step-item::marker,
.dark .guide-steps .step-item::marker,
[data-theme="dark"] .guide-steps .step-item::marker {
  color: #818cf8;
}

html.dark .guide-steps .step-link,
.dark .guide-steps .step-link,
[data-theme="dark"] .guide-steps .step-link {
  color: #a5b4fc;
}

html.dark .guide-steps .step-link:hover,
.dark .guide-steps .step-link:hover,
[data-theme="dark"] .guide-steps .step-link:hover {
  color: #c7d2fe;
}

html.dark .guide-tips,
.dark .guide-tips,
[data-theme="dark"] .guide-tips {
  background: rgba(251, 191, 36, 0.12);
  border-left-color: #fbbf24;
}

html.dark .guide-tips.warning,
.dark .guide-tips.warning,
[data-theme="dark"] .guide-tips.warning {
  background: rgba(239, 68, 68, 0.12);
  border-left-color: #ef4444;
}

html.dark .feature-item,
.dark .feature-item,
[data-theme="dark"] .feature-item {
  background: rgba(55, 65, 81, 0.5);
  border: 1px solid rgba(75, 85, 99, 0.3);
}

html.dark .feature-item:hover,
.dark .feature-item:hover,
[data-theme="dark"] .feature-item:hover {
  background: rgba(75, 85, 99, 0.6);
  border-color: rgba(107, 114, 128, 0.5);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

html.dark .feature-content h5,
.dark .feature-content h5,
[data-theme="dark"] .feature-content h5 {
  color: #f9fafb;
}

html.dark .feature-content p,
.dark .feature-content p,
[data-theme="dark"] .feature-content p {
  color: #d1d5db;
}

/* 响应式布局优化 */
@media (max-width: 768px) {
  .guide-header {
    padding: 10px 16px;
  }

  .header-icon {
    width: 36px;
    height: 36px;
    font-size: 18px;
  }

  .header-title {
    font-size: 16px;
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }

  .header-subtitle {
    font-size: 12px;
  }

  .guide-tab-bar {
    padding: 6px;
    gap: 6px;
  }

  .guide-tab {
    flex-direction: column;
    padding: 8px 10px;
    gap: 4px;
    min-width: 80px;
  }

  .tab-icon {
    font-size: 20px;
  }

  .tab-name {
    font-size: 12px;
    text-align: center;
  }

  .tab-badge {
    font-size: 9px;
    padding: 1px 4px;
  }

  .guide-content {
    padding: 16px;
    max-height: 500px;
  }

  .service-description {
    padding: 12px;
  }

  .service-description p {
    font-size: 13px;
  }

  .guide-steps h4,
  .guide-tips h4 {
    font-size: 14px;
  }

  .guide-steps .step-item,
  .guide-tips li {
    font-size: 13px;
  }

  .features-grid {
    grid-template-columns: 1fr;
  }

  .feature-item {
    padding: 12px;
  }
}

@media (max-width: 480px) {
  .guide-header {
    padding: 8px 12px;
  }

  .header-icon {
    width: 32px;
    height: 32px;
    font-size: 16px;
  }

  .header-title {
    font-size: 14px;
  }

  .header-subtitle {
    font-size: 11px;
  }

  .guide-tab {
    min-width: 70px;
    padding: 6px 8px;
  }

  .tab-icon {
    font-size: 18px;
  }

  .tab-name {
    font-size: 11px;
  }

  .guide-content {
    padding: 12px;
    max-height: 450px;
  }
}
</style>
