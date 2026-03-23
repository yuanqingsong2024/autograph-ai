<template>
  <div class="animation-settings">
    <div class="settings-header">
      <h3>动画设置</h3>
      <p>调整页面动画效果以获得最佳体验</p>
    </div>

    <div class="settings-content">
      <!-- 动画开关 -->
      <div class="setting-item">
        <div class="setting-info">
          <label class="setting-label">启用动画</label>
          <span class="setting-description">开启或关闭页面动画效果</span>
        </div>
        <el-switch
          v-model="animationEnabled"
          :disabled="reducedMotion"
          @change="onAnimationEnabledChange"
        />
      </div>

      <!-- 动画质量 -->
      <div class="setting-item">
        <div class="setting-info">
          <label class="setting-label">动画质量</label>
          <span class="setting-description">调整动画的流畅度和复杂度</span>
        </div>
        <el-select
          v-model="animationQuality"
          :disabled="!animationEnabled || reducedMotion"
          style="width: 120px"
          @change="onAnimationQualityChange"
        >
          <el-option label="低" value="low" />
          <el-option label="中" value="medium" />
          <el-option label="高" value="high" />
        </el-select>
      </div>

      <!-- 性能模式 -->
      <div class="setting-item">
        <div class="setting-info">
          <label class="setting-label">性能模式</label>
          <span class="setting-description">优化动画性能，适合低配置设备</span>
        </div>
        <el-switch
          v-model="performanceMode"
          :disabled="!animationEnabled || reducedMotion"
          @change="onPerformanceModeChange"
        />
      </div>

      <!-- 系统偏好检测 -->
      <div v-if="reducedMotion" class="setting-item system-preference">
        <div class="setting-info">
          <label class="setting-label">
            <el-icon><Warning /></el-icon>
            系统偏好设置
          </label>
          <span class="setting-description">
            检测到您的系统设置为"减少动画"，动画功能已自动禁用
          </span>
        </div>
      </div>

      <!-- 性能信息 -->
      <div class="performance-info">
        <h4>性能信息</h4>
        <div class="performance-metrics">
          <div class="metric-item">
            <span class="metric-label">平均帧率</span>
            <span class="metric-value" :class="getFPSClass(averageFPS)">
              {{ averageFPS }} FPS
            </span>
          </div>
          <div class="metric-item">
            <span class="metric-label">活跃动画</span>
            <span class="metric-value">{{ activeAnimations }}</span>
          </div>
          <div class="metric-item">
            <span class="metric-label">动画状态</span>
            <span class="metric-value" :class="getStatusClass()">
              {{ getAnimationStatus() }}
            </span>
          </div>
        </div>
      </div>

      <!-- 预览区域 -->
      <div class="animation-preview">
        <h4>动画预览</h4>
        <div class="preview-buttons">
          <el-button size="small" @click="previewAnimation('FADE_IN')">
            淡入效果
          </el-button>
          <el-button size="small" @click="previewAnimation('SLIDE_IN_UP')">
            滑入效果
          </el-button>
          <el-button size="small" @click="previewAnimation('BOUNCE_IN')">
            弹跳效果
          </el-button>
          <el-button size="small" @click="previewAnimation('SHAKE')">
            震动效果
          </el-button>
        </div>
        <div class="preview-area">
          <div ref="previewElement" class="preview-box">
            <el-icon><Star /></el-icon>
            <span>预览动画</span>
          </div>
        </div>
      </div>

      <!-- 重置按钮 -->
      <div class="settings-actions">
        <el-button @click="resetToDefaults">
          <el-icon><RefreshLeft /></el-icon>
          恢复默认设置
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("AnimationSettings");
import { ref, computed, onMounted, onUnmounted } from "vue";
import { ElMessage } from "element-plus";
import { Warning, Star, RefreshLeft } from "@element-plus/icons-vue";
import { globalAnimationConfig, animate } from "@/config/animation";

// 响应式数据
const animationEnabled = ref(globalAnimationConfig.enabled);
const animationQuality = ref(globalAnimationConfig.animationQuality);
const performanceMode = ref(globalAnimationConfig.performanceMode);
const reducedMotion = ref(globalAnimationConfig.reducedMotion);
const averageFPS = ref(globalAnimationConfig.performanceMetrics.averageFPS);
const activeAnimations = ref(globalAnimationConfig.activeAnimations.size);

// 预览元素引用
const previewElement = ref();

// 性能监控定时器
let performanceTimer = null;

// 计算属性
const getFPSClass = (fps) => {
  if (fps >= 50) return "fps-good";
  if (fps >= 30) return "fps-medium";
  return "fps-poor";
};

const getStatusClass = () => {
  if (!animationEnabled.value || reducedMotion.value) return "status-disabled";
  if (performanceMode.value) return "status-performance";
  return "status-normal";
};

const getAnimationStatus = () => {
  if (!animationEnabled.value) return "已禁用";
  if (reducedMotion.value) return "系统禁用";
  if (performanceMode.value) return "性能模式";
  return "正常";
};

// 方法
const onAnimationEnabledChange = (enabled) => {
  globalAnimationConfig.setEnabled(enabled);
  ElMessage.success(enabled ? "动画已启用" : "动画已禁用");
};

const onAnimationQualityChange = (quality) => {
  globalAnimationConfig.setAnimationQuality(quality);
  ElMessage.success(
    `动画质量已设置为${quality === "low" ? "低" : quality === "medium" ? "中" : "高"}`,
  );
};

const onPerformanceModeChange = (enabled) => {
  globalAnimationConfig.setPerformanceMode(enabled);
  if (enabled) {
    animationQuality.value = "low";
  }
  ElMessage.success(enabled ? "性能模式已启用" : "性能模式已禁用");
};

const previewAnimation = async (animationType) => {
  if (!previewElement.value || !animationEnabled.value) return;

  try {
    await animate.create(previewElement.value, animationType);
  } catch (error) {
    log.warn("Preview animation failed:", error);
  }
};

const resetToDefaults = () => {
  globalAnimationConfig.resetToDefaults();

  // 更新本地状态
  animationEnabled.value = true;
  animationQuality.value = "high";
  performanceMode.value = false;

  ElMessage.success("设置已恢复为默认值");
};

const updatePerformanceMetrics = () => {
  const config = globalAnimationConfig.getConfig();
  averageFPS.value = config.averageFPS;
  activeAnimations.value = config.activeAnimations;
};

// 生命周期
onMounted(() => {
  // 定期更新性能指标
  performanceTimer = setInterval(updatePerformanceMetrics, 1000);
});

onUnmounted(() => {
  if (performanceTimer) {
    clearInterval(performanceTimer);
  }
});
</script>

<style scoped>
.animation-settings {
  max-width: 600px;
  margin: 0 auto;
  padding: var(--space-6);
}

.settings-header {
  margin-bottom: var(--space-6);
  text-align: center;
}

.settings-header h3 {
  margin: 0 0 var(--space-2) 0;
  font-size: var(--font-size-xl);
  font-weight: var(--font-weight-bold);
  color: var(--text-primary);
}

.settings-header p {
  margin: 0;
  color: var(--text-secondary);
  font-size: var(--font-size-sm);
}

.settings-content {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-4);
  background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
  border: 1px solid var(--border-primary);
  border-radius: var(--radius-lg);
  transition: var(--transition-all);
}

.setting-item:hover {
  border-color: var(--primary-color);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.15);
}

.setting-item.system-preference {
  background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
  border-color: #f59e0b;
}

.setting-info {
  flex: 1;
}

.setting-label {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-semibold);
  color: var(--text-primary);
  margin-bottom: var(--space-1);
}

.setting-description {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  line-height: var(--line-height-relaxed);
}

.performance-info {
  padding: var(--space-4);
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  border: 1px solid rgba(59, 130, 246, 0.2);
  border-radius: var(--radius-lg);
}

.performance-info h4 {
  margin: 0 0 var(--space-3) 0;
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-semibold);
  color: var(--text-primary);
}

.performance-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: var(--space-3);
}

.metric-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-2) var(--space-3);
  background: rgba(255, 255, 255, 0.7);
  border-radius: var(--radius-md);
}

.metric-label {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
}

.metric-value {
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-semibold);
}

.fps-good {
  color: var(--success-color);
}
.fps-medium {
  color: var(--warning-color);
}
.fps-poor {
  color: var(--error-color);
}

.status-normal {
  color: var(--success-color);
}
.status-performance {
  color: var(--warning-color);
}
.status-disabled {
  color: var(--error-color);
}

.animation-preview {
  padding: var(--space-4);
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border: 1px solid var(--border-primary);
  border-radius: var(--radius-lg);
}

.animation-preview h4 {
  margin: 0 0 var(--space-3) 0;
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-semibold);
  color: var(--text-primary);
}

.preview-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-bottom: var(--space-4);
}

.preview-area {
  display: flex;
  justify-content: center;
  padding: var(--space-6);
}

.preview-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-4);
  background: var(--gradient-primary);
  color: white;
  border-radius: var(--radius-lg);
  font-weight: var(--font-weight-semibold);
  cursor: pointer;
  transition: var(--transition-all);
}

.preview-box:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.3);
}

.settings-actions {
  display: flex;
  justify-content: center;
  padding-top: var(--space-4);
  border-top: 1px solid var(--border-primary);
}

/* 响应式设计 */
@media (max-width: 767px) {
  .animation-settings {
    padding: var(--space-4);
  }

  .setting-item {
    flex-direction: column;
    align-items: stretch;
    gap: var(--space-3);
  }

  .performance-metrics {
    grid-template-columns: 1fr;
  }

  .preview-buttons {
    justify-content: center;
  }
}
</style>
