<template>
  <div class="api-page-header">
    <!-- 背景装饰层 -->
    <!-- D-S6：类名从通用的 header-gradient/header-pattern 改为 api- 前缀。
         全局 page-header.css 里有 `!important` 的无作用域 `.header-gradient` 规则，
         会把这里本来的深紫渐变覆盖成「白底 + 12% 浅蓝叠加」，白字直接贴白底（实测 1.09:1）。 -->
    <div class="header-background">
      <div class="api-header-gradient"></div>
      <div class="api-header-pattern"></div>
    </div>

    <!-- 内容层 -->
    <div class="header-content">
      <div class="title-section">
        <h2 class="page-title">
          <span class="title-icon">🔌</span>
          数据采集API配置
        </h2>
        <p class="page-description">配置第三方API服务密钥和免费爬虫数据源</p>
      </div>

      <div class="header-stats">
        <div class="stat-card">
          <div class="stat-icon api-icon">
            <span>📊</span>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ configuredCount }}/{{ totalCount }}</div>
            <div class="stat-label">API已配置</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon crawler-icon">
            <span>🕷️</span>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ enabledCount }}/{{ crawlerCount }}</div>
            <div class="stat-label">爬虫已启用</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  configuredCount: { type: Number, default: 0 },
  totalCount: { type: Number, default: 3 },
  enabledCount: { type: Number, default: 0 },
  crawlerCount: { type: Number, default: 3 },
});
</script>

<style scoped>
.api-page-header {
  position: relative;
  overflow: hidden;
  border-radius: 16px;
  margin-bottom: 8px;
}

/* 背景层 */
.header-background {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 0;
}

.api-header-gradient {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  /* D-S6：原渐变 #667eea 端对白字对比约 3.9:1（<4.5），整体压深一档保证达标。
     副标题用 rgba(255,255,255,.9)，叠加后最浅端 4.31:1 仍不达标，
     故 opacity 提到 1 并把浅端压到 #4f5fd0：白字 5.41:1、白 90% 4.72:1。 */
  background: linear-gradient(135deg, #4f5fd0 0%, #5b3a8c 100%);
  opacity: 1;
}

.api-header-pattern {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
    radial-gradient(
      circle at 20% 50%,
      rgba(255, 255, 255, 0.1) 0%,
      transparent 50%
    ),
    radial-gradient(
      circle at 80% 80%,
      rgba(255, 255, 255, 0.08) 0%,
      transparent 50%
    );
}

/* 内容层 */
.header-content {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 28px;
  gap: 24px;
}

.title-section {
  flex: 1;
  min-width: 0;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 12px;
  color: white;
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 700;
  line-height: 1.3;
}

/* D-S6：暗色主题下全局 `.dark h1..h6 { color:#f3f4f6 !important }`、
   `.dark p/span/div { color:#e5e7eb !important }` 会盖掉本组件写死的白色，
   实测白字变成 #f3f4f6 / #e5e7eb 压在 #5f68cc 渐变上只剩 4.40:1 / 3.95:1。
   页眉渐变是深紫底，必须始终是纯白字，这里用更高优先级钉死。 */
.api-page-header .page-title,
.api-page-header .page-description,
.api-page-header .stat-value,
.api-page-header .stat-label {
  color: #ffffff !important;
}

.api-page-header .stat-label {
  color: rgba(255, 255, 255, 0.92) !important;
}

.title-icon {
  font-size: 28px;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
}

.page-description {
  /* D-S6：原 rgba(255,255,255,.9) 叠在渐变上实测最亮像素仅 239,240,250 且占比 0.0%，
     白字被 0.9 的 alpha 稀释到与渐变几乎同色（肉眼近乎不可见）。
     改为不透明纯白：最浅渐变端 #4f5fd0 上白字 5.41:1，最深处 #5b3a8c 上 8.65:1。 */
  color: #ffffff;
  margin: 0;
  font-size: 14px;
  line-height: 1.5;
}

/* 统计卡片 */
.header-stats {
  display: flex;
  gap: 12px;
  flex-shrink: 0;
}

.stat-card {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 14px 18px;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 130px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  transition: all 0.3s ease;
}

.stat-card:hover {
  background: rgba(255, 255, 255, 0.2);
  transform: translateY(-2px);
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
}

.stat-icon.api-icon {
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.3),
    rgba(255, 255, 255, 0.1)
  );
}

.stat-icon.crawler-icon {
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.3),
    rgba(255, 255, 255, 0.1)
  );
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: white;
  line-height: 1;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1;
}

/* 响应式 */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    align-items: flex-start;
    padding: 20px;
  }

  .header-stats {
    width: 100%;
  }

  .stat-card {
    flex: 1;
    min-width: 0;
  }

  .page-title {
    font-size: 20px;
  }
}

/* 暗色主题 */
html.dark .api-header-gradient,
.dark .api-header-gradient,
[data-theme="dark"] .api-header-gradient {
  /* 暗色主题下底本来就是深的，再叠 0.85 只会把白字衬得更浅，保持不透明。 */
  opacity: 1;
}

html.dark .stat-card,
.dark .stat-card,
[data-theme="dark"] .stat-card {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.15);
}

html.dark .stat-card:hover,
.dark .stat-card:hover,
[data-theme="dark"] .stat-card:hover {
  background: rgba(255, 255, 255, 0.15);
}
</style>
