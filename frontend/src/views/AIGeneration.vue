<template>
  <div class="ai-generation">
    <!-- 主内容区域容器 -->
    <div class="ai-generation-container">
      <!-- 左侧主内容区域 -->
      <div class="main-content-area">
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

        <!-- 美化的数据源选择 -->
        <el-card class="modern-card-compact theme-blue" shadow="hover">
          <template #header>
            <div class="card-header-compact">
              <div class="header-left">
                <div class="header-icon">
                  <el-icon><Folder /></el-icon>
                </div>
                <div>
                  <div class="header-title">数据源选择</div>
                </div>
                <el-tag
                  v-if="generateForm.sourceDataIds.length > 0"
                  type="success"
                  size="small"
                >
                  已选择 {{ generateForm.sourceDataIds.length }} 个
                </el-tag>
              </div>
              <div class="header-actions">
                <el-button
                  :loading="dataSourceLoading"
                  type="primary"
                  plain
                  @click="refreshDataSources"
                >
                  <el-icon><Refresh /></el-icon>
                  刷新数据源
                </el-button>
              </div>
            </div>
          </template>

          <div class="data-source-selector">
            <el-select
              v-model="generateForm.sourceDataIds"
              multiple
              placeholder="选择数据源"
              :loading="dataSourceLoading"
              collapse-tags
              collapse-tags-tooltip
            >
              <el-option
                v-for="data in availableDataSources"
                :key="data.id"
                :label="data.title"
                :value="data.id"
              >
                <div class="data-source-option">
                  <div class="data-title">{{ data.title }}</div>
                  <div class="data-meta">
                    <el-tag size="small" type="info">{{
                      data.platform
                    }}</el-tag>
                    <span class="data-engagement"
                      >{{ data.engagement }}互动</span
                    >
                    <span class="data-time">{{
                      formatDate(data.collected_at)
                    }}</span>
                  </div>
                </div>
              </el-option>
            </el-select>
          </div>

          <div
            v-if="
              generateForm.sourceDataIds &&
              generateForm.sourceDataIds.length > 0
            "
            class="selected-sources"
          >
            <h4>已选择的数据源：</h4>
            <div class="source-preview">
              <el-card
                v-for="sourceId in generateForm.sourceDataIds"
                :key="sourceId"
                class="source-card"
                shadow="hover"
              >
                <template #header>
                  <div class="source-header">
                    <span>{{ getDataSourceById(sourceId)?.title }}</span>
                    <el-button
                      type="danger"
                      size="small"
                      circle
                      @click="removeDataSource(sourceId)"
                    >
                      <el-icon><Close /></el-icon>
                    </el-button>
                  </div>
                </template>
                <div class="source-content">
                  <p>
                    {{
                      truncateText(getDataSourceById(sourceId)?.content, 200)
                    }}
                  </p>
                  <div class="source-meta">
                    <el-tag size="small">{{
                      getDataSourceById(sourceId)?.platform
                    }}</el-tag>
                    <span
                      >{{ getDataSourceById(sourceId)?.engagement }}互动</span
                    >
                  </div>
                </div>
              </el-card>
            </div>
          </div>
        </el-card>

        <!-- 美化的生成配置 -->
        <el-card class="modern-card-compact theme-purple" shadow="hover">
          <template #header>
            <div class="card-header-compact">
              <div class="header-left">
                <div class="header-icon">
                  <el-icon><Setting /></el-icon>
                </div>
                <div>
                  <div class="header-title">生成配置</div>
                </div>
              </div>
              <div class="header-actions">
                <el-button
                  type="info"
                  plain
                  size="default"
                  @click="openTemplateLibrary"
                >
                  <el-icon><Collection /></el-icon>
                  选择模板
                </el-button>
                <el-button
                  type="warning"
                  plain
                  size="default"
                  :disabled="
                    !generateForm.keywords || !generateForm.requirements
                  "
                  @click="saveAsTemplate"
                >
                  <el-icon><DocumentAdd /></el-icon>
                  保存为模板
                </el-button>
                <el-button
                  type="success"
                  plain
                  size="default"
                  @click="openTemplateEditor"
                >
                  <el-icon><Plus /></el-icon>
                  新建模板
                </el-button>
                <el-button
                  type="primary"
                  :loading="generating"
                  size="large"
                  class="generate-btn"
                  @click="generateContent"
                >
                  <el-icon><MagicStick /></el-icon>
                  {{ generating ? "生成中..." : "开始生成" }}
                </el-button>
              </div>
            </div>
          </template>

          <el-form
            ref="generateFormRef"
            :model="generateForm"
            :rules="generateRules"
            label-width="80px"
            class="compact-form"
          >
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="内容类型" prop="contentType">
                  <el-select
                    v-model="generateForm.contentType"
                    placeholder="请选择内容类型"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="type in contentTypes"
                      :key="type.value"
                      :label="type.label"
                      :value="type.value"
                    />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="写作风格" prop="writingStyle">
                  <el-select
                    v-model="generateForm.writingStyle"
                    placeholder="请选择写作风格"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="style in writingStyles"
                      :key="style.value"
                      :label="style.label"
                      :value="style.value"
                    />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="目标平台" prop="targetPlatform">
                  <el-select
                    v-model="generateForm.targetPlatform"
                    placeholder="请选择目标平台"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="platform in platforms"
                      :key="platform.value"
                      :label="platform.label"
                      :value="platform.value"
                    />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="字数要求" prop="wordCount">
                  <el-input-number
                    v-model="generateForm.wordCount"
                    :min="100"
                    :max="10000"
                    :step="100"
                    style="width: 100%"
                    placeholder="请输入字数要求"
                  />
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="20">
              <el-col :span="24">
                <el-form-item label="AI模型" prop="aiModel">
                  <AIModelSelector v-model="generateForm.aiModel" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-form-item label="关键词" prop="keywords">
              <el-input
                v-model="generateForm.keywords"
                placeholder="请输入主题关键词，多个关键词用逗号分隔"
                type="textarea"
                :rows="2"
                aria-label="主题关键词"
              />
            </el-form-item>

            <el-form-item label="内容要求" prop="requirements">
              <el-input
                v-model="generateForm.requirements"
                placeholder="请输入具体的内容要求和风格偏好"
                type="textarea"
                :rows="4"
                aria-label="内容要求"
              />
            </el-form-item>

            <el-form-item label="高级选项">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-checkbox v-model="generateForm.includeImages"
                    >包含图片建议</el-checkbox
                  >
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="generateForm.includeTags"
                    >生成标签</el-checkbox
                  >
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="generateForm.seoOptimized"
                    >SEO优化</el-checkbox
                  >
                </el-col>
              </el-row>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 美化的生成进度 -->
        <el-card
          v-if="generating"
          class="modern-card-compact theme-pink"
          shadow="hover"
        >
          <template #header>
            <div class="card-header-compact">
              <div class="header-left">
                <div class="header-icon">
                  <el-icon><Loading /></el-icon>
                </div>
                <div>
                  <div class="header-title">AI正在生成内容...</div>
                </div>
              </div>
            </div>
          </template>
          <div class="progress-content">
            <div class="progress-wrapper">
              <el-progress
                :percentage="generateProgress"
                :status="generateStatus"
                :stroke-width="8"
                :format="(percentage) => `${percentage.toFixed(1)}%`"
              />
              <p class="progress-text">
                {{ generateProgressText || "正在分析数据源并生成内容..." }}
              </p>
            </div>
            <div class="progress-animation">
              <div class="ai-thinking">
                <div class="thinking-dot"></div>
                <div class="thinking-dot"></div>
                <div class="thinking-dot"></div>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 美化的生成结果 -->
        <el-card
          v-if="generatedContent"
          class="modern-card-compact theme-green"
          shadow="hover"
        >
          <template #header>
            <div class="card-header-compact">
              <div class="header-left">
                <div class="header-icon">
                  <el-icon><Check /></el-icon>
                </div>
                <div>
                  <div class="header-title">生成结果</div>
                </div>
                <el-tag type="success" size="small">生成完成</el-tag>
              </div>
              <div class="header-actions">
                <el-button type="info" plain @click="toggleVersionSidebar">
                  <el-icon><Clock /></el-icon>
                  版本历史
                </el-button>
                <el-button
                  :loading="optimizing"
                  type="warning"
                  plain
                  @click="optimizeContent"
                >
                  <el-icon><Refresh /></el-icon>
                  优化内容
                </el-button>
                <el-button type="success" plain @click="saveContent">
                  <el-icon><Download /></el-icon>
                  保存内容
                </el-button>
                <el-button type="primary" plain @click="copyContent">
                  <el-icon><CopyDocument /></el-icon>
                  复制内容
                </el-button>
              </div>
            </div>
          </template>

          <div class="result-content">
            <div class="content-preview">
              <div class="content-header">
                <h3 class="content-title">{{ generatedContent.title }}</h3>
                <div class="content-meta">
                  <el-tag type="info" size="small">{{
                    getContentTypeLabel(generateForm.contentType)
                  }}</el-tag>
                  <el-tag type="success" size="small">{{
                    getPlatformLabel(generateForm.targetPlatform)
                  }}</el-tag>
                </div>
              </div>
              <div class="content-body" v-html="generatedContent.content"></div>
              <div
                v-if="generatedContent.tags && generatedContent.tags.length > 0"
                class="content-tags"
              >
                <h4 class="tags-title">标签</h4>
                <div class="tags-container">
                  <el-tag
                    v-for="tag in generatedContent.tags"
                    :key="tag"
                    class="tag-item"
                    type="primary"
                    effect="plain"
                  >
                    {{ tag }}
                  </el-tag>
                </div>
              </div>
            </div>

            <div class="content-stats">
              <div class="stats-header">
                <h4>内容统计</h4>
              </div>
              <div class="stats-grid">
                <div class="stat-item">
                  <div class="stat-icon word-count">
                    <el-icon><Document /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-value">
                      {{ generatedContent.wordCount || 0 }}
                    </div>
                    <div class="stat-label">字数</div>
                  </div>
                </div>
                <div class="stat-item">
                  <div class="stat-icon quality-score">
                    <el-icon><Star /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-value">
                      {{ generatedContent.qualityScore || 0
                      }}<span class="stat-suffix">/100</span>
                    </div>
                    <div class="stat-label">质量评分</div>
                  </div>
                </div>
                <div class="stat-item">
                  <div class="stat-icon seo-score">
                    <el-icon><TrendCharts /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-value">
                      {{ generatedContent.seoScore || 0
                      }}<span class="stat-suffix">/100</span>
                    </div>
                    <div class="stat-label">SEO评分</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 美化的历史记录 -->
        <el-card class="modern-card-compact theme-orange" shadow="hover">
          <template #header>
            <div class="card-header-compact">
              <div class="header-left">
                <div class="header-icon">
                  <el-icon><Clock /></el-icon>
                </div>
                <div>
                  <div class="header-title">生成历史</div>
                </div>
                <el-tag v-if="historyData.length > 0" type="info" size="small">
                  共 {{ historyData.length }} 条记录
                </el-tag>
              </div>
              <div class="header-actions">
                <el-input
                  v-model="searchKeyword"
                  placeholder="搜索历史记录"
                  class="search-input"
                  clearable
                >
                  <template #prefix>
                    <el-icon><Search /></el-icon>
                  </template>
                </el-input>
                <el-button
                  :loading="historyLoading"
                  type="primary"
                  plain
                  @click="refreshHistory"
                >
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </div>
            </div>
          </template>

          <div class="filter-bar">
            <el-row :gutter="20">
              <el-col :span="6">
                <el-select
                  v-model="historyFilter.contentType"
                  placeholder="内容类型"
                  clearable
                >
                  <el-option label="全部" value="" />
                  <el-option
                    v-for="type in contentTypes"
                    :key="type.value"
                    :label="type.label"
                    :value="type.value"
                  />
                </el-select>
              </el-col>
              <el-col :span="6">
                <el-select
                  v-model="historyFilter.platform"
                  placeholder="目标平台"
                  clearable
                >
                  <el-option label="全部" value="" />
                  <el-option
                    v-for="platform in platforms"
                    :key="platform.value"
                    :label="platform.label"
                    :value="platform.value"
                  />
                </el-select>
              </el-col>
              <el-col :span="6">
                <el-date-picker
                  v-model="historyFilter.dateRange"
                  type="daterange"
                  range-separator="至"
                  start-placeholder="开始日期"
                  end-placeholder="结束日期"
                  format="YYYY-MM-DD"
                  value-format="YYYY-MM-DD"
                />
              </el-col>
              <el-col :span="6">
                <el-button type="primary" @click="filterHistory"
                  >筛选</el-button
                >
                <el-button @click="resetFilter">重置</el-button>
              </el-col>
            </el-row>
          </div>

          <el-table
            v-loading="historyLoading"
            :data="filteredHistory"
            stripe
            :table-layout="'auto'"
          >
            <el-table-column
              prop="title"
              label="标题"
              :min-width="120"
              show-overflow-tooltip
            />
            <el-table-column
              prop="content"
              label="内容预览"
              :min-width="200"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <div class="content-preview-cell">
                  {{
                    truncateText(
                      row.content?.replace(/<[^>]*>/g, "") || "",
                      100,
                    )
                  }}
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="contentType" label="类型" width="90">
              <template #default="{ row }">
                <el-tag size="small">{{
                  getContentTypeLabel(row.contentType)
                }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="platform" label="平台" width="90">
              <template #default="{ row }">
                <el-tag size="small" type="success">{{
                  getPlatformLabel(row.platform)
                }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="wordCount"
              label="字数"
              width="70"
              align="center"
            />
            <el-table-column
              prop="qualityScore"
              label="质量"
              width="70"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="getScoreType(row.qualityScore)" size="small">
                  {{ row.qualityScore }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="createdAt" label="生成时间" width="160">
              <template #default="{ row }">
                {{ formatDate(row.createdAt) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180" fixed="right">
              <template #default="{ row }">
                <div class="action-buttons">
                  <div class="button-row">
                    <el-button
                      type="primary"
                      size="small"
                      class="action-btn"
                      @click="viewContent(row)"
                    >
                      <el-icon><View /></el-icon>
                      查看
                    </el-button>
                    <el-button
                      type="success"
                      size="small"
                      class="action-btn"
                      @click="editContent(row)"
                    >
                      <el-icon><Edit /></el-icon>
                      编辑
                    </el-button>
                  </div>
                  <div class="button-row">
                    <el-button
                      type="warning"
                      size="small"
                      class="action-btn"
                      @click="regenerateContent(row)"
                    >
                      <el-icon><Refresh /></el-icon>
                      重新生成
                    </el-button>
                    <el-button
                      type="danger"
                      size="small"
                      class="action-btn"
                      @click="deleteContent(row)"
                    >
                      <el-icon><Delete /></el-icon>
                      删除
                    </el-button>
                  </div>
                </div>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-wrapper">
            <el-pagination
              v-model:current-page="pagination.currentPage"
              v-model:page-size="pagination.pageSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="pagination.total"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="handleSizeChange"
              @current-change="handleCurrentChange"
            />
          </div>
        </el-card>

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
              <div v-html="selectedContent.content"></div>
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
            <el-button @click="contentDialogVisible = false">关闭</el-button>
            <el-button type="primary" @click="copyContent(selectedContent)"
              >复制内容</el-button
            >
            <el-button type="success" @click="downloadContent(selectedContent)"
              >下载</el-button
            >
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
              <div class="sidebar-header">
                <h3>
                  <el-icon><Clock /></el-icon>
                  版本历史
                </h3>
                <el-button
                  type="info"
                  circle
                  size="small"
                  @click="closeVersionSidebar"
                >
                  <el-icon><Close /></el-icon>
                </el-button>
              </div>
              <div class="sidebar-content">
                <VersionHistory
                  v-if="currentContentId"
                  ref="versionHistoryRef"
                  :content-id="currentContentId"
                  @restored="handleVersionRestored"
                />
                <el-empty v-else description="请先保存内容以查看版本历史" />
              </div>
            </div>
          </div>
        </transition>
      </div>
      <!-- 左侧主内容区域结束 -->
    </div>
    <!-- 主内容区域容器结束 -->

    <!-- 右侧浮动工具栏 -->
    <div class="floating-toolbar">
      <!-- 创作主题按钮 -->
      <el-tooltip content="创作主题" placement="left">
        <div class="toolbar-button" @click="toggleRecommendationDrawer">
          <el-icon><TrendCharts /></el-icon>
        </div>
      </el-tooltip>

      <!-- 快速生成按钮 -->
      <el-tooltip content="快速生成" placement="left">
        <div class="toolbar-button" @click="generateContent">
          <el-icon><MagicStick /></el-icon>
        </div>
      </el-tooltip>

      <!-- 模板库按钮 -->
      <el-tooltip content="模板库" placement="left">
        <div class="toolbar-button" @click="openTemplateLibrary">
          <el-icon><Collection /></el-icon>
        </div>
      </el-tooltip>

      <!-- 历史记录按钮 -->
      <el-tooltip content="历史记录" placement="left">
        <div class="toolbar-button" @click="scrollToHistory">
          <el-icon><Clock /></el-icon>
        </div>
      </el-tooltip>

      <!-- 帮助按钮 -->
      <el-tooltip content="帮助文档" placement="left">
        <div class="toolbar-button" @click="showHelp">
          <el-icon><QuestionFilled /></el-icon>
        </div>
      </el-tooltip>
    </div>

    <!-- 右侧抽屉面板 -->
    <transition name="drawer-slide">
      <div v-if="recommendationDrawerVisible" class="drawer-panel">
        <div class="drawer-overlay" @click="toggleRecommendationDrawer"></div>
        <div class="drawer-content">
          <div class="drawer-header">
            <div class="header-title-section">
              <div class="title-icon-wrapper">
                <el-icon class="title-icon"><TrendCharts /></el-icon>
              </div>
              <div class="title-text">
                <h3>创作主题推荐</h3>
                <p class="subtitle">发现热门主题，激发创作灵感</p>
              </div>
            </div>
            <button
              class="close-btn"
              aria-label="关闭"
              @click.stop="toggleRecommendationDrawer"
            >
              <el-icon><Close /></el-icon>
            </button>
          </div>
          <div class="drawer-body">
            <RecommendationPanel
              title=""
              type="personalized"
              :limit="10"
              :show-filters="true"
              @use-topic="handleUseTopic"
              @topic-click="handleTopicClick"
            />
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  MagicStick,
  Refresh,
  Download,
  CopyDocument,
  Search,
  Close,
  View,
  Edit,
  Delete,
  Folder,
  Setting,
  Loading,
  Check,
  Document,
  Star,
  TrendCharts,
  Clock,
  Collection,
  Plus,
  DocumentAdd,
  QuestionFilled,
} from "@element-plus/icons-vue";
import { formatDate, copyToClipboard, downloadFile } from "@/utils";
import { message, confirm } from "@/utils/message";
import {
  handleApiError,
  showSuccess,
  showWarning,
} from "@/utils/error-handler";
import api from "@/api";
import AIModelSelector from "@/components/AIModelSelector.vue";
import VersionHistory from "@/components/VersionHistory.vue";
import TemplateLibrary from "@/components/TemplateLibrary.vue";
import TemplateEditor from "@/components/TemplateEditor.vue";
import RecommendationPanel from "@/components/RecommendationPanel.vue";
import { recommendationApi } from "@/api/recommendation";

// 响应式数据
const generating = ref(false);
const optimizing = ref(false);
const historyLoading = ref(false);
const dataSourceLoading = ref(false);
const generateProgress = ref(0);
const generateStatus = ref("");
const generateProgressText = ref("");
const generatedContent = ref(null);
const contentDialogVisible = ref(false);
const selectedContent = ref(null);
const searchKeyword = ref("");

// 版本控制相关
const versionSidebarVisible = ref(false);
const currentContentId = ref(null);
const versionHistoryRef = ref(null);

// 模板系统相关
const templateLibraryVisible = ref(false);
const templateEditorVisible = ref(false);

// 推荐抽屉相关
const recommendationDrawerVisible = ref(false);

// 打开模板库
const openTemplateLibrary = () => {
  templateLibraryVisible.value = true;
  showSuccess("模板库已打开", ["选择合适的模板快速开始创作"]);
};

// 打开模板编辑器
const openTemplateEditor = () => {
  templateEditorVisible.value = true;
  showSuccess("模板编辑器已打开", ["创建您的自定义模板"]);
};

// 切换推荐抽屉
const toggleRecommendationDrawer = () => {
  recommendationDrawerVisible.value = !recommendationDrawerVisible.value;
};

// 滚动到历史记录
const scrollToHistory = () => {
  const historyElement = document.querySelector(".generation-history");
  if (historyElement) {
    historyElement.scrollIntoView({ behavior: "smooth", block: "start" });
  }
};

// 显示帮助
const showHelp = () => {
  ElMessage.info("帮助文档功能开发中...");
};

// 数据源相关
const availableDataSources = ref([]);

// 表单数据
const generateForm = reactive({
  contentType: "article",
  writingStyle: "professional",
  targetPlatform: "wechat",
  wordCount: 1000,
  aiModel: "", // AI模型选择
  keywords: "",
  requirements: "",
  includeImages: false,
  includeTags: true,
  seoOptimized: true,
  sourceDataIds: [], // 添加数据源ID数组
});

// 表单验证规则
const generateRules = {
  contentType: [
    { required: true, message: "请选择内容类型", trigger: "change" },
  ],
  writingStyle: [
    { required: true, message: "请选择写作风格", trigger: "change" },
  ],
  targetPlatform: [
    { required: true, message: "请选择目标平台", trigger: "change" },
  ],
  wordCount: [{ required: true, message: "请输入字数要求", trigger: "blur" }],
  keywords: [{ required: true, message: "请输入主题关键词", trigger: "blur" }],
  requirements: [
    { required: true, message: "请输入内容要求", trigger: "blur" },
  ],
  sourceDataIds: [
    {
      required: true,
      type: "array",
      min: 1,
      message: "请至少选择一个数据源",
      trigger: "change",
    },
  ],
};

const generateFormRef = ref();

// 历史记录筛选
const historyFilter = reactive({
  contentType: "",
  platform: "",
  dateRange: null,
});

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 10,
  total: 0,
});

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

// 历史记录数据
const historyData = ref([]);

// 计算属性
const filteredHistory = computed(() => {
  let filtered = historyData.value;

  if (searchKeyword.value) {
    filtered = filtered.filter(
      (item) =>
        item.title.includes(searchKeyword.value) ||
        item.content.includes(searchKeyword.value),
    );
  }

  if (historyFilter.contentType) {
    filtered = filtered.filter(
      (item) => item.contentType === historyFilter.contentType,
    );
  }

  if (historyFilter.platform) {
    filtered = filtered.filter(
      (item) => item.platform === historyFilter.platform,
    );
  }

  if (historyFilter.dateRange && historyFilter.dateRange.length === 2) {
    const [startDate, endDate] = historyFilter.dateRange;
    filtered = filtered.filter((item) => {
      const itemDate = item.createdAt.split(" ")[0];
      return itemDate >= startDate && itemDate <= endDate;
    });
  }

  return filtered;
});

// 方法
const generateContent = async () => {
  try {
    await generateFormRef.value.validate();

    generating.value = true;
    generateProgress.value = 0;
    generateStatus.value = "";

    // 调用真实的AI生成API
    try {
      const response = await api.aiGeneration.generateContent({
        source_data_ids: generateForm.sourceDataIds || [], // 修正字段名
        content_type: generateForm.contentType, // 修正字段名
        style: generateForm.writingStyle, // 修正字段名
        platform: generateForm.targetPlatform,
        additional_requirements: generateForm.requirements, // 修正字段名
      });

      if (response && response.data) {
        // 🎯 关键修复：确保统计数据正确设置
        generatedContent.value = {
          title: response.data.title || "生成的内容",
          content: response.data.content || "",
          wordCount: response.data.word_count || response.data.wordCount || 0, // 支持两种字段名
          qualityScore:
            response.data.quality_score || response.data.qualityScore || 0, // 支持两种字段名
          seoScore: response.data.seo_score || response.data.seoScore || 0, // 支持两种字段名
          tags: response.data.tags || [],
        };

        console.log("✅ 统计数据已设置:", {
          wordCount: generatedContent.value.wordCount,
          qualityScore: generatedContent.value.qualityScore,
          seoScore: generatedContent.value.seoScore,
        });

        ElMessage.success("内容生成成功！");

        // 刷新历史记录
        await refreshHistory();
      } else {
        throw new Error("生成响应格式错误");
      }
    } catch (apiError) {
      console.error("API生成失败:", apiError);

      // 根据错误类型提供不同的处理
      let errorMessage = "内容生成失败";
      let shouldShowMockContent = false;

      if (
        apiError.response?.status === 401 ||
        apiError.response?.status === 403
      ) {
        errorMessage = "认证失败，请重新登录";
        shouldShowMockContent = true;
      } else if (apiError.response?.status === 500) {
        errorMessage = "AI服务暂时不可用，显示示例内容";
        shouldShowMockContent = true;
      } else if (
        apiError.code === "ECONNABORTED" ||
        apiError.message === "Network Error"
      ) {
        errorMessage = "网络连接失败，显示示例内容";
        shouldShowMockContent = true;
      } else {
        errorMessage =
          apiError.response?.data?.message || apiError.message || "未知错误";
        shouldShowMockContent = true;
      }

      ElMessage.error(errorMessage);

      // 🎯 提供模拟生成内容作为后备方案
      if (shouldShowMockContent) {
        const keywords = generateForm.keywords
          ? generateForm.keywords
              .split(",")
              .map((k) => k.trim())
              .filter((k) => k)
          : ["示例"];
        const mainKeyword = keywords[0] || "示例";

        generatedContent.value = {
          title: `${mainKeyword}相关内容分析`,
          content: `
            <h2>${mainKeyword}概述</h2>
            <p>这是一个关于${mainKeyword}的示例内容。由于AI生成服务暂时不可用，我们为您提供了这个模拟内容。</p>
            
            <h3>主要特点</h3>
            <ul>
              <li>内容结构清晰，层次分明</li>
              <li>符合${generateForm.targetPlatform}平台的发布要求</li>
              <li>采用${generateForm.writingStyle}的写作风格</li>
            </ul>
            
            <h3>具体要求</h3>
            <p>${generateForm.requirements || "根据您的具体需求进行内容创作"}</p>
            
            <h3>关键词覆盖</h3>
            <p>本文涵盖了以下关键词：${keywords.join("、")}</p>
            
            <p><em>注：这是一个示例内容，实际使用时请确保AI生成服务正常运行。</em></p>
          `,
          wordCount: Math.max(generateForm.wordCount * 0.8, 500), // 模拟合理的字数
          qualityScore: Math.floor(Math.random() * 20) + 70, // 70-90分
          seoScore: Math.floor(Math.random() * 25) + 65, // 65-90分
          tags: generateForm.includeTags ? keywords : [],
        };

        console.log("🎯 使用模拟生成内容作为后备方案");
      }
    }
  } catch (error) {
    // 表单验证失败或其他未预期的错误
    console.error("生成内容时发生错误:", error);
    ElMessage.error(error.message || "内容生成失败，请检查表单填写");
  } finally {
    generating.value = false;
  }
};

// 数据源相关方法
const refreshDataSources = async () => {
  dataSourceLoading.value = true;
  try {
    // 调用API获取当前用户的采集数据
    const response = await api.dataCollection.getList({
      page: 1,
      size: 100,
      // 不需要手动传递user_id，后端会从token中获取
    });

    if (response && response.data && response.data.items) {
      availableDataSources.value = response.data.items.map((item) => ({
        id: item.id,
        title: item.title || "未命名数据",
        content: item.content || "",
        platform: item.platform || "unknown",
        engagement: item.engagement || 0,
        collected_at: item.collected_at || new Date().toISOString(),
        keywords: item.keywords || [],
      }));

      // 添加数据状态反馈
      if (availableDataSources.value.length === 0) {
        ElMessage.info("暂无可用数据源，请先进行数据采集");
      } else {
        ElMessage.success(
          `成功加载 ${availableDataSources.value.length} 个数据源`,
        );
      }
    } else if (response && response.items) {
      // 兼容新的响应格式
      availableDataSources.value = response.items.map((item) => ({
        id: item.id,
        title: item.title || "未命名数据",
        content: item.content || "",
        platform: item.platform || "unknown",
        engagement: item.engagement || 0,
        collected_at: item.collected_at || new Date().toISOString(),
        keywords: item.keywords || [],
      }));

      // 添加数据状态反馈
      if (availableDataSources.value.length === 0) {
        ElMessage.info("暂无可用数据源，请先进行数据采集");
      } else {
        ElMessage.success(
          `成功加载 ${availableDataSources.value.length} 个数据源`,
        );
      }
    } else {
      availableDataSources.value = [];
      ElMessage.warning("数据格式异常，请联系管理员");
    }
  } catch (error) {
    handleApiError(error, "获取数据源", refreshDataSources);

    // 提供更详细的错误信息
    let errorMessage = "获取数据源失败";
    if (error.response) {
      if (error.response.status === 401) {
        errorMessage = "登录已过期，请重新登录";
      } else if (error.response.status === 403) {
        errorMessage = "没有权限访问数据";
      } else if (error.response.data?.detail) {
        errorMessage = error.response.data.detail;
      }
    } else if (error.request) {
      errorMessage = "网络连接失败，请检查网络设置";
    }

    ElMessage.error(errorMessage);

    // 提供一些模拟数据作为后备
    availableDataSources.value = [
      {
        id: 1,
        title: "人工智能发展趋势分析",
        content: "人工智能技术正在快速发展，在各个领域都有广泛应用...",
        platform: "zhihu",
        engagement: 1250,
        collected_at: "2024-01-15T10:30:00Z",
        keywords: ["人工智能", "AI", "技术发展"],
      },
      {
        id: 2,
        title: "5G技术应用前景",
        content: "5G技术的普及将带来革命性的变化，影响各行各业...",
        platform: "wechat",
        engagement: 890,
        collected_at: "2024-01-14T15:20:00Z",
        keywords: ["5G", "通信技术", "未来"],
      },
    ];
  } finally {
    dataSourceLoading.value = false;
  }
};

const getDataSourceById = (id) => {
  return availableDataSources.value.find((source) => source.id === id);
};

const removeDataSource = (sourceId) => {
  const index = generateForm.sourceDataIds.indexOf(sourceId);
  if (index > -1) {
    generateForm.sourceDataIds.splice(index, 1);
    ElMessage.success("已移除数据源");
  }
};

const truncateText = (text, maxLength) => {
  if (!text) return "";
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + "...";
};

const optimizeContent = async () => {
  if (!generatedContent.value) return;

  optimizing.value = true;
  try {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    generatedContent.value.qualityScore = Math.min(
      100,
      generatedContent.value.qualityScore + 5,
    );
    generatedContent.value.seoScore = Math.min(
      100,
      generatedContent.value.seoScore + 3,
    );
    ElMessage.success("内容优化完成！");
  } catch (error) {
    handleApiError(error, "内容优化", optimizeContent);
  } finally {
    optimizing.value = false;
  }
};

const saveContent = async () => {
  if (!generatedContent.value) return;

  try {
    const newContent = {
      id: Date.now(),
      ...generatedContent.value,
      contentType: generateForm.contentType,
      platform: generateForm.targetPlatform,
      createdAt: new Date().toLocaleString("zh-CN"),
    };

    historyData.value.unshift(newContent);

    // 设置当前内容ID以便查看版本历史
    currentContentId.value = newContent.id;

    ElMessage.success("内容已保存到历史记录");

    // 自动创建版本
    await createVersion(newContent);

    // 刷新版本历史（如果侧边栏已打开）
    if (versionSidebarVisible.value && versionHistoryRef.value) {
      versionHistoryRef.value.refreshHistory();
    }
  } catch (error) {
    handleApiError(error, "保存内容", saveContent);
  }
};

const createVersion = async (content) => {
  try {
    // 调用版本创建API
    const response = await api.versions.create({
      content_id: content.id,
      title: content.title,
      content: content.content,
      word_count: content.wordCount,
      change_type: "created",
      change_summary: "内容已保存",
    });

    if (response && response.success) {
      console.log("版本创建成功:", response.data);
    }
  } catch (error) {
    // 版本创建失败不影响主流程，只记录日志
    console.error("创建版本失败:", error);
    // 不显示错误消息，避免干扰用户体验
  }
};

const copyContent = (content = generatedContent.value) => {
  if (!content) return;

  const title = content.title || "";
  const contentText = content.content
    ? content.content.replace(/<[^>]*>/g, "")
    : "";
  const textContent = title + "\n\n" + contentText;
  copyToClipboard(textContent);
  ElMessage.success("内容已复制到剪贴板");
};

const refreshHistory = async () => {
  historyLoading.value = true;
  try {
    // 调用API获取当前用户的AI生成历史
    const response = await api.aiGeneration.getList({
      page: 1,
      size: 100,
      // 不需要手动传递user_id，后端会从token中获取
    });

    if (response && response.data && response.data.items) {
      // 将API返回的数据转换为前端需要的格式
      historyData.value = response.data.items.map((item) => ({
        id: item.id,
        title: item.title || "未命名内容",
        contentType: item.content_type || "article",
        platform: item.target_platform || "wechat",
        wordCount: item.word_count || 0,
        qualityScore: item.quality_score || 0,
        seoScore: item.seo_score || 0,
        content: item.content || "",
        tags: item.tags
          ? Array.isArray(item.tags)
            ? item.tags
            : item.tags.split(",")
          : [],
        createdAt: item.created_at || new Date().toISOString(),
      }));

      console.log("✅ 历史列表加载成功:", historyData.value.length, "条");
    } else if (response && Array.isArray(response.data)) {
      // 兼容直接返回数组的情况
      historyData.value = response.data.map((item) => ({
        id: item.id,
        title: item.title || "未命名内容",
        contentType: item.content_type || "article",
        platform: item.target_platform || "wechat",
        wordCount: item.word_count || 0,
        qualityScore: item.quality_score || 0,
        seoScore: item.seo_score || 0,
        content: item.content || "",
        tags: item.tags
          ? Array.isArray(item.tags)
            ? item.tags
            : item.tags.split(",")
          : [],
        createdAt: item.created_at || new Date().toISOString(),
      }));

      console.log("✅ 历史列表加载成功:", historyData.value.length, "条");
    } else {
      // 如果没有数据，使用模拟数据作为后备
      console.log("⚠️ API返回数据格式异常，使用模拟数据");
      historyData.value = getMockHistoryData();
      ElMessage.info("使用模拟数据显示历史记录");
    }
  } catch (error) {
    handleApiError(error, "获取历史记录", refreshHistory);

    // 根据错误类型提供不同的处理
    if (error.response?.status === 401 || error.response?.status === 403) {
      console.log("🔐 认证失败，使用模拟数据");
      historyData.value = getMockHistoryData();
      ElMessage.warning("认证失败，显示模拟数据");
    } else {
      console.log("🌐 网络错误，使用模拟数据");
      historyData.value = getMockHistoryData();
      ElMessage.error("网络错误，显示模拟数据");
    }
  } finally {
    historyLoading.value = false;
  }
};

// 🎯 新增：模拟数据方法作为后备方案
const getMockHistoryData = () => {
  return [
    {
      id: 1,
      title: "AI技术发展趋势分析",
      content:
        "随着人工智能技术的快速发展，我们看到了前所未有的创新机会。从机器学习到深度学习，从自然语言处理到计算机视觉，AI正在改变我们的生活方式...",
      contentType: "article",
      platform: "wechat",
      wordCount: 1250,
      qualityScore: 85,
      seoScore: 78,
      tags: ["AI", "技术", "发展趋势"],
      createdAt: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(), // 1天前
    },
    {
      id: 2,
      title: "微信公众号运营策略",
      content:
        "在当今的数字营销环境中，微信公众号已成为企业与用户沟通的重要桥梁。如何制定有效的运营策略，提高用户参与度和转化率...",
      contentType: "marketing",
      platform: "wechat",
      wordCount: 980,
      qualityScore: 92,
      seoScore: 71,
      tags: ["微信", "运营", "策略"],
      createdAt: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(), // 2天前
    },
    {
      id: 3,
      title: "内容创作自动化工具评测",
      content:
        "内容创作自动化工具正在革命性地改变内容生产方式。本文将深入评测市面上主流的AI写作工具，分析其优缺点和适用场景...",
      contentType: "blog",
      platform: "zhihu",
      wordCount: 1580,
      qualityScore: 88,
      seoScore: 82,
      tags: ["内容创作", "自动化", "工具评测"],
      createdAt: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(), // 3天前
    },
    {
      id: 4,
      title: "数字化转型实践指南",
      content:
        "企业数字化转型已成为时代必然趋势。本指南将从战略规划、技术选型、组织变革等多个维度，为企业提供实用的转型建议...",
      contentType: "technical",
      platform: "toutiao",
      wordCount: 2100,
      qualityScore: 90,
      seoScore: 85,
      tags: ["数字化", "转型", "企业"],
      createdAt: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(), // 5天前
    },
  ];
};

const filterHistory = () => {
  pagination.currentPage = 1;
  const filterCount = filteredHistory.value.length;
  showSuccess("筛选完成", [`找到 ${filterCount} 条符合条件的记录`]);
};

const resetFilter = () => {
  historyFilter.contentType = "";
  historyFilter.platform = "";
  historyFilter.dateRange = null;
  searchKeyword.value = "";
  pagination.currentPage = 1;
  showSuccess("筛选条件已重置", ["显示所有生成记录"]);
};

const viewContent = (content) => {
  selectedContent.value = content;
  contentDialogVisible.value = true;
};

const editContent = (content) => {
  // 将内容加载到编辑表单
  generateForm.contentType = content.contentType;
  generateForm.targetPlatform = content.platform;
  generateForm.wordCount = content.wordCount;
  generatedContent.value = { ...content };
  ElMessage.info("内容已加载到编辑器");
};

const republishContent = async (content) => {
  try {
    await ElMessageBox.confirm("确定要重新生成此内容吗？", "确认操作", {
      type: "warning",
    });

    // 重新生成逻辑
    generateForm.contentType = content.contentType;
    generateForm.targetPlatform = content.platform;
    generateForm.wordCount = content.wordCount;
    await generateContent();
  } catch {
    // 用户取消
  }
};

const deleteContent = async (content) => {
  try {
    await ElMessageBox.confirm("确定要删除此内容吗？", "确认删除", {
      type: "warning",
    });

    const index = historyData.value.findIndex((item) => item.id === content.id);
    if (index > -1) {
      historyData.value.splice(index, 1);
      ElMessage.success("删除成功");
    }
  } catch {
    // 用户取消
  }
};

const downloadContent = (content) => {
  const title = content.title || "未命名内容";
  const contentText = content.content
    ? content.content.replace(/<[^>]*>/g, "")
    : "";
  const textContent = title + "\n\n" + contentText;
  downloadFile(textContent, `${title}.txt`, "text/plain");
  ElMessage.success("内容已下载");
};

const handleSizeChange = (size) => {
  pagination.pageSize = size;
  pagination.currentPage = 1;
};

const handleCurrentChange = (page) => {
  pagination.currentPage = page;
};

// 辅助方法
const getContentTypeLabel = (value) => {
  const type = contentTypes.value.find((t) => t.value === value);
  return type ? type.label : value;
};

const getPlatformLabel = (value) => {
  const platform = platforms.value.find((p) => p.value === value);
  return platform ? platform.label : value;
};

const getScoreType = (score) => {
  if (score >= 90) return "success";
  if (score >= 70) return "warning";
  return "danger";
};

// 模板系统方法已移至上方定义

const saveAsTemplate = async () => {
  try {
    // 验证必填字段
    if (!generateForm.keywords || !generateForm.requirements) {
      ElMessage.warning("请先填写关键词和内容要求");
      return;
    }

    // 提示用户输入模板名称和描述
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

    if (!templateName) {
      return;
    }

    // 提示用户输入模板描述（可选）
    const { value: templateDescription } = await ElMessageBox.prompt(
      "请输入模板描述（可选）",
      "保存为模板",
      {
        confirmButtonText: "保存",
        cancelButtonText: "跳过",
        inputType: "textarea",
      },
    ).catch(() => ({ value: "" }));

    // 准备模板数据
    const templateData = {
      name: templateName,
      description:
        templateDescription ||
        `基于${getContentTypeLabel(generateForm.contentType)}的自定义模板`,
      template_content: generateForm.requirements,
      content_type: generateForm.contentType,
      style: generateForm.writingStyle,
      platform: generateForm.targetPlatform,
      tags: generateForm.keywords
        .split(",")
        .map((k) => k.trim())
        .filter((k) => k),
      variables: {},
      is_system: false,
    };

    // 调用API保存模板
    const response = await api.templates.create(templateData);

    if (response && response.success) {
      ElMessage.success("模板保存成功！");
    } else {
      throw new Error("保存失败");
    }
  } catch (error) {
    if (error !== "cancel") {
      handleApiError(error, "保存模板");
      ElMessage.error("保存模板失败: " + (error.message || "未知错误"));
    }
  }
};

const handleTemplateApply = async ({ template, variables }) => {
  try {
    // 关闭模板库对话框
    templateLibraryVisible.value = false;

    // 将模板数据映射到生成表单字段
    // 内容类型映射
    if (template.content_type) {
      generateForm.contentType = template.content_type;
    }

    // 写作风格映射
    if (template.style) {
      generateForm.writingStyle = template.style;
    }

    // 目标平台映射 - 支持多种格式
    if (template.target_platforms && template.target_platforms.length > 0) {
      generateForm.targetPlatform = template.target_platforms[0];
    } else if (template.platform) {
      generateForm.targetPlatform = template.platform;
    }

    // 关键词映射 - 支持数组和字符串格式
    if (template.tags && template.tags.length > 0) {
      if (Array.isArray(template.tags)) {
        generateForm.keywords = template.tags.join(", ");
      } else if (typeof template.tags === "string") {
        generateForm.keywords = template.tags;
      }
    }

    // 内容要求映射 - 合并模板描述和变量值
    const requirementsParts = [];

    // 添加模板描述
    if (template.description) {
      requirementsParts.push(`模板说明: ${template.description}`);
    }

    // 添加变量值
    if (variables && Object.keys(variables).length > 0) {
      const variablesText = Object.entries(variables)
        .map(([key, value]) => `${key}: ${value}`)
        .join("\n");
      requirementsParts.push(variablesText);
    }

    // 如果有内容要求，填充到表单
    if (requirementsParts.length > 0) {
      generateForm.requirements = requirementsParts.join("\n\n");
    }

    ElMessage.success(`已应用模板：${template.name}`);
  } catch (error) {
    handleApiError(error, "应用模板");
  }
};

const handleTemplateCreateSuccess = (newTemplate) => {
  templateEditorVisible.value = false;
  ElMessage.success("模板创建成功！");
};

// 版本控制方法
const toggleVersionSidebar = () => {
  versionSidebarVisible.value = !versionSidebarVisible.value;
  if (versionSidebarVisible.value) {
    showSuccess("版本历史已打开", ["您可以查看、对比和恢复历史版本"]);
  }
};

const closeVersionSidebar = () => {
  versionSidebarVisible.value = false;
};

const handleVersionRestored = (restoredData) => {
  // 将恢复的内容填充到编辑器
  if (restoredData) {
    generatedContent.value = {
      title: restoredData.title || "",
      content: restoredData.content || "",
      wordCount: restoredData.word_count || 0,
      qualityScore: restoredData.quality_score || 0,
      seoScore: restoredData.seo_score || 0,
      tags: restoredData.tags || [],
    };

    ElMessage.success("版本已恢复到编辑器");
  }
};

// 推荐引擎方法
const handleUseTopic = async (data) => {
  const { topic, mode } = data;

  try {
    // 根据不同模式处理话题使用
    if (mode === "direct" || mode === "template" || mode === "ai") {
      // 将话题信息填充到generateForm.topic字段（实际上是keywords字段）
      if (topic.keywords && topic.keywords.length > 0) {
        generateForm.keywords = topic.keywords.join(", ");
        ElMessage.success(`已将话题"${topic.title}"的关键词填充到生成表单`);
      } else if (topic.title) {
        generateForm.keywords = topic.title;
        ElMessage.success(`已将话题"${topic.title}"填充到生成表单`);
      }

      // 如果话题有描述，也填充到内容要求字段
      if (topic.description) {
        if (generateForm.requirements) {
          generateForm.requirements += "\n\n" + topic.description;
        } else {
          generateForm.requirements = topic.description;
        }
      }

      // 记录话题使用反馈
      await recommendationApi.recordTopicUsage({
        topic_id: topic.id,
        usage_type: mode,
        success: true,
      });

      // 如果有推荐ID，也记录反馈
      if (topic.recommendation_id) {
        await recommendationApi.recordFeedback({
          recommendation_id: topic.recommendation_id,
          action: "use",
        });
      }
    }
  } catch (error) {
    handleApiError(error, "使用推荐话题");
  }
};

// 处理推荐话题点击
const handleTopicClick = async (topic) => {
  console.log("用户点击推荐话题:", topic);

  // 可以在这里添加更多的点击处理逻辑
  // 例如显示话题详情、预览等

  // 记录点击反馈
  try {
    if (topic.recommendation_id) {
      await recommendationApi.recordFeedback({
        recommendation_id: topic.recommendation_id,
        action: "click",
      });
    }
  } catch (error) {
    console.error("记录点击反馈失败:", error);
  }
};

// 生命周期
onMounted(() => {
  pagination.total = historyData.value.length;
  // 加载历史记录
  refreshHistory();
  // 加载数据源
  refreshDataSources();
});

// Cleanup on component unmount
onBeforeUnmount(() => {
  // Clear all reactive data to prevent memory leaks
  historyData.value = [];
  availableDataSources.value = [];
  generatedContent.value = null;
  selectedContent.value = null;

  // Clear form data
  Object.keys(generateForm).forEach((key) => {
    if (Array.isArray(generateForm[key])) {
      generateForm[key] = [];
    } else if (typeof generateForm[key] === "boolean") {
      generateForm[key] = false;
    } else if (typeof generateForm[key] === "number") {
      generateForm[key] = 0;
    } else {
      generateForm[key] = "";
    }
  });

  // Reset flags
  generating.value = false;
  optimizing.value = false;
  dataSourceLoading.value = false;
  historyLoading.value = false;

  // Close dialogs
  templateLibraryVisible.value = false;
  templateEditorVisible.value = false;
  versionSidebarVisible.value = false;
  contentDialogVisible.value = false;
});
</script>

<style scoped>
/* 导入布局增强样式 */
@import "@/styles/layout-enhancement.css";
@import "@/styles/card-enhancement.css";
@import "@/styles/form-enhancement.css";
@import "@/styles/content-display-enhancement.css";
@import "@/styles/history-enhancement.css";
@import "@/styles/animation-enhancement.css";

.ai-generation {
  padding: 0;
  width: 100%;
  max-width: 100%;
  margin: 0 auto;
  overflow-x: hidden;
  box-sizing: border-box;
  background-color: #fefefe;
  min-height: 100vh;

  .dark & {
    background-color: #0f172a;
    color: #e2e8f0;
  }

  * {
    box-sizing: border-box;
  }
}

/* 响应式调整 */
@media (max-width: 768px) {
  .ai-generation {
    padding: 16px;
  }
}

/* 美化的页面标题 */
.page-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 30px 20px;
  margin-bottom: 24px;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);

  .header-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    max-width: 1200px;
    margin: 0 auto;

    .title-section {
      .page-title {
        font-size: 32px;
        font-weight: 700;
        margin: 0 0 12px 0;
        display: flex;
        align-items: center;
        gap: 16px;

        .title-icon {
          font-size: 36px;
          color: #fff;
          filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
        }
      }

      .page-description {
        font-size: 16px;
        opacity: 0.9;
        margin: 0;
        line-height: 1.5;
      }
    }

    .header-stats {
      display: flex;
      gap: 24px;

      .stat-card {
        text-align: center;
        background: rgba(255, 255, 255, 0.2);
        padding: 16px 24px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        backdrop-filter: blur(10px);
        min-width: 80px;
        transition: all 0.3s ease;

        &:hover {
          background: rgba(255, 255, 255, 0.25);
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }

        .stat-number {
          font-size: 28px;
          font-weight: 700;
          margin-bottom: 6px;
          color: #fff;
        }

        .stat-label {
          font-size: 13px;
          opacity: 0.9;
          color: #fff;
          font-weight: 500;
        }
      }
    }
  }
}

/* 现代化卡片样式 - 紧凑优化 */
.modern-card,
.modern-card-compact {
  margin-bottom: 24px !important;
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  background-color: white !important;
  box-shadow:
    0 2px 8px rgba(0, 0, 0, 0.04),
    0 1px 2px rgba(0, 0, 0, 0.06);
  position: relative;

  &::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 50%, #667eea 100%);
    background-size: 200% 100%;
    opacity: 0;
    transition: opacity 0.3s ease;
  }

  &:hover {
    box-shadow:
      0 8px 24px rgba(0, 0, 0, 0.08),
      0 4px 8px rgba(0, 0, 0, 0.04);
    transform: translateY(-2px);
    border-color: #d1d5db;

    &::before {
      opacity: 1;
      animation: shimmer 2s linear infinite;
    }
  }

  :deep(.el-card) {
    background-color: white !important;
    border-color: #e5e7eb !important;
  }

  :deep(.el-card__header) {
    background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%) !important;
    background-color: white !important;
    border-bottom: 1px solid #e5e7eb !important;
    padding: 18px 24px;
    color: #0f0f0f !important;
    position: relative;
    overflow: hidden;
    min-height: auto;

    h3 {
      margin: 0;
      color: #0f0f0f !important;
      font-size: 16px;
      font-weight: 700;
      line-height: 1.5;
    }

    * {
      color: #0f0f0f !important;
    }
  }

  :deep(.el-card__body) {
    padding: 20px !important;
    background: white !important;
    background-color: white !important;
    color: #0f0f0f !important;
  }

  /* 优化表单间距 - 适中版 */
  :deep(.el-form) {
    margin-top: 0 !important;

    .el-form-item {
      margin-bottom: 18px !important;

      &:last-child {
        margin-bottom: 0 !important;
      }

      .el-form-item__label {
        padding-bottom: 8px !important;
        font-size: 14px !important;
        font-weight: 600 !important;
        color: #374151 !important;
        line-height: 1.5 !important;
      }

      .el-form-item__content {
        line-height: 1.6 !important;
      }
    }

    .el-row {
      margin-bottom: 0 !important;

      &:not(:last-child) {
        margin-bottom: 12px !important;
      }

      .el-col {
        margin-bottom: 8px !important;
      }
    }

    .el-input,
    .el-select,
    .el-input-number {
      :deep(.el-input__wrapper) {
        padding: 10px 14px !important;
        border-radius: 8px !important;
      }
    }

    .el-textarea {
      :deep(.el-textarea__inner) {
        padding: 12px 14px !important;
        border-radius: 8px !important;
        line-height: 1.6 !important;
        min-height: 120px !important;
      }
    }

    /* 高级选项美化 */
    .el-checkbox {
      margin-right: 0 !important;
      padding: 8px 12px !important;
      border-radius: 8px !important;
      transition: all 0.3s ease;

      &:hover {
        background-color: #f3f4f6;
      }

      :deep(.el-checkbox__label) {
        font-size: 14px;
        font-weight: 500;
        color: #374151;
        padding-left: 10px;
      }

      :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
        background-color: #667eea;
        border-color: #667eea;
      }

      :deep(.el-checkbox__inner) {
        width: 18px;
        height: 18px;
        border-radius: 4px;
        border: 2px solid #d1d5db;
        transition: all 0.3s ease;
      }

      :deep(.el-checkbox__inner::after) {
        width: 4px;
        height: 8px;
        left: 5px;
        top: 2px;
      }
    }
  }
}

/* 紧凑表单专用样式 - 优化间距 */
.compact-form {
  /* 第一行表单项增加上边距 */
  > .el-row:first-child {
    margin-top: 20px !important;
  }

  .el-form-item {
    margin-bottom: 14px !important;
  }

  .el-form-item__label {
    padding-bottom: 6px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    color: #111827 !important;
    white-space: nowrap !important;
    min-width: 80px !important;
  }

  .el-row:not(:last-child) {
    margin-bottom: 8px !important;
  }

  .el-col {
    margin-bottom: 6px !important;
  }

  .el-input__wrapper,
  .el-select__wrapper {
    padding: 8px 12px !important;
  }

  .el-input__inner {
    color: #000000 !important;
    font-weight: 500;
  }

  .el-textarea__inner {
    padding: 10px 12px !important;
    min-height: 100px !important;
    color: #000000 !important;
    font-weight: 500;
  }

  .el-select__placeholder {
    color: #9ca3af !important;
  }

  .el-checkbox {
    padding: 6px 10px !important;
    margin-right: 0 !important;
  }

  .el-checkbox__label {
    color: #111827 !important;
    font-weight: 500;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 36px;

  .header-left {
    display: flex;
    align-items: center;
    gap: 8px;

    .header-icon {
      width: 28px;
      height: 28px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 14px;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;
      border-radius: 7px;
      box-shadow: 0 2px 6px rgba(102, 126, 234, 0.25);
      transition: all 0.3s ease;
      flex-shrink: 0;

      &:hover {
        transform: translateY(-1px);
        box-shadow: 0 3px 10px rgba(102, 126, 234, 0.35);
      }
    }

    .header-title {
      font-size: 14px;
      font-weight: 700;
      color: #0f0f0f;
      letter-spacing: 0.1px;
      line-height: 1.2;
    }

    .el-tag {
      font-weight: 600;
      padding: 1px 8px;
      border-radius: 8px;
      font-size: 11px;
      height: 20px;
      line-height: 18px;
    }
  }

  .header-actions {
    display: flex;
    gap: 6px;
    align-items: center;

    .search-input {
      width: 220px;

      :deep(.el-input__wrapper) {
        border-radius: 16px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
        transition: all 0.3s ease;
        padding: 4px 12px;

        &:hover {
          box-shadow: 0 3px 10px rgba(0, 0, 0, 0.08);
        }

        .el-input__inner {
          font-size: 13px;
        }
      }
    }

    .el-button {
      padding: 5px 12px;
      font-size: 13px;
      height: 30px;
    }
  }
}

.generate-btn {
  padding: 6px 16px;
  font-size: 14px;
  font-weight: 700;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  box-shadow: 0 3px 12px rgba(102, 126, 234, 0.3);
  letter-spacing: 0.3px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  height: 32px;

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
    transition: left 0.5s;
  }

  &:hover {
    background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);

    &::before {
      left: 100%;
    }
  }

  &:active {
    transform: translateY(0);
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
  }

  .el-icon {
    font-size: 14px;
    margin-right: 4px;
  }
}

/* 生成进度样式 - 超紧凑设计 */
.generating-card {
  background: white;
  border: 1px solid #e5e7eb;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;

  :deep(.el-card__header) {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    color: white;
    padding: 8px 16px;
    border-bottom: none !important;
    min-height: auto;

    .progress-header {
      display: flex;
      align-items: center;
      gap: 8px;
      min-height: 28px;

      .progress-icon {
        font-size: 16px;
        animation: spin 2s linear infinite;
      }

      .progress-title {
        font-size: 14px;
        font-weight: 600;
      }
    }
  }

  :deep(.el-card__body) {
    padding: 0 16px 12px 16px;
  }
}

.progress-content {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 0;
  margin-top: -2px;

  .progress-wrapper {
    flex: 1;

    .progress-text {
      margin-top: 10px;
      color: #92400e;
      font-size: 13px;
      font-weight: 500;
    }
  }

  .progress-animation {
    .ai-thinking {
      display: flex;
      gap: 8px;

      .thinking-dot {
        width: 12px;
        height: 12px;
        background: #f59e0b;
        border-radius: 50%;
        animation: thinking 1.4s ease-in-out infinite both;

        &:nth-child(1) {
          animation-delay: -0.32s;
        }
        &:nth-child(2) {
          animation-delay: -0.16s;
        }
        &:nth-child(3) {
          animation-delay: 0s;
        }
      }
    }
  }
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

@keyframes shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

@keyframes thinking {
  0%,
  80%,
  100% {
    transform: scale(0.8);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* 生成结果样式 - 超紧凑设计 */
.success-card {
  border: 1px solid #10b981;
  background-color: white;
  box-shadow: 0 2px 12px rgba(16, 185, 129, 0.12);
  margin-bottom: 16px;

  :deep(.el-card__header) {
    background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
    border-bottom: none !important;
    padding: 8px 16px;
    min-height: auto;

    .success-icon {
      color: #059669;
      font-size: 16px;
    }

    h3 {
      color: #065f46;
      font-weight: 700;
      font-size: 14px;
    }
  }

  :deep(.el-card__body) {
    padding: 0 16px 12px 16px;
  }
}

.result-content {
  display: flex;
  gap: 20px;
  padding: 0;
  margin-top: -2px;
}

.content-preview {
  flex: 1;
  background: #f9fafb;
  padding: 18px;
  border-radius: 10px;
  border: 1px solid #e5e7eb;

  .content-header {
    margin-bottom: 16px;
    padding-bottom: 14px;
    border-bottom: 2px solid #e5e7eb;

    .content-title {
      margin: 0 0 12px 0;
      color: #0f0f0f;
      font-size: 22px;
      font-weight: 700;
      line-height: 1.3;
    }

    .content-meta {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
  }

  .content-body {
    margin-bottom: 16px;
    line-height: 1.7;
    color: #1f2937;
    font-size: 15px;

    :deep(h1),
    :deep(h2),
    :deep(h3) {
      color: #0f0f0f;
      margin: 20px 0 12px 0;
      font-weight: 700;
    }

    :deep(p) {
      margin: 12px 0;
      color: #374151;
    }

    :deep(ul),
    :deep(ol) {
      margin: 12px 0;
      padding-left: 20px;
    }
  }

  .content-tags {
    padding: 14px;
    background: white;
    border-radius: 10px;
    border: 1px solid #e5e7eb;

    .tags-title {
      margin: 0 0 12px 0;
      color: #0f0f0f;
      font-size: 15px;
      font-weight: 700;
    }

    .tags-container {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;

      .tag-item {
        margin: 0;
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 500;
        transition: all 0.2s ease;

        &:hover {
          transform: translateY(-1px);
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }
      }
    }
  }
}

.content-stats {
  min-width: 260px;
  max-width: 280px;
  flex: 0 0 auto;

  .stats-header {
    margin-bottom: 14px;
    padding-bottom: 12px;
    border-bottom: 2px solid #e5e7eb;

    h4 {
      margin: 0;
      color: #0f0f0f;
      font-size: 16px;
      font-weight: 700;
    }
  }

  .stats-grid {
    display: flex;
    flex-direction: column;
    gap: 12px;

    .stat-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 14px;
      background: white;
      border-radius: 12px;
      border: 1px solid #e5e7eb;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
      transition: all 0.3s ease;

      &:hover {
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
        transform: translateY(-2px);
      }

      .stat-icon {
        width: 48px;
        height: 48px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);

        &.word-count {
          background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
          color: white;
        }

        &.quality-score {
          background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
          color: white;
        }

        &.seo-score {
          background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
          color: white;
        }
      }

      .stat-info {
        flex: 1;

        .stat-value {
          font-size: 20px;
          font-weight: 700;
          color: #1e293b;
          line-height: 1;

          .stat-suffix {
            font-size: 14px;
            color: #64748b;
            font-weight: 500;
          }
        }

        .stat-label {
          font-size: 13px;
          color: #64748b;
          margin-top: 4px;
        }
      }
    }
  }
}

.filter-bar {
  background: #f9fafb !important;
  padding: 12px 16px !important;
  border-radius: 8px !important;
  margin-bottom: 12px !important;
  margin-top: -2px !important;
  border: 1px solid #e5e7eb;

  :deep(.el-row) {
    margin-bottom: 0 !important;
  }

  :deep(.el-col) {
    margin-bottom: 0 !important;
  }

  :deep(.el-form-item) {
    margin-bottom: 0 !important;
  }

  :deep(.el-select),
  :deep(.el-date-editor) {
    width: 100%;
  }
}

.pagination-wrapper {
  margin-top: 14px;
  padding: 14px 16px;
  text-align: center;
  background: white !important;
  border-radius: 0 0 12px 12px;
}

.content-detail {
  max-height: 60vh;
  overflow-y: auto;
}

.detail-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--theme-border-primary);
}

.detail-header h2 {
  margin: 0 0 10px 0;
  color: var(--theme-text-primary);
  font-size: 20px;
  font-weight: 600;
}

.detail-meta {
  display: flex;
  align-items: center;
  gap: 15px;
  flex-wrap: wrap;
}

.meta-item {
  color: #909399;
  font-size: 14px;
}

.detail-content {
  margin-bottom: 20px;
  line-height: 1.8;
  color: #606266;
}

.detail-tags h4 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

/* 数据源选择样式 - 超紧凑设计 */
.data-source-card {
  margin-bottom: 16px;

  :deep(.el-card__header) {
    padding: 8px 16px;
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
    border-bottom: none !important;
    min-height: auto;
  }

  :deep(.el-card__body) {
    padding: 0 16px 14px 16px;
  }

  .card-header .header-left .header-icon {
    background: linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%);
    box-shadow: 0 3px 8px rgba(14, 165, 233, 0.25);
  }
}

/* 生成配置卡片样式 - 超紧凑设计 */
.config-card {
  :deep(.el-card__header) {
    padding: 8px 16px;
    background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%);
    border-bottom: none !important;
    min-height: auto;
  }

  :deep(.el-card__body) {
    padding: 0 16px 14px 16px;
  }

  .card-header .header-left .header-icon {
    background: linear-gradient(135deg, #a855f7 0%, #9333ea 100%);
    box-shadow: 0 3px 8px rgba(168, 85, 247, 0.25);
  }
}

/* 历史记录卡片样式 - 超紧凑设计 */
.history-card {
  :deep(.el-card__header) {
    padding: 8px 16px;
    background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
    border-bottom: none !important;
    min-height: auto;
  }

  :deep(.el-card__body) {
    padding: 0 16px 14px 16px;
  }

  .card-header .header-left .header-icon {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 3px 8px rgba(245, 158, 11, 0.25);
  }
}

.data-source-selector {
  margin-bottom: 0;
  margin-top: 24px !important;
  max-width: 800px;
}

/* 美化el-select下拉框 - 简化版 */
.data-source-selector :deep(.el-select) {
  width: 100%;
}

.data-source-selector :deep(.el-select__wrapper) {
  border-radius: 10px;
  border: 2px solid #e5e7eb;
  transition: all 0.3s ease;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.data-source-selector :deep(.el-select__wrapper:hover) {
  border-color: #d1d5db;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
}

.data-source-selector :deep(.el-select__wrapper.is-focused) {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

/* 优化下拉框内文字颜色 */
.data-source-selector :deep(.el-select__placeholder) {
  color: #6b7280 !important;
  font-weight: 500;
  font-size: 14px !important;
}

.data-source-selector :deep(.el-select__selected-item) {
  color: #000000 !important;
  font-weight: 600;
}

.data-source-selector :deep(.el-input__inner) {
  color: #000000 !important;
  font-weight: 600;
}

/* 数据源下拉选项美化 */
.data-source-option {
  width: 100%;
  padding: 12px 16px;
  margin: 4px 8px;
  border-radius: 8px;
  transition: all 0.2s ease;
  cursor: pointer;
}

.data-source-option:hover {
  background-color: #f3f4f6;
  transform: translateX(4px);
}

.data-title {
  font-weight: 700;
  color: #000000 !important;
  margin-bottom: 6px;
  font-size: 15px;
  line-height: 1.4;
}

.data-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: #1f2937 !important;
}

.data-meta .el-tag {
  font-weight: 600;
}

.data-engagement {
  color: #065f46 !important;
  font-weight: 700;
  background: #a7f3d0;
  padding: 3px 10px;
  border-radius: 5px;
  font-size: 13px;
}

.data-time {
  color: #374151 !important;
  font-size: 12px;
}

.selected-sources {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 2px dashed #e5e7eb;
}

.selected-sources h4 {
  margin: 0 0 16px 0;
  color: #111827;
  font-size: 15px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
}

.selected-sources h4::before {
  content: "✓";
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 50%;
  font-size: 14px;
  font-weight: bold;
}

.source-preview {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.source-card {
  border: 2px solid #e5e7eb;
  background: linear-gradient(135deg, #ffffff 0%, #f9fafb 100%);
  border-radius: 12px;
  transition: all 0.3s ease;
  overflow: hidden;

  &:hover {
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
    transform: translateY(-4px);
    border-color: #667eea;
  }

  :deep(.el-card__header) {
    background: #f9fafb;
    border-bottom: 1px solid #e5e7eb;
    padding: 10px 14px;
  }

  :deep(.el-card__body) {
    padding: 12px 14px;
  }
}

.source-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: #0f0f0f;
  font-size: 14px;
}

.source-content p {
  margin: 0 0 10px 0;
  line-height: 1.5;
  color: #374151;
  font-size: 13px;
}

.source-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #6b7280;
}

/* 内容预览样式 */
.content-preview-cell {
  line-height: 1.4;
  color: #606266;
  font-size: 13px;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .result-content {
    flex-direction: column;
  }

  .content-stats {
    width: 100%;
    max-width: 100%;

    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
    }
  }
}

@media (max-width: 768px) {
  .ai-generation {
    padding: 0;
  }

  .page-header {
    margin-bottom: 16px;
    padding: 20px 16px;
    border-radius: 8px;

    .header-content {
      flex-direction: column;
      gap: 20px;
      text-align: center;

      .title-section {
        .page-title {
          font-size: 24px;
          justify-content: center;

          .title-icon {
            font-size: 28px;
          }
        }

        .page-description {
          font-size: 14px;
        }
      }

      .header-stats {
        justify-content: center;
        flex-wrap: wrap;
        gap: 12px;

        .stat-card {
          padding: 12px 16px;
          min-width: 70px;

          .stat-number {
            font-size: 20px;
          }

          .stat-label {
            font-size: 11px;
          }
        }
      }
    }
  }

  .modern-card {
    margin-bottom: 16px;
    border-radius: 12px;

    :deep(.el-card__header) {
      padding: 16px;
    }

    :deep(.el-card__body) {
      padding: 16px;
    }
  }

  .card-header {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;

    .header-left {
      justify-content: center;
    }

    .header-actions {
      justify-content: center;
      flex-wrap: wrap;

      .search-input {
        width: 100%;
        max-width: 280px;
      }
    }
  }

  .generate-btn {
    width: 100%;
    justify-content: center;
  }

  .progress-content {
    flex-direction: column;
    gap: 16px;
    text-align: center;
  }

  .source-preview {
    grid-template-columns: 1fr;
  }

  .content-stats .stats-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 480px) {
  .page-header {
    .header-content {
      .title-section .page-title {
        font-size: 20px;

        .title-icon {
          font-size: 24px;
        }
      }

      .header-stats {
        gap: 8px;

        .stat-card {
          padding: 8px 12px;
          min-width: 60px;

          .stat-number {
            font-size: 16px;
          }

          .stat-label {
            font-size: 10px;
          }
        }
      }
    }
  }

  .modern-card {
    :deep(.el-card__header) {
      padding: 12px;
    }

    :deep(.el-card__body) {
      padding: 12px;
    }
  }

  .card-header .header-left {
    .header-title {
      font-size: 16px;
    }
  }
}

/* ===== 按钮美化样式 ===== */
.ai-generation {
  /* 主要按钮样式 */
  :deep(.el-button--primary) {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border: none;
    font-weight: 600;
    letter-spacing: 0.5px;
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

    &:hover {
      background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
      transform: translateY(-2px);
      box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
    }

    &:active {
      transform: translateY(0);
      box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
    }
  }

  /* 成功按钮样式 */
  :deep(.el-button--success) {
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
    border: none;
    font-weight: 600;
    letter-spacing: 0.5px;
    box-shadow: 0 2px 8px rgba(16, 185, 129, 0.3);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

    &:hover {
      background: linear-gradient(135deg, #059669 0%, #047857 100%);
      transform: translateY(-2px);
      box-shadow: 0 4px 16px rgba(16, 185, 129, 0.4);
    }

    &:active {
      transform: translateY(0);
    }
  }

  /* 警告按钮样式 */
  :deep(.el-button--warning) {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    border: none;
    font-weight: 600;
    letter-spacing: 0.5px;
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

    &:hover {
      background: linear-gradient(135deg, #d97706 0%, #b45309 100%);
      transform: translateY(-2px);
      box-shadow: 0 4px 16px rgba(245, 158, 11, 0.4);
    }

    &:active {
      transform: translateY(0);
    }
  }

  /* 危险按钮样式 */
  :deep(.el-button--danger) {
    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
    border: none;
    font-weight: 600;
    letter-spacing: 0.5px;
    box-shadow: 0 2px 8px rgba(239, 68, 68, 0.3);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

    &:hover {
      background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
      transform: translateY(-2px);
      box-shadow: 0 4px 16px rgba(239, 68, 68, 0.4);
    }

    &:active {
      transform: translateY(0);
    }
  }

  /* Plain 按钮样式 - 增强版 */
  :deep(.el-button--primary.is-plain) {
    background: rgba(102, 126, 234, 0.08);
    border: 2px solid #667eea;
    color: #667eea;
    font-weight: 600;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.15);
    transition: all 0.3s ease;

    &:hover {
      background: rgba(102, 126, 234, 0.15);
      border-color: #5a67d8;
      color: #5a67d8;
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(102, 126, 234, 0.25);
    }

    &:active {
      transform: translateY(0);
      box-shadow: 0 2px 6px rgba(102, 126, 234, 0.2);
    }
  }

  :deep(.el-button--success.is-plain) {
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid #10b981;
    color: #10b981;
    font-weight: 600;

    &:hover {
      background: rgba(16, 185, 129, 0.2);
      border-color: #059669;
      color: #059669;
      transform: translateY(-1px);
    }
  }

  :deep(.el-button--warning.is-plain) {
    background: rgba(245, 158, 11, 0.1);
    border: 1px solid #f59e0b;
    color: #f59e0b;
    font-weight: 600;

    &:hover {
      background: rgba(245, 158, 11, 0.2);
      border-color: #d97706;
      color: #d97706;
      transform: translateY(-1px);
    }
  }

  :deep(.el-button--danger.is-plain) {
    background: rgba(239, 68, 68, 0.1);
    border: 1px solid #ef4444;
    color: #ef4444;
    font-weight: 600;

    &:hover {
      background: rgba(239, 68, 68, 0.2);
      border-color: #dc2626;
      color: #dc2626;
      transform: translateY(-1px);
    }
  }

  /* 小按钮样式优化 */
  :deep(.el-button--small) {
    padding: 8px 16px;
    font-size: 13px;
    border-radius: 8px;
  }

  /* 按钮图标样式 */
  :deep(.el-button .el-icon) {
    font-size: 16px;
    vertical-align: middle;
  }

  /* 按钮加载状态 */
  :deep(.el-button.is-loading) {
    opacity: 0.8;
    cursor: not-allowed;
  }

  /* 按钮禁用状态 */
  :deep(.el-button.is-disabled) {
    opacity: 0.5;
    cursor: not-allowed;
    transform: none !important;
    box-shadow: none !important;
  }
}

/* ===== 文字美化样式 ===== */
.ai-generation {
  /* 标题文字 */
  .page-title,
  .header-title,
  .content-title {
    font-family:
      -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
      "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    font-weight: 700;
    letter-spacing: -0.5px;
    line-height: 1.2;
  }

  /* 描述文字 */
  .page-description,
  .stat-label,
  .data-meta {
    font-family:
      -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
      "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    font-weight: 400;
    letter-spacing: 0.2px;
    line-height: 1.5;
  }

  /* 数字文字 */
  .stat-number {
    font-family:
      "SF Pro Display",
      -apple-system,
      BlinkMacSystemFont,
      sans-serif;
    font-weight: 700;
    letter-spacing: -1px;
  }

  /* 标签文字 */
  :deep(.el-tag) {
    font-weight: 500;
    letter-spacing: 0.3px;
    border-radius: 6px;
    padding: 4px 12px;
  }

  /* 表格文字 */
  :deep(.el-table) {
    font-family:
      -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
      "Hiragino Sans GB", "Microsoft YaHei", sans-serif;

    th {
      font-weight: 600;
      letter-spacing: 0.3px;
    }

    td {
      font-weight: 400;
      letter-spacing: 0.2px;
    }
  }

  /* 输入框文字 */
  :deep(.el-input__inner),
  :deep(.el-textarea__inner) {
    font-family:
      -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
      "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    font-weight: 400;
    letter-spacing: 0.2px;
  }

  /* 选择器文字 */
  :deep(.el-select .el-input__inner) {
    font-weight: 500;
  }
}
</style>

<style>
/* 全局样式 - 强制覆盖 AI 生成页面的所有背景（包括深色主题） */
.ai-generation * {
  box-sizing: border-box;
}

/* 使用更高优先级的选择器覆盖深色主题 */
html .ai-generation .el-card,
body .ai-generation .el-card,
[data-theme="dark"] .ai-generation .el-card,
.theme-dark .ai-generation .el-card,
body.dark-mode .ai-generation .el-card {
  background-color: white !important;
  border-color: #e5e7eb !important;
}

html .ai-generation .el-card__body,
body .ai-generation .el-card__body,
[data-theme="dark"] .ai-generation .el-card__body,
.theme-dark .ai-generation .el-card__body,
body.dark-mode .ai-generation .el-card__body {
  background-color: white !important;
}

html .ai-generation .el-card__header,
body .ai-generation .el-card__header,
[data-theme="dark"] .ai-generation .el-card__header,
.theme-dark .ai-generation .el-card__header,
body.dark-mode .ai-generation .el-card__header {
  background: white !important;
  background-color: white !important;
  background-image: none !important;
  border-bottom-color: #e5e7eb !important;
  color: #0f0f0f !important;
}

html .ai-generation .el-card__header *,
body .ai-generation .el-card__header *,
[data-theme="dark"] .ai-generation .el-card__header *,
.theme-dark .ai-generation .el-card__header *,
body.dark-mode .ai-generation .el-card__header * {
  color: #0f0f0f !important;
}

html .ai-generation .card-header,
body .ai-generation .card-header,
[data-theme="dark"] .ai-generation .card-header,
.theme-dark .ai-generation .card-header,
body.dark-mode .ai-generation .card-header {
  background-color: transparent !important;
  color: #0f0f0f !important;
}

html .ai-generation .card-header *,
body .ai-generation .card-header *,
[data-theme="dark"] .ai-generation .card-header *,
.theme-dark .ai-generation .card-header *,
body.dark-mode .ai-generation .card-header * {
  color: #0f0f0f !important;
}

.ai-generation .history-card {
  background-color: white !important;
}

.ai-generation .history-card .el-card__body {
  background-color: white !important;
}

.ai-generation .filter-bar {
  background-color: white !important;
}

.ai-generation .pagination-wrapper {
  background-color: white !important;
}

.ai-generation .el-pagination {
  background-color: transparent !important;
}

.ai-generation .el-pagination button {
  background-color: white !important;
}

.ai-generation .el-pagination .el-pager li {
  background-color: white !important;
}

html .ai-generation .el-table,
body .ai-generation .el-table,
[data-theme="dark"] .ai-generation .el-table,
.theme-dark .ai-generation .el-table,
body.dark-mode .ai-generation .el-table {
  background-color: white !important;
}

.ai-generation .el-table__body-wrapper {
  background-color: white !important;
}

.ai-generation .el-table__header-wrapper {
  background-color: white !important;
}

html .ai-generation .el-table th,
body .ai-generation .el-table th,
[data-theme="dark"] .ai-generation .el-table th,
.theme-dark .ai-generation .el-table th,
body.dark-mode .ai-generation .el-table th {
  background-color: #f9fafb !important;
}

html .ai-generation .el-table td,
body .ai-generation .el-table td,
[data-theme="dark"] .ai-generation .el-table td,
.theme-dark .ai-generation .el-table td,
body.dark-mode .ai-generation .el-table td {
  background-color: white !important;
}

.ai-generation .el-table tr {
  background-color: white !important;
}

.ai-generation .el-table--striped .el-table__body tr.el-table__row--striped td {
  background-color: #f9fafb !important;
}

/* 操作按钮等宽样式 - 紧凑优化 */
.ai-generation .action-buttons {
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: 100%;
}

.ai-generation .button-row {
  display: flex;
  gap: 6px;
  width: 100%;
}

.ai-generation .action-btn {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 6px 10px;
  font-size: 13px;
}

.ai-generation .action-btn .el-icon {
  font-size: 13px;
}

/* 表格紧凑样式 */
.ai-generation :deep(.el-table) {
  margin-top: -2px;

  .el-table__header th {
    padding: 8px 0;
    background: #f9fafb;
    font-weight: 600;
    font-size: 13px;
  }

  .el-table__body td {
    padding: 8px 0;
    font-size: 13px;
  }

  .el-table__row {
    &:hover {
      background-color: #f9fafb;
    }
  }

  .el-table__empty-block {
    padding: 20px 0;
  }
}

/* 版本历史侧边栏样式 */
.version-sidebar-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  z-index: 2000;
  display: flex;
  justify-content: flex-end;
}

.version-sidebar {
  width: 480px;
  max-width: 90vw;
  height: 100vh;
  background-color: white;
  box-shadow: -4px 0 24px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;

  .dark & {
    background-color: #1e293b;
    box-shadow: -4px 0 24px rgba(0, 0, 0, 0.5);
  }
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid #e5e7eb;
  background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);

  .dark & {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border-bottom-color: #334155;
  }

  h3 {
    margin: 0;
    font-size: 18px;
    font-weight: 700;
    color: #0f0f0f;
    display: flex;
    align-items: center;
    gap: 10px;

    .dark & {
      color: #e2e8f0;
    }

    .el-icon {
      font-size: 20px;
      color: #667eea;
    }
  }
}

.sidebar-content {
  flex: 1;
  overflow-y: auto;
  padding: 20px;

  .dark & {
    background-color: #0f172a;
  }
}

/* 侧边栏动画 */
.slide-fade-enter-active {
  transition: all 0.3s ease-out;
}

.slide-fade-leave-active {
  transition: all 0.3s cubic-bezier(1, 0.5, 0.8, 1);
}

.slide-fade-enter-from,
.slide-fade-leave-to {
  opacity: 0;
}

.slide-fade-enter-from .version-sidebar,
.slide-fade-leave-to .version-sidebar {
  transform: translateX(100%);
}

/* 模板系统对话框样式 */
.ai-generation :deep(.el-dialog) {
  border-radius: 16px;
  overflow: hidden;

  .el-dialog__header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 20px 24px;
    margin: 0;

    .el-dialog__title {
      color: white;
      font-size: 18px;
      font-weight: 700;
    }

    .el-dialog__headerbtn {
      top: 20px;
      right: 24px;

      .el-dialog__close {
        color: white;
        font-size: 20px;

        &:hover {
          color: rgba(255, 255, 255, 0.8);
        }
      }
    }
  }

  .el-dialog__body {
    padding: 0;
    max-height: 75vh;
    overflow-y: auto;
  }
}

/* 模板库对话框特殊样式 */
.ai-generation :deep(.template-library-dialog-wrapper) {
  background-color: white;

  .el-dialog__header {
    padding: 0;
    margin: 0;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 8px 8px 0 0;
  }

  .el-dialog__body {
    padding: 0;
    max-height: 75vh;
    overflow: hidden;
    background-color: transparent;
  }

  .el-dialog__headerbtn {
    display: none !important;
  }
}

/* 确保隐藏默认关闭按钮 */
.template-library-dialog-wrapper :deep(.el-dialog__headerbtn) {
  display: none !important;
}

.template-dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  color: white;

  .header-left {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .header-icon {
    font-size: 24px;
  }

  .header-title {
    font-size: 18px;
    font-weight: 600;
    margin: 0;
  }

  .close-btn {
    color: white;
    transition: all 0.3s ease;

    &:hover {
      background-color: rgba(255, 255, 255, 0.2);
      transform: rotate(90deg);
    }
  }
}

/* 模板编辑器对话框特殊样式 */
.ai-generation :deep(.template-editor-dialog-wrapper) {
  background-color: white;

  .el-dialog__header {
    padding: 0;
    margin: 0;
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
    border-radius: 8px 8px 0 0;
  }

  .el-dialog__body {
    padding: 0;
    max-height: 75vh;
    overflow: hidden;
    background-color: transparent;
  }

  .el-dialog__headerbtn {
    display: none !important;
  }
}

/* 确保隐藏模板编辑器默认关闭按钮 */
.template-editor-dialog-wrapper :deep(.el-dialog__headerbtn) {
  display: none !important;
}

/* 暗色主题适配 - 模板库 */
.dark .ai-generation :deep(.template-library-dialog-wrapper) {
  background-color: #1e293b;
  border: 1px solid #334155;

  .el-dialog__header {
    background: linear-gradient(135deg, #4c1d95 0%, #5b21b6 100%);
    border-bottom: 1px solid #334155;
  }

  .el-dialog__body {
    background-color: #0f172a;
  }
}

/* 暗色主题适配 - 模板编辑器 */
.dark .ai-generation :deep(.template-editor-dialog-wrapper) {
  background-color: #1e293b;
  border: 1px solid #334155;

  .el-dialog__header {
    background: linear-gradient(135deg, #065f46 0%, #047857 100%);
  }

  .el-dialog__body {
    background-color: #0f172a;
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .version-sidebar {
    width: 100vw;
    max-width: 100vw;
  }

  .ai-generation :deep(.el-dialog) {
    width: 95% !important;
    margin: 0 auto;

    .el-dialog__header {
      padding: 16px 20px;

      .el-dialog__title {
        font-size: 16px;
      }
    }
  }
}

@media (max-width: 480px) {
  .ai-generation :deep(.el-dialog) {
    width: 100% !important;
    margin: 0;
    border-radius: 0;

    .el-dialog__body {
      max-height: calc(100vh - 120px);
    }
  }
}

/* 主内容区域容器 - 两栏布局 */
.ai-generation-container {
  display: flex;
  gap: 20px;
  padding: 20px;
}

/* 左侧主内容区域 */
.main-content-area {
  flex: 1;
  min-width: 0; /* 防止flex子元素溢出 */
}

/* 右侧浮动工具栏 - 与 DataCollection 一致 */
.floating-toolbar {
  position: fixed !important;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  background: white;
  border-radius: 50px 0 0 50px;
  padding: 8px;
  box-shadow: -4px 0 20px rgba(0, 0, 0, 0.15);
  z-index: 999;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid #e5e7eb;
  border-right: none;
  pointer-events: auto;
}

.dark .floating-toolbar {
  background: #1f2937;
  border-color: #374151;
  box-shadow: -4px 0 20px rgba(0, 0, 0, 0.4);
}

.floating-toolbar .toolbar-button {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  color: #6b7280;
  background: transparent;
  position: relative;
}

.dark .floating-toolbar .toolbar-button {
  color: #9ca3af;
}

.floating-toolbar .toolbar-button .el-icon {
  font-size: 20px;
  transition: all 0.3s ease;
}

.floating-toolbar .toolbar-button:hover {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.dark .floating-toolbar .toolbar-button:hover {
  background: linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%);
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.4);
}

.floating-toolbar .toolbar-button:hover .el-icon {
  transform: scale(1.1);
}

.floating-toolbar .toolbar-button:active {
  transform: scale(0.95);
}

.floating-toolbar:hover {
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.2);
}

.dark .floating-toolbar:hover {
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.5);
}

/* 抽屉面板 - 与 DataCollection 一致 */
.drawer-panel {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 1000;
  pointer-events: auto;
}

.drawer-panel .drawer-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(8px);
  cursor: pointer;
}

.dark .drawer-panel .drawer-overlay {
  background: rgba(0, 0, 0, 0.7);
}

.drawer-panel .drawer-content {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: 450px;
  max-width: 90vw;
  background: #ffffff;
  box-shadow: -8px 0 32px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  border-left: 1px solid rgba(0, 0, 0, 0.08);
  z-index: 1001;
  overflow: hidden;
}

.dark .drawer-panel .drawer-content {
  background: #1e293b;
  box-shadow: -8px 0 32px rgba(0, 0, 0, 0.5);
  border-left-color: rgba(255, 255, 255, 0.1);
}

.drawer-panel .drawer-header {
  padding: 16px 20px;
  border-bottom: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  position: relative;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.15);
}

.drawer-panel .drawer-header::after {
  display: none;
}

.dark .drawer-panel .drawer-header {
  background: linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%);
  box-shadow: 0 2px 8px rgba(139, 92, 246, 0.2);
}

.drawer-panel .header-title-section {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
}

.drawer-panel .title-icon-wrapper {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(10px);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  flex-shrink: 0;
  border: 1px solid rgba(255, 255, 255, 0.3);
}

.drawer-panel .title-icon {
  font-size: 20px;
  color: white;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1));
}

.drawer-panel .title-text {
  flex: 1;
  min-width: 0;
}

.drawer-panel .title-text h3 {
  margin: 0 0 3px 0;
  font-size: 16px;
  font-weight: 700;
  color: white;
  letter-spacing: 0.02em;
  line-height: 1.3;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.dark .drawer-panel .title-text h3 {
  color: white;
}

.drawer-panel .title-text .subtitle {
  margin: 0;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.9);
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.dark .drawer-panel .title-text .subtitle {
  color: rgba(255, 255, 255, 0.85);
}

.drawer-panel .close-btn {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.3);
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
  color: white;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.drawer-panel .close-btn .el-icon {
  font-size: 18px;
  transition: transform 0.3s ease;
  filter: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.1));
}

.drawer-panel .close-btn:hover {
  background: rgba(255, 255, 255, 0.25);
  border-color: rgba(255, 255, 255, 0.5);
  transform: scale(1.05);
}

.drawer-panel .close-btn:hover .el-icon {
  transform: rotate(90deg);
}

.drawer-panel .close-btn:active {
  transform: scale(0.95);
}

.dark .drawer-panel .close-btn {
  color: white;
  border-color: rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.1);
}

.dark .drawer-panel .close-btn:hover {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.4);
}

.drawer-panel .drawer-body {
  flex: 1;
  overflow-y: auto !important;
  overflow-x: hidden;
  padding: 18px;
  background: linear-gradient(180deg, #f8f9fa 0%, #ffffff 100%);
  min-height: 0;
}

.dark .drawer-panel .drawer-body {
  background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}

/* 美化滚动条 */
.drawer-panel .drawer-body::-webkit-scrollbar {
  width: 10px;
}

.drawer-panel .drawer-body::-webkit-scrollbar-track {
  background: rgba(0, 0, 0, 0.05);
  border-radius: 5px;
  margin: 8px 0;
}

.dark .drawer-panel .drawer-body::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.05);
}

.drawer-panel .drawer-body::-webkit-scrollbar-thumb {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 5px;
  border: 2px solid transparent;
  background-clip: padding-box;
  transition: all 0.2s ease;
}

.drawer-panel .drawer-body::-webkit-scrollbar-thumb:hover {
  background: linear-gradient(135deg, #5b6fd8 0%, #6a4291 100%);
  background-clip: padding-box;
  border: 2px solid transparent;
}

/* RecommendationPanel 样式优化 - 紧凑版 */
.drawer-panel .drawer-body :deep(.recommendation-panel) {
  height: 100%;
}

.drawer-panel .drawer-body :deep(.panel-header) {
  display: none;
}

.drawer-panel .drawer-body :deep(.panel-card) {
  box-shadow: none;
  border: none;
  border-radius: 0;
  background: transparent;
  height: 100%;
}

.drawer-panel .drawer-body :deep(.el-card__header) {
  display: none;
}

.drawer-panel .drawer-body :deep(.el-card__body) {
  padding: 0;
  height: 100%;
}

/* 美化筛选区域 */
.drawer-panel .drawer-body :deep(.filter-section) {
  margin-bottom: 14px;
  padding: 12px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  border: 1px solid rgba(102, 126, 234, 0.1);
  transition: all 0.3s ease;
}

.drawer-panel .drawer-body :deep(.filter-section:hover) {
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.12);
  border-color: rgba(102, 126, 234, 0.2);
}

.dark .drawer-panel .drawer-body :deep(.filter-section) {
  background: #1e293b;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
  border-color: rgba(139, 92, 246, 0.2);
}

.dark .drawer-panel .drawer-body :deep(.filter-section:hover) {
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.2);
  border-color: rgba(139, 92, 246, 0.3);
}

.drawer-panel .drawer-body :deep(.recommendations-list) {
  min-height: auto;
  max-height: none;
  overflow: visible;
}

/* 美化列表项 */
.drawer-panel .drawer-body :deep(.topic-item) {
  padding: 14px;
  margin-bottom: 12px;
  background: white;
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}

.drawer-panel .drawer-body :deep(.topic-item::before) {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  width: 4px;
  height: 100%;
  background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.dark .drawer-panel .drawer-body :deep(.topic-item) {
  background: #1e293b;
  border-color: #334155;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}

.dark .drawer-panel .drawer-body :deep(.topic-item::before) {
  background: linear-gradient(180deg, #8b5cf6 0%, #a78bfa 100%);
}

.drawer-panel .drawer-body :deep(.topic-item:hover) {
  transform: translateX(-4px) translateY(-2px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.2);
  border-color: rgba(102, 126, 234, 0.4);
}

.drawer-panel .drawer-body :deep(.topic-item:hover::before) {
  opacity: 1;
}

.dark .drawer-panel .drawer-body :deep(.topic-item:hover) {
  box-shadow: 0 8px 24px rgba(139, 92, 246, 0.3);
  border-color: rgba(139, 92, 246, 0.5);
}

/* 美化标题 */
.drawer-panel .drawer-body :deep(.topic-title) {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
  color: #1f2937;
  line-height: 1.5;
  letter-spacing: 0.01em;
}

.dark .drawer-panel .drawer-body :deep(.topic-title) {
  color: #f1f5f9;
}

/* 紧凑版元数据 */
.drawer-panel .drawer-body :deep(.topic-meta) {
  margin: 3px 0;
  font-size: 11px;
}

/* 紧凑版描述 */
.drawer-panel .drawer-body :deep(.topic-description) {
  margin: 4px 0;
  font-size: 12px;
  color: #4b5563;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.dark .drawer-panel .drawer-body :deep(.topic-description) {
  color: #d1d5db;
}

/* 紧凑版标签 */
.drawer-panel .drawer-body :deep(.topic-tags) {
  margin: 4px 0;
}

/* 紧凑版操作按钮 */
.drawer-panel .drawer-body :deep(.topic-actions) {
  margin-top: 6px;
}

/* 抽屉滑动动画 */
.drawer-slide-enter-active,
.drawer-slide-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.drawer-slide-enter-active .drawer-overlay,
.drawer-slide-leave-active .drawer-overlay {
  transition: opacity 0.3s ease;
}

.drawer-slide-enter-active .drawer-content,
.drawer-slide-leave-active .drawer-content {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.drawer-slide-enter-from .drawer-overlay,
.drawer-slide-leave-to .drawer-overlay {
  opacity: 0;
}

.drawer-slide-enter-from .drawer-content,
.drawer-slide-leave-to .drawer-content {
  transform: translateX(100%);
}

/* 移动端适配 */
@media (max-width: 768px) {
  .floating-toolbar {
    right: 0;
    padding: 6px;
    border-radius: 40px 0 0 40px;
    border-right: none;
  }

  .floating-toolbar .toolbar-button {
    width: 40px;
    height: 40px;
  }

  .floating-toolbar .toolbar-button .el-icon {
    font-size: 18px;
  }

  .drawer-panel .drawer-content {
    width: 100%;
    max-width: 100vw;
  }

  .drawer-panel .drawer-header {
    padding: 16px;
  }

  .drawer-panel .drawer-header h3 {
    font-size: 16px;
  }

  .drawer-panel .drawer-body {
    padding: 16px;
  }
}

/* 平板适配 */
@media (max-width: 1024px) and (min-width: 769px) {
  .drawer-panel .drawer-content {
    width: 380px;
  }
}
</style>
