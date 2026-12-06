<template>
  <el-dialog
    v-model="visible"
    :title="`${platformName} 测试结果`"
    width="700px"
    class="test-result-dialog"
    destroy-on-close
  >
    <!-- 加载状态 -->
    <div v-if="loading" class="test-loading">
      <el-icon class="is-loading" :size="40"><Loading /></el-icon>
      <p>正在测试采集，请稍候...</p>
    </div>

    <!-- 成功状态 -->
    <div v-else-if="success" class="test-success">
      <!-- 降级数据提示：连接通路正常，但未采到真实热搜 -->
      <div v-if="isFallback" class="fallback-alert">
        <el-icon><WarningFilled /></el-icon>
        <div class="fallback-text">
          <strong>结果为占位数据，不是真实热搜内容</strong>
          <span>
            后端已连通，但目标站返回反爬拦截，当前返回的是通用占位话题，不是真实热搜内容。
            下方统计中的「成功」仅代表接口通路正常，不代表采到了真实数据。
          </span>
          <span v-if="fallbackReason" class="fallback-reason">
            降级原因：{{ fallbackReason }}
          </span>
        </div>
      </div>

      <div class="success-header">
        <div class="success-icon">{{ isFallback ? "⚠️" : "✅" }}</div>
        <div class="success-info">
          <h3>{{ isFallback ? "接口连通，但返回的是占位数据" : "测试成功" }}</h3>
          <div class="summary-stats">
            <div class="stat-item">
              <span class="stat-label">采集数量</span>
              <span class="stat-value">{{ itemsCount }} 条</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">响应时间</span>
              <span class="stat-value">{{ responseTime }}秒</span>
            </div>
            <div class="stat-item stat-item--wide">
              <span class="stat-label">数据来源</span>
              <span class="stat-value stat-value--text">{{
                dataSource || "—"
              }}</span>
            </div>
            <div class="stat-item stat-item--wide">
              <span class="stat-label">抓取时间</span>
              <span class="stat-value stat-value--text">{{
                formatFetchedAt(fetchedAt)
              }}</span>
            </div>
          </div>
          <!-- 降级数据必须显式区分，不得让占位数据看起来像真实榜单 -->
          <div v-if="isFallback" class="fallback-badge">
            降级数据（非平台实时榜单）
          </div>
        </div>
      </div>

      <!-- 数据预览 -->
      <div v-if="items.length > 0" class="preview-section">
        <h4 class="preview-title">数据预览</h4>
        <div class="preview-list">
          <div v-for="(item, index) in items" :key="index" class="preview-item">
            <span v-if="item.rank" class="item-rank">{{ item.rank }}</span>
            <div class="item-content">
              <div class="item-title">{{ item.title }}</div>
              <div class="item-meta">
                <span v-if="item.hot_value" class="hot-value"
                  >🔥 {{ item.hot_value }}</span
                >
                <a
                  v-if="item.url"
                  :href="item.url"
                  target="_blank"
                  class="item-link"
                  >查看详情</a
                >
              </div>
              <!-- 每条结果都标明数据来源与真实抓取时刻，缺失时显示明确占位 -->
              <div class="item-source-line">
                <span class="item-source"
                  >来源：{{ item.source || "—" }}</span
                >
                <span class="item-fetched-at"
                  >抓取时间：{{ formatFetchedAt(item.fetched_at) }}</span
                >
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 失败状态 - Requirements 2.5, 7.1 -->
    <div v-else class="test-error">
      <div class="error-header">
        <div class="error-icon">❌</div>
        <div class="error-info">
          <h3>测试失败</h3>
          <div class="error-message">
            <div class="error-title">错误信息</div>
            <div class="error-content">{{ error }}</div>
          </div>
        </div>
      </div>

      <!-- 详细错误信息和建议操作 - Requirements 2.5, 7.1 -->
      <div class="error-details">
        <div class="detail-section">
          <h4 class="detail-title">
            <el-icon><QuestionFilled /></el-icon>
            可能的原因
          </h4>
          <ul class="detail-list">
            <li v-for="(reason, index) in getPossibleReasons()" :key="index">
              {{ reason }}
            </li>
          </ul>
        </div>

        <div class="detail-section">
          <h4 class="detail-title">
            <el-icon><Tools /></el-icon>
            建议操作
          </h4>
          <ul class="detail-list suggestions">
            <li v-for="(suggestion, index) in getSuggestions()" :key="index">
              {{ suggestion }}
            </li>
          </ul>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button type="primary" @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed } from "vue";
import {
  Loading,
  QuestionFilled,
  Tools,
  WarningFilled,
} from "@element-plus/icons-vue";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  platformName: { type: String, default: "" },
  loading: { type: Boolean, default: false },
  success: { type: Boolean, default: false },
  responseTime: { type: Number, default: 0 },
  itemsCount: { type: Number, default: 0 },
  items: { type: Array, default: () => [] },
  /** 后端返回的是降级占位数据（采集源被反爬拦截）时为 true */
  isFallback: { type: Boolean, default: false },
  /** 降级原因（后端透出），用于在弹窗显著说明占位性质 */
  fallbackReason: { type: String, default: "" },
  /** 本次整体数据来源标识（顶层 data_source，如 weibo/hot_band） */
  dataSource: { type: String, default: "" },
  /** 本次真实抓取时刻（顶层 fetched_at，ISO 字符串；缓存命中时为缓存写入时刻） */
  fetchedAt: { type: String, default: "" },
  error: { type: String, default: "" },
});

const emit = defineEmits(["update:modelValue"]);

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit("update:modelValue", val),
});

/**
 * 把 ISO 时刻格式化为可读的「YYYY-MM-DD HH:mm 时区」。
 *
 * 时区安全：后端返回的是绝对时刻（ISO，带 Z 或 +08:00 偏移），
 * 用 Date 解析后按浏览器本地时区展示，并显式带上时区名，
 * 避免把「平台时刻」和「本地时刻」混淆。解析失败或缺失时统一返回
 * 明确占位「—」，绝不出现 undefined / Invalid Date / NaN。
 */
function formatFetchedAt(iso) {
  if (!iso || typeof iso !== "string") return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  const pad = (n) => String(n).padStart(2, "0");
  const y = date.getFullYear();
  const mo = pad(date.getMonth() + 1);
  const d = pad(date.getDate());
  const h = pad(date.getHours());
  const mi = pad(date.getMinutes());
  // 时区名可能为空（个别环境），兜底用 UTC 偏移量，保证始终可读
  let tz = "";
  try {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZoneName: "short",
    }).formatToParts(date);
    tz = parts.find((p) => p.type === "timeZoneName")?.value || "";
  } catch {
    tz = "";
  }
  if (!tz) {
    const offset = -date.getTimezoneOffset();
    const sign = offset >= 0 ? "+" : "-";
    const oh = pad(Math.floor(Math.abs(offset) / 60));
    const om = pad(Math.abs(offset) % 60);
    tz = `UTC${sign}${oh}:${om}`;
  }
  return `${y}-${mo}-${d} ${h}:${mi} ${tz}`;
}

// 详细错误信息展示 - Requirements 2.5, 7.1
function getPossibleReasons() {
  const error = props.error.toLowerCase();
  const reasons = [];

  if (
    error.includes("api") ||
    error.includes("key") ||
    error.includes("密钥")
  ) {
    reasons.push("API密钥可能无效或已过期");
    reasons.push("API密钥格式不正确");
  }

  if (
    error.includes("network") ||
    error.includes("timeout") ||
    error.includes("连接")
  ) {
    reasons.push("网络连接不稳定或超时");
    reasons.push("API服务器可能暂时不可用");
  }

  if (
    error.includes("401") ||
    error.includes("403") ||
    error.includes("unauthorized")
  ) {
    reasons.push("API密钥权限不足");
    reasons.push("账户可能已被限制访问");
  }

  if (
    error.includes("429") ||
    error.includes("rate limit") ||
    error.includes("限流")
  ) {
    reasons.push("API调用频率超过限制");
    reasons.push("账户配额已用完");
  }

  if (error.includes("500") || error.includes("502") || error.includes("503")) {
    reasons.push("API服务器内部错误");
    reasons.push("服务正在维护中");
  }

  if (reasons.length === 0) {
    reasons.push("API配置可能不正确");
    reasons.push("服务暂时不可用");
  }

  return reasons;
}

function getSuggestions() {
  const error = props.error.toLowerCase();
  const suggestions = [];

  if (
    error.includes("api") ||
    error.includes("key") ||
    error.includes("密钥")
  ) {
    suggestions.push("检查API密钥是否正确复制，注意不要有多余的空格");
    suggestions.push("前往服务商官网确认密钥是否有效");
    suggestions.push("尝试重新生成API密钥");
  }

  if (
    error.includes("network") ||
    error.includes("timeout") ||
    error.includes("连接")
  ) {
    suggestions.push("检查网络连接是否正常");
    suggestions.push("稍后重试，或联系网络管理员");
    suggestions.push("尝试使用VPN或代理服务");
  }

  if (
    error.includes("401") ||
    error.includes("403") ||
    error.includes("unauthorized")
  ) {
    suggestions.push("确认API密钥具有所需的访问权限");
    suggestions.push("检查账户是否已激活相关服务");
    suggestions.push("联系服务商客服确认账户状态");
  }

  if (
    error.includes("429") ||
    error.includes("rate limit") ||
    error.includes("限流")
  ) {
    suggestions.push("等待一段时间后再试");
    suggestions.push("考虑升级到更高配额的套餐");
    suggestions.push("优化API调用频率");
  }

  if (error.includes("500") || error.includes("502") || error.includes("503")) {
    suggestions.push("稍后重试，服务可能正在恢复");
    suggestions.push("查看服务商状态页面了解维护信息");
    suggestions.push("如果问题持续，联系服务商技术支持");
  }

  if (suggestions.length === 0) {
    suggestions.push("仔细检查所有配置项是否正确");
    suggestions.push("查看服务商文档确认配置方法");
    suggestions.push("尝试使用服务商提供的测试工具验证");
    suggestions.push("如果问题持续，请联系技术支持");
  }

  return suggestions;
}
</script>

<style scoped>
.test-result-dialog :deep(.el-dialog) {
  border-radius: 16px;
  overflow: hidden;
}

.test-result-dialog :deep(.el-dialog__header) {
  padding: 20px 24px 16px;
  border-bottom: 1px solid var(--border-light, #f0f2f5);
  margin-right: 0;
}

.test-result-dialog :deep(.el-dialog__title) {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.test-result-dialog :deep(.el-dialog__body) {
  padding: 24px;
}

.test-result-dialog :deep(.el-dialog__footer) {
  padding: 16px 24px 20px;
  border-top: 1px solid var(--border-light, #f0f2f5);
}

/* 加载状态 */
.test-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
}

.test-loading .el-icon {
  color: #667eea;
}

.test-loading p {
  margin-top: 16px;
  font-size: 15px;
  color: var(--text-regular, #606266);
}

/* 成功状态 - Requirements 2.5 */
.fallback-alert {
  display: flex;
  gap: 12px;
  padding: 14px 16px;
  margin-bottom: 16px;
  background: linear-gradient(135deg, #fff7e6 0%, #ffecd2 100%);
  border: 1px solid rgba(230, 162, 60, 0.35);
  border-radius: 10px;
  color: #b45309;
}

.fallback-alert .el-icon {
  font-size: 20px;
  flex-shrink: 0;
  margin-top: 2px;
}

.fallback-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
  line-height: 1.6;
}

.fallback-text strong {
  font-size: 14px;
  font-weight: 600;
}

.success-header {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #f0f9eb 0%, #e8f5e1 100%);
  border-radius: 12px;
  margin-bottom: 24px;
  border: 1px solid rgba(103, 194, 58, 0.2);
}

.success-icon {
  font-size: 48px;
  line-height: 1;
  flex-shrink: 0;
  animation: success-bounce 0.6s cubic-bezier(0.68, -0.55, 0.265, 1.55);
}

@keyframes success-bounce {
  0% {
    transform: scale(0);
    opacity: 0;
  }
  50% {
    transform: scale(1.1);
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}

.success-info {
  flex: 1;
  min-width: 0;
}

.success-info h3 {
  margin: 0 0 12px 0;
  font-size: 20px;
  font-weight: 600;
  color: #10b981;
}

.summary-stats {
  display: flex;
  gap: 32px;
  flex-wrap: wrap;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 16px;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 8px;
  min-width: 120px;
}

/* 来源/时间这类文本值需要更宽，且值用纯色而非渐变，保证可读 */
.stat-item--wide {
  min-width: 180px;
}

.stat-value--text {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary, #303133);
  background: none;
  -webkit-background-clip: initial;
  -webkit-text-fill-color: initial;
  background-clip: initial;
  word-break: break-all;
}

/* 降级数据显式徽标：让占位数据一眼可辨，不像真实榜单 */
.fallback-badge {
  display: inline-block;
  margin-top: 12px;
  padding: 4px 12px;
  background: rgba(230, 162, 60, 0.15);
  border: 1px solid rgba(230, 162, 60, 0.5);
  border-radius: 999px;
  color: #b45309;
  font-size: 13px;
  font-weight: 600;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary, #909399);
  font-weight: 500;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary, #303133);
  background: linear-gradient(135deg, #10b981 0%, #52c41a 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

/* 预览区域 */
.preview-section {
  margin-top: 8px;
}

.preview-title {
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.preview-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.preview-item {
  display: flex;
  gap: 12px;
  padding: 14px;
  background: var(--bg-light, #f5f7fa);
  border-radius: 10px;
  transition: all 0.2s ease;
}

.preview-item:hover {
  background: var(--bg-hover, #e8eaed);
  transform: translateX(4px);
}

.item-rank {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 8px;
  font-weight: 600;
  font-size: 14px;
}

.item-content {
  flex: 1;
  min-width: 0;
}

.item-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary, #303133);
  line-height: 1.5;
  margin-bottom: 6px;
}

.item-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 13px;
}

.hot-value {
  color: #ef4444;
  font-weight: 500;
}

/* 每条结果的来源与抓取时间行 */
.item-source-line {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-secondary, #909399);
}

.item-source {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.item-fetched-at {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.item-link {
  color: #667eea;
  text-decoration: none;
  transition: color 0.2s;
}

.item-link:hover {
  color: #66b1ff;
  text-decoration: underline;
}

/* 错误状态 - Requirements 2.5, 7.1 */
.error-header {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #fef0f0 0%, #fde2e2 100%);
  border-radius: 12px;
  margin-bottom: 24px;
}

.error-icon {
  font-size: 48px;
  line-height: 1;
  flex-shrink: 0;
}

.error-info {
  flex: 1;
  min-width: 0;
}

.error-info h3 {
  margin: 0 0 12px 0;
  font-size: 20px;
  font-weight: 600;
  color: #ef4444;
}

.error-message {
  padding: 14px 16px;
  background: rgba(245, 108, 108, 0.1);
  border: 1px solid rgba(245, 108, 108, 0.25);
  border-radius: 8px;
}

.error-title {
  font-size: 13px;
  font-weight: 600;
  color: #ef4444;
  margin-bottom: 8px;
}

.error-content {
  color: #ef4444;
  font-size: 14px;
  line-height: 1.6;
  word-break: break-word;
}

/* 详细错误信息 - Requirements 2.5, 7.1 */
.error-details {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-section {
  padding: 16px;
  background: var(--bg-light, #f5f7fa);
  border-radius: 10px;
  border: 1px solid var(--border-light, #e4e7ed);
}

.detail-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 12px 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.detail-title .el-icon {
  font-size: 18px;
  color: #667eea;
}

.detail-list {
  margin: 0;
  padding-left: 20px;
  list-style: none;
}

.detail-list li {
  position: relative;
  padding-left: 16px;
  margin-bottom: 8px;
  font-size: 14px;
  color: var(--text-regular, #606266);
  line-height: 1.6;
}

.detail-list li:last-child {
  margin-bottom: 0;
}

.detail-list li::before {
  content: "•";
  position: absolute;
  left: 0;
  color: #909399;
  font-weight: bold;
}

.detail-list.suggestions li::before {
  content: "→";
  color: #667eea;
}

/* 暗色主题 */
html.dark .test-result-dialog :deep(.el-dialog),
.dark .test-result-dialog :deep(.el-dialog),
[data-theme="dark"] .test-result-dialog :deep(.el-dialog) {
  background: #1f2937;
}

html.dark .test-result-dialog :deep(.el-dialog__header),
.dark .test-result-dialog :deep(.el-dialog__header),
[data-theme="dark"] .test-result-dialog :deep(.el-dialog__header) {
  border-bottom-color: #374151;
}

html.dark .test-result-dialog :deep(.el-dialog__title),
.dark .test-result-dialog :deep(.el-dialog__title),
[data-theme="dark"] .test-result-dialog :deep(.el-dialog__title) {
  color: #f3f4f6;
}

html.dark .test-result-dialog :deep(.el-dialog__footer),
.dark .test-result-dialog :deep(.el-dialog__footer),
[data-theme="dark"] .test-result-dialog :deep(.el-dialog__footer) {
  border-top-color: #374151;
}

html.dark .test-loading p,
.dark .test-loading p,
[data-theme="dark"] .test-loading p {
  color: #e5e7eb;
}

html.dark .success-header,
.dark .success-header,
[data-theme="dark"] .success-header {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.15) 0%,
    rgba(82, 196, 26, 0.1) 100%
  );
  border-color: rgba(103, 194, 58, 0.3);
}

html.dark .stat-item,
.dark .stat-item,
[data-theme="dark"] .stat-item {
  background: rgba(255, 255, 255, 0.05);
}

html.dark .stat-label,
.dark .stat-label,
[data-theme="dark"] .stat-label {
  color: #9ca3af;
}

html.dark .stat-value,
.dark .stat-value,
[data-theme="dark"] .stat-value {
  color: #86efac;
  -webkit-text-fill-color: #86efac;
}

html.dark .stat-value--text,
.dark .stat-value--text,
[data-theme="dark"] .stat-value--text {
  color: #f3f4f6;
  -webkit-text-fill-color: #f3f4f6;
}

html.dark .fallback-badge,
.dark .fallback-badge,
[data-theme="dark"] .fallback-badge {
  background: rgba(230, 162, 60, 0.15);
  border-color: rgba(230, 162, 60, 0.5);
  color: #fbbf24;
}

html.dark .item-source-line,
.dark .item-source-line,
[data-theme="dark"] .item-source-line {
  color: #9ca3af;
}

html.dark .preview-title,
.dark .preview-title,
[data-theme="dark"] .preview-title {
  color: #f3f4f6;
}

html.dark .preview-item,
.dark .preview-item,
[data-theme="dark"] .preview-item {
  background: #374151;
}

html.dark .preview-item:hover,
.dark .preview-item:hover,
[data-theme="dark"] .preview-item:hover {
  background: #4b5563;
}

html.dark .item-title,
.dark .item-title,
[data-theme="dark"] .item-title {
  color: #f3f4f6;
}

html.dark .error-header,
.dark .error-header,
[data-theme="dark"] .error-header {
  background: linear-gradient(
    135deg,
    rgba(245, 108, 108, 0.15) 0%,
    rgba(245, 108, 108, 0.1) 100%
  );
}

html.dark .error-message,
.dark .error-message,
[data-theme="dark"] .error-message {
  background: rgba(245, 108, 108, 0.12);
  border-color: rgba(245, 108, 108, 0.35);
}

html.dark .error-title,
.dark .error-title,
[data-theme="dark"] .error-title {
  color: #f87171;
}

html.dark .error-content,
.dark .error-content,
[data-theme="dark"] .error-content {
  color: #f87171;
}

html.dark .detail-section,
.dark .detail-section,
[data-theme="dark"] .detail-section {
  background: #374151;
  border-color: #4b5563;
}

html.dark .detail-title,
.dark .detail-title,
[data-theme="dark"] .detail-title {
  color: #f3f4f6;
}

html.dark .detail-list li,
.dark .detail-list li,
[data-theme="dark"] .detail-list li {
  color: #e5e7eb;
}

html.dark .detail-list li::before,
.dark .detail-list li::before,
[data-theme="dark"] .detail-list li::before {
  color: #6b7280;
}

html.dark .detail-list.suggestions li::before,
.dark .detail-list.suggestions li::before,
[data-theme="dark"] .detail-list.suggestions li::before {
  color: #60a5fa;
}
</style>
