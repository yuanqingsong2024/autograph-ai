<template>
  <div class="ai-generation-tab">
    <!-- 营销模式开关 - 开启后切换为营销生成面板，不替换既有 AI 生成流程 -->
    <div class="mode-switch-row">
      <span class="mode-switch-label">营销模式</span>
      <el-switch
        v-model="marketingMode"
        inline-prompt
        active-text="开启"
        inactive-text="关闭"
        @change="handleMarketingModeChange"
      />
      <span class="mode-switch-hint">
        {{ marketingMode ? '已开启：标题矩阵 / Hook 矩阵 / 营销文章' : '默认 AI 生成（文章 / 短视频 / 社交媒体）' }}
      </span>
    </div>

    <!-- 营销生成面板（新增分支） -->
    <MarketingGenerationPanel v-if="marketingMode" />

    <!-- 既有 AI 生成流程（marketingMode 关闭时显示） -->
    <template v-if="!marketingMode">
    <!-- 紧凑型生成表单 - 需求 7.1, 7.2 -->
    <div class="generation-form compact-form">
      <div class="form-row">
        <el-button
          type="primary"
          size="small"
          class="full-page-btn entry-button advanced-entry"
          @click="handleGoToFullPage"
        >
          <el-icon><FullScreen /></el-icon>
          <span>AI生成</span>
          <span class="pro-badge">高级</span>
          <el-icon class="entry-arrow"><ArrowRight /></el-icon>
        </el-button>
        <el-divider direction="vertical" class="form-divider" />
        <el-select
          v-model="form.dataSource"
          placeholder="选择数据源"
          multiple
          collapse-tags
          collapse-tags-tooltip
          size="default"
          class="source-select"
          :disabled="isGenerating"
          :loading="dataSourceLoading"
          data-testid="data-source-select"
        >
          <el-option
            v-for="source in dataSources"
            :key="source.id"
            :label="source.title"
            :value="source.id"
          >
            <span class="source-option">
              <el-tag size="small" :type="getPlatformTagType(source.platform)">
                {{ getPlatformLabel(source.platform) }}
              </el-tag>
              <span class="source-title">{{ source.title }}</span>
            </span>
          </el-option>
          <!-- A-S3：无数据源时给明确引导，而不是只留一个空下拉 -->
          <template #empty>
            <div class="source-select-empty" data-testid="data-source-empty">
              <el-icon><Warning /></el-icon>
              <span>暂无可用数据源，请先在「数据采集」步骤采集内容</span>
            </div>
          </template>
        </el-select>
        <el-input v-model="form.title" placeholder="标题" class="title-input" :disabled="isGenerating" />
        <el-input v-model="form.summary" placeholder="摘要" class="summary-input" :disabled="isGenerating" />
        <el-input v-model="form.keywords" placeholder="关键词（逗号分隔）" class="keywords-input" :disabled="isGenerating" />
        <el-select
          v-model="form.platform"
          placeholder="平台"
          class="platform-select"
          :disabled="isGenerating"
        >
          <el-option v-for="platform in platformOptions" :key="platform" :label="getPlatformLabel(platform)" :value="platform" />
        </el-select>
        <el-select
          v-model="form.contentType"
          placeholder="内容类型"
          size="default"
          class="type-select"
          :disabled="isGenerating"
        >
          <el-option label="文章" value="article">
            <span class="type-option">
              <el-icon><Document /></el-icon>
              <span>文章</span>
            </span>
          </el-option>
          <el-option label="短视频脚本" value="video">
            <span class="type-option">
              <el-icon><VideoCamera /></el-icon>
              <span>短视频脚本</span>
            </span>
          </el-option>
          <el-option label="社交媒体" value="social">
            <span class="type-option">
              <el-icon><ChatDotRound /></el-icon>
              <span>社交媒体</span>
            </span>
          </el-option>
          <el-option label="营销文案" value="marketing">
            <span class="type-option">
              <el-icon><Promotion /></el-icon>
              <span>营销文案</span>
            </span>
          </el-option>
        </el-select>
        <div class="generate-action">
          <el-button
            type="primary"
            size="default"
            :loading="isGenerating"
            :disabled="!canGenerate"
            @click="handleGenerate"
          >
            <el-icon v-if="!isGenerating"><MagicStick /></el-icon>
            {{ isGenerating ? "生成中..." : "开始生成" }}
          </el-button>
          <!-- A-S3：置灰时在按钮「旁」写明缺失条件 + 给引导入口，不再让按钮永久哑置灰 -->
          <div v-if="!canGenerate" class="generate-blocked-reason" data-testid="generate-blocked-reason">
            <el-icon><Warning /></el-icon>
            <span>{{ generateBlockedText }}</span>
            <el-button
              v-if="!form.dataSource.length"
              link
              type="primary"
              size="small"
              class="generate-blocked-guide"
              @click="goToCollectionStep"
            >
              先去采集
            </el-button>
            <el-button
              v-if="!hasDefaultModel"
              link
              type="primary"
              size="small"
              class="generate-blocked-guide"
              @click="goToModelSettings"
            >
              先配置模型
            </el-button>
          </div>
        </div>
      </div>
      <div v-if="sourceTopic" class="source-topic">
        <span>来源热点：{{ sourceTopic.title || sourceTopic.name || "未命名热点" }}</span>
        <a v-if="safeSourceUrl" :href="safeSourceUrl" target="_blank" rel="noopener noreferrer">查看来源</a>
      </div>
      <!-- 自动填充提示 -->
      <transition name="fade">
        <div v-if="autoFilledFromCollection" class="auto-fill-hint">
          <el-icon><InfoFilled /></el-icon>
          <span
            >已自动填充来自数据采集的
            {{ form.dataSource.length }} 个数据源</span
          >
          <el-button text size="small" @click="clearAutoFill">清除</el-button>
        </div>
      </transition>
    </div>

    <!-- 流式结果预览 - 需求 7.3, 7.4 -->
    <transition name="slide-fade">
      <div v-if="currentResult || isGenerating" class="generation-result">
        <div class="result-header">
          <span class="result-title">
            <el-icon><Document /></el-icon>
            生成结果
          </span>
          <div v-if="!isGenerating && currentResult" class="result-actions">
            <el-button size="small" @click="handleEdit">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button size="small" @click="handleCopy">
              <el-icon><CopyDocument /></el-icon>
              复制
            </el-button>
            <el-button
              size="small"
              type="primary"
              @click="handleSendToPublishing"
            >
              <el-icon><Promotion /></el-icon>
              发布
            </el-button>
          </div>
        </div>
        <div class="result-content">
          <div v-if="isGenerating" class="streaming-indicator">
            <div class="streaming-animation">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>AI正在生成内容...</span>
            </div>
            <el-progress
              :percentage="generateProgress"
              :stroke-width="6"
              :show-text="false"
            />
            <span class="progress-text">{{ generateProgressText }}</span>
          </div>
          <div v-else class="content-preview">
            <div v-if="currentResult.title" class="preview-title">
              {{ currentResult.title }}
            </div>
            <div class="preview-body">
              <RichTextEditor v-model="currentResult.content" :read-only="true" />
            </div>
            <div class="preview-meta">
              <el-tag size="small" type="info">
                {{ getContentTypeLabel(currentResult.type) }}
              </el-tag>
              <span class="meta-item">
                <el-icon><Document /></el-icon>
                {{
                  currentResult.wordCount ||
                  estimateWordCount(currentResult.content)
                }}
                字
              </span>
              <span v-if="currentResult.qualityScore" class="meta-item">
                <el-icon><Star /></el-icon>
                质量分: {{ currentResult.qualityScore }}
              </span>
            </div>

            <!-- F3: 发布前检查清单（生成成功后显示） -->
            <PostGenerateChecklist
              v-if="currentResult && currentResult.content"
              :content-id="currentResult.id"
              :title="currentResult.title"
              :content="currentResult.content"
            />

            <!-- 需求 8.2: 生成完成后显示"立即发布"按钮 -->
            <div class="next-step-actions">
              <el-button
                type="primary"
                class="next-step-btn pulse-animation"
                @click="handleGoToPublishing"
              >
                <el-icon><Promotion /></el-icon>
                立即发布
                <el-icon class="arrow-icon"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </transition>

    <!-- 工作流引导提示 - 需求 8.2: 持续显示下一步入口 -->
    <transition name="fade">
      <div
        v-if="showNextStepGuide && !isGenerating && currentResult"
        class="workflow-guide-hint"
      >
        <div class="guide-content">
          <el-icon class="guide-icon"><InfoFilled /></el-icon>
          <span class="guide-text">内容已生成完成，可以继续发布</span>
          <el-button
            type="primary"
            size="small"
            class="guide-btn"
            @click="handleGoToPublishing"
          >
            <el-icon><Promotion /></el-icon>
            立即发布
          </el-button>
          <el-button text size="small" @click="dismissNextStepGuide">
            稍后再说
          </el-button>
        </div>
      </div>
    </transition>

    <!-- 最近生成结果 - 已提取为独立展示组件 -->
    <AIGenerationHistoryList
      :items="historyItems"
      :total="historyTotal"
      :max-display="maxHistoryDisplay"
      :loading="historyLoading"
      empty-text="暂无生成记录"
      aria-label="最近生成记录"
      :has-current-result="Boolean(currentResult)"
      :content-type-label="getContentTypeLabel"
      :content-type-tag-type="getContentTypeTagType"
      @select="handleSelectHistory"
      @view-all="handleViewAllHistory"
    />
    </template>

  </div>
</template>

<script setup>
/**
 * AIGenerationTab - AI生成标签页组件
 * 紧凑布局，支持流式输出和发送到发布
 * 
 * 优化内容：
 * - 为所有按钮添加涟漪点击效果
 *
 * 实现需求:
 * - 7.1: 紧凑型生成表单（数据源选择器、内容类型选择器、生成按钮）
 * - 7.2: 数据源自动填充（从采集标签页传递）
 * - 7.3: 流式结果预览
 * - 7.4: 内联操作按钮（编辑、复制、发布）
 * - 7.5: 可折叠历史记录区域
 * - 2.3: 最多显示5条最近记录
 *
 * @component
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("AIGenerationTab");
import { ref, computed, onMounted, onUnmounted, nextTick, defineAsyncComponent } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "@/stores/workflow";
import {
  Edit,
  CopyDocument,
  Loading,
  Document,
  VideoCamera,
  ChatDotRound,
  Promotion,
  MagicStick,
  InfoFilled,
  ArrowRight,
  Star,
  Collection,
  Refresh,
  QuestionFilled,
  FullScreen,
  Right,
  Warning,
} from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import api from "@/api";
import RichTextEditor from "@/components/RichTextEditor.vue";
import { useRipple } from "@/composables/useRipple";
import { applyStaggerAnimation } from "@/composables/useStaggerAnimation";
import AIGenerationHistoryList from "./AIGenerationHistoryList.vue";
import MarketingGenerationPanel from "./MarketingGenerationPanel.vue";
import { useHistoryList } from "../composables/useHistoryList";
import { useConfigIntegration } from "../composables/useConfigIntegration";

// F3: 发布前检查清单（懒加载）
const PostGenerateChecklist = defineAsyncComponent(() =>
  import("@/components/PostGenerateChecklist.vue")
);

const emit = defineEmits([
  "generation-complete",
  "send-to-publishing",
  // A-S3：置灰原因旁的「先去采集」引导跳步（index.vue 拥有 activeStep）
  "switch-step",
]);
const router = useRouter();
const workflowStore = useWorkflowStore();

// 营销模式开关 - 开启后展示营销生成面板，不干预既有 AI 生成状态
const marketingMode = ref(false);
const handleMarketingModeChange = (val) => {
  if (val) {
    ElMessage.info("已切换到营销模式");
  }
};

// 最大显示数量常量 - 需求 2.3
const maxHistoryDisplay = 5;

// 表单数据
const form = ref({
  dataSource: [],
  contentType: "article",
  title: "",
  summary: "",
  keywords: "",
  platform: "wechat",
});
const platformOptions = ["wechat", "weibo", "zhihu", "douyin", "xiaohongshu", "bilibili"];
const sourceTopic = ref(null);
const safeSourceUrl = computed(() => {
  const url = sourceTopic.value?.url || sourceTopic.value?.link;
  return typeof url === "string" && /^https?:\/\//i.test(url) ? url : "";
});

// 数据源列表
const dataSources = ref([]);
const dataSourceLoading = ref(false);

// 自动填充标记
const autoFilledFromCollection = ref(false);

// 生成状态
const isGenerating = ref(false);
const generateProgress = ref(0);
const generateProgressText = ref("");
const currentResult = ref(null);

// 历史记录 - 单一数据源：去掉硬编码计数(12)与请求失败时的 mock 兜底，
// total 与顶部「已生成」统计同源，均取自接口返回值
const historyList = useHistoryList({
  fetchList: (params) => api.aiGeneration.getList(params),
  pageSize: 10,
  transform: (item) => ({
    id: item.id,
    type: item.content_type || item.contentType || "article",
    preview: item.title || item.content?.substring(0, 50) || "未命名内容",
    content: item.content,
    wordCount: item.word_count || item.wordCount || 0,
    time: formatTime(item.created_at || item.createdAt),
  }),
});
// 历史记录项引用（供 handleSelectHistory 等使用）
const {
  items: historyItems,
  total: historyTotal,
  loading: historyLoading,
} = historyList;

// 工作流引导状态 - 需求 8.2
const showNextStepGuide = ref(false);

// 计算属性
// ==================== A-S3：置灰原因 + 引导入口 ====================
// 与 ConfigStatsContent / 右上状态同源（useConfigIntegration.configStats），
// 保证「未设置默认模型」的判定口径全站一致，不再各页自算。
const { configStats, loadAllConfigs } = useConfigIntegration();
const hasDefaultModel = computed(() => !!configStats.value.aiModels?.hasDefault);

/**
 * A-S3：「开始生成」的启用条件必须与**真实配置**一致。
 *
 * 走查实测：按钮置灰原因写着「未设置默认模型」，但原实现只看 dataSource + contentType，
 * 两者口径分裂 —— 一旦有数据源，按钮会亮起，点下去后端才抛「尚未配置可用的 AI 模型」。
 * 现在把 hasDefaultModel 并进启用条件，让「按钮能不能点」与「点了会不会失败」同源。
 */
const canGenerate = computed(() => {
  return (
    form.value.dataSource.length > 0 &&
    !!form.value.contentType &&
    hasDefaultModel.value
  );
});

/**
 * 「开始生成」置灰时，按钮**旁**的可见原因文案（按缺失条件优先级拼接）。
 * 不再让按钮永久哑置灰、用户不知道缺什么。
 */
const generateBlockedText = computed(() => {
  const reasons = [];
  if (!form.value.dataSource.length) {
    // A-S3：区分「还没选」与「根本没有可选」——后者要引导去采集
    reasons.push(
      dataSources.value.length === 0
        ? "未选择数据源（当前没有可用数据源，请先完成数据采集）"
        : "未选择数据源",
    );
  }
  if (!form.value.contentType) reasons.push("未选择内容类型");
  if (!hasDefaultModel.value) reasons.push("未设置默认模型");
  return reasons.length ? `无法生成：${reasons.join("、")}` : "";
});

/** 引导去采集步：emit 给父级（index.vue 拥有 activeStep，负责真正切步） */
const goToCollectionStep = () => {
  emit("switch-step", 0);
};

/** 引导去模型设置页 */
const goToModelSettings = () => {
  router.push({ path: "/settings", query: { section: "ai" } });
};

/**
 * 获取平台标签
 */
const getPlatformLabel = (platformValue) => {
  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B站",
    wechat: "微信",
    toutiao: "头条",
  };
  return labelMap[platformValue] || platformValue || "未知";
};

/**
 * 获取平台标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: "danger",
    zhihu: "info",
    douyin: "warning",
    xiaohongshu: "success",
    bilibili: "info",
    wechat: "success",
  };
  return typeMap[platform] || "info";
};

/**
 * 获取内容类型标签
 */
const getContentTypeLabel = (type) => {
  const labelMap = {
    article: "文章",
    video: "短视频脚本",
    social: "社交媒体",
    marketing: "营销文案",
  };
  return labelMap[type] || type || "未知";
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
  };
  return typeMap[type] || "info";
};

/**
 * 格式化内容显示
 */
const formatContent = (content) => {
  if (!content) return "";
  // 如果已经是HTML，直接返回
  if (content.includes("<")) return content;
  // 否则将换行转换为<br>
  return content.replace(/\n/g, "<br>");
};

/**
 * 估算字数
 */
const estimateWordCount = (content) => {
  if (!content) return 0;
  // 移除HTML标签
  const text = content.replace(/<[^>]*>/g, "");
  return text.length;
};

/**
 * 加载数据源列表
 */
const loadDataSources = async () => {
  dataSourceLoading.value = true;
  try {
    const response = await api.dataCollection.getList({
      page: 1,
      size: 100,
    });

    const items = response?.items || response?.data?.items || [];
    dataSources.value = items.map((item) => ({
      id: item.id,
      title: item.title || item.keyword || "未命名数据",
      platform: item.source || item.platform || "weibo",
      content: item.content || "",
    }));
  } catch (error) {
    log.error("加载数据源失败:", error);
    dataSources.value = [];
  } finally {
    dataSourceLoading.value = false;
  }
};

/**
 * 监听从采集传递的数据 - 需求 7.2
 */
watch(
  () => workflowStore.selectedCollectionIds,
  (ids) => {
    if (ids && ids.length > 0) {
      form.value.dataSource = [...ids];
      autoFilledFromCollection.value = true;
    }
  },
  { immediate: true },
);

/**
 * 清除自动填充
 */
const clearAutoFill = () => {
  form.value.dataSource = [];
  autoFilledFromCollection.value = false;
  workflowStore.selectedCollectionIds = [];
};

/**
 * 开始生成 - 需求 7.1
 */
const handleGenerate = async () => {
  if (!canGenerate.value) {
    ElMessage.warning("请选择数据源和内容类型");
    return;
  }

  isGenerating.value = true;
  generateProgress.value = 0;
  generateProgressText.value = "正在分析数据源...";
  currentResult.value = null;

  // 更新 store 状态
  workflowStore.updateGenerationState({
    isGenerating: true,
    form: { ...form.value },
  });

  try {
    // 模拟进度更新
    const progressSteps = [
      { progress: 20, text: "正在分析数据源..." },
      { progress: 40, text: "正在构建内容框架..." },
      { progress: 60, text: "正在生成内容..." },
      { progress: 80, text: "正在优化内容质量..." },
      { progress: 95, text: "即将完成..." },
    ];

    let stepIndex = 0;
    const progressInterval = setInterval(() => {
      if (stepIndex < progressSteps.length) {
        generateProgress.value = progressSteps[stepIndex].progress;
        generateProgressText.value = progressSteps[stepIndex].text;
        stepIndex++;
      }
    }, 400);

    // 调用实际API；只有真实来源 ID 才传 source_data_ids
    const payload = {
      content_type: form.value.contentType,
      style: "professional",
      platform: form.value.platform,
      title: form.value.title,
      summary: form.value.summary,
      keywords: form.value.keywords,
    };
    if (form.value.dataSource.length > 0) payload.source_data_ids = form.value.dataSource;
    const response = await api.aiGeneration.generateContent(payload);

    clearInterval(progressInterval);
    generateProgress.value = 100;
    generateProgressText.value = "生成完成！";

    // 处理响应
    if (response && response.data) {
      currentResult.value = {
        id: response.data.id || Date.now(),
        title: response.data.title || "生成的内容",
        content: response.data.content || "",
        type: form.value.contentType,
        wordCount: response.data.word_count || response.data.wordCount || 0,
        qualityScore:
          response.data.quality_score || response.data.qualityScore || 0,
      };
    } else {
      throw new Error("生成接口未返回内容");
    }

    // 更新 store
    workflowStore.updateGenerationState({
      isGenerating: false,
      currentResult: currentResult.value,
    });

    // 更新管道计数
    workflowStore.pipelineCounts.generated++;

    // 广播数据变更事件 - Requirements 2.1, 2.2
    workflowStore.notifyGenerationComplete({
      id: currentResult.value.id,
      title: currentResult.value.title,
      type: currentResult.value.type,
      wordCount: currentResult.value.wordCount,
    });

    // 添加到历史记录
    addToHistory(currentResult.value);

    emit("generation-complete", currentResult.value);
    ElMessage.success("内容生成成功！");
  } catch (error) {
    log.error("生成失败:", error);
    // 失败时保留表单，不伪造结果或成功事件
    currentResult.value = null;
    workflowStore.updateGenerationState({
      isGenerating: false,
      form: { ...form.value },
      currentResult: null,
    });
    ElMessage.error("内容生成失败，请稍后重试");
  } finally {
    isGenerating.value = false;
    generateProgress.value = 0;
    generateProgressText.value = "";
    workflowStore.updateGenerationState({ isGenerating: false });
  }
};

/**
 * 生成模拟内容
 */
const generateMockContent = () => {
  const typeContent = {
    article: {
      title: "深度分析：行业发展趋势与机遇",
      content: `<h2>引言</h2>
<p>在当今快速变化的市场环境中，了解行业发展趋势对于企业决策至关重要。本文将从多个维度分析当前行业现状，并展望未来发展方向。</p>

<h3>一、市场现状分析</h3>
<p>根据最新数据显示，行业整体呈现稳步增长态势。主要表现在以下几个方面：</p>
<ul>
<li>市场规模持续扩大</li>
<li>用户需求日益多元化</li>
<li>技术创新驱动发展</li>
</ul>

<h3>二、发展趋势预测</h3>
<p>展望未来，我们认为行业将呈现以下发展趋势：数字化转型加速、智能化应用普及、生态化合作深化。</p>

<h3>三、结语</h3>
<p>面对机遇与挑战并存的市场环境，企业需要保持敏锐的市场洞察力，积极拥抱变化，才能在竞争中脱颖而出。</p>`,
    },
    video: {
      title: "短视频脚本：产品介绍",
      content: `【开场】(0-3秒)
画面：产品特写镜头
旁白：你还在为XXX烦恼吗？

【痛点】(3-8秒)
画面：用户使用场景
旁白：传统方式存在这些问题...

【解决方案】(8-20秒)
画面：产品功能展示
旁白：现在，有了我们的产品，一切变得简单...

【行动号召】(20-25秒)
画面：产品logo + 二维码
旁白：点击下方链接，立即体验！`,
    },
    social: {
      title: "社交媒体文案",
      content: `🔥 重磅消息！

今天给大家分享一个超实用的技巧，看完记得点赞收藏哦～

✨ 核心要点：
1️⃣ 第一点内容
2️⃣ 第二点内容
3️⃣ 第三点内容

💡 小贴士：记得关注我，获取更多干货内容！

#话题标签 #热门话题 #干货分享`,
    },
    marketing: {
      title: "营销文案：限时优惠",
      content: `【限时特惠】仅剩最后24小时！

🎁 活动内容：
- 全场商品8折起
- 满299减50
- 新用户首单立减30

⏰ 活动时间：即日起至本周日

📱 参与方式：
点击链接直达活动页面，输入优惠码【VIP2024】即可享受专属优惠！

🔥 数量有限，先到先得！`,
    },
  };

  const content = typeContent[form.value.contentType] || typeContent.article;

  return {
    id: Date.now(),
    title: content.title,
    content: content.content,
    type: form.value.contentType,
    wordCount: content.content.replace(/<[^>]*>/g, "").length,
    qualityScore: Math.floor(Math.random() * 20) + 75,
  };
};

/**
 * 添加到历史记录
 */
const addToHistory = (result) => {
  historyList.prependItem({
    id: result.id,
    type: result.type,
    preview: result.title || result.content?.substring(0, 50) + "...",
    wordCount: result.wordCount,
    time: "刚刚",
  });
};

/**
 * 编辑内容 - 需求 7.4
 */
const handleEdit = () => {
  // 复用全页导航上下文，将当前结果带入编辑器
  workflowStore.prepareNavigateToFullPage("ai-generation", {
    form: { ...form.value },
    currentResult: currentResult.value,
  });
  router.push({
    path: "/ai-generation",
    query: { from: "creation-center", mode: "edit" },
  });
};

/**
 * 复制内容 - 需求 7.4
 */
const handleCopy = async () => {
  if (currentResult.value?.content) {
    const text = currentResult.value.content.replace(/<[^>]*>/g, "");
    await navigator.clipboard.writeText(text);
    ElMessage.success("已复制到剪贴板");
  }
};

/**
 * 发送到发布 - 需求 8.2
 */
const handleSendToPublishing = () => {
  if (currentResult.value) {
    // 使用 store 传递数据
    workflowStore.passContentToPublishing(currentResult.value.id, true);
    emit("send-to-publishing", currentResult.value.id);
    ElMessage.success("已将内容发送到发布标签页");
  }
};

/**
 * 跳转到发布 - 需求 8.2: 生成完成后显示"立即发布"按钮
 */
const handleGoToPublishing = () => {
  if (currentResult.value) {
    workflowStore.passContentToPublishing(currentResult.value.id, true);
    emit("send-to-publishing", currentResult.value.id);

    // 隐藏引导提示
    showNextStepGuide.value = false;

    ElMessage.success("已跳转到发布，准备发布内容");
  } else {
    workflowStore.switchTab("publishing");
  }
};

/**
 * 关闭下一步引导提示
 */
const dismissNextStepGuide = () => {
  showNextStepGuide.value = false;
  workflowStore.hideWorkflowGuide();
};

/**
 * 选择历史记录
 */
const handleSelectHistory = (record) => {
  // 从历史记录恢复内容
  const fullRecord = historyItems.value.find((item) => item.id === record.id);
  if (fullRecord) {
    currentResult.value = {
      id: fullRecord.id,
      title: fullRecord.preview,
      content: fullRecord.content || fullRecord.preview + "（完整内容）",
      type: fullRecord.type,
      wordCount: fullRecord.wordCount,
    };
    ElMessage.info("已加载历史记录");
  }
};

/**
 * 加载历史记录 - 单一数据源 - 需求 7.5
 * 委托给 useHistoryList：去掉 mock 兜底与硬编码计数，失败时由组件渲染空状态
 */
const loadHistory = async () => {
  await historyList.load();
  // 列表项 Stagger 渐入动画
  nextTick(() => {
    applyStaggerAnimation('.ai-generation-tab .history-item-compact', {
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
    query: { type: "generated" },
  });
};

/**
 * 进入完整页面 - 需求 4.5, 2.3, 4.6
 */
const handleGoToFullPage = () => {
  // 使用新的导航上下文系统 - Requirements 2.3, 4.6
  workflowStore.prepareNavigateToFullPage("ai-generation", {
    form: { ...form.value },
    currentResult: currentResult.value,
  });

  router.push({
    path: "/ai-generation",
    query: { from: "creation-center" },
  });
};

/**
 * 打开模板库
 */
const handleOpenTemplates = () => {
  ElMessage.info("模板库功能开发中...");
};

/**
 * 刷新数据源
 */
const refreshDataSources = () => {
  loadDataSources();
  ElMessage.success("数据源已刷新");
};

// 初始化
onMounted(() => {
  // 加载数据源
  loadDataSources();

  // A-S3：加载配置统计（AI 模型是否设默认），置灰原因需真实数据驱动
  loadAllConfigs();

  // 加载历史记录 - 需求 4.2: 显示最近5条生成结果
  loadHistory();

  // 消费一次性热点草稿 seed 并预填表单
  const seed = workflowStore.consumeTopicDraftSeed();
  if (seed) {
    sourceTopic.value = seed.sourceTopic || null;
    form.value.title = seed.suggestedTitle || "";
    form.value.summary = seed.summary || "";
    form.value.keywords = (seed.keywords || []).join(", ");
    const suggestedPlatform = seed.geoSuggestions?.find((value) => platformOptions.includes(value));
    if (suggestedPlatform) form.value.platform = suggestedPlatform;
    const sourceId = seed.sourceTopic?.id ?? seed.sourceTopic?.source_data_id;
    if (sourceId !== undefined && sourceId !== null) form.value.dataSource = [sourceId];
  }

  // 从 store 恢复状态
  const savedState = workflowStore.generationState;
  if (savedState.form) {
    form.value = { ...form.value, ...savedState.form };
  }
  if (savedState.currentResult) {
    currentResult.value = savedState.currentResult;
  }

  // 注册主要操作回调 (需求 4.5)
  workflowStore.registerPrimaryAction("generation", handleGenerate);

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.ai-generation-tab .el-button');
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

  workflowStore.updateGenerationState({
    form: { ...form.value },
    currentResult: currentResult.value,
  });

  // 注销主要操作回调
  workflowStore.unregisterPrimaryAction("generation");
});
</script>

<style lang="scss" scoped>
.ai-generation-tab {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 0;
}

/* 营销模式开关行 */
.mode-switch-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  background: var(--el-fill-color-lighter, #f5f7fa);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);

  .mode-switch-label {
    font-weight: 600;
    font-size: 14px;
  }

  .mode-switch-hint {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.total-tag {
  margin-left: 8px;
}

/* 表单分隔线和完整功能按钮 */
.form-divider {
  height: 24px;
  margin: 0 4px;
}

/**
 * 入口按钮增强样式 - 高级功能入口
 * 
 * Requirements: 1.2, 1.5 - 增强"AI生成"高级入口按钮
 * - 添加箭头移动动画效果
 * - 优化 hover 状态的视觉反馈
 * - 统一按钮尺寸 (44px 高度)
 */
.full-page-btn.entry-button.advanced-entry {
  flex-shrink: 0;
  padding: 10px 20px 10px 16px;
  border-radius: 22px;
  border: none;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  font-weight: 600;
  font-size: 14px;
  gap: 6px;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.35);
  position: relative;
  overflow: hidden;
  min-height: 44px;
  height: 44px;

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
      rgba(255, 255, 255, 0.3),
      transparent
    );
    transition: left 0.5s ease;
  }

  &:hover {
    background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.45);

    &::before {
      left: 100%;
    }
  }

  &:active {
    transform: translateY(0);
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
  }

  .pro-badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    margin-left: 4px;
    font-size: 10px;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.25);
    border-radius: 10px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
  }

  /* Requirements: 1.5 - 箭头移动动画效果 */
  .entry-arrow {
    font-size: 16px;
    margin-left: 4px;
    transition: transform 0.25s ease;
  }

  &:hover .entry-arrow {
    transform: translateX(4px);
    animation: arrow-bounce 0.5s ease infinite;
  }
}

/* 箭头弹跳动画 - Requirements: 1.5 */
@keyframes arrow-bounce {
  0%,
  100% {
    transform: translateX(4px);
  }
  50% {
    transform: translateX(6px);
  }
}

/* 最近生成结果区域 - 需求 4.2 */
.generation-history-section {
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
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  cursor: pointer;
  transition: background 0.2s;

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: var(--el-fill-color-light);
  }
}

/**
 * 紧凑表单布局
 * 
 * Requirements: 1.1 - 优化紧凑型生成表单布局
 * - 数据源选择器、内容类型选择器和生成按钮的单行布局
 * - 优化表单元素间距和响应式适配
 * - 统一按钮高度 (32px for default size)
 */
.compact-form {
  /* A-G4：生成表单改为**纵向排布**。
   * 原来 .form-row 是 flex 单行（nowrap→wrap），数据源/标题/摘要/关键词/平台/类型/按钮
   * 7 个控件在同一行抢宽度，标题被压成「QA走查-A-生…」截断。
   * 现在一行只放一个控件：控件纵向堆叠、各自占满整行宽度，输入内容不再被挤压截断。 */
  .form-row {
    display: flex;
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }

  /* 每个控件独占一行、占满宽度；min-width:0 让 flex 项可以真正撑满而不溢出 */
  .title-input,
  .summary-input,
  .keywords-input,
  .source-select,
  .platform-select,
  .type-select {
    width: 100%;
    max-width: none;
    min-width: 0;
    flex: 0 0 auto;
  }

  /* 入口按钮不需要拉伸，左对齐保持按钮自然宽度 */
  .el-button.entry-button {
    align-self: flex-start;
    flex-shrink: 0;
    height: 32px;
  }

  .el-button {
    flex-shrink: 0;
    height: 32px;
  }

  /* 纵向排布下竖分隔线失去意义，隐藏避免一条竖线悬在堆叠控件之间 */
  .form-divider {
    display: none;
  }
}

.source-option {
  display: flex;
  align-items: center;
  gap: 8px;

  .source-title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

/* A-S3：数据源下拉为空时的可见引导（不是空白下拉） */
.source-select-empty {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.type-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 自动填充提示 */
.auto-fill-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--el-color-primary-light-9);
  border-radius: 6px;
  font-size: 13px;
  color: var(--el-color-primary);

  .el-icon {
    font-size: 16px;
  }
}

/* 生成结果 - 需求 7.3, 7.4 */
.generation-result {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  background: var(--el-bg-color);
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.result-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.result-actions {
  display: flex;
  gap: 8px;
}

.result-content {
  padding: 16px;
  min-height: 120px;
  max-height: 400px;
  overflow-y: auto;
}

/* 流式生成指示器 */
.streaming-indicator {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 24px;
}

.streaming-animation {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--el-color-primary);
  font-size: 14px;

  .el-icon {
    font-size: 20px;
  }
}

.progress-text {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 内容预览 */
.content-preview {
  .preview-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }

  .preview-body {
    font-size: 14px;
    line-height: 1.8;
    color: var(--el-text-color-primary);

    h2,
    h3 {
      margin: 16px 0 8px;
      font-weight: 600;
    }

    h2 {
      font-size: 16px;
    }

    h3 {
      font-size: 14px;
    }

    p {
      margin: 8px 0;
    }

    ul,
    ol {
      margin: 8px 0;
      padding-left: 20px;
    }

    li {
      margin: 4px 0;
    }
  }

  .preview-meta {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-top: 16px;
    padding-top: 12px;
    border-top: 1px solid var(--el-border-color-lighter);
  }

  .meta-item {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }

  /* 下一步操作区域 - 需求 8.2 */
  .next-step-actions {
    display: flex;
    justify-content: flex-start;
    margin-top: 16px;
    padding-top: 12px;
    border-top: 1px solid var(--el-border-color-lighter);
  }

  .next-step-btn {
    position: relative;

    .arrow-icon {
      margin-left: 4px;
      transition: transform 0.2s ease;
    }

    &:hover .arrow-icon {
      transform: translateX(3px);
    }
  }
}

/* 脉冲动画 - 需求 8.2 */
.pulse-animation {
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0% {
    box-shadow: 0 0 0 0 rgba(var(--el-color-primary-rgb), 0.4);
  }
  70% {
    box-shadow: 0 0 0 8px rgba(var(--el-color-primary-rgb), 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(var(--el-color-primary-rgb), 0);
  }
}

/* 工作流引导提示 - 需求 8.2 */
.workflow-guide-hint {
  padding: 12px 16px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-color-success-light-9) 100%
  );
  border-radius: 8px;
  border: 1px solid var(--el-color-primary-light-7);
}

.guide-content {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.guide-icon {
  font-size: 18px;
  color: var(--el-color-primary);
}

.guide-text {
  font-size: 14px;
  color: var(--el-text-color-primary);
  flex: 1;
  min-width: 200px;
}

.guide-btn {
  flex-shrink: 0;
}

/* 历史记录折叠 - 需求 7.5 */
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
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  cursor: pointer;
  transition: background 0.2s;

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: var(--el-fill-color-light);
  }
}

.history-item-main {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.history-preview {
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-item-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.history-count {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-color-primary);
}

.history-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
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

/**
 * 深色主题适配
 * 
 * Requirements: 6.1 - 主题切换过渡
 * Requirements: 6.3 - 统一主要操作按钮渐变
 */
.dark {
  /* 高级入口按钮深色主题 */
  .full-page-btn.entry-button.advanced-entry {
    background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
    box-shadow: 0 4px 16px rgba(124, 58, 237, 0.4);

    &:hover {
      background: linear-gradient(135deg, #6d28d9 0%, #9333ea 100%);
      box-shadow: 0 6px 24px rgba(124, 58, 237, 0.5);
    }

    .pro-badge {
      background: rgba(255, 255, 255, 0.2);
    }
  }

  .auto-fill-hint {
    background: rgba(var(--el-color-primary-rgb), 0.15);
  }

  .generation-result {
    background: var(--el-bg-color-overlay);
    border-color: var(--el-border-color-darker);
  }

  .result-header {
    background: var(--el-fill-color-dark);
    border-color: var(--el-border-color-darker);
  }

  .content-preview {
    .preview-title {
      border-color: var(--el-border-color-darker);
    }

    .preview-meta {
      border-color: var(--el-border-color-darker);
    }
  }

  .history-collapse {
    border-color: var(--el-border-color-darker);

    :deep(.el-collapse-item__header) {
      background: var(--el-fill-color-dark);
    }
  }

  .history-item {
    border-color: var(--el-border-color-darker);

    &:hover {
      background: var(--el-fill-color-darker);
    }
  }

  .history-more {
    border-color: var(--el-border-color-darker);
  }

  /* 历史记录区域深色主题 */
  .generation-history-section {
    background: var(--el-bg-color-overlay);
    border-color: var(--el-border-color-darker);
  }

  .section-header {
    background: var(--el-fill-color-dark);
    border-color: var(--el-border-color-darker);
  }

  .history-item-compact {
    border-color: var(--el-border-color-darker);

    &:hover {
      background: var(--el-fill-color-darker);
    }
  }
}

/* 响应式布局 */
@media (max-width: 768px) {
  /* A-G4：窄屏同样保持纵向单列排布（控件已在上面统一为 width:100%） */
  .compact-form .form-row {
    flex-direction: column;
  }

  .compact-form .source-select {
    max-width: none;
  }

  .compact-form .type-select {
    width: 100%;
  }

  .compact-form .el-button {
    flex-shrink: 0;
  }

  .result-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }

  .result-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .history-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .history-item-meta {
    width: 100%;
    justify-content: space-between;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
