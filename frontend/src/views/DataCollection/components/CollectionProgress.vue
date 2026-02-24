<template>
  <transition name="progress-fade">
    <el-card
      v-if="visible"
      class="collection-progress modern-card"
      shadow="hover"
    >
      <template #header>
        <div class="card-header-enhanced">
          <div class="header-left">
            <div
              class="header-icon"
              :class="{
                animated: progress.status === 'active',
                success: progress.status === 'success',
                error: progress.status === 'exception',
              }"
            >
              <el-icon v-if="progress.status === 'active'"><Loading /></el-icon>
              <el-icon v-else-if="progress.status === 'success'"
                ><SuccessFilled
              /></el-icon>
              <el-icon v-else-if="progress.status === 'exception'"
                ><CircleCloseFilled
              /></el-icon>
            </div>
            <div class="header-info">
              <h3 class="header-title">{{ statusTitle }}</h3>
              <p class="header-subtitle">{{ statusSubtitle }}</p>
            </div>
          </div>
          <div class="header-right">
            <!-- 采集方式标签 - 需求 6.1 -->
            <el-tag
              v-if="methodUsed && methodUsed.primary"
              :type="getMethodTagType(methodUsed.primary)"
              size="small"
              class="method-tag"
            >
              <el-icon
                ><component :is="getMethodIcon(methodUsed.primary)"
              /></el-icon>
              {{ getMethodLabel(methodUsed.primary) }}
            </el-tag>
            <el-tag
              v-if="duration && progress.status === 'success'"
              type="success"
              size="small"
            >
              <el-icon><Timer /></el-icon>
              {{ formatDuration(duration) }}
            </el-tag>
          </div>
        </div>
      </template>

      <div class="progress-content-enhanced">
        <!-- 需求 6.1: 实时采集进度显示 - 已采集数量/目标数量 -->
        <div
          v-if="progress.status === 'active'"
          class="realtime-progress-display"
        >
          <div class="progress-counter">
            <span class="counter-current">{{ animatedCurrent }}</span>
            <span class="counter-separator">/</span>
            <span class="counter-total">{{ progress.total }}</span>
          </div>
          <div class="progress-label">已采集 / 目标数量</div>
        </div>

        <!-- 主进度条 -->
        <el-progress
          :percentage="displayPercentage"
          :status="getProgressStatus(progress.status)"
          :stroke-width="12"
          :format="formatProgressText"
          class="main-progress"
          :class="{ 'progress-success': progress.status === 'success' }"
        />

        <!-- 进度信息 -->
        <div class="progress-info-enhanced">
          <div class="progress-stat">
            <span class="stat-label">已完成</span>
            <span class="stat-value progress-count-value">
              <span class="count-animated">{{ animatedCurrent }}</span>
              <span class="count-separator">/</span>
              <span class="count-total">{{ progress.total }}</span>
            </span>
          </div>
          <div class="progress-stat">
            <span class="stat-label">当前平台</span>
            <span class="stat-value">{{ platformLabel }}</span>
          </div>
          <div v-if="methodUsed && methodUsed.primary" class="progress-stat">
            <span class="stat-label">采集方式</span>
            <span class="stat-value method-value">
              <el-icon
                ><component :is="getMethodIcon(methodUsed.primary)"
              /></el-icon>
              {{ getMethodLabel(methodUsed.primary) }}
            </span>
          </div>
          <div v-if="progress.status === 'active'" class="progress-stat">
            <span class="stat-label">状态</span>
            <span class="stat-value status-active">
              <span class="status-dot"></span>
              采集中
            </span>
          </div>
        </div>

        <!-- 多平台进度追踪 - 需求 6.2: 为每个平台分别显示状态和进度，使用不同颜色区分平台 -->
        <div v-if="platformProgress.length > 1" class="multi-platform-progress">
          <div class="platform-progress-header">
            <h4>各平台进度</h4>
            <span class="platform-count"
              >{{ completedPlatforms }} /
              {{ platformProgress.length }} 完成</span
            >
          </div>
          <transition-group
            name="platform-list"
            tag="div"
            class="platform-list"
          >
            <div
              v-for="platform in platformProgress"
              :key="platform.name"
              class="platform-item"
              :class="{
                active: platform.status === 'active',
                completed: platform.status === 'success',
                failed: platform.status === 'exception',
              }"
              :style="getPlatformItemStyle(platform)"
            >
              <div class="platform-info">
                <div
                  class="platform-icon"
                  :style="{ background: platform.color }"
                >
                  <span>{{ platform.icon }}</span>
                </div>
                <div class="platform-details">
                  <span class="platform-name">{{ platform.label }}</span>
                  <span
                    class="platform-status"
                    :style="{
                      color:
                        platform.status === 'active'
                          ? platform.color
                          : undefined,
                    }"
                  >
                    <template v-if="platform.status === 'active'">
                      <el-icon class="is-loading"><Loading /></el-icon>
                      采集中 ({{ platform.collected || 0 }}/{{
                        Math.ceil(progress.total / platformProgress.length)
                      }})
                    </template>
                    <template v-else-if="platform.status === 'success'">
                      <el-icon><SuccessFilled /></el-icon>
                      已完成 ({{ platform.collected }})
                    </template>
                    <template v-else-if="platform.status === 'exception'">
                      <el-icon><CircleCloseFilled /></el-icon>
                      失败
                    </template>
                    <template v-else>
                      <el-icon><Clock /></el-icon>
                      等待中
                    </template>
                  </span>
                </div>
              </div>
              <div
                class="platform-progress-bar"
                :style="getPlatformProgressStyle(platform)"
              >
                <el-progress
                  :percentage="platform.percentage"
                  :status="getProgressStatus(platform.status)"
                  :show-text="false"
                  :stroke-width="8"
                  :color="platform.color"
                />
              </div>
            </div>
          </transition-group>
        </div>

        <!-- 混合模式下各采集方式进度 - 需求 6.2 -->
        <div v-if="hasMethodProgress" class="method-progress-section">
          <div class="method-progress-header">
            <h4>各采集方式进度</h4>
            <span class="method-count"
              >{{ completedMethods }} / {{ totalMethods }} 完成</span
            >
          </div>
          <div class="method-progress-list">
            <div
              v-for="method in methodProgressList"
              :key="method.type"
              class="method-progress-item"
              :class="{
                active: method.status === 'active',
                completed: method.status === 'success',
                failed: method.status === 'exception',
              }"
            >
              <div class="method-info">
                <div class="method-icon" :class="method.type">
                  <el-icon
                    ><component :is="getMethodIcon(method.type)"
                  /></el-icon>
                </div>
                <div class="method-details">
                  <span class="method-name">{{
                    getMethodLabel(method.type)
                  }}</span>
                  <span class="method-status">
                    <template v-if="method.status === 'active'">
                      <el-icon class="is-loading"><Loading /></el-icon>
                      采集中 ({{ method.platforms?.join(", ") || "" }})
                    </template>
                    <template v-else-if="method.status === 'success'">
                      <el-icon><SuccessFilled /></el-icon>
                      已完成 ({{ method.collected }} 条)
                    </template>
                    <template v-else-if="method.status === 'exception'">
                      <el-icon><CircleCloseFilled /></el-icon>
                      失败
                    </template>
                    <template v-else> 等待中 </template>
                  </span>
                </div>
              </div>
              <div class="method-progress-bar">
                <el-progress
                  :percentage="method.percentage || 0"
                  :status="getProgressStatus(method.status)"
                  :show-text="false"
                  :stroke-width="6"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- 错误信息和重试/备用方式切换 - 需求 6.3 -->
        <!-- 需求 6.4: 错误信息和重试/备用方式切换 -->
        <div
          v-if="progress.status === 'exception' && errorMessage"
          class="error-section"
        >
          <el-alert
            :title="errorMessage"
            type="error"
            :closable="false"
            show-icon
          >
            <template #default>
              <div class="error-details">
                <p v-if="failureReason" class="failure-reason">
                  <strong>失败原因：</strong>{{ failureReason }}
                </p>

                <!-- 需求 6.4: 显示各平台失败详情 -->
                <div
                  v-if="failedPlatformsList.length > 0"
                  class="failed-platforms-section"
                >
                  <div class="failed-platforms-header">
                    <el-icon><Warning /></el-icon>
                    <span>以下平台采集失败：</span>
                  </div>
                  <div class="failed-platforms-list">
                    <div
                      v-for="platform in failedPlatformsList"
                      :key="platform.name"
                      class="failed-platform-item"
                    >
                      <div
                        class="platform-icon-small"
                        :style="{ background: platform.color }"
                      >
                        <span>{{ platform.icon }}</span>
                      </div>
                      <span class="platform-name">{{ platform.label }}</span>
                      <el-button
                        type="primary"
                        size="small"
                        link
                        :loading="retryingPlatform === platform.name"
                        @click="handleRetryPlatform(platform.name)"
                      >
                        <el-icon><RefreshRight /></el-icon>
                        重试
                      </el-button>
                    </div>
                  </div>
                </div>

                <div class="error-actions">
                  <el-button
                    type="primary"
                    size="small"
                    :loading="retrying"
                    @click="handleRetry"
                  >
                    <el-icon><RefreshRight /></el-icon>
                    重试全部
                  </el-button>
                  <!-- 备用方式切换按钮 - 需求 6.3 -->
                  <el-button
                    v-if="hasFallbackMethod"
                    type="warning"
                    size="small"
                    :loading="switchingMethod"
                    @click="handleSwitchToFallback"
                  >
                    <el-icon><Switch /></el-icon>
                    切换到{{ getFallbackMethodLabel() }}
                  </el-button>
                  <el-button size="small" @click="handleCancel">
                    取消
                  </el-button>
                </div>
              </div>
            </template>
          </el-alert>
        </div>

        <!-- 需求 6.4: 部分平台失败时的警告提示（在成功状态下显示） -->
        <div
          v-if="progress.status === 'success' && failedPlatformsList.length > 0"
          class="partial-failure-section"
        >
          <el-alert
            title="部分平台采集失败"
            type="warning"
            :closable="false"
            show-icon
          >
            <template #default>
              <div class="partial-failure-details">
                <p class="partial-failure-message">
                  以下
                  {{ failedPlatformsList.length }}
                  个平台采集失败，您可以选择重试：
                </p>
                <div class="failed-platforms-list compact">
                  <div
                    v-for="platform in failedPlatformsList"
                    :key="platform.name"
                    class="failed-platform-item"
                  >
                    <div
                      class="platform-icon-small"
                      :style="{ background: platform.color }"
                    >
                      <span>{{ platform.icon }}</span>
                    </div>
                    <span class="platform-name">{{ platform.label }}</span>
                    <el-button
                      type="warning"
                      size="small"
                      link
                      :loading="retryingPlatform === platform.name"
                      @click="handleRetryPlatform(platform.name)"
                    >
                      <el-icon><RefreshRight /></el-icon>
                      重试
                    </el-button>
                  </div>
                </div>
                <div class="partial-failure-actions">
                  <el-button
                    type="warning"
                    size="small"
                    :loading="retrying"
                    @click="handleRetryFailed"
                  >
                    <el-icon><RefreshRight /></el-icon>
                    重试失败的平台
                  </el-button>
                </div>
              </div>
            </template>
          </el-alert>
        </div>

        <!-- 采集完成摘要 - 需求 6.3, 6.4: 采集统计摘要，包括总数、成功数、失败数、耗时 -->
        <div v-if="progress.status === 'success'" class="success-section">
          <el-alert
            :title="successMessage || '采集完成'"
            type="success"
            :closable="false"
            show-icon
          >
            <template #default>
              <div class="success-summary">
                <!-- 需求 6.3: 采集统计摘要 - 总数、成功数、失败数、耗时 -->
                <div class="collection-stats-summary">
                  <div class="stats-row">
                    <div class="stat-card total">
                      <div class="stat-icon">
                        <el-icon><Document /></el-icon>
                      </div>
                      <div class="stat-content">
                        <span class="stat-number">{{
                          collectionStats.total
                        }}</span>
                        <span class="stat-label">总采集数</span>
                      </div>
                    </div>
                    <div class="stat-card success">
                      <div class="stat-icon">
                        <el-icon><SuccessFilled /></el-icon>
                      </div>
                      <div class="stat-content">
                        <span class="stat-number">{{
                          collectionStats.success
                        }}</span>
                        <span class="stat-label">成功</span>
                      </div>
                    </div>
                    <div
                      v-if="collectionStats.failed > 0"
                      class="stat-card failed"
                    >
                      <div class="stat-icon">
                        <el-icon><CircleCloseFilled /></el-icon>
                      </div>
                      <div class="stat-content">
                        <span class="stat-number">{{
                          collectionStats.failed
                        }}</span>
                        <span class="stat-label">失败</span>
                      </div>
                    </div>
                    <div class="stat-card duration">
                      <div class="stat-icon">
                        <el-icon><Timer /></el-icon>
                      </div>
                      <div class="stat-content">
                        <span class="stat-number">{{
                          formatDuration(duration)
                        }}</span>
                        <span class="stat-label">耗时</span>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- 采集详情信息 -->
                <div class="summary-grid">
                  <div class="summary-item">
                    <span class="summary-label">采集方式</span>
                    <span class="summary-value">
                      <el-icon
                        ><component
                          :is="getMethodIcon(methodUsed?.primary || 'auto')"
                      /></el-icon>
                      {{ getMethodLabel(methodUsed?.primary || "auto") }}
                    </span>
                  </div>
                  <div class="summary-item">
                    <span class="summary-label">采集数量</span>
                    <span class="summary-value">{{ progress.current }} 条</span>
                  </div>
                  <div
                    v-if="actualCost !== null && actualCost !== undefined"
                    class="summary-item"
                  >
                    <span class="summary-label">实际成本</span>
                    <span
                      class="summary-value"
                      :class="{ free: actualCost === 0 }"
                    >
                      {{
                        actualCost === 0 ? "免费" : `¥${actualCost.toFixed(2)}`
                      }}
                    </span>
                  </div>
                  <div class="summary-item">
                    <span class="summary-label">完成时间</span>
                    <span class="summary-value">{{
                      formatTime(completedAt)
                    }}</span>
                  </div>
                </div>
                <!-- 各平台使用的采集方式明细 -->
                <div
                  v-if="
                    methodUsed?.perPlatform &&
                    Object.keys(methodUsed.perPlatform).length > 0
                  "
                  class="platform-method-details"
                >
                  <div class="details-header">各平台采集方式</div>
                  <div class="platform-method-list">
                    <el-tag
                      v-for="(method, platform) in methodUsed.perPlatform"
                      :key="platform"
                      size="small"
                      :type="getMethodTagType(method)"
                      class="platform-method-tag"
                    >
                      {{ getPlatformLabel(platform) }}:
                      {{ getMethodLabel(method) }}
                    </el-tag>
                  </div>
                </div>
                <!-- 方式切换提示 -->
                <div v-if="methodUsed?.fallbackUsed" class="fallback-notice">
                  <el-icon><Warning /></el-icon>
                  <span
                    >采集过程中发生了方式切换，部分数据使用了备用采集方式</span
                  >
                </div>
              </div>
            </template>
          </el-alert>

          <!-- 关键词搜索无结果提示 - 需求 1.4, 9.1 -->
          <el-alert
            v-if="showNoResultsPrompt"
            title="未找到与关键词相关的内容"
            type="warning"
            :closable="false"
            show-icon
            class="no-results-alert"
          >
            <template #default>
              <div class="no-results-content">
                <p class="no-results-message">{{ noResultsMessage }}</p>
                <div class="no-results-suggestions">
                  <p class="suggestions-title">建议调整采集参数：</p>
                  <ul class="suggestions-list">
                    <li>尝试使用更通用的关键词</li>
                    <li>减少关键词数量，使用单个核心词</li>
                    <li>检查关键词是否有拼写错误</li>
                    <li>尝试使用相关的同义词或近义词</li>
                    <li>选择更多平台进行采集</li>
                  </ul>
                </div>
                <!-- 需求 6.5: 空结果操作按钮 -->
                <div class="no-results-actions">
                  <el-button
                    type="primary"
                    size="small"
                    :loading="retrying"
                    @click="handleRetry"
                  >
                    <el-icon><RefreshRight /></el-icon>
                    重新采集
                  </el-button>
                  <el-button
                    type="warning"
                    size="small"
                    @click="handleViewTrending"
                  >
                    <el-icon><TrendCharts /></el-icon>
                    查看热门话题
                  </el-button>
                </div>
              </div>
            </template>
          </el-alert>

          <!-- 需求 6.5: 采集结果为空时的友好提示（非关键词搜索） -->
          <el-alert
            v-if="showEmptyResultsPrompt"
            title="暂无采集结果"
            type="info"
            :closable="false"
            show-icon
            class="empty-results-alert"
          >
            <template #default>
              <div class="empty-results-content">
                <p class="empty-results-message">
                  当前平台暂时没有可采集的内容，这可能是由于：
                </p>
                <ul class="empty-results-reasons">
                  <li>平台数据更新延迟</li>
                  <li>网络连接不稳定</li>
                  <li>平台接口限制</li>
                </ul>
                <div class="empty-results-actions">
                  <el-button
                    type="primary"
                    size="small"
                    :loading="retrying"
                    @click="handleRetry"
                  >
                    <el-icon><RefreshRight /></el-icon>
                    重新采集
                  </el-button>
                  <el-button size="small" @click="handleChangePlatform">
                    <el-icon><Switch /></el-icon>
                    更换平台
                  </el-button>
                </div>
              </div>
            </template>
          </el-alert>

          <!-- 使用降级数据警告 - 需求 2.3, 9.2 -->
          <el-alert
            v-if="showFallbackWarning"
            title="当前显示的是热门话题，非关键词搜索结果"
            type="warning"
            :closable="false"
            show-icon
            class="fallback-warning-alert"
          >
            <template #default>
              <div class="fallback-warning-content">
                <p class="fallback-reason">
                  <strong>原因：</strong>{{ fallbackReasonText }}
                </p>
                <p class="fallback-explanation">
                  由于关键词搜索未能获取到相关内容，系统自动切换为热门话题模式。
                  如需获取关键词相关内容，请尝试修改关键词后重新采集。
                </p>
              </div>
            </template>
          </el-alert>
        </div>
      </div>
    </el-card>
  </transition>
</template>

<script setup>
/**
 * CollectionProgress - 数据采集进度显示组件
 *
 * 增强功能:
 * - 实时进度更新
 * - 平滑动画效果
 * - 显示当前平台和状态
 * - 显示采集方式信息 (需求 6.1)
 * - 混合模式下分别显示各方式进度 (需求 6.2)
 * - 采集失败处理和备用方式切换提示 (需求 6.3)
 * - 采集完成摘要显示 (需求 6.4)
 * - 成功完成消息(包含数量和时长)
 * - 错误详情展示和重试选项
 *
 * @component
 * @example
 * <CollectionProgress
 *   :visible="collecting"
 *   :progress="progressData"
 *   :platform-label="currentPlatform"
 *   :duration="collectionDuration"
 *   :error-message="errorMsg"
 *   :success-message="successMsg"
 *   :method-used="methodUsedData"
 *   :actual-cost="cost"
 *   :failure-reason="failureReason"
 *   :fallback-method="fallbackMethod"
 *   :method-progress="methodProgressData"
 *   @retry="handleRetry"
 *   @cancel="handleCancel"
 *   @switch-method="handleSwitchMethod"
 * />
 */

import { ref, computed, watch } from "vue";
import {
  Loading,
  SuccessFilled,
  CircleCloseFilled,
  Timer,
  RefreshRight,
  Switch,
  Warning,
  Connection,
  Monitor,
  MagicStick,
  Operation,
  Clock,
  Document,
  TrendCharts,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 是否显示进度卡片 */
  visible: {
    type: Boolean,
    default: false,
  },
  /** 进度数据对象 */
  progress: {
    type: Object,
    required: true,
    validator: (value) => {
      return (
        typeof value.percentage === "number" &&
        typeof value.current === "number" &&
        typeof value.total === "number"
      );
    },
  },
  /** 当前平台标签 */
  platformLabel: {
    type: String,
    default: "未知平台",
  },
  /** 采集持续时间(毫秒) */
  duration: {
    type: Number,
    default: 0,
  },
  /** 错误消息 */
  errorMessage: {
    type: String,
    default: "",
  },
  /** 成功消息 */
  successMessage: {
    type: String,
    default: "",
  },
  /** 完成时间 */
  completedAt: {
    type: Date,
    default: null,
  },
  /** 多平台进度数据 */
  platformProgress: {
    type: Array,
    default: () => [],
  },
  /**
   * 使用的采集方式信息 - 需求 6.1, 6.4
   * @type {{ primary: string, fallbackUsed: boolean, perPlatform: Object }}
   */
  methodUsed: {
    type: Object,
    default: null,
  },
  /** 实际产生的成本 - 需求 6.4 */
  actualCost: {
    type: Number,
    default: null,
  },
  /** 失败原因 - 需求 6.3 */
  failureReason: {
    type: String,
    default: "",
  },
  /** 可用的备用采集方式 - 需求 6.3 */
  fallbackMethod: {
    type: String,
    default: null,
  },
  /**
   * 各采集方式的进度数据 - 需求 6.2
   * @type {Array<{ type: string, status: string, percentage: number, collected: number, platforms: string[] }>}
   */
  methodProgress: {
    type: Array,
    default: () => [],
  },
  /**
   * 搜索结果元数据 - 需求 1.4, 9.1, 9.2
   * @type {{ searchKeywords: string[], isKeywordSearch: boolean, noResultsMessage: string, resultCount: number, hasResults: boolean }}
   */
  searchResultMetadata: {
    type: Object,
    default: () => ({
      searchKeywords: [],
      isKeywordSearch: false,
      noResultsMessage: "",
      resultCount: 0,
      hasResults: true,
    }),
  },
});

/**
 * Emits定义
 */
const emit = defineEmits([
  "retry",
  "cancel",
  "switch-method",
  "retry-platform",
  "retry-failed",
  "view-trending",
  "change-platform",
]);

/**
 * 状态
 */
const animatedPercentage = ref(0);
const animatedCurrent = ref(0); // 需求 6.1: 动画化的当前采集数量
const retrying = ref(false);
const switchingMethod = ref(false);
const retryingPlatform = ref(null); // 需求 6.4: 正在重试的单个平台

/**
 * 计算属性 - 已完成平台数
 */
const completedPlatforms = computed(() => {
  return props.platformProgress.filter((p) => p.status === "success").length;
});

/**
 * 需求 6.3: 计算属性 - 采集统计摘要
 * 包括总数、成功数、失败数
 */
const collectionStats = computed(() => {
  const total = props.progress.current || 0;
  const failedPlatforms = props.platformProgress.filter(
    (p) => p.status === "exception",
  ).length;
  const successPlatforms = props.platformProgress.filter(
    (p) => p.status === "success",
  ).length;

  // 计算失败的采集数量（基于失败平台的比例估算）
  const totalPlatforms = props.platformProgress.length || 1;
  const failedRatio = failedPlatforms / totalPlatforms;
  const estimatedFailed = Math.round(props.progress.total * failedRatio);

  return {
    total: total,
    success: total, // 成功采集的数量就是当前采集到的数量
    failed: estimatedFailed,
    platforms: {
      total: totalPlatforms,
      success: successPlatforms,
      failed: failedPlatforms,
    },
  };
});

/**
 * 计算属性 - 状态标题
 */
const statusTitle = computed(() => {
  switch (props.progress.status) {
    case "active":
      return "采集进度";
    case "success":
      return "采集完成";
    case "exception":
      return "采集失败";
    default:
      return "采集进度";
  }
});

/**
 * 计算属性 - 状态副标题（增强版，包含采集方式信息）
 */
const statusSubtitle = computed(() => {
  const methodLabel = props.methodUsed?.primary
    ? getMethodLabel(props.methodUsed.primary)
    : "";
  const methodSuffix = methodLabel ? ` (${methodLabel})` : "";

  switch (props.progress.status) {
    case "active":
      return `正在从 ${props.platformLabel} 采集数据${methodSuffix}`;
    case "success":
      return `成功从 ${props.platformLabel} 采集 ${props.progress.current} 条数据${methodSuffix}`;
    case "exception":
      return `从 ${props.platformLabel} 采集数据时出错${methodSuffix}`;
    default:
      return `正在从 ${props.platformLabel} 采集数据${methodSuffix}`;
  }
});

/**
 * 计算属性 - 是否有采集方式进度数据（混合模式）- 需求 6.2
 */
const hasMethodProgress = computed(() => {
  return props.methodProgress && props.methodProgress.length > 1;
});

/**
 * 计算属性 - 采集方式进度列表
 */
const methodProgressList = computed(() => {
  return props.methodProgress || [];
});

/**
 * 计算属性 - 已完成的采集方式数量
 */
const completedMethods = computed(() => {
  return methodProgressList.value.filter((m) => m.status === "success").length;
});

/**
 * 计算属性 - 总采集方式数量
 */
const totalMethods = computed(() => {
  return methodProgressList.value.length;
});

/**
 * 计算属性 - 是否有可用的备用方式 - 需求 6.3
 */
const hasFallbackMethod = computed(() => {
  return !!props.fallbackMethod;
});

/**
 * 需求 6.4: 计算属性 - 失败的平台列表
 */
const failedPlatformsList = computed(() => {
  return props.platformProgress.filter((p) => p.status === "exception");
});

/**
 * 计算属性 - 是否显示无结果提示 - 需求 1.4, 9.1
 * 当关键词搜索完成但没有结果时显示
 */
const showNoResultsPrompt = computed(() => {
  const metadata = props.searchResultMetadata;
  return (
    props.progress.status === "success" &&
    metadata?.isKeywordSearch &&
    !metadata?.hasResults &&
    props.progress.current === 0
  );
});

/**
 * 需求 6.5: 计算属性 - 是否显示空结果提示（非关键词搜索）
 * 当采集完成但没有结果且不是关键词搜索时显示
 */
const showEmptyResultsPrompt = computed(() => {
  const metadata = props.searchResultMetadata;
  return (
    props.progress.status === "success" &&
    !metadata?.isKeywordSearch &&
    props.progress.current === 0
  );
});

/**
 * 计算属性 - 无结果提示消息 - 需求 1.4, 9.1
 */
const noResultsMessage = computed(() => {
  const metadata = props.searchResultMetadata;
  if (metadata?.noResultsMessage) {
    return metadata.noResultsMessage;
  }
  const keywords = metadata?.searchKeywords || [];
  if (keywords.length > 0) {
    return `未找到与关键词"${keywords.join("、")}"相关的内容，请尝试其他关键词或调整搜索条件`;
  }
  return "未找到相关内容，请尝试其他关键词";
});

/**
 * 计算属性 - 是否显示降级数据警告 - 需求 2.3, 9.2
 * 当使用了降级数据且有关键词搜索时显示
 */
const showFallbackWarning = computed(() => {
  const metadata = props.searchResultMetadata;
  return (
    props.progress.status === "success" &&
    props.methodUsed?.fallbackUsed &&
    metadata?.isKeywordSearch &&
    props.progress.current > 0
  );
});

/**
 * 计算属性 - 降级原因文本 - 需求 2.3, 9.2
 */
const fallbackReasonText = computed(() => {
  if (props.failureReason) {
    return props.failureReason;
  }
  return "关键词搜索服务暂时不可用，已自动切换为热门话题模式";
});

/**
 * 计算属性 - 显示的百分比
 * 当状态为success时，强制显示100%
 */
const displayPercentage = computed(() => {
  if (props.progress.status === "success") {
    return 100;
  }
  return animatedPercentage.value;
});

/**
 * 监听进度变化，实现平滑动画
 * 当状态为success时，立即显示100%
 */
watch(
  () => [props.progress.percentage, props.progress.status],
  ([newVal, status]) => {
    // 如果状态是成功，立即设置为100%
    if (status === "success") {
      animatedPercentage.value = 100;
      return;
    }

    // 使用requestAnimationFrame实现平滑过渡
    const animate = () => {
      const diff = newVal - animatedPercentage.value;
      if (Math.abs(diff) < 0.5) {
        animatedPercentage.value = newVal;
        return;
      }
      animatedPercentage.value += diff * 0.15;
      requestAnimationFrame(animate);
    };
    animate();
  },
  { immediate: true },
);

/**
 * 需求 6.1: 监听当前采集数量变化，实现平滑动画
 * 实时更新已采集数量显示
 */
watch(
  () => [props.progress.current, props.progress.status],
  ([newVal, status]) => {
    // 如果状态是成功，立即设置为最终值
    if (status === "success") {
      animatedCurrent.value = newVal;
      return;
    }

    // 使用requestAnimationFrame实现平滑过渡
    const animateCount = () => {
      const diff = newVal - animatedCurrent.value;
      if (Math.abs(diff) < 0.5) {
        animatedCurrent.value = newVal;
        return;
      }
      // 使用较快的动画速度，让数字更新更及时
      animatedCurrent.value += diff * 0.25;
      requestAnimationFrame(animateCount);
    };
    animateCount();
  },
  { immediate: true },
);

/**
 * 获取 el-progress 组件的有效 status 值
 * Element Plus el-progress 只接受: 'success' | 'exception' | 'warning' | undefined
 * @param {string} status - 内部状态值
 * @returns {string|undefined} el-progress 有效的 status 值
 */
const getProgressStatus = (status) => {
  // el-progress 只接受 'success', 'exception', 'warning' 或 undefined
  const validStatuses = ["success", "exception", "warning"];
  if (validStatuses.includes(status)) {
    return status;
  }
  // 'active' 或其他状态返回 undefined，使用默认样式
  return undefined;
};

/**
 * 格式化百分比显示
 * @param {number} percentage - 百分比值
 * @returns {string} 格式化后的百分比文本
 */
const formatPercentage = (percentage) => {
  return `${percentage.toFixed(1)}%`;
};

/**
 * 需求 6.1: 格式化进度条文本，显示百分比和已采集数量
 * @param {number} percentage - 百分比值
 * @returns {string} 格式化后的进度文本
 */
const formatProgressText = (percentage) => {
  const current = Math.round(animatedCurrent.value);
  const total = props.progress.total;
  return `${percentage.toFixed(0)}% (${current}/${total})`;
};

/**
 * 格式化持续时间
 * @param {number} ms - 毫秒数
 * @returns {string} 格式化后的时间文本
 */
const formatDuration = (ms) => {
  if (!ms) return "0秒";

  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);

  if (hours > 0) {
    return `${hours}小时${minutes % 60}分钟`;
  } else if (minutes > 0) {
    return `${minutes}分钟${seconds % 60}秒`;
  } else {
    return `${seconds}秒`;
  }
};

/**
 * 格式化时间
 * @param {Date} date - 日期对象
 * @returns {string} 格式化后的时间文本
 */
const formatTime = (date) => {
  if (!date) return "";

  const d = new Date(date);
  const hours = String(d.getHours()).padStart(2, "0");
  const minutes = String(d.getMinutes()).padStart(2, "0");
  const seconds = String(d.getSeconds()).padStart(2, "0");

  return `${hours}:${minutes}:${seconds}`;
};

/**
 * 处理重试
 */
const handleRetry = () => {
  retrying.value = true;
  emit("retry");
  setTimeout(() => {
    retrying.value = false;
  }, 1000);
};

/**
 * 处理取消
 */
const handleCancel = () => {
  emit("cancel");
};

/**
 * 需求 6.4: 处理重试单个平台
 * @param {string} platformName - 平台名称
 */
const handleRetryPlatform = (platformName) => {
  retryingPlatform.value = platformName;
  emit("retry-platform", platformName);
  setTimeout(() => {
    retryingPlatform.value = null;
  }, 1000);
};

/**
 * 需求 6.4: 处理重试所有失败的平台
 */
const handleRetryFailed = () => {
  retrying.value = true;
  const failedPlatforms = failedPlatformsList.value.map((p) => p.name);
  emit("retry-failed", failedPlatforms);
  setTimeout(() => {
    retrying.value = false;
  }, 1000);
};

/**
 * 需求 6.5: 处理查看热门话题
 */
const handleViewTrending = () => {
  emit("view-trending");
};

/**
 * 需求 6.5: 处理更换平台
 */
const handleChangePlatform = () => {
  emit("change-platform");
};

/**
 * 处理切换到备用方式 - 需求 6.3
 */
const handleSwitchToFallback = () => {
  if (!props.fallbackMethod) return;

  switchingMethod.value = true;
  emit("switch-method", props.fallbackMethod);
  setTimeout(() => {
    switchingMethod.value = false;
  }, 1000);
};

/**
 * 获取备用方式标签 - 需求 6.3
 * @returns {string}
 */
const getFallbackMethodLabel = () => {
  return getMethodLabel(props.fallbackMethod);
};

/**
 * 获取采集方式标签
 * @param {string} method - 采集方式类型
 * @returns {string}
 */
const getMethodLabel = (method) => {
  const labelMap = {
    api: "API采集",
    crawler: "爬虫采集",
    ai: "AI智能采集",
    auto: "自动选择",
    juhe: "聚合数据",
    jina_reader: "Jina Reader",
  };
  return labelMap[method] || method || "未知方式";
};

/**
 * 获取采集方式图标
 * @param {string} method - 采集方式类型
 * @returns {Component}
 */
const getMethodIcon = (method) => {
  const iconMap = {
    api: Connection,
    crawler: Monitor,
    ai: MagicStick,
    auto: Operation,
    juhe: Connection,
    jina_reader: MagicStick,
  };
  return iconMap[method] || Operation;
};

/**
 * 获取采集方式标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 * @param {string} method - 采集方式类型
 * @returns {string}
 */
const getMethodTagType = (method) => {
  const typeMap = {
    api: "info",
    crawler: "success",
    ai: "warning",
    auto: "info",
    juhe: "info",
    jina_reader: "warning",
  };
  return typeMap[method] || "info";
};

/**
 * 获取平台标签
 * @param {string} platform - 平台值
 * @returns {string}
 */
const getPlatformLabel = (platform) => {
  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    toutiao: "今日头条",
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B站",
    kuaishou: "快手",
  };
  return labelMap[platform] || platform || "未知平台";
};

/**
 * 需求 6.2: 获取平台项目的动态样式
 * 使用平台特定颜色作为边框和背景色
 * @param {Object} platform - 平台进度对象
 * @returns {Object} CSS样式对象
 */
const getPlatformItemStyle = (platform) => {
  if (!platform.color) return {};

  const baseStyle = {};

  if (platform.status === "active") {
    // 活动状态：使用平台颜色作为边框和淡色背景
    baseStyle.borderColor = platform.color;
    baseStyle.backgroundColor = `${platform.color}10`; // 10% 透明度
    baseStyle.boxShadow = `0 2px 12px ${platform.color}30`; // 30% 透明度阴影
  } else if (platform.status === "success") {
    // 成功状态：保持绿色但添加平台颜色点缀
    baseStyle.borderLeftColor = platform.color;
    baseStyle.borderLeftWidth = "4px";
  }

  return baseStyle;
};

/**
 * 需求 6.2: 获取平台进度条的动态样式
 * @param {Object} platform - 平台进度对象
 * @returns {Object} CSS样式对象
 */
const getPlatformProgressStyle = (platform) => {
  if (!platform.color) return {};

  return {
    "--platform-progress-color": platform.color,
  };
};
</script>

<style scoped>
/* 进度卡片过渡动画 */
.progress-fade-enter-active,
.progress-fade-leave-active {
  transition: all 0.3s ease;
}

.progress-fade-enter-from {
  opacity: 0;
  transform: translateY(-20px);
}

.progress-fade-leave-to {
  opacity: 0;
  transform: translateY(20px);
}

.collection-progress {
  margin-bottom: 0;
}

/* 卡片头部样式优化 */
.card-header-enhanced {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.header-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.4;
}

.header-subtitle {
  margin: 0;
  font-size: 13px;
  color: #64748b;
  line-height: 1.4;
}

/* 头部图标动画 */
.header-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  flex-shrink: 0;
  transition: all 0.3s ease;
}

.header-icon.animated {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  animation: pulse-glow 2s ease-in-out infinite;
}

.header-icon.success {
  background: linear-gradient(135deg, #10b981 0%, #34d399 100%);
}

.header-icon.error {
  background: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
}

.header-icon :deep(.el-icon) {
  color: white;
  font-size: 18px;
}

@keyframes pulse-glow {
  0%,
  100% {
    box-shadow: 0 0 0 0 rgba(102, 126, 234, 0.4);
  }
  50% {
    box-shadow: 0 0 0 8px rgba(102, 126, 234, 0);
  }
}

/* 头部右侧 */
.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.header-right .el-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 深色主题 - 头部 */
.dark .header-title {
  color: #f1f5f9;
}

.dark .header-subtitle {
  color: #94a3b8;
}

/* 进度内容 */
.progress-content-enhanced {
  padding: 20px 0;
}

/* 需求 6.1: 实时采集进度显示 - 已采集数量/目标数量 */
.realtime-progress-display {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
  padding: 16px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.3);
  animation: progress-pulse 2s ease-in-out infinite;
}

@keyframes progress-pulse {
  0%,
  100% {
    box-shadow: 0 4px 16px rgba(102, 126, 234, 0.3);
  }
  50% {
    box-shadow: 0 4px 24px rgba(102, 126, 234, 0.5);
  }
}

.progress-counter {
  display: flex;
  align-items: baseline;
  gap: 4px;
  font-family: "SF Mono", "Monaco", "Inconsolata", "Fira Code", monospace;
}

.counter-current {
  font-size: 42px;
  font-weight: 800;
  color: #ffffff;
  text-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
  animation: counter-update 0.3s ease-out;
}

@keyframes counter-update {
  0% {
    transform: scale(1.1);
  }
  100% {
    transform: scale(1);
  }
}

.counter-separator {
  font-size: 28px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.7);
  margin: 0 4px;
}

.counter-total {
  font-size: 28px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.85);
}

.progress-label {
  margin-top: 8px;
  font-size: 13px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.9);
  letter-spacing: 0.5px;
}

/* 深色主题 - 实时进度显示 */
.dark .realtime-progress-display {
  background: linear-gradient(135deg, #4c51bf 0%, #553c9a 100%);
  box-shadow: 0 4px 16px rgba(76, 81, 191, 0.4);
}

@keyframes dark-progress-pulse {
  0%,
  100% {
    box-shadow: 0 4px 16px rgba(76, 81, 191, 0.4);
  }
  50% {
    box-shadow: 0 4px 24px rgba(76, 81, 191, 0.6);
  }
}

.dark .realtime-progress-display {
  animation: dark-progress-pulse 2s ease-in-out infinite;
}

/* 进度计数值样式 - 需求 6.1 */
.progress-count-value {
  display: flex;
  align-items: baseline;
  gap: 2px;
  font-family: "SF Mono", "Monaco", "Inconsolata", "Fira Code", monospace;
}

.count-animated {
  font-weight: 800;
  color: #667eea;
  transition: all 0.2s ease;
}

.count-separator {
  color: #94a3b8;
  margin: 0 2px;
}

.count-total {
  color: #64748b;
}

.dark .count-animated {
  color: #818cf8;
}

.dark .count-separator {
  color: #64748b;
}

.dark .count-total {
  color: #94a3b8;
}

/* 主进度条 */
.main-progress {
  margin-bottom: 24px;
}

.main-progress :deep(.el-progress__text) {
  font-size: 14px;
  font-weight: 600;
  min-width: 100px;
}

/* 进度信息 - 浅色主题优化（高对比度，强制覆盖） */
.progress-info-enhanced {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-top: 16px;
  padding: 16px;
  background: linear-gradient(135deg, #ddd6fe 0%, #c7d2fe 100%) !important;
  border: 2px solid #8b5cf6 !important;
  border-radius: 10px;
  transition: all 0.3s ease;
}

.progress-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 14px 10px;
  background: #ffffff !important;
  border: 2px solid #a78bfa !important;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(139, 92, 246, 0.2);
  transition: all 0.2s ease;
}

.progress-stat:hover {
  border-color: #7c3aed !important;
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.3);
  transform: translateY(-1px);
}

/* 浅色主题 - 统计标签和数值（高对比度，强制覆盖所有继承样式） */
.progress-info-enhanced .progress-stat .stat-label {
  font-size: 13px !important;
  color: #4c1d95 !important;
  font-weight: 700 !important;
  text-align: center;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  text-shadow: 0 0 1px rgba(0, 0, 0, 0.1);
  -webkit-text-stroke: 0;
}

.progress-info-enhanced .progress-stat .stat-value {
  font-size: 17px !important;
  font-weight: 800 !important;
  color: #1e1b4b !important;
  text-align: center;
  transition: all 0.3s ease;
  text-shadow: 0 0 1px rgba(0, 0, 0, 0.1);
  -webkit-text-stroke: 0;
}

/* 进度条成功状态样式 */
.progress-success :deep(.el-progress-bar__inner) {
  background-color: #10b981 !important;
}

.progress-success :deep(.el-progress__text) {
  color: #10b981 !important;
  font-weight: 700;
}

/* 状态指示 */
.status-active {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--el-color-primary);
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--el-color-primary);
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.5;
    transform: scale(1.2);
  }
}

/* 错误区域 */
.error-section {
  margin-top: 20px;
  animation: shake 0.5s ease;
}

@keyframes shake {
  0%,
  100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-10px);
  }
  75% {
    transform: translateX(10px);
  }
}

.error-actions {
  display: flex;
  gap: 12px;
  margin-top: 12px;
}

/* 成功区域 */
.success-section {
  margin-top: 20px;
  animation: slideIn 0.5s ease;
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.success-details {
  margin-top: 8px;
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

/* 采集方式标签样式 */
.method-tag {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-right: 8px;
}

.method-value {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--el-color-primary);
}

/* 采集方式进度区域 - 需求 6.2 */
.method-progress-section {
  margin-top: 24px;
  padding: 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  transition: all 0.3s ease;
}

.method-progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.method-progress-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.method-count {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  font-weight: 500;
}

.method-progress-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.method-progress-item {
  padding: 12px;
  background: white;
  border-radius: 8px;
  border: 2px solid transparent;
  transition: all 0.3s ease;
}

.method-progress-item.active {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.method-progress-item.completed {
  border-color: var(--el-color-success);
  background: var(--el-color-success-light-9);
}

.method-progress-item.failed {
  border-color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}

.method-info {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.method-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: white;
  flex-shrink: 0;
  transition: all 0.3s ease;
}

.method-icon.api {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.method-icon.crawler {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
}

.method-icon.ai {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.method-icon.auto {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.method-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.method-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.method-status {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.method-progress-bar {
  margin-top: 4px;
}

/* 错误详情样式 - 需求 6.3 */
.error-details {
  margin-top: 8px;
}

.failure-reason {
  margin-bottom: 12px;
  padding: 8px 12px;
  background: var(--el-color-danger-light-9);
  border-radius: 4px;
  font-size: 13px;
  color: var(--el-color-danger);
}

/* 成功摘要样式 - 需求 6.4 */
.success-summary {
  margin-top: 12px;
}

/* 需求 6.3: 采集统计摘要样式 */
.collection-stats-summary {
  margin-bottom: 20px;
}

.stats-row {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: white;
  border-radius: 12px;
  border: 2px solid transparent;
  flex: 1;
  min-width: 140px;
  transition: all 0.3s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.stat-card.total {
  border-color: #667eea;
  background: linear-gradient(135deg, #667eea10 0%, #764ba210 100%);
}

.stat-card.total .stat-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-card.success {
  border-color: #10b981;
  background: linear-gradient(135deg, #10b98110 0%, #34d39910 100%);
}

.stat-card.success .stat-icon {
  background: linear-gradient(135deg, #10b981 0%, #34d399 100%);
}

.stat-card.failed {
  border-color: #ef4444;
  background: linear-gradient(135deg, #ef444410 0%, #f8717110 100%);
}

.stat-card.failed .stat-icon {
  background: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
}

.stat-card.duration {
  border-color: #f59e0b;
  background: linear-gradient(135deg, #f59e0b10 0%, #fbbf2410 100%);
}

.stat-card.duration .stat-icon {
  background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-icon .el-icon {
  font-size: 20px;
  color: white;
}

.stat-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-number {
  font-size: 24px;
  font-weight: 700;
  color: #1e293b;
  line-height: 1;
}

.stat-card .stat-label {
  font-size: 13px;
  color: #64748b;
  font-weight: 500;
}

/* 深色主题 - 统计卡片 */
.dark .stat-card {
  background: #1e293b;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.dark .stat-card.total {
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
}

.dark .stat-card.success {
  background: linear-gradient(135deg, #10b98115 0%, #34d39915 100%);
}

.dark .stat-card.failed {
  background: linear-gradient(135deg, #ef444415 0%, #f8717115 100%);
}

.dark .stat-card.duration {
  background: linear-gradient(135deg, #f59e0b15 0%, #fbbf2415 100%);
}

.dark .stat-number {
  color: #f1f5f9;
}

.dark .stat-card .stat-label {
  color: #94a3b8;
}

@media (max-width: 768px) {
  .stats-row {
    flex-direction: column;
  }

  .stat-card {
    min-width: 100%;
  }
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 16px;
  padding: 16px;
  background: rgba(103, 194, 58, 0.05);
  border-radius: 8px;
}

@media (max-width: 768px) {
  .summary-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.summary-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px;
  text-align: center;
}

.summary-label {
  font-size: 12px;
  color: #475569;
  font-weight: 600;
  letter-spacing: 0.3px;
}

.summary-value {
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.summary-value.free {
  color: var(--el-color-success);
}

/* 深色主题 - 成功摘要 */
.dark .summary-grid {
  background: rgba(103, 194, 58, 0.1);
  border: 1px solid rgba(103, 194, 58, 0.2);
}

.dark .summary-label {
  color: #cbd5e1;
}

.dark .summary-value {
  color: #ffffff;
}

.platform-method-details {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-light);
}

.details-header {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.platform-method-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.platform-method-tag {
  font-size: 12px;
}

.fallback-notice {
  margin-top: 12px;
  padding: 8px 12px;
  background: var(--el-color-warning-light-9);
  border-radius: 4px;
  font-size: 13px;
  color: var(--el-color-warning-dark-2);
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 深色主题适配 */
.dark .progress-info-enhanced {
  background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%) !important;
  border-color: #6366f1 !important;
}

.dark .progress-info-enhanced .progress-stat {
  background: #1e293b !important;
  border-color: #6366f1 !important;
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.2);
}

.dark .progress-info-enhanced .progress-stat:hover {
  background: #334155 !important;
  border-color: #818cf8 !important;
  box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
}

/* 深色主题 - 统计标签和数值 */
.dark .progress-info-enhanced .progress-stat .stat-label {
  color: #c4b5fd !important;
  text-shadow: none;
}

.dark .progress-info-enhanced .progress-stat .stat-value {
  color: #ffffff !important;
  text-shadow: none;
}

.dark .header-icon.animated {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.dark .header-icon.success {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
}

.dark .header-icon.error {
  background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
}

.dark .method-progress-section {
  background: var(--el-fill-color-darker);
}

.dark .method-progress-item {
  background: var(--el-bg-color);
}

.dark .method-progress-item.active {
  background: rgba(102, 126, 234, 0.1);
}

.dark .method-progress-item.completed {
  background: rgba(103, 194, 58, 0.1);
}

.dark .method-progress-item.failed {
  background: rgba(245, 108, 108, 0.1);
}

.dark .failure-reason {
  background: rgba(245, 108, 108, 0.1);
}

/* 需求 6.4: 失败平台列表样式 */
.failed-platforms-section {
  margin: 16px 0;
  padding: 12px;
  background: rgba(245, 108, 108, 0.05);
  border-radius: 8px;
  border: 1px solid rgba(245, 108, 108, 0.2);
}

.failed-platforms-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-color-danger);
}

.failed-platforms-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.failed-platforms-list.compact {
  flex-direction: row;
  flex-wrap: wrap;
  gap: 12px;
}

.failed-platform-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: white;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-light);
  transition: all 0.2s ease;
}

.failed-platform-item:hover {
  border-color: var(--el-color-danger-light-3);
  box-shadow: 0 2px 8px rgba(245, 108, 108, 0.15);
}

.platform-icon-small {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: white;
  flex-shrink: 0;
}

.failed-platform-item .platform-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  flex: 1;
}

/* 部分失败提示样式 */
.partial-failure-section {
  margin-top: 16px;
}

.partial-failure-details {
  margin-top: 8px;
}

.partial-failure-message {
  margin-bottom: 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.partial-failure-actions {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* 深色主题 - 失败平台列表 */
.dark .failed-platforms-section {
  background: rgba(245, 108, 108, 0.1);
  border-color: rgba(245, 108, 108, 0.3);
}

.dark .failed-platform-item {
  background: var(--el-bg-color);
  border-color: var(--el-border-color);
}

.dark .failed-platform-item:hover {
  border-color: var(--el-color-danger-light-5);
  background: rgba(245, 108, 108, 0.05);
}

.dark .fallback-notice {
  background: rgba(230, 162, 60, 0.1);
}

/* 多平台进度追踪 */
.multi-platform-progress {
  margin-top: 24px;
  padding: 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  transition: all 0.3s ease;
}

.platform-progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.platform-progress-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.platform-count {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  font-weight: 500;
}

.platform-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 平台列表过渡动画 */
.platform-list-enter-active,
.platform-list-leave-active {
  transition: all 0.3s ease;
}

.platform-list-enter-from {
  opacity: 0;
  transform: translateX(-20px);
}

.platform-list-leave-to {
  opacity: 0;
  transform: translateX(20px);
}

.platform-list-move {
  transition: transform 0.3s ease;
}

.platform-item {
  padding: 12px;
  background: white;
  border-radius: 8px;
  border: 2px solid transparent;
  transition: all 0.3s ease;
}

.platform-item.active {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
}

.platform-item.completed {
  border-color: var(--el-color-success);
  background: var(--el-color-success-light-9);
}

.platform-item.failed {
  border-color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}

.platform-info {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.platform-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: white;
  flex-shrink: 0;
  transition: all 0.3s ease;
}

.platform-item.active .platform-icon {
  animation: bounce 1s ease-in-out infinite;
}

@keyframes bounce {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-4px);
  }
}

.platform-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.platform-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.platform-status {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.platform-status .el-icon {
  font-size: 14px;
}

.platform-progress-bar {
  margin-top: 4px;
}

.platform-progress-bar :deep(.el-progress-bar__outer) {
  background-color: var(--el-fill-color);
}

/* 需求 6.2: 平台特定颜色进度条 */
.platform-progress-bar :deep(.el-progress-bar__inner) {
  transition: all 0.3s ease;
}

/* 平台项目悬停效果 */
.platform-item:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

/* 活动状态的平台项目脉冲动画 */
.platform-item.active {
  animation: platform-pulse 2s ease-in-out infinite;
}

@keyframes platform-pulse {
  0%,
  100% {
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
  }
  50% {
    box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
  }
}

/* 平台状态文字颜色增强 */
.platform-status {
  transition: color 0.3s ease;
}

.platform-item.completed .platform-status {
  color: var(--el-color-success);
}

.platform-item.failed .platform-status {
  color: var(--el-color-danger);
}

/* 深色主题适配 */
.dark .multi-platform-progress {
  background: var(--el-fill-color-darker);
}

.dark .platform-item {
  background: var(--el-bg-color);
}

.dark .platform-item.active {
  background: rgba(102, 126, 234, 0.1);
}

.dark .platform-item.completed {
  background: rgba(103, 194, 58, 0.1);
}

.dark .platform-item.failed {
  background: rgba(245, 108, 108, 0.1);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .progress-info-enhanced {
    flex-direction: column;
    gap: 16px;
  }

  .progress-stat {
    flex-direction: row;
    justify-content: space-between;
    width: 100%;
  }

  .error-actions {
    flex-direction: column;
  }

  .error-actions .el-button {
    width: 100%;
  }

  .multi-platform-progress {
    padding: 12px;
  }

  .platform-progress-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
}

/* 无结果提示样式 - 需求 1.4, 9.1 */
.no-results-alert {
  margin-top: 16px;
  animation: slideIn 0.3s ease;
}

.no-results-content {
  margin-top: 8px;
}

.no-results-message {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--el-color-warning-dark-2);
  line-height: 1.5;
}

.no-results-suggestions {
  padding: 12px;
  background: rgba(230, 162, 60, 0.08);
  border-radius: 6px;
}

.suggestions-title {
  margin: 0 0 8px 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.suggestions-list {
  margin: 0;
  padding-left: 20px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.8;
}

.suggestions-list li {
  margin-bottom: 4px;
}

.suggestions-list li:last-child {
  margin-bottom: 0;
}

/* 需求 6.5: 无结果操作按钮 */
.no-results-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(230, 162, 60, 0.2);
}

/* 需求 6.5: 空结果提示样式 */
.empty-results-alert {
  margin-top: 16px;
  animation: slideIn 0.3s ease;
}

.empty-results-content {
  margin-top: 8px;
}

.empty-results-message {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}

.empty-results-reasons {
  margin: 0 0 16px 0;
  padding-left: 20px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.8;
}

.empty-results-reasons li {
  margin-bottom: 4px;
}

.empty-results-actions {
  display: flex;
  gap: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* 深色主题 - 空结果提示 */
.dark .empty-results-message {
  color: #94a3b8;
}

.dark .empty-results-reasons {
  color: #94a3b8;
}

.dark .empty-results-actions,
.dark .no-results-actions {
  border-top-color: rgba(255, 255, 255, 0.1);
}

/* 降级数据警告样式 - 需求 2.3, 9.2 */
.fallback-warning-alert {
  margin-top: 16px;
  animation: slideIn 0.3s ease;
}

.fallback-warning-content {
  margin-top: 8px;
}

.fallback-reason {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: var(--el-color-warning-dark-2);
  line-height: 1.5;
}

.fallback-reason strong {
  color: var(--el-text-color-primary);
}

.fallback-explanation {
  margin: 0;
  padding: 10px 12px;
  background: rgba(230, 162, 60, 0.08);
  border-radius: 6px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.6;
}

/* 深色主题 - 无结果提示和降级警告 */
.dark .no-results-suggestions,
.dark .fallback-explanation {
  background: rgba(230, 162, 60, 0.15);
}

.dark .no-results-message,
.dark .fallback-reason {
  color: #fbbf24;
}

.dark .suggestions-title,
.dark .fallback-reason strong {
  color: #f1f5f9;
}

.dark .suggestions-list {
  color: #cbd5e1;
}
</style>
