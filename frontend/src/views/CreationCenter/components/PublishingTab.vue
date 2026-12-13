<template>
  <div class="publishing-tab">
    <!-- 紧凑型发布表单 - 需求 8.1, 8.2 -->
    <div class="publishing-form compact-form">
      <div class="form-row">
        <el-button
          type="primary"
          size="small"
          class="full-page-btn entry-button advanced-entry"
          @click="handleGoToFullPage"
        >
          <el-icon><FullScreen /></el-icon>
          <span>内容发布</span>
          <span class="pro-badge">高级</span>
          <el-icon class="entry-arrow"><ArrowRight /></el-icon>
        </el-button>
        <el-divider direction="vertical" class="form-divider" />
        <el-select
          v-model="form.contentId"
          placeholder="选择内容"
          class="content-select"
          :disabled="isPublishing"
          :loading="contentLoading"
          filterable
          no-data-text="暂无内容"
        >
          <el-option
            v-for="content in availableContents"
            :key="content.id"
            :label="content.title"
            :value="content.id"
          >
            <span class="content-option">
              <el-tag size="small" :type="getContentTypeTagType(content.type)">
                {{ getContentTypeLabel(content.type) }}
              </el-tag>
              <span class="content-title">{{ content.title }}</span>
            </span>
          </el-option>
        </el-select>
        <div class="platform-checkboxes">
          <!-- A-M2：平台图标改用 Element Plus 矢量图标，⛔ 不再用 emoji（💬🔥📕📰）。
               映射与 components/PlatformButtonGroup.vue 保持同一套，全站平台图标样式统一。 -->
          <el-checkbox-group v-model="form.platforms" :disabled="isPublishing">
            <el-checkbox label="wechat">
              <span class="platform-label">
                <el-icon class="platform-icon"><ChatLineSquare /></el-icon>
                微信
              </span>
            </el-checkbox>
            <el-checkbox label="weibo">
              <span class="platform-label">
                <el-icon class="platform-icon"><ChatDotRound /></el-icon>
                微博
              </span>
            </el-checkbox>
            <el-checkbox label="xiaohongshu">
              <span class="platform-label">
                <el-icon class="platform-icon"><Notebook /></el-icon>
                小红书
              </span>
            </el-checkbox>
            <el-checkbox label="toutiao">
              <span class="platform-label">
                <el-icon class="platform-icon"><Document /></el-icon>
                头条
              </span>
            </el-checkbox>
          </el-checkbox-group>
        </div>
        <el-button
          type="primary"
          :loading="isPublishing"
          :disabled="!canPublish"
          @click="handlePublish"
        >
          <el-icon v-if="!isPublishing"><Promotion /></el-icon>
          {{ isPublishing ? "发布中..." : "立即发布" }}
        </el-button>
      </div>
      <!-- 自动选择提示 - 需求 8.2 -->
      <transition name="fade">
        <div v-if="autoSelectedFromGeneration" class="auto-select-hint">
          <el-icon><InfoFilled /></el-icon>
          <span>已自动选择来自AI生成的内容</span>
          <el-button text size="small" @click="clearAutoSelect">清除</el-button>
        </div>
      </transition>
    </div>

    <!-- P1-10: 发布前检查清单（复用 PostGenerateChecklist，只提示不拦截） -->
    <!-- 选定内容后显示；检测失败由组件自带逻辑降级为「需人工确认」 -->
    <PostGenerateChecklist
      v-if="selectedContentForChecklist && selectedContentForChecklist.content"
      :content-id="selectedContentForChecklist.id"
      :title="selectedContentForChecklist.title"
      :content="selectedContentForChecklist.content"
    />
    <!-- 正文未就绪：明确说明，不静默通过、不显示「全部通过」 -->
    <el-alert
      v-else-if="form.contentId && !selectedContentForChecklist?.content"
      type="info"
      :closable="false"
      show-icon
      title="正文未就绪，暂不检测"
      data-testid="publish-checklist-content-not-ready"
    />

    <!-- 按平台显示进度 - 需求 8.3, 8.4 -->
    <transition name="slide-fade">
      <div v-if="publishingStatus.length > 0" class="publishing-progress">
        <div class="progress-header">
          <span class="progress-title">
            <el-icon
              ><Loading v-if="isPublishing" class="is-loading" /><Document
                v-else
            /></el-icon>
            发布进度
          </span>
          <span v-if="!isPublishing" class="progress-summary">
            {{ successCount }}/{{ publishingStatus.length }} 成功
          </span>
        </div>
        <div class="progress-list">
          <div
            v-for="status in publishingStatus"
            :key="status.platform"
            class="progress-item"
          >
            <div class="platform-info">
              <el-icon class="platform-icon-wrapper">
                <component :is="getPlatformIcon(status.platform)" />
              </el-icon>
              <span class="platform-name">{{
                getPlatformName(status.platform)
              }}</span>
            </div>
            <div class="platform-status">
              <template v-if="status.status === 'pending'">
                <el-progress
                  :percentage="status.progress || 0"
                  :stroke-width="6"
                  :show-text="false"
                  class="inline-progress"
                />
                <span class="status-text pending">发布中...</span>
              </template>
              <template v-else-if="status.status === 'success'">
                <el-icon class="status-icon success"><CircleCheck /></el-icon>
                <span class="status-text success">发布成功</span>
              </template>
              <template v-else>
                <el-icon class="status-icon error"><CircleClose /></el-icon>
                <span class="status-text error">{{
                  status.error || "发布失败"
                }}</span>
              </template>
            </div>
            <div class="platform-actions">
              <el-link
                v-if="status.status === 'success' && status.url"
                type="primary"
                :href="status.url"
                target="_blank"
                :underline="false"
              >
                <el-icon><Link /></el-icon>
                查看
              </el-link>
              <el-button
                v-if="status.status === 'error'"
                text
                size="small"
                type="primary"
                @click="handleRetry(status.platform)"
              >
                <el-icon><RefreshRight /></el-icon>
                重试
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </transition>

    <!-- 最近发布记录 - 已提取为独立展示组件 -->
    <PublishingHistoryList
      :platform-name="getPlatformName"
      @view-all="handleViewAllHistory"
      @observe-citation="handleObserveCitation"
      :items="historyItems"
      :total="historyTotal"
      :max-display="maxHistoryDisplay"
      :loading="historyLoading"
      empty-text="暂无发布记录"
      aria-label="最近发布记录"
    />

  </div>
</template>

<script setup>
/**
 * PublishingTab - 内容发布标签页组件
 * 紧凑布局，支持多平台发布和进度显示
 * 
 * 优化内容：
 * - 为所有按钮添加涟漪点击效果
 *
 * 实现需求:
 * - 8.1: 紧凑型发布表单（内容选择器、平台复选框、发布按钮）
 * - 8.2: 内容自动选择（从生成标签页传递）
 * - 8.3: 按平台显示进度（内联进度指示器）
 * - 8.4: 成功/失败状态显示
 * - 8.5: 可折叠历史记录区域
 * - 2.3: 最多显示5条最近记录
 *
 * @component
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("PublishingTab");
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "@/stores/workflow";
import {
  Loading,
  CircleCheck,
  CircleClose,
  Promotion,
  Document,
  InfoFilled,
  ArrowRight,
  Link,
  RefreshRight,
  Refresh,
  Setting,
  QuestionFilled,
  FullScreen,
} from "@element-plus/icons-vue";
// A-M2：平台图标收敛到 config/platformIcons.ts 单一来源（与 PlatformButtonGroup 共用）
// ⚠️ 模板里仍直接写 <ChatLineSquare /> 等标签 ⇒ 需保留具名导入；
// 但「哪个平台用哪个图标」只由 platformIcons.ts 决定，页面不再各自维护映射表。
import {
  ChatLineSquare,
  ChatDotRound,
  Notebook,
} from "@element-plus/icons-vue";
// 注：`Document` 已在上面基础图标清单里导入，模板的「发布」按钮与头条平台图标共用它。
import { platformIconOf } from "@/config/platformIcons";
import { ElMessage } from "element-plus";
import api from "@/api";
import { useRipple } from "@/composables/useRipple";
import { applyStaggerAnimation } from "@/composables/useStaggerAnimation";
import PublishingHistoryList from "./PublishingHistoryList.vue";
import { useHistoryList } from "../composables/useHistoryList";

// P1-10: 发布前检查清单（懒加载，复用现有组件，只提示不拦截）
const PostGenerateChecklist = defineAsyncComponent(
  () => import("@/components/PostGenerateChecklist.vue"),
);

const emit = defineEmits(["publish-complete"]);
const router = useRouter();
const workflowStore = useWorkflowStore();

// 最大显示数量常量 - 需求 2.3
const maxHistoryDisplay = 5;

// 表单数据
const form = ref({
  contentId: null,
  platforms: [],
});

// 可用内容列表
const availableContents = ref([]);
const contentLoading = ref(false);

// 自动选择标记
const autoSelectedFromGeneration = ref(false);

// 发布状态
const isPublishing = ref(false);
const publishingStatus = ref([]);

// 历史记录 - 单一数据源：去掉硬编码计数(8)与请求失败时的 mock 兜底，
// total 与顶部「已发布」统计同源，均取自接口返回值
const historyList = useHistoryList({
  fetchList: (params) => api.publishing.getList(params),
  pageSize: 10,
  // 透传引用观察入口所需字段：publish_url / has_publish_url / platform /
  // platform_post_id（后端 /publishing/list 返回 platform 为单数字符串，
  // 这里兼容 platforms 数组与 platform 单值两种形态，见 P1-9-FE 报告）。
  transform: (item) => {
    const platformSource = (item.platforms || []).length
      ? item.platforms
      : item.platform
        ? [{ name: item.platform, success: item.status !== "error" }]
        : [];
    return {
      id: item.id,
      title: item.title || item.content?.substring(0, 30) || "未命名内容",
      platforms: (platformSource).map((p) => ({
        name: typeof p === "string" ? p : p.name,
        success: typeof p === "string" ? true : p.success !== false,
      })),
      time: formatTime(item.created_at || item.createdAt || item.publishedAt),
      publish_url: item.publish_url || "",
      has_publish_url: item.has_publish_url === true,
      platform_post_id: item.platform_post_id || "",
    };
  },
});
const {
  items: historyItems,
  total: historyTotal,
  loading: historyLoading,
} = historyList;

// 计算属性
const canPublish = computed(() => {
  return form.value.contentId && form.value.platforms.length > 0;
});

/**
 * P1-10: 当前选定内容（用于发布前清单）
 * 复用 loadAvailableContents 已拉到的 content 字段；
 * 仅在 contentId + content 都就绪时渲染清单，否则走「正文未就绪」说明。
 * 注意：清单不参与 canPublish / handlePublish —— 只提示、不拦截。
 */
const selectedContentForChecklist = computed(() => {
  if (!form.value.contentId) return null;
  return (
    availableContents.value.find((c) => c.id === form.value.contentId) || null
  );
});

const successCount = computed(() => {
  return publishingStatus.value.filter((s) => s.status === "success").length;
});

/**
 * 获取平台名称
 */
const getPlatformName = (platform) => {
  const names = {
    weibo: "微博",
    zhihu: "知乎",
    douyin: "抖音",
    wechat: "微信",
    xiaohongshu: "小红书",
    bilibili: "B站",
    toutiao: "头条",
  };
  return names[platform] || platform;
};

/**
 * 获取平台图标（A-M2：返回 Element Plus 矢量图标组件，⛔ 不再返回 emoji 字符串）
 * 映射表在 config/platformIcons.ts（全站唯一来源），与 components/PlatformButtonGroup.vue
 * 共用 ⇒ 同一平台在任何页面都是同一个图标，尺寸/线宽随 el-icon 统一。
 */
const getPlatformIcon = (platform) => platformIconOf(platform);

/**
 * 获取内容类型标签
 */
const getContentTypeLabel = (type) => {
  const labelMap = {
    article: "文章",
    video: "短视频脚本",
    social: "社交媒体",
    marketing: "营销文案",
    generated: "生成内容",
  };
  return labelMap[type] || type || "内容";
};

/**
 * 获取内容类型标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getContentTypeTagType = (type) => {
  const typeMap = {
    article: "info",
    video: "success",
    social: "warning",
    marketing: "danger",
    generated: "info",
  };
  return typeMap[type] || "info";
};

/**
 * 加载可用内容列表
 */
const loadAvailableContents = async () => {
  contentLoading.value = true;
  try {
    const response = await api.aiGeneration.getList({
      page: 1,
      size: 100,
    });

    const items =
      response?.items || response?.data?.items || response?.data || [];
    availableContents.value = items.map((item) => ({
      id: item.id,
      title: item.title || item.content?.substring(0, 50) || "未命名内容",
      type: item.content_type || item.contentType || "generated",
      content: item.content || "",
    }));
  } catch (error) {
    log.error("加载内容列表失败:", error);
    // 使用模拟数据
    availableContents.value = [
      { id: 1, title: "AI生成的文章内容 1", type: "article" },
      { id: 2, title: "AI生成的文章内容 2", type: "article" },
      { id: 3, title: "AI生成的短视频脚本", type: "video" },
      { id: 4, title: "社交媒体推文", type: "social" },
    ];
  } finally {
    contentLoading.value = false;
  }
};

/**
 * 监听从生成传递的内容 - 需求 8.2
 */
watch(
  () => workflowStore.selectedGenerationId,
  (id) => {
    if (id) {
      form.value.contentId = id;
      autoSelectedFromGeneration.value = true;
    }
  },
  { immediate: true },
);

/**
 * 清除自动选择
 */
const clearAutoSelect = () => {
  form.value.contentId = null;
  autoSelectedFromGeneration.value = false;
  workflowStore.selectedGenerationId = null;
};

/**
 * 开始发布 - 需求 8.1
 */
const handlePublish = async () => {
  if (!canPublish.value) {
    ElMessage.warning("请选择内容和发布平台");
    return;
  }

  isPublishing.value = true;
  publishingStatus.value = form.value.platforms.map((platform) => ({
    platform,
    status: "pending",
    progress: 0,
    url: null,
    error: null,
  }));

  // 更新 store 状态
  workflowStore.updatePublishingState({
    isPublishing: true,
    form: { ...form.value },
  });

  try {
    // 逐个平台发布 - 需求 8.3
    for (let i = 0; i < publishingStatus.value.length; i++) {
      const platformStatus = publishingStatus.value[i];

      // 模拟进度更新
      const progressInterval = setInterval(() => {
        if (platformStatus.progress < 90) {
          platformStatus.progress += 10;
        }
      }, 100);

      try {
        // 调用实际API
        const response = await api.publishing.publish({
          content_id: form.value.contentId,
          platform: platformStatus.platform,
        });

        clearInterval(progressInterval);
        platformStatus.progress = 100;

        // 使用真实 API 响应数据
        const apiStatus = response?.data?.status;
        if (apiStatus === 'success') {
          platformStatus.status = "success";
          platformStatus.url = response?.data?.url || response?.url || null;
        } else {
          platformStatus.status = "error";
          platformStatus.error = response?.data?.error_message || response?.data?.error || response?.message || "发布失败";
        }
      } catch (error) {
        clearInterval(progressInterval);
        platformStatus.status = "error";
        platformStatus.error = error?.response?.data?.error_message || error?.response?.data?.error || error.message || "网络错误";
      }

      // 短暂延迟，让用户看到进度
      await new Promise((resolve) => setTimeout(resolve, 500));
    }

    // 更新 store
    workflowStore.updatePublishingState({
      isPublishing: false,
      platformProgress: publishingStatus.value.reduce((acc, s) => {
        acc[s.platform] = s;
        return acc;
      }, {}),
    });

    // 更新管道计数
    const successfulCount = publishingStatus.value.filter(
      (s) => s.status === "success",
    ).length;
    workflowStore.pipelineCounts.published += successfulCount;

    // 广播数据变更事件 - Requirements 2.1, 2.2
    workflowStore.notifyPublishingComplete({
      contentId: form.value.contentId,
      platforms: form.value.platforms,
      successCount: successfulCount,
      results: publishingStatus.value,
    });

    // 添加到历史记录
    addToHistory();

    // 显示结果消息 - 需求 8.4
    if (successfulCount === publishingStatus.value.length) {
      ElMessage.success("全部发布成功");
    } else if (successfulCount > 0) {
      ElMessage.warning(
        `${successfulCount}/${publishingStatus.value.length} 个平台发布成功`,
      );
    } else {
      ElMessage.error("发布失败");
    }

    emit("publish-complete", {
      contentId: form.value.contentId,
      results: publishingStatus.value,
    });
  } catch (error) {
    log.error("发布失败:", error);
    ElMessage.error("发布失败: " + (error.message || "未知错误"));
  } finally {
    isPublishing.value = false;
    workflowStore.updatePublishingState({ isPublishing: false });
  }
};

/**
 * 重试发布单个平台
 */
const handleRetry = async (platform) => {
  const statusItem = publishingStatus.value.find(
    (s) => s.platform === platform,
  );
  if (!statusItem) return;

  statusItem.status = "pending";
  statusItem.progress = 0;
  statusItem.error = null;

  const progressInterval = setInterval(() => {
    if (statusItem.progress < 90) {
      statusItem.progress += 10;
    }
  }, 100);

  try {
    const response = await api.publishing.publish({
      content_id: form.value.contentId,
      platform: platform,
    });

    clearInterval(progressInterval);
    statusItem.progress = 100;

    if (response?.data?.status !== "success") {
      statusItem.status = "error";
      statusItem.error = response?.data?.error || response?.message || "重试失败";
      ElMessage.error(`${getPlatformName(platform)} 重试失败: ${statusItem.error}`);
      return;
    }

    statusItem.status = "success";
    statusItem.url = response?.data?.url || null;

    ElMessage.success(`${getPlatformName(platform)} 发布成功`);
    workflowStore.pipelineCounts.published++;
  } catch (error) {
    clearInterval(progressInterval);
    statusItem.status = "error";
    statusItem.error = error?.response?.data?.error_message || error?.response?.data?.error || error.message || "重试失败";
    ElMessage.error(`${getPlatformName(platform)} 重试失败`);
  }
};

/**
 * 添加到历史记录
 */
const addToHistory = () => {
  const selectedContent = availableContents.value.find(
    (c) => c.id === form.value.contentId,
  );
  historyList.prependItem({
    id: Date.now(),
    title: selectedContent?.title || "未命名内容",
    platforms: publishingStatus.value.map((s) => ({
      name: s.platform,
      success: s.status === "success",
    })),
    time: "刚刚",
  });
};

/**
 * 加载历史记录 - 单一数据源 - 需求 8.5
 * 委托给 useHistoryList：去掉 mock 兜底与硬编码计数，失败时由组件渲染空状态
 */
const loadHistory = async () => {
  await historyList.load();
  // 列表项 Stagger 渐入动画
  nextTick(() => {
    applyStaggerAnimation('.publishing-tab .history-item-compact', {
      type: 'fade',
      delay: 0.04,
      maxItems: 5,
    });
  });
};

/**
 * 格式化时间
 */
const formatTime = (dateStr) => {
  if (!dateStr) return "未知时间";
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now - date;

  if (diff < 60000) return "刚刚";
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
  if (diff < 172800000) return "昨天";

  return date.toLocaleDateString("zh-CN", { month: "short", day: "numeric" });
};

/**
 * 查看全部历史 - 需求 4.4
 */
const handleViewAllHistory = () => {
  router.push({
    path: "/content-library",
    query: { type: "published" },
  });
};

/**
 * 跳转引用观察（只做入口跳转，不在发布页发起引用检查）。
 * 带上真实 URL 与标题，供 CitationTracker 预填「引用观察」表单。
 * ⛔ 这里绝不调用 observeCitation / checkCitation。
 */
const handleObserveCitation = (entry) => {
  if (!entry?.showEntry) return;
  router.push({
    path: "/geo/citation-tracker",
    query: { url: entry.url, title: entry.title },
  });
};

/**
 * 进入完整页面 - 需求 4.5, 2.3, 4.6
 */
const handleGoToFullPage = () => {
  // 使用新的导航上下文系统 - Requirements 2.3, 4.6
  workflowStore.prepareNavigateToFullPage("publishing", {
    form: { ...form.value },
    publishingStatus: publishingStatus.value,
  });

  router.push({
    path: "/publishing",
    query: { from: "creation-center" },
  });
};

/**
 * 刷新内容列表
 */
const refreshContents = () => {
  loadAvailableContents();
  ElMessage.success("内容列表已刷新");
};

/**
 * 打开发布设置
 */
const handleOpenSettings = () => {
  router.push({
    path: "/settings",
    query: { section: "platforms" },
  });
};

// 初始化
onMounted(() => {
  // 加载可用内容
  loadAvailableContents();

  // 加载历史记录 - 需求 4.3: 显示最近5条发布记录
  loadHistory();

  // 从 store 恢复状态
  const savedState = workflowStore.publishingState;
  if (savedState.form) {
    form.value = { ...form.value, ...savedState.form };
  }

  // 注册主要操作回调 (需求 4.5)
  workflowStore.registerPrimaryAction("publishing", handlePublish);

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.publishing-tab .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});

// 组件卸载时保存状态
onUnmounted(() => {
  // 阻止竞态：卸载后旧请求回来不再写入历史列表
  historyList.dispose();

  workflowStore.updatePublishingState({
    form: { ...form.value },
  });

  // 注销主要操作回调
  workflowStore.unregisterPrimaryAction("publishing");
});
</script>

<style lang="scss" scoped>
.publishing-tab {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 0;
}

.total-tag {
  margin-left: 8px;
}

/* 表单分隔线和完整功能按钮 */
.form-divider {
  height: 24px;
  margin: 0 4px;
}

/* 入口按钮增强样式 - 高级功能入口 - 放大醒目版 */
.full-page-btn.entry-button.advanced-entry {
  flex-shrink: 0;
  padding: 12px 24px 12px 20px;
  border-radius: 28px;
  border: none;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
  color: #fff;
  font-weight: 700;
  font-size: 15px;
  gap: 8px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow:
    0 4px 15px rgba(102, 126, 234, 0.4),
    0 0 0 3px rgba(102, 126, 234, 0.1);
  animation: advanced-glow 2.5s ease-in-out infinite;
  position: relative;
  overflow: hidden;
  min-height: 44px;

  /* 闪光扫过效果 */
  &::before {
    content: "";
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(
      90deg,
      transparent,
      rgba(255, 255, 255, 0.35),
      transparent
    );
    transition: left 0.6s ease;
  }

  /* 边框光晕 */
  &::after {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: 30px;
    background: linear-gradient(135deg, #667eea, #764ba2, #f093fb, #667eea);
    background-size: 300% 300%;
    animation: border-flow 3s ease infinite;
    z-index: -1;
    opacity: 0.6;
  }

  &:hover {
    background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 50%, #ed64a6 100%);
    transform: translateY(-3px) scale(1.05);
    box-shadow:
      0 8px 30px rgba(102, 126, 234, 0.5),
      0 0 0 4px rgba(102, 126, 234, 0.15);

    &::before {
      left: 100%;
    }

    &::after {
      opacity: 0.9;
    }
  }

  &:active {
    transform: translateY(-1px) scale(1.02);
  }

  .pro-badge {
    display: inline-flex;
    align-items: center;
    padding: 3px 10px;
    margin-left: 6px;
    font-size: 11px;
    font-weight: 800;
    background: rgba(255, 255, 255, 0.3);
    border-radius: 12px;
    letter-spacing: 1px;
    text-transform: uppercase;
    backdrop-filter: blur(4px);
    border: 1px solid rgba(255, 255, 255, 0.2);
  }

  .entry-arrow {
    font-size: 18px;
    margin-left: 6px;
    transition: transform 0.3s ease;
  }

  &:hover .entry-arrow {
    transform: translateX(5px);
    animation: arrow-bounce 0.6s ease infinite;
  }
}

/* 高级按钮呼吸发光动画 */
@keyframes advanced-glow {
  0%,
  100% {
    box-shadow:
      0 4px 15px rgba(102, 126, 234, 0.4),
      0 0 0 3px rgba(102, 126, 234, 0.1);
  }
  50% {
    box-shadow:
      0 6px 25px rgba(118, 75, 162, 0.5),
      0 0 0 5px rgba(118, 75, 162, 0.15);
  }
}

/* 边框流动动画 */
@keyframes border-flow {
  0% {
    background-position: 0% 50%;
  }
  50% {
    background-position: 100% 50%;
  }
  100% {
    background-position: 0% 50%;
  }
}

/* 箭头弹跳动画 */
@keyframes arrow-bounce {
  0%,
  100% {
    transform: translateX(5px);
  }
  50% {
    transform: translateX(8px);
  }
}

/* 最近发布记录区域 - 需求 4.3 */
.publishing-history-section {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  background: var(--el-bg-color);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.history-list-compact {
  max-height: 220px;
  overflow-y: auto;
}

.history-item-compact {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);

  &:last-child {
    border-bottom: none;
  }
}

/* 紧凑表单 - 需求 8.1 - 与数据采集样式一致 */
.compact-form {
  .form-row {
    display: flex;
    gap: 12px;
    align-items: center;
  }

  .content-select {
    flex: 1;
    min-width: 150px;
    max-width: 300px;
  }

  .platform-checkboxes {
    display: flex;
    align-items: center;
    flex-shrink: 0;

    :deep(.el-checkbox-group) {
      display: flex;
      gap: 8px;
    }

    :deep(.el-checkbox) {
      margin-right: 0;
    }
  }

  .el-button {
    flex-shrink: 0;
  }
}

.content-option {
  display: flex;
  align-items: center;
  gap: 8px;

  .content-title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.platform-label {
  display: flex;
  align-items: center;
  gap: 4px;
}

.platform-icon {
  font-size: 14px;
}

/* 自动选择提示 */
.auto-select-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--el-color-success-light-9);
  border-radius: 6px;
  font-size: 13px;
  color: var(--el-color-success);

  .el-icon {
    font-size: 16px;
  }
}

/* 发布进度 - 需求 8.3, 8.4 */
.publishing-progress {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  background: var(--el-bg-color);
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.progress-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.progress-summary {
  font-size: 13px;
  color: var(--el-color-success);
  font-weight: 500;
}

.progress-list {
  padding: 8px 0;
}

.progress-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);

  &:last-child {
    border-bottom: none;
  }
}

.platform-info {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 80px;
  flex-shrink: 0;
}

.platform-icon-wrapper {
  font-size: 16px;
}

.platform-name {
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.platform-status {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.inline-progress {
  width: 100px;
  flex-shrink: 0;
}

.status-icon {
  font-size: 18px;

  &.success {
    color: var(--el-color-success);
  }

  &.error {
    color: var(--el-color-danger);
  }
}

.status-text {
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;

  &.pending {
    color: var(--el-color-primary);
  }

  &.success {
    color: var(--el-color-success);
  }

  &.error {
    color: var(--el-color-danger);
  }
}

.platform-actions {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 历史记录折叠 - 需求 8.5 */
.history-collapse {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;

  :deep(.el-collapse-item__header) {
    background: var(--el-fill-color-lighter);
    border: none;
    padding: 12px 16px;
    height: auto;
    line-height: 1.5;
  }

  :deep(.el-collapse-item__wrap) {
    border: none;
  }

  :deep(.el-collapse-item__content) {
    padding: 0;
  }

  :deep(.el-collapse-item__arrow) {
    margin-right: 0;
  }
}

.history-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  font-size: 14px;
}

.history-badge {
  margin-left: 4px;
}

.history-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  color: var(--el-text-color-secondary);
}

.loading-icon {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.history-list {
  max-height: 250px;
  overflow-y: auto;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);

  &:last-child {
    border-bottom: none;
  }
}

.history-item-main {
  flex: 1;
  min-width: 0;
}

.history-content {
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: block;
}

.history-platforms {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
}

.history-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  flex-shrink: 0;
}

.history-more {
  padding: 8px 16px;
  text-align: center;
  border-top: 1px solid var(--el-border-color-extra-light);
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

.slide-fade-enter-active,
.slide-fade-leave-active {
  transition: all 0.3s ease;
}

.slide-fade-enter-from,
.slide-fade-leave-to {
  opacity: 0;
  transform: translateY(-20px);
}

/* 深色主题适配 */
.dark {
  .full-page-btn.entry-button.advanced-entry {
    background: linear-gradient(135deg, #7c3aed 0%, #a855f7 50%, #ec4899 100%);
    box-shadow:
      0 4px 20px rgba(124, 58, 237, 0.5),
      0 0 0 3px rgba(124, 58, 237, 0.2);

    &::after {
      background: linear-gradient(135deg, #7c3aed, #a855f7, #ec4899, #7c3aed);
      opacity: 0.7;
    }

    &:hover {
      background: linear-gradient(
        135deg,
        #6d28d9 0%,
        #9333ea 50%,
        #db2777 100%
      );
      box-shadow:
        0 8px 35px rgba(124, 58, 237, 0.6),
        0 0 0 5px rgba(124, 58, 237, 0.25);
    }

    .pro-badge {
      background: rgba(255, 255, 255, 0.25);
      border-color: rgba(255, 255, 255, 0.3);
    }
  }

  .auto-select-hint {
    background: rgba(var(--el-color-success-rgb), 0.15);
  }

  .publishing-progress {
    background: var(--el-bg-color-overlay);
    border-color: var(--el-border-color-darker);
  }

  .progress-header {
    background: var(--el-fill-color-dark);
    border-color: var(--el-border-color-darker);
  }

  .progress-item {
    border-color: var(--el-border-color-darker);
  }

  .history-collapse {
    border-color: var(--el-border-color-darker);

    :deep(.el-collapse-item__header) {
      background: var(--el-fill-color-dark);
    }
  }

  .history-item {
    border-color: var(--el-border-color-darker);
  }

  .history-more {
    border-color: var(--el-border-color-darker);
  }
}

/* 响应式布局 */
@media (max-width: 768px) {
  .compact-form .form-row {
    flex-wrap: wrap;
  }

  .compact-form .content-select {
    flex: 1;
    min-width: 150px;
    max-width: none;
  }

  .compact-form .platform-checkboxes {
    flex-shrink: 0;

    :deep(.el-checkbox-group) {
      flex-wrap: wrap;
    }
  }

  .compact-form .el-button {
    flex-shrink: 0;
  }

  .progress-item {
    flex-wrap: wrap;
    gap: 8px;
  }

  .platform-info {
    width: auto;
  }

  .platform-status {
    flex: 1;
    min-width: 120px;
  }

  .platform-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .history-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .history-platforms {
    width: 100%;
    flex-wrap: wrap;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
