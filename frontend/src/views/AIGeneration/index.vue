<template>
  <div class="ai-generation page-background">
    <!-- 主内容区域容器 -->
    <div class="ai-generation-container">
      <!-- 左侧主内容区域 -->
      <div class="main-content-area">
        <!-- 需求 8.3: 返回创作中心入口 -->
        <ReturnToCreationCenter
          v-if="fromCreationCenter"
          source-page="ai-generation"
          :result-data="{ generatedCount: historyData.length }"
        />

        <!-- 紧凑型页面标题 -->
        <div class="page-header page-header-compact">
          <!-- 背景装饰层 -->
          <div class="header-background">
            <div class="header-gradient"></div>
            <div class="header-pattern"></div>
          </div>

          <!-- 内容层 -->
          <div class="header-content header-content-compact">
            <div class="header-text header-text-compact">
              <h1 class="header-title header-title-compact">
                <el-icon class="title-icon title-icon-compact"
                  ><MagicStick
                /></el-icon>
                AI智能内容生成
              </h1>
              <p class="header-subtitle header-subtitle-compact">
                基于先进的AI技术，快速生成高质量、个性化的内容
              </p>
            </div>
            <div class="header-stats header-stats-compact">
              <div class="stat-card stat-card-compact">
                <div class="stat-icon success">
                  <el-icon><Document /></el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">{{ historyData.length }}</div>
                  <div class="stat-label">已生成</div>
                </div>
              </div>
              <div class="stat-card stat-card-compact">
                <div class="stat-icon primary">
                  <el-icon><Folder /></el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">
                    {{ availableDataSources.length }}
                  </div>
                  <div class="stat-label">数据源</div>
                </div>
              </div>
              <div class="stat-card stat-card-compact">
                <div class="stat-icon" :class="generating ? 'warning' : 'info'">
                  <el-icon
                    ><MagicStick v-if="!generating" /><Loading v-else
                  /></el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">
                    {{ generating ? "生成中" : "就绪" }}
                  </div>
                  <div class="stat-label">状态</div>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <el-tabs v-model="activeTab" class="ai-generation-tabs">
          <el-tab-pane label="📝 文本/长文生成" name="text">

        <!-- 数据源选择组件 -->
        <DataSourceSelector
          v-model="generateForm.sourceDataIds"
          :data-sources="availableDataSources"
          :loading="dataSourceLoading"
          @refresh="refreshDataSources"
          @remove="removeDataSource"
        />

        <!-- 生成配置表单组件 -->
        <GenerationForm
          v-model="generateForm"
          :generating="generating"
          :content-types="contentTypes"
          :writing-styles="writingStyles"
          :platforms="platforms"
          @generate="generateContent"
          @save-template="saveAsTemplate"
          @open-template-library="openTemplateLibrary"
          @open-template-editor="openTemplateEditor"
        />

        <!-- 生成结果组件 -->
        <GenerationResult
          :content="generatedContent"
          :generating="generating"
          :optimizing="optimizing"
          :progress="generateProgress"
          :status="generateStatus"
          :progress-text="generateProgressText"
          :content-type-label="getContentTypeLabel(generateForm.contentType)"
          :platform-label="getPlatformLabel(generateForm.targetPlatform)"
          @save="saveContent"
          @copy="copyContent"
          @optimize="optimizeContent"
          @toggle-version="toggleVersionSidebar"
        />

        <!-- 历史记录组件 -->
        <GenerationHistory
          :history-data="historyData"
          :loading="historyLoading"
          :content-types="contentTypes"
          :platforms="platforms"
          @refresh="refreshHistory"
          @view="viewContent"
          @edit="editContent"
          @regenerate="regenerateContent"
          @delete="deleteContent"
        />

        </el-tab-pane>
        
        <el-tab-pane label="🖼️ 图片扩展生成" name="image">
          <ImageGenerationPanel />
        </el-tab-pane>
        </el-tabs>

        <!-- 内容详情对话框 -->
        <el-dialog
          v-model="contentDialogVisible"
          title="内容详情"
          width="80%"
          top="5vh"
        >
          <div v-if="selectedContent" class="content-detail">
            <div class="detail-header">
              <h2>{{ selectedContent.title }}</h2>
              <div class="detail-meta">
                <el-tag>{{
                  getContentTypeLabel(selectedContent.contentType)
                }}</el-tag>
                <el-tag type="success">{{
                  getPlatformLabel(selectedContent.platform)
                }}</el-tag>
                <span class="meta-item"
                  >字数: {{ selectedContent.wordCount }}</span
                >
                <span class="meta-item"
                  >质量: {{ selectedContent.qualityScore }}/100</span
                >
                <span class="meta-item"
                  >时间: {{ formatDate(selectedContent.createdAt) }}</span
                >
              </div>
            </div>

            <div class="detail-content">
              <!-- 这里我们将只读模式稍微开放一下或者只在新建时读写 -->
              <RichTextEditor v-model="selectedContent.content" :read-only="false" />
            </div>

            <div v-if="selectedContent.tags" class="detail-tags">
              <h4>标签:</h4>
              <el-tag
                v-for="tag in selectedContent.tags"
                :key="tag"
                class="tag-item"
              >
                {{ tag }}
              </el-tag>
            </div>
          </div>

          <template #footer>
            <div style="display: flex; justify-content: space-between; width: 100%;">
              <div>
                <el-button type="info" plain @click="openVersionHistoryDialog">
                  <el-icon><Refresh /></el-icon> 版本历史
                </el-button>
                <el-button type="warning" plain @click="saveCurrentAsVersion">
                  <el-icon><DocumentAdd /></el-icon> 保存为新版本
                </el-button>
              </div>
              <div>
                <el-button @click="contentDialogVisible = false">关闭</el-button>
                <el-button type="primary" @click="copyContent(selectedContent)">复制内容</el-button>
                <el-button type="success" @click="downloadContent(selectedContent)">下载</el-button>
              </div>
            </div>
          </template>
        </el-dialog>

        <!-- 模板库对话框 -->
        <el-dialog
          v-model="templateLibraryVisible"
          width="85%"
          top="5vh"
          destroy-on-close
          :close-on-click-modal="false"
          :show-close="false"
          class="template-library-dialog-wrapper"
        >
          <template #header="{ close }">
            <div class="template-dialog-header">
              <div class="header-left">
                <el-icon class="header-icon"><Collection /></el-icon>
                <span class="header-title">内容模板库</span>
                <el-tag size="small" type="info" effect="plain"
                  >快速开始创作</el-tag
                >
              </div>
              <el-button
                type="info"
                text
                circle
                class="close-btn"
                @click="close"
              >
                <el-icon :size="20"><Close /></el-icon>
              </el-button>
            </div>
          </template>
          <TemplateLibrary
            v-if="templateLibraryVisible"
            @apply="handleTemplateApply"
          />
        </el-dialog>

        <!-- 模板编辑器对话框 -->
        <el-dialog
          v-model="templateEditorVisible"
          width="80%"
          top="5vh"
          destroy-on-close
          :close-on-click-modal="false"
          :show-close="false"
          class="template-editor-dialog-wrapper"
        >
          <template #header="{ close }">
            <div class="template-dialog-header">
              <div class="header-left">
                <el-icon class="header-icon"><DocumentAdd /></el-icon>
                <span class="header-title">创建内容模板</span>
                <el-tag size="small" type="success" effect="plain"
                  >自定义模板</el-tag
                >
              </div>
              <el-button
                type="info"
                text
                circle
                class="close-btn"
                @click="close"
              >
                <el-icon :size="20"><Close /></el-icon>
              </el-button>
            </div>
          </template>
          <TemplateEditor
            v-if="templateEditorVisible"
            @success="handleTemplateCreateSuccess"
            @cancel="templateEditorVisible = false"
          />
        </el-dialog>

        <!-- 版本历史侧边栏 -->
        <transition name="slide-fade">
          <div
            v-if="versionSidebarVisible"
            class="version-sidebar-overlay"
            @click="closeVersionSidebar"
          >
            <div class="version-sidebar" @click.stop>
              <VersionHistory
                ref="versionHistoryRef"
                :content-id="currentContentId"
                @close="closeVersionSidebar"
                @restored="handleVersionRestored"
              />
            </div>
          </div>
        </transition>
      </div>
    </div>

    <!-- 右侧浮动工具栏 - Requirements 9.1, 9.2, 9.3: 精简为3个核心按钮 -->
    <div class="floating-toolbar">
      <el-tooltip
        content="模板库"
        placement="left"
        popper-class="floating-toolbar-tooltip"
      >
        <div class="toolbar-button" @click="openTemplateLibrary">
          <el-icon><Collection /></el-icon>
        </div>
      </el-tooltip>

      <el-tooltip
        content="快速生成"
        placement="left"
        popper-class="floating-toolbar-tooltip"
      >
        <div
          class="toolbar-button toolbar-button--primary"
          @click="generateContent"
        >
          <el-icon><MagicStick /></el-icon>
        </div>
      </el-tooltip>

      <el-tooltip
        content="帮助文档"
        placement="left"
        popper-class="floating-toolbar-tooltip"
      >
        <div class="toolbar-button" @click="showHelp">
          <el-icon><QuestionFilled /></el-icon>
        </div>
      </el-tooltip>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("AIGeneration");
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  MagicStick,
  Loading,
  Document,
  Folder,
  Collection,
  DocumentAdd,
  Close,
  Refresh,
  QuestionFilled,
} from "@element-plus/icons-vue";
import { formatDate, downloadFile } from "@/utils";
import { showSuccess, handleApiError } from "@/utils/error-handler";
import api from "@/api";

// 导入子组件
import DataSourceSelector from "./components/DataSourceSelector.vue";
import GenerationForm from "./components/GenerationForm.vue";
import GenerationResult from "./components/GenerationResult.vue";
import GenerationHistory from "./components/GenerationHistory.vue";
import VersionHistory from "@/components/VersionHistory.vue";
import TemplateLibrary from "@/components/TemplateLibrary.vue";
import TemplateEditor from "@/components/TemplateEditor.vue";
import ReturnToCreationCenter from "@/components/ReturnToCreationCenter.vue";
import ImageGenerationPanel from "./components/ImageGenerationPanel.vue";
import RichTextEditor from "@/components/RichTextEditor.vue";

// 导入composable
import { useAIGeneration } from "@/composables/useAIGeneration";
import { useRipple } from "@/composables/useRipple";

// 导入 workflow store - Requirements 2.1, 2.2, 2.3, 4.6
import { useWorkflowStore, DATA_CHANGE_EVENTS } from "@/stores/workflow";

// Active Tab
const activeTab = ref('text');

// 使用composable获取状态和方法
const {
  generating,
  optimizing,
  generateProgress,
  generateStatus,
  generateProgressText,
  generatedContent,
  availableDataSources,
  dataSourceLoading,
  historyData,
  historyLoading,
  generateForm,
  generateContent,
  optimizeContent,
  refreshDataSources,
  refreshHistory,
  saveContent,
  copyContent,
  deleteContent,
} = useAIGeneration();

// 使用 workflow store - Requirements 2.1, 2.2, 2.3, 4.6
const workflowStore = useWorkflowStore();
const route = useRoute();

// 事件订阅取消函数
let unsubscribeGenerationUpdate = null;

// 是否从创作中心跳转过来 - Requirements 2.3, 4.6
const fromCreationCenter = computed(
  () => route.query.from === "creation-center",
);

// 对话框状态
const contentDialogVisible = ref(false);
const selectedContent = ref(null);
const templateLibraryVisible = ref(false);
const templateEditorVisible = ref(false);

// 版本控制相关
const versionSidebarVisible = ref(false);
const currentContentId = ref(null);
const versionHistoryRef = ref(null);

// 选项数据
const contentTypes = ref([
  { label: "文章", value: "article" },
  { label: "新闻", value: "news" },
  { label: "博客", value: "blog" },
  { label: "产品介绍", value: "product" },
  { label: "营销文案", value: "marketing" },
  { label: "技术文档", value: "technical" },
]);

const writingStyles = ref([
  { label: "专业", value: "professional" },
  { label: "轻松", value: "casual" },
  { label: "正式", value: "formal" },
  { label: "创意", value: "creative" },
  { label: "幽默", value: "humorous" },
  { label: "学术", value: "academic" },
]);

const platforms = ref([
  { label: "微信公众号", value: "wechat" },
  { label: "微博", value: "weibo" },
  { label: "知乎", value: "zhihu" },
  { label: "今日头条", value: "toutiao" },
  { label: "小红书", value: "xiaohongshu" },
  { label: "抖音", value: "douyin" },
]);

/**
 * 移除数据源
 */
const removeDataSource = (sourceId) => {
  const index = generateForm.value.sourceDataIds.indexOf(sourceId);
  if (index > -1) {
    generateForm.value.sourceDataIds.splice(index, 1);
    ElMessage.success("已移除数据源");
  }
};

/**
 * 查看内容
 */
const viewContent = (content) => {
  selectedContent.value = content;
  contentDialogVisible.value = true;
};

/**
 * 编辑内容
 */
const editContent = (content) => {
  generateForm.value.contentType = content.contentType;
  generateForm.value.targetPlatform = content.platform;
  generateForm.value.wordCount = content.wordCount;
  generatedContent.value = { ...content };
  ElMessage.info("内容已加载到编辑器");
};

/**
 * 重新生成内容
 */
const regenerateContent = async (content) => {
  try {
    await ElMessageBox.confirm("确定要重新生成此内容吗？", "确认操作", {
      type: "warning",
    });

    generateForm.value.contentType = content.contentType;
    generateForm.value.targetPlatform = content.platform;
    generateForm.value.wordCount = content.wordCount;
    await generateContent();
  } catch {
    // 用户取消
  }
};

/**
 * 下载内容
 */
const downloadContent = (content) => {
  const title = content.title || "未命名内容";
  const contentText = content.content
    ? content.content.replace(/<[^>]*>/g, "")
    : "";
  const textContent = title + "\n\n" + contentText;
  downloadFile(textContent, `${title}.txt`, "text/plain");
  ElMessage.success("内容已下载");
};

/**
 * 打开模板库
 */
const openTemplateLibrary = () => {
  templateLibraryVisible.value = true;
  showSuccess("模板库已打开", ["选择合适的模板快速开始创作"]);
};

/**
 * 打开版本历史对话框
 */
const openVersionHistoryDialog = () => {
  if (!selectedContent.value || !selectedContent.value.id) return;
  currentContentId.value = selectedContent.value.id;
  versionSidebarVisible.value = true;
};

/**
 * 将当前编辑内容保存为新版本
 */
const saveCurrentAsVersion = async () => {
  if (!selectedContent.value || !selectedContent.value.id) return;
  
  try {
    const { value: versionName } = await ElMessageBox.prompt(
      "请为当前版本输入名称",
      "保存版本",
      {
        confirmButtonText: "保存",
        cancelButtonText: "取消",
        inputValue: `手动保存 - ${formatDate(new Date())}`,
        inputValidator: (val) => !!val.trim() || "版本名称不能为空",
      }
    );
    
    // 调用 API
    const res = await api.ai.saveVersion(selectedContent.value.id, {
      content: selectedContent.value.content,
      title: selectedContent.value.title,
      summary: selectedContent.value.summary || '',
      version_name: versionName,
      is_auto_save: false
    });
    
    if (res && res.success) {
      ElMessage.success("版本保存成功");
    } else {
      throw new Error(res?.message || "无有效返回");
    }
  } catch(e) {
    if (e !== 'cancel') {
      ElMessage.error(e.message || "存储版本时出错");
    }
  }
};

/**
 * 打开模板编辑器
 */
const openTemplateEditor = () => {
  templateEditorVisible.value = true;
  showSuccess("模板编辑器已打开", ["创建您的自定义模板"]);
};

/**
 * 保存为模板
 */
const saveAsTemplate = async () => {
  try {
    if (!generateForm.value.keywords || !generateForm.value.requirements) {
      ElMessage.warning("请先填写关键词和内容要求");
      return;
    }

    const { value: templateName } = await ElMessageBox.prompt(
      "请输入模板名称",
      "保存为模板",
      {
        confirmButtonText: "保存",
        cancelButtonText: "取消",
        inputPattern: /.+/,
        inputErrorMessage: "模板名称不能为空",
      },
    );

    if (!templateName) return;

    const { value: templateDescription } = await ElMessageBox.prompt(
      "请输入模板描述（可选）",
      "保存为模板",
      {
        confirmButtonText: "保存",
        cancelButtonText: "跳过",
        inputType: "textarea",
      },
    ).catch(() => ({ value: "" }));

    const templateData = {
      name: templateName,
      description:
        templateDescription ||
        `基于${getContentTypeLabel(generateForm.value.contentType)}的自定义模板`,
      template_content: generateForm.value.requirements,
      content_type: generateForm.value.contentType,
      style: generateForm.value.writingStyle,
      platform: generateForm.value.targetPlatform,
      tags: generateForm.value.keywords
        .split(",")
        .map((k) => k.trim())
        .filter((k) => k),
      variables: {},
      is_system: false,
    };

    const response = await api.templates.create(templateData);

    if (response && response.success) {
      ElMessage.success("模板保存成功！");
    } else {
      throw new Error("保存失败");
    }
  } catch (error) {
    if (error !== "cancel") {
      handleApiError(error, "保存模板");
      ElMessage.error("保存模板失败: " + (error?.message || "未知错误"));
    }
  }
};

/**
 * 应用模板
 */
const handleTemplateApply = async ({ template, variables }) => {
  try {
    templateLibraryVisible.value = false;

    if (template.content_type) {
      generateForm.value.contentType = template.content_type;
    }

    if (template.style) {
      generateForm.value.writingStyle = template.style;
    }

    if (template.target_platforms && template.target_platforms.length > 0) {
      generateForm.value.targetPlatform = template.target_platforms[0];
    } else if (template.platform) {
      generateForm.value.targetPlatform = template.platform;
    }

    if (template.tags && template.tags.length > 0) {
      if (Array.isArray(template.tags)) {
        generateForm.value.keywords = template.tags.join(", ");
      } else if (typeof template.tags === "string") {
        generateForm.value.keywords = template.tags;
      }
    }

    const requirementsParts = [];

    if (template.description) {
      requirementsParts.push(`模板说明: ${template.description}`);
    }

    if (variables && Object.keys(variables).length > 0) {
      const variablesText = Object.entries(variables)
        .map(([key, value]) => `${key}: ${value}`)
        .join("\n");
      requirementsParts.push(variablesText);
    }

    if (requirementsParts.length > 0) {
      generateForm.value.requirements = requirementsParts.join("\n\n");
    }

    ElMessage.success(`已应用模板：${template.name}`);
  } catch (error) {
    handleApiError(error, "应用模板");
  }
};

/**
 * 模板创建成功
 */
const handleTemplateCreateSuccess = () => {
  templateEditorVisible.value = false;
  ElMessage.success("模板创建成功！");
};

/**
 * 显示帮助文档
 */
const showHelp = () => {
  ElMessage.info("帮助文档功能开发中...");
};

/**
 * 切换版本历史侧边栏
 */
const toggleVersionSidebar = () => {
  versionSidebarVisible.value = !versionSidebarVisible.value;
  if (versionSidebarVisible.value) {
    showSuccess("版本历史已打开", ["您可以查看、对比和恢复历史版本"]);
  }
};

/**
 * 关闭版本历史侧边栏
 */
const closeVersionSidebar = () => {
  versionSidebarVisible.value = false;
};

/**
 * 版本恢复处理
 */
const handleVersionRestored = (restoredData) => {
  if (restoredData && selectedContent.value) {
    selectedContent.value.title = restoredData.title || selectedContent.value.title;
    selectedContent.value.content = restoredData.content || selectedContent.value.content;
    
    ElMessage.success("内容已恢复到所选版本，请记住另存新版本或原样保存");
    closeVersionSidebar();
  }
};

/**
 * 获取内容类型标签
 */
const getContentTypeLabel = (value) => {
  const type = contentTypes.value.find((t) => t.value === value);
  return type ? type.label : value;
};

/**
 * 获取平台标签
 */
const getPlatformLabel = (value) => {
  const platform = platforms.value.find((p) => p.value === value);
  return platform ? platform.label : value;
};

// 生命周期
onMounted(() => {
  refreshHistory();
  refreshDataSources();

  // Requirements 2.1, 2.2: 订阅数据变更事件，实现与创作中心的数据同步
  unsubscribeGenerationUpdate = workflowStore.subscribeToDataChange(
    DATA_CHANGE_EVENTS.GENERATION_COMPLETE,
    (event) => {
      // 当创作中心完成生成时，刷新独立页面的数据
      log.debug("收到生成完成事件:", event);
      refreshHistory();
    },
  );

  // Requirements 2.3, 4.6: 应用从创作中心传递的导航上下文
  if (fromCreationCenter.value && workflowStore.hasNavigationContext()) {
    workflowStore.applyNavigationContext("ai-generation");

    // 获取传递的上下文数据
    const navContext = workflowStore.getNavigationContext();
    if (navContext.context?.form) {
      // 应用表单数据
      Object.assign(generateForm.value, navContext.context.form);
    }

    // 显示来源提示
    ElMessage.info("已从创作中心继承工作上下文");
  }

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  const buttons = document.querySelectorAll('.ai-generation-container .el-button');
  buttons.forEach(button => {
    if (!button.classList.contains('ripple-container')) {
      button.classList.add('ripple-container');
      button.addEventListener('click', addRipple);
    }
  });
});

onBeforeUnmount(() => {
  // 清理工作已在composable中处理

  // 取消事件订阅
  if (unsubscribeGenerationUpdate) {
    unsubscribeGenerationUpdate();
  }
});
</script>

<style scoped>
/**
 * AI Generation Page Styles
 * 
 * 布局样式由统一布局系统提供 (unified-page-layout.css)
 * - .ai-generation-container: 容器样式
 * - .main-content-area: 主内容区域样式
 * - .floating-toolbar: 浮动工具栏样式
 * 
 * Requirements: 1.1, 1.2, 1.3, 3.1
 * See: frontend/src/styles/layout/unified-page-layout.css
 */

/* 页面根容器 - 背景由 page-background.css 统一管理 */
.ai-generation {
  min-height: 100vh;
}

/* 确保页面头部和各区域使用统一间距（gap已处理） */
.main-content-area > .page-header,
.main-content-area > .page-header-compact {
  margin-bottom: 0 !important;
}

.main-content-area > .el-card,
.main-content-area > .modern-card-compact {
  margin-bottom: 0 !important;
}

/* 内容详情对话框样式 */
.content-detail {
  padding: 20px;
}

.detail-header {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.detail-header h2 {
  margin: 0 0 12px 0;
  font-size: 24px;
  font-weight: 600;
}

.detail-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.meta-item {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.detail-content {
  line-height: 1.8;
  color: var(--el-text-color-regular);
}

.detail-tags {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-light);
}

.detail-tags h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
}

.tag-item {
  margin-right: 8px;
  margin-bottom: 8px;
}

/* 模板对话框样式 */
.template-dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
}

.template-dialog-header .header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.template-dialog-header .header-icon {
  font-size: 24px;
  color: var(--el-color-primary);
}

.template-dialog-header .header-title {
  font-size: 18px;
  font-weight: 600;
}

/* 版本历史侧边栏样式 */
.version-sidebar-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 2000;
  display: flex;
  justify-content: flex-end;
}

.version-sidebar {
  width: 600px;
  max-width: 90vw;
  background: var(--el-bg-color);
  box-shadow: -2px 0 8px rgba(0, 0, 0, 0.15);
  overflow-y: auto;
}

.slide-fade-enter-active,
.slide-fade-leave-active {
  transition: all 0.3s ease;
}

.slide-fade-enter-from,
.slide-fade-leave-to {
  opacity: 0;
}

.slide-fade-enter-from .version-sidebar,
.slide-fade-leave-to .version-sidebar {
  transform: translateX(100%);
}

/* 
 * 浮动工具栏样式
 * 
 * Requirements: 9.4 - 统一按钮尺寸（44px）和图标尺寸（20px）
 * Requirements: 3.1 - 垂直布局固定在右侧
 */
.floating-toolbar {
  position: fixed;
  right: 24px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  gap: 12px;
  z-index: 100;
}

.toolbar-button {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.toolbar-button .el-icon {
  font-size: 20px;
  color: var(--el-text-color-regular);
  transition: color 0.25s ease;
}

.toolbar-button:hover {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary-light-5);
  transform: translateX(-4px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.toolbar-button:hover .el-icon {
  color: var(--el-color-primary);
}

/* 主要操作按钮样式 */
.toolbar-button--primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.35);
}

.toolbar-button--primary .el-icon {
  color: #fff;
}

.toolbar-button--primary:hover {
  background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
  transform: translateX(-4px) scale(1.05);
  box-shadow: 0 6px 16px rgba(102, 126, 234, 0.45);
}

.toolbar-button--primary:hover .el-icon {
  color: #fff;
}

/* 深色主题 */
.dark .toolbar-button {
  background: rgba(30, 41, 59, 0.95);
  border-color: var(--el-border-color-darker);
}

.dark .toolbar-button:hover {
  background: rgba(102, 126, 234, 0.15);
  border-color: rgba(102, 126, 234, 0.4);
}

.dark .toolbar-button--primary {
  background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.4);
}

.dark .toolbar-button--primary:hover {
  background: linear-gradient(135deg, #6d28d9 0%, #9333ea 100%);
  box-shadow: 0 6px 16px rgba(124, 58, 237, 0.5);
}

/* 响应式调整 */
@media (max-width: 768px) {
  .floating-toolbar {
    right: 16px;
    bottom: 24px;
    top: auto;
    transform: none;
    flex-direction: row;
  }

  .toolbar-button:hover {
    transform: translateY(-4px);
  }

  .toolbar-button--primary:hover {
    transform: translateY(-4px) scale(1.05);
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button {
  position: relative;
  overflow: hidden;
}

.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>

<!-- 
  非scoped样式说明：
  - 浮动工具栏样式由 unified-page-layout.css 全局提供
  - 容器和主内容区域样式由 unified-page-layout.css 全局提供
  - 页面背景样式由 page-background.css 全局提供
  Requirements: 1.1, 1.2, 1.3, 3.1, 4.1, 4.2, 4.3
-->
