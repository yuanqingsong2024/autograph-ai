<template>
  <el-card class="collection-history modern-card" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-cyan">
        <h3 class="header-title">
          <el-icon><List /></el-icon>
          采集历史
          <el-tag type="info" size="small" style="margin-left: 12px"
            >共 {{ total }} 条记录</el-tag
          >
        </h3>
        <div class="header-actions">
          <el-button v-if="compact" type="primary" text @click="handleViewAll">
            查看全部
            <el-icon><ArrowRight /></el-icon>
          </el-button>
          <el-button :loading="loading" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新数据
          </el-button>
        </div>
      </div>
    </template>

    <!-- 紧凑模式 - 简化列表 -->
    <template v-if="compact">
      <!-- 紧凑模式空状态 -->
      <div
        v-if="!loading && compactData.length === 0"
        class="compact-empty-state"
      >
        <el-empty description="暂无采集记录" :image-size="60" />
      </div>

      <!-- 紧凑模式列表 -->
      <div v-else class="compact-list-wrapper">
        <div v-loading="loading" class="compact-items">
          <div
            v-for="item in compactData"
            :key="item.id"
            class="compact-item"
            @click="handleView(item)"
          >
            <div class="compact-item-left">
              <el-tag
                :type="getPlatformTagType(item.source)"
                size="small"
                class="compact-platform-tag"
              >
                {{ getPlatformLabel(item.source) }}
              </el-tag>
              <span class="compact-item-title">{{ item.title }}</span>
            </div>
            <div class="compact-item-right">
              <!-- 采集方式标签 - Requirements: 4.1, 4.3 -->
              <el-tooltip
                :content="getMethodTooltip(item)"
                placement="top"
                :disabled="!isFallbackMethod(item)"
              >
                <el-tag
                  :type="getMethodTagType(item.source_type)"
                  size="small"
                  :class="{
                    'compact-method-tag': true,
                    'fallback-tag': isFallbackMethod(item),
                  }"
                >
                  {{ getMethodLabel(item.source_type) }}
                </el-tag>
              </el-tooltip>
              <el-tag :type="getStatusTagType(item.status)" size="small">
                {{ getStatusLabel(item.status) }}
              </el-tag>
              <el-tooltip
                :content="formatFullDate(item.created_at)"
                placement="top"
              >
                <span class="compact-item-time">
                  <el-icon class="compact-time-icon"><Clock /></el-icon>
                  {{ formatRelativeTime(item.created_at) }}
                </span>
              </el-tooltip>
            </div>
          </div>
        </div>

        <!-- 查看更多按钮 -->
        <div v-if="hasMoreData" class="compact-footer">
          <el-button
            type="primary"
            text
            class="view-all-btn"
            @click="handleViewAll"
          >
            查看全部 {{ total }} 条记录
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>
    </template>

    <!-- 完整模式 -->
    <template v-else>
      <!-- 筛选器 - 增强版 -->
      <div class="filters-enhanced">
        <el-row :gutter="12">
          <!-- 平台筛选器 - 带图标 -->
          <el-col :xs="24" :sm="12" :md="6" :lg="5">
            <el-select
              v-model="localFilters.platform"
              placeholder="选择平台"
              clearable
              filterable
              @change="handleInstantFilter"
            >
              <el-option label="全部平台" value="">
                <span class="filter-option">
                  <el-icon><Grid /></el-icon>
                  <span>全部平台</span>
                </span>
              </el-option>
              <el-option
                v-for="platform in availablePlatforms"
                :key="platform.value"
                :label="platform.label"
                :value="platform.value"
              >
                <span class="filter-option">
                  <span class="platform-icon" :style="{ color: platform.color }"
                    >●</span
                  >
                  <span>{{ platform.label }}</span>
                  <el-tag
                    v-if="platform.badge"
                    :type="platform.badgeType"
                    size="small"
                    class="platform-badge"
                  >
                    {{ platform.badge }}
                  </el-tag>
                </span>
              </el-option>
            </el-select>
          </el-col>

          <!-- 状态筛选器 -->
          <el-col :xs="24" :sm="12" :md="6" :lg="4">
            <el-select
              v-model="localFilters.status"
              placeholder="选择状态"
              clearable
              @change="handleInstantFilter"
            >
              <el-option label="全部状态" value="">
                <span class="filter-option">
                  <el-icon><Filter /></el-icon>
                  <span>全部状态</span>
                </span>
              </el-option>
              <el-option label="成功" value="success">
                <span class="filter-option">
                  <el-icon class="status-icon success"><CircleCheck /></el-icon>
                  <span>成功</span>
                </span>
              </el-option>
              <el-option label="失败" value="failed">
                <span class="filter-option">
                  <el-icon class="status-icon failed"><CircleClose /></el-icon>
                  <span>失败</span>
                </span>
              </el-option>
              <el-option label="进行中" value="running">
                <span class="filter-option">
                  <el-icon class="status-icon running"><Loading /></el-icon>
                  <span>进行中</span>
                </span>
              </el-option>
            </el-select>
          </el-col>

          <!-- 日期范围选择 -->
          <el-col :xs="24" :sm="24" :md="12" :lg="8">
            <el-date-picker
              v-model="localFilters.dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              style="width: 100%"
              :shortcuts="dateShortcuts"
              @change="handleInstantFilter"
            />
          </el-col>

          <!-- 关键词搜索 -->
          <el-col :xs="24" :sm="24" :md="8" :lg="5">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索标题、内容或关键词..."
              clearable
              @input="handleSearchInput"
              @clear="handleInstantFilter"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </el-col>

          <!-- 显示条数 - 放在筛选器行末尾 -->
          <el-col :xs="24" :sm="12" :md="4" :lg="2" class="result-count-col">
            <span class="result-count-inline">
              <el-icon><Document /></el-icon>
              {{ data.length }}/{{ total }}条
            </span>
          </el-col>
        </el-row>

        <!-- 快速筛选标签 -->
        <div v-if="hasActiveFilters" class="active-filters">
          <span class="filter-label">当前筛选：</span>
          <el-tag
            v-if="localFilters.platform"
            closable
            type="primary"
            size="small"
            @close="clearFilter('platform')"
          >
            平台: {{ getPlatformLabel(localFilters.platform) }}
          </el-tag>
          <el-tag
            v-if="localFilters.status"
            closable
            type="success"
            size="small"
            @close="clearFilter('status')"
          >
            状态: {{ getStatusLabel(localFilters.status) }}
          </el-tag>
          <el-tag
            v-if="localFilters.dateRange && localFilters.dateRange.length === 2"
            closable
            type="warning"
            size="small"
            @close="clearFilter('dateRange')"
          >
            日期: {{ localFilters.dateRange[0] }} ~
            {{ localFilters.dateRange[1] }}
          </el-tag>
          <el-tag
            v-if="searchKeyword"
            closable
            type="info"
            size="small"
            @close="clearFilter('keyword')"
          >
            关键词: {{ searchKeyword }}
          </el-tag>
          <el-button type="danger" size="small" text @click="clearAllFilters">
            清空所有筛选
          </el-button>
        </div>
      </div>

      <!-- 批量操作区域 - 仅在有选中项时显示 -->
      <transition name="fade">
        <div v-if="selectedItems.length > 0" class="table-actions-enhanced">
          <div class="actions-left">
            <!-- 批量选择提示 -->
            <div class="batch-selection-info">
              <el-icon class="selection-icon"><Select /></el-icon>
              <span class="selection-text"
                >已选择 <strong>{{ selectedItems.length }}</strong> 项</span
              >
              <el-button type="primary" text size="small" @click="selectAll">
                全选
              </el-button>
              <el-button type="info" text size="small" @click="clearSelection">
                取消选择
              </el-button>
            </div>

            <!-- 批量操作按钮组 - Requirements: 5.3 支持批量删除和批量发送到AI生成 -->
            <el-button-group class="batch-actions">
              <el-button
                type="primary"
                :loading="batchSendingToAI"
                @click="handleBatchSendToAI"
              >
                <el-icon><MagicStick /></el-icon>
                发送到AI生成
              </el-button>
              <el-button
                type="danger"
                :loading="batchDeleting"
                @click="showBatchDeleteConfirm"
              >
                <el-icon><Delete /></el-icon>
                批量删除
              </el-button>
              <el-button
                type="success"
                :loading="batchExporting"
                @click="handleBatchExport"
              >
                <el-icon><Download /></el-icon>
                批量导出
              </el-button>
            </el-button-group>
          </div>
        </div>
      </transition>

      <!-- 批量删除确认对话框 -->
      <el-dialog
        v-model="batchDeleteDialogVisible"
        title="批量删除确认"
        width="500px"
        :close-on-click-modal="false"
      >
        <div class="batch-delete-content">
          <el-alert type="warning" :closable="false" show-icon>
            <template #title>
              <div class="alert-title">
                <span
                  >您即将删除
                  <strong class="danger-text">{{
                    selectedItems.length
                  }}</strong>
                  条记录</span
                >
              </div>
            </template>
          </el-alert>

          <div class="delete-preview">
            <div class="preview-header">
              <el-icon><List /></el-icon>
              <span>待删除的记录：</span>
            </div>
            <div class="preview-list">
              <div
                v-for="item in selectedItems.slice(0, 5)"
                :key="item.id"
                class="preview-item"
              >
                <el-tag :type="getPlatformTagType(item.source)" size="small">
                  {{ getPlatformLabel(item.source) }}
                </el-tag>
                <span class="preview-title">{{ item.title }}</span>
                <span class="preview-date">{{
                  formatDate(item.created_at)
                }}</span>
              </div>
              <div v-if="selectedItems.length > 5" class="preview-more">
                还有 {{ selectedItems.length - 5 }} 条记录...
              </div>
            </div>
          </div>

          <el-alert type="error" :closable="false" class="warning-alert">
            此操作不可撤销，请谨慎操作！
          </el-alert>
        </div>

        <template #footer>
          <div class="dialog-footer">
            <el-button @click="batchDeleteDialogVisible = false">
              取消
            </el-button>
            <el-button
              type="danger"
              :loading="batchDeleting"
              @click="confirmBatchDelete"
            >
              <el-icon><Delete /></el-icon>
              确认删除
            </el-button>
          </div>
        </template>
      </el-dialog>

      <!-- 详情查看对话框 - 增强版 -->
      <el-dialog
        v-model="detailDialogVisible"
        :title="detailDialogTitle"
        width="70%"
        destroy-on-close
        append-to-body
        align-center
        class="detail-dialog"
      >
        <div v-if="currentDetailItem" class="detail-content">
          <!-- 头部信息卡片 -->
          <el-card class="detail-header-card" shadow="never">
            <div class="detail-header">
              <div class="header-left">
                <el-tag
                  :type="getPlatformTagType(currentDetailItem.source)"
                  size="large"
                  class="platform-tag-large"
                >
                  {{ getPlatformLabel(currentDetailItem.source) }}
                </el-tag>
                <el-tag
                  :type="getStatusTagType(currentDetailItem.status)"
                  size="large"
                >
                  {{ getStatusLabel(currentDetailItem.status) }}
                </el-tag>
              </div>
              <div class="header-right">
                <el-button
                  type="primary"
                  :icon="Download"
                  @click="exportSingleItem(currentDetailItem)"
                >
                  导出
                </el-button>
                <el-button
                  v-if="currentDetailItem.source_url"
                  type="success"
                  @click="openSourceUrl(currentDetailItem.source_url)"
                >
                  <el-icon><Link /></el-icon>
                  访问原文
                </el-button>
              </div>
            </div>
          </el-card>

          <!-- 基本信息 -->
          <el-card class="detail-section" shadow="never">
            <template #header>
              <div class="section-header">
                <el-icon><InfoFilled /></el-icon>
                <span>基本信息</span>
              </div>
            </template>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="标题" :span="2">
                <div class="detail-title">{{ currentDetailItem.title }}</div>
              </el-descriptions-item>
              <el-descriptions-item label="作者">
                {{ currentDetailItem.author || "-" }}
              </el-descriptions-item>
              <el-descriptions-item label="采集时间">
                {{ formatDate(currentDetailItem.created_at) }}
              </el-descriptions-item>
              <el-descriptions-item label="来源链接" :span="2">
                <el-link
                  v-if="currentDetailItem.source_url"
                  :href="currentDetailItem.source_url"
                  target="_blank"
                  type="primary"
                  :underline="false"
                >
                  {{ currentDetailItem.source_url }}
                  <el-icon><TopRight /></el-icon>
                </el-link>
                <span v-else>-</span>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>

          <!-- 元数据 -->
          <el-card
            v-if="hasMetadata(currentDetailItem)"
            class="detail-section"
            shadow="never"
          >
            <template #header>
              <div class="section-header">
                <el-icon><DataAnalysis /></el-icon>
                <span>元数据</span>
              </div>
            </template>
            <el-descriptions :column="2" border>
              <el-descriptions-item
                v-if="currentDetailItem.strategy"
                label="采集策略"
              >
                <el-tag type="info" size="small">
                  {{ getStrategyLabel(currentDetailItem.strategy) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item
                v-if="currentDetailItem.ai_optimized"
                label="AI优化"
              >
                <el-tag type="success" size="small">
                  <el-icon><MagicStick /></el-icon>
                  已启用
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item
                v-if="currentDetailItem.cost"
                label="采集成本"
              >
                <span class="cost-value"
                  >¥{{ currentDetailItem.cost.toFixed(4) }}</span
                >
              </el-descriptions-item>
              <el-descriptions-item
                v-if="
                  currentDetailItem.keywords &&
                  currentDetailItem.keywords.length > 0
                "
                label="采集关键词"
                :span="2"
              >
                <div class="keywords-display">
                  <el-tag
                    v-for="keyword in currentDetailItem.keywords"
                    :key="keyword"
                    size="small"
                    effect="plain"
                    class="keyword-tag"
                  >
                    {{ keyword }}
                  </el-tag>
                </div>
              </el-descriptions-item>
              
              <el-descriptions-item label="素材标签" :span="2">
                <div class="keywords-display" style="align-items: center;">
                  <template v-if="currentDetailItem.tags && currentDetailItem.tags.length > 0">
                    <el-tag
                      v-for="tag in currentDetailItem.tags"
                      :key="tag"
                      size="small"
                      type="success"
                      class="keyword-tag"
                    >
                      <el-icon><CollectionTag /></el-icon>
                      {{ tag }}
                    </el-tag>
                  </template>
                  <span v-else class="no-data" style="margin-right: 8px;">无标签</span>
                  <el-button size="small" type="primary" link @click="openEditTagsDialog(currentDetailItem)">
                    <el-icon><Edit /></el-icon> 编辑标签
                  </el-button>
                </div>
              </el-descriptions-item>
              <el-descriptions-item
                v-if="currentDetailItem.summary"
                label="摘要"
                :span="2"
              >
                <div class="summary-display">
                  {{ currentDetailItem.summary }}
                </div>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>

          <!-- 关键词匹配信息 - Requirements: 3.2, 3.3 -->
          <el-card
            v-if="hasKeywordMatchInfo(currentDetailItem)"
            class="detail-section"
            shadow="never"
          >
            <template #header>
              <div class="section-header">
                <el-icon><Search /></el-icon>
                <span>关键词匹配</span>
                <el-tag
                  v-if="currentDetailItem.relevance_score"
                  size="small"
                  :type="getRelevanceTagType(currentDetailItem.relevance_score)"
                  class="relevance-score-tag"
                >
                  相关度:
                  {{ formatRelevanceScore(currentDetailItem.relevance_score) }}
                </el-tag>
              </div>
            </template>
            <div class="keyword-match-content">
              <!-- 匹配的关键词 -->
              <div
                v-if="getMatchedKeywords(currentDetailItem).length > 0"
                class="matched-keywords-section"
              >
                <div class="match-label">匹配的关键词：</div>
                <div class="matched-keywords-list">
                  <el-tag
                    v-for="keyword in getMatchedKeywords(currentDetailItem)"
                    :key="keyword"
                    type="success"
                    size="small"
                    effect="light"
                    class="matched-keyword-tag"
                  >
                    <el-icon><CircleCheck /></el-icon>
                    {{ keyword }}
                  </el-tag>
                </div>
              </div>
              <!-- 未匹配的关键词 -->
              <div
                v-if="getUnmatchedKeywords(currentDetailItem).length > 0"
                class="unmatched-keywords-section"
              >
                <div class="match-label">未匹配的关键词：</div>
                <div class="unmatched-keywords-list">
                  <el-tag
                    v-for="keyword in getUnmatchedKeywords(currentDetailItem)"
                    :key="keyword"
                    type="info"
                    size="small"
                    effect="plain"
                    class="unmatched-keyword-tag"
                  >
                    {{ keyword }}
                  </el-tag>
                </div>
              </div>
              <!-- 降级警告 -->
              <el-alert
                v-if="isFallbackMethod(currentDetailItem)"
                type="warning"
                :closable="false"
                show-icon
                class="fallback-alert"
              >
                <template #title>
                  <span>⚠️ 降级采集提示</span>
                </template>
                <template #default>
                  <p>当前显示的是热门话题，非关键词搜索结果。</p>
                  <p
                    v-if="
                      currentDetailItem.fallback_reason ||
                      currentDetailItem.metadata?.fallback_reason
                    "
                  >
                    原因:
                    {{
                      currentDetailItem.fallback_reason ||
                      currentDetailItem.metadata?.fallback_reason
                    }}
                  </p>
                </template>
              </el-alert>
            </div>
          </el-card>

          <!-- 图片预览 -->
          <el-card
            v-if="hasDetailImages(currentDetailItem)"
            class="detail-section"
            shadow="never"
          >
            <template #header>
              <div class="section-header">
                <el-icon><Picture /></el-icon>
                <span>图片预览</span>
                <el-tag size="small" type="info" class="image-count">
                  {{ getImageCount(currentDetailItem) }} 张
                </el-tag>
              </div>
            </template>
            <div class="images-grid">
              <!-- 特色图片 -->
              <div
                v-if="
                  currentDetailItem.featured_image &&
                  currentDetailItem.featured_image.url
                "
                class="image-item featured"
              >
                <el-image
                  :src="currentDetailItem.featured_image.url"
                  :preview-src-list="getAllImageUrls(currentDetailItem)"
                  fit="cover"
                  class="detail-image"
                  lazy
                >
                  <template #error>
                    <div class="image-error">
                      <el-icon><PictureFilled /></el-icon>
                      <span>加载失败</span>
                    </div>
                  </template>
                </el-image>
                <div class="image-label">特色图片</div>
              </div>
              <!-- 其他图片 -->
              <div
                v-for="(image, index) in currentDetailItem.images"
                :key="index"
                class="image-item"
              >
                <el-image
                  :src="image.url"
                  :preview-src-list="getAllImageUrls(currentDetailItem)"
                  :initial-index="
                    index + (currentDetailItem.featured_image ? 1 : 0)
                  "
                  fit="cover"
                  class="detail-image"
                  lazy
                >
                  <template #error>
                    <div class="image-error">
                      <el-icon><PictureFilled /></el-icon>
                      <span>加载失败</span>
                    </div>
                  </template>
                </el-image>
                <div v-if="image.alt" class="image-label">{{ image.alt }}</div>
              </div>
            </div>
          </el-card>

          <!-- 完整内容 -->
          <el-card
            v-if="currentDetailItem.content || currentDetailItem.full_content"
            class="detail-section"
            shadow="never"
          >
            <template #header>
              <div class="section-header">
                <el-icon><Document /></el-icon>
                <span>完整内容</span>
                <el-button
                  type="primary"
                  text
                  size="small"
                  @click="
                    copyContent(
                      currentDetailItem.content ||
                        currentDetailItem.full_content,
                    )
                  "
                >
                  <el-icon><CopyDocument /></el-icon>
                  复制内容
                </el-button>
              </div>
            </template>
            <div
              class="content-display"
              v-html="getHighlightedContent(currentDetailItem)"
            ></div>
          </el-card>
        </div>

        <template #footer>
          <div class="dialog-footer">
            <el-button @click="detailDialogVisible = false"> 关闭 </el-button>
            <el-button type="danger" @click="deleteFromDetail">
              <el-icon><Delete /></el-icon>
              删除此记录
            </el-button>
          </div>
        </template>
      </el-dialog>

      <!-- 空状态 -->
      <div v-if="!loading && data.length === 0" class="empty-state">
        <div class="empty-state-content">
          <div class="empty-icon">
            <el-icon><FolderOpened /></el-icon>
          </div>
          <h3 class="empty-title">
            {{ hasActiveFilters ? "未找到匹配的记录" : "还没有采集记录" }}
          </h3>
          <p class="empty-description">
            {{
              hasActiveFilters
                ? "尝试调整筛选条件或清空筛选以查看所有记录"
                : "开始您的第一次数据采集，探索各大平台的热门内容"
            }}
          </p>

          <div v-if="!hasActiveFilters" class="empty-actions">
            <el-button
              type="primary"
              size="large"
              @click="handleStartCollection"
            >
              <el-icon><VideoPlay /></el-icon>
              开始采集
            </el-button>
            <el-button size="large" @click="handleViewGuide">
              <el-icon><QuestionFilled /></el-icon>
              查看使用指南
            </el-button>
          </div>

          <div v-else class="empty-actions">
            <el-button type="primary" size="large" @click="clearAllFilters">
              <el-icon><RefreshLeft /></el-icon>
              清空筛选
            </el-button>
          </div>

          <!-- 快速入门提示 -->
          <div v-if="!hasActiveFilters" class="quick-start-tips">
            <div class="tips-header">
              <el-icon><Promotion /></el-icon>
              <span>快速入门</span>
            </div>
            <div class="tips-list">
              <div class="tip-item">
                <span class="tip-number">1</span>
                <span class="tip-text">选择要采集的平台（支持多选）</span>
              </div>
              <div class="tip-item">
                <span class="tip-number">2</span>
                <span class="tip-text">输入关键词或选择热门话题</span>
              </div>
              <div class="tip-item">
                <span class="tip-number">3</span>
                <span class="tip-text">点击"开始采集"按钮</span>
              </div>
              <div class="tip-item">
                <span class="tip-number">4</span>
                <span class="tip-text">等待采集完成，查看结果</span>
              </div>
            </div>
          </div>

          <!-- 示例链接 -->
          <div v-if="!hasActiveFilters" class="example-links">
            <el-link type="primary" @click="loadExample('trending')">
              <el-icon><TrendCharts /></el-icon>
              查看热门话题示例
            </el-link>
            <el-link type="success" @click="loadExample('keyword')">
              <el-icon><Search /></el-icon>
              查看关键词搜索示例
            </el-link>
          </div>
        </div>
      </div>

      <!-- 骨架屏加载效果 - Requirements: 5.5 -->
      <div v-if="loading && data.length === 0" class="table-skeleton">
        <div class="skeleton-header">
          <div class="skeleton-cell checkbox"></div>
          <div class="skeleton-cell time"></div>
          <div class="skeleton-cell platform"></div>
          <div class="skeleton-cell title"></div>
          <div class="skeleton-cell content"></div>
          <div class="skeleton-cell keywords"></div>
          <div class="skeleton-cell status"></div>
          <div class="skeleton-cell actions"></div>
        </div>
        <div v-for="i in 5" :key="i" class="skeleton-row">
          <div class="skeleton-cell checkbox">
            <div class="skeleton-box small"></div>
          </div>
          <div class="skeleton-cell time">
            <div class="skeleton-box medium"></div>
          </div>
          <div class="skeleton-cell platform">
            <div class="skeleton-box tag"></div>
          </div>
          <div class="skeleton-cell title">
            <div class="skeleton-box large"></div>
          </div>
          <div class="skeleton-cell content">
            <div class="skeleton-box xlarge"></div>
          </div>
          <div class="skeleton-cell keywords">
            <div class="skeleton-box tag"></div>
          </div>
          <div class="skeleton-cell status">
            <div class="skeleton-box tag"></div>
          </div>
          <div class="skeleton-cell actions">
            <div class="skeleton-box button"></div>
            <div class="skeleton-box button"></div>
          </div>
        </div>
      </div>

      <!-- 数据表格 - 列顺序优化: 选择框、时间、平台、标题、内容预览、关键词匹配、状态、操作 -->
      <!-- Requirements: 5.1, 5.4 - 支持点击表头排序 -->
      <!-- Requirements: 1.1 - 点击列表项打开内容详情弹窗，支持键盘导航 -->
      <el-table
        v-if="data.length > 0"
        ref="tableRef"
        v-loading="loading"
        :data="sortedData"
        stripe
        style="width: 100%"
        :table-layout="'auto'"
        :default-sort="{ prop: sortState.prop, order: sortState.order }"
        :row-class-name="getRowClassName"
        highlight-current-row
        tabindex="0"
        @selection-change="handleSelectionChange"
        @sort-change="handleSortChange"
        @row-click="handleRowClick"
        @keydown="handleTableKeydown"
      >
        <!-- 1. 选择框列 -->
        <el-table-column type="selection" width="55" />

        <!-- 2. 时间列 -->
        <el-table-column label="时间" width="120" sortable prop="created_at">
          <template #default="{ row }">
            <el-tooltip
              :content="formatFullDate(row.created_at)"
              placement="top"
            >
              <div class="time-display-compact">
                <el-icon class="time-icon"><Clock /></el-icon>
                <span class="time-text">{{
                  formatRelativeTime(row.created_at)
                }}</span>
              </div>
            </el-tooltip>
          </template>
        </el-table-column>

        <!-- 3. 平台列 -->
        <el-table-column
          label="平台"
          width="100"
          align="center"
          sortable
          prop="source"
        >
          <template #default="{ row }">
            <el-tag :type="getPlatformTagType(row.source)" size="small">
              {{ getPlatformLabel(row.source) }}
            </el-tag>
          </template>
        </el-table-column>

        <!-- 4. 标题列 -->
        <el-table-column
          prop="title"
          label="标题"
          :min-width="150"
          show-overflow-tooltip
          sortable
        />

        <!-- 5. 内容预览列 - Requirements: 3.1, 3.2 内容截断显示（100字符），悬停显示更多内容（300字符） -->
        <el-table-column prop="content" label="内容预览" :min-width="200">
          <template #default="{ row }">
            <el-tooltip
              :content="getTooltipContent(row.content)"
              placement="top"
              :disabled="!row.content || row.content.length <= 100"
              :show-after="300"
              effect="light"
              popper-class="content-preview-tooltip"
            >
              <div class="content-preview">
                <div
                  class="content-text"
                  :class="{
                    truncated: row.content && row.content.length > 100,
                  }"
                >
                  {{ getContentPreview(row.content) }}
                </div>
              </div>
            </el-tooltip>
          </template>
        </el-table-column>

        <!-- 6. 图片数量徽章列 - Requirements: 3.3 有图片时显示图片图标和数量 -->
        <el-table-column label="图片" width="80" align="center">
          <template #default="{ row }">
            <div v-if="getImageCount(row) > 0" class="image-count-badge">
              <el-icon class="image-icon"><Picture /></el-icon>
              <span class="image-count">{{ getImageCount(row) }}</span>
            </div>
            <span v-else class="no-image-text">-</span>
          </template>
        </el-table-column>

        <!-- 7. 关键词匹配标签列 - Requirements: 5.1, 1.2, 1.3 -->
        <el-table-column label="关键词匹配" width="180">
          <template #default="{ row }">
            <KeywordMatchBadge
              :keywords="row.search_keywords || row.keywords || []"
              :matched-keywords="
                row.matched_keywords || getMatchedKeywords(row)
              "
              :is-fallback="isFallbackMethod(row)"
              :fallback-reason="
                row.fallback_reason || row.metadata?.fallback_reason || ''
              "
              :relevance-score="row.relevance_score || 0"
              :show-relevance-score="true"
              :max-display-keywords="2"
            />
          </template>
        </el-table-column>

        <!-- 8. 状态列 -->
        <el-table-column
          prop="status"
          label="状态"
          width="90"
          align="center"
          sortable
        >
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <!-- 9. 素材标签列 -->
        <el-table-column label="素材标签" :min-width="120">
          <template #default="{ row }">
            <div style="display: flex; flex-wrap: wrap; gap: 4px;">
              <template v-if="row.tags && row.tags.length > 0">
                <el-tag
                  v-for="tag in row.tags.slice(0, 2)"
                  :key="tag"
                  size="small"
                  type="success"
                >
                  {{ tag }}
                </el-tag>
                <el-tag v-if="row.tags.length > 2" size="small" type="info">
                  +{{ row.tags.length - 2 }}
                </el-tag>
              </template>
              <span v-else class="no-data" style="font-size: 12px">-</span>
            </div>
          </template>
        </el-table-column>

        <!-- 10. 操作列 -->
        <el-table-column label="操作" width="160" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-tooltip content="编辑标签" placement="top">
                <el-button
                  class="action-btn"
                  circle
                  size="small"
                  type="success"
                  plain
                  @click.stop="openEditTagsDialog(row)"
                >
                  <el-icon><CollectionTag /></el-icon>
                </el-button>
              </el-tooltip>
              
              <el-tooltip content="查看详情" placement="top">
                <el-button
                  class="action-btn action-btn--view"
                  circle
                  size="small"
                  @click="handleView(row)"
                >
                  <el-icon><View /></el-icon>
                </el-button>
              </el-tooltip>

              <el-tooltip content="删除记录" placement="top">
                <el-button
                  class="action-btn action-btn--delete"
                  circle
                  size="small"
                  @click="handleDelete(row)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 编辑标签对话框 -->
      <el-dialog
        v-model="editTagsDialogVisible"
        title="编辑素材标签"
        width="400px"
        :close-on-click-modal="false"
      >
        <div style="margin-bottom: 16px;">
          对素材 <strong>{{ tagEditItem?.title || '' }}</strong> 打标签，方便后续检索管理。
        </div>
        <el-select
          v-model="editingTags"
          multiple
          filterable
          allow-create
          default-first-option
          placeholder="选择或输入标签按回车创建"
          style="width: 100%"
        >
          <!-- 这里可以配置常用标签库选项，当前使用自创输入 -->
          <el-option
            v-for="item in commonTags"
            :key="item"
            :label="item"
            :value="item"
          />
        </el-select>
        <template #footer>
          <div class="dialog-footer">
            <el-button @click="editTagsDialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="savingTags" @click="saveTags">
              保存
            </el-button>
          </div>
        </template>
      </el-dialog>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="localPagination.currentPage"
          v-model:page-size="localPagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </template>
  </el-card>
</template>

<script setup>
/**
 * CollectionHistory - 数据采集历史列表组件
 *
 * @component
 * @example
 * <CollectionHistory
 *   :data="collectionData"
 *   :loading="loading"
 *   :total="total"
 *   :filters="filters"
 *   :pagination="pagination"
 *   :available-platforms="platforms"
 *   @refresh="handleRefresh"
 *   @search="handleSearch"
 *   @view="handleView"
 *   @delete="handleDelete"
 *   @batch-delete="handleBatchDelete"
 *   @filter-change="handleFilterChange"
 *   @page-change="handlePageChange"
 * />
 */

import { createLogger } from "@/utils/logger";
const log = createLogger("CollectionHistory");
import { ref, computed, watch } from "vue";
import { useRouter } from "vue-router";
import { useDebounceFn } from "@vueuse/core";
import {
  List,
  Refresh,
  Search,
  Delete,
  View,
  Operation,
  MagicStick,
  Coin,
  Document,
  Grid,
  Filter,
  CircleCheck,
  CircleClose,
  Loading,
  Download,
  Select,
  Link,
  InfoFilled,
  DataAnalysis,
  Picture,
  PictureFilled,
  CopyDocument,
  TopRight,
  FolderOpened,
  VideoPlay,
  QuestionFilled,
  RefreshLeft,
  Promotion,
  TrendCharts,
  ArrowRight,
  Clock,
  WarningFilled,
  Connection,
  Monitor,
  Cpu,
  CollectionTag,
  Edit,
} from "@element-plus/icons-vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { dataCollection as dataCollectionApi } from "@/api/modules/dataCollection";
// 导入关键词匹配标签组件 - Requirements: 5.1, 1.2, 1.3
import KeywordMatchBadge from "./KeywordMatchBadge.vue";
import {
  availablePlatforms as globalPlatforms,
  getPlatformLabel,
} from "@/config/platforms";

/**
 * Props定义
 */
const props = defineProps({
  /** 数据列表 */
  data: {
    type: Array,
    default: () => [],
  },
  /** 加载状态 */
  loading: {
    type: Boolean,
    default: false,
  },
  /** 总记录数 */
  total: {
    type: Number,
    default: 0,
  },
  /** 筛选条件 */
  filters: {
    type: Object,
    default: () => ({}),
  },
  /** 分页信息 */
  pagination: {
    type: Object,
    default: () => ({
      currentPage: 1,
      pageSize: 20,
    }),
  },
  /** 可用平台列表 */
  availablePlatforms: {
    type: Array,
    default: () => [],
  },
  /** 紧凑模式 - 默认显示5条记录 */
  compact: {
    type: Boolean,
    default: false,
  },
  /** 紧凑模式下默认显示条数 */
  compactLimit: {
    type: Number,
    default: 5,
  },
  /** 查看全部的跳转链接 */
  viewAllLink: {
    type: String,
    default: "/data-collection",
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 刷新数据 */
  refresh: () => true,
  /** 搜索 */
  search: () => true,
  /** 查看详情 */
  view: (row) => true,
  /** 删除 */
  delete: (row) => true,
  /** 批量删除 */
  "batch-delete": (ids) => true,
  /** 批量发送到AI生成 - Requirements: 5.3 */
  "batch-send-to-ai": (items) => true,
  /** 筛选条件变化 */
  "filter-change": (filters) => true,
  /** 分页变化 */
  "page-change": (pagination) => true,
  /** 查看全部（紧凑模式） */
  "view-all": () => true,
});

// 紧凑模式下显示的数据
const compactData = computed(() => {
  if (!props.compact) return props.data;
  return props.data.slice(0, props.compactLimit);
});

// 是否有更多数据（紧凑模式）
const hasMoreData = computed(() => {
  return props.total > props.compactLimit;
});

// 路由实例
const router = useRouter();

/**
 * 排序后的数据 - Requirements: 5.4
 * 支持点击表头按该列排序，支持升序/降序切换
 */
const sortedData = computed(() => {
  if (!sortState.value.prop || !sortState.value.order) {
    return props.data;
  }

  const { prop, order } = sortState.value;
  const sortedArray = [...props.data];

  sortedArray.sort((a, b) => {
    let valueA = a[prop];
    let valueB = b[prop];

    // 处理空值
    if (valueA === null || valueA === undefined) valueA = "";
    if (valueB === null || valueB === undefined) valueB = "";

    // 日期类型特殊处理
    if (prop === "created_at") {
      valueA = new Date(valueA).getTime();
      valueB = new Date(valueB).getTime();
    }

    // 字符串比较
    if (typeof valueA === "string" && typeof valueB === "string") {
      valueA = valueA.toLowerCase();
      valueB = valueB.toLowerCase();
    }

    let result = 0;
    if (valueA < valueB) result = -1;
    else if (valueA > valueB) result = 1;

    // 降序时反转结果
    return order === "descending" ? -result : result;
  });

  return sortedArray;
});

/**
 * 处理查看全部（紧凑模式）
 */
const handleViewAll = () => {
  emit("view-all");
  if (props.viewAllLink) {
    router.push(props.viewAllLink);
  }
};

// 表格引用 - Requirements: 1.1 支持键盘导航
const tableRef = ref(null);

// 当前选中的行索引（用于键盘导航）
const currentRowIndex = ref(-1);

// 选中的项
const selectedItems = ref([]);

// 搜索关键词
const searchKeyword = ref("");

// 筛选结果计数
const filteredCount = ref(null);

// 批量删除对话框
const batchDeleteDialogVisible = ref(false);

// 批量操作加载状态 - Requirements: 5.3
const batchDeleting = ref(false);
const batchExporting = ref(false);
const batchSendingToAI = ref(false);

// 排序状态 - Requirements: 5.4
const sortState = ref({
  prop: "",
  order: "",
});

// 编辑标签对话框状态
const editTagsDialogVisible = ref(false);
const tagEditItem = ref(null);
const editingTags = ref([]);
const savingTags = ref(false);
const commonTags = ref(["爆款", "干货", "灵感", "数据", "教程", "设计库"]);

// 打开编辑标签
const openEditTagsDialog = (row) => {
  tagEditItem.value = row;
  editingTags.value = row.tags ? [...row.tags] : [];
  editTagsDialogVisible.value = true;
};

// 保存标签
const saveTags = async () => {
  if (!tagEditItem.value) return;
  savingTags.value = true;
  try {
    await dataCollectionApi.updateTags(tagEditItem.value.id, editingTags.value);
    ElMessage.success("标签更新成功");
    // 更新本地数据
    tagEditItem.value.tags = [...editingTags.value];
    
    // 如果当前打开了详情框且正是这个数据项，同步更新以保证响应性
    if (currentDetailItem.value && currentDetailItem.value.id === tagEditItem.value.id) {
       currentDetailItem.value.tags = [...editingTags.value];
    }

    editTagsDialogVisible.value = false;
  } catch (error) {
    ElMessage.error("标签更新失败: " + (error.message || "未知错误"));
  } finally {
    savingTags.value = false;
  }
};

// 详情对话框
const detailDialogVisible = ref(false);
const currentDetailItem = ref(null);

// 详情对话框标题
const detailDialogTitle = computed(() => {
  if (!currentDetailItem.value) return "详情";
  return `📖 ${currentDetailItem.value.title || "内容详情"}`;
});

// 本地筛选条件（使用computed实现双向绑定）
const localFilters = computed({
  get: () => props.filters,
  set: (value) => emit("filter-change", value),
});

// 本地分页信息
const localPagination = computed({
  get: () => props.pagination,
  set: (value) => emit("page-change", value),
});

// 日期快捷选项
const dateShortcuts = [
  {
    text: "今天",
    value: () => {
      const today = new Date();
      return [today, today];
    },
  },
  {
    text: "最近7天",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 7);
      return [start, end];
    },
  },
  {
    text: "最近30天",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 30);
      return [start, end];
    },
  },
  {
    text: "本月",
    value: () => {
      const end = new Date();
      const start = new Date(end.getFullYear(), end.getMonth(), 1);
      return [start, end];
    },
  },
];

// 检查是否有激活的筛选条件
const hasActiveFilters = computed(() => {
  return (
    localFilters.value.platform ||
    localFilters.value.status ||
    (localFilters.value.dateRange &&
      localFilters.value.dateRange.length === 2) ||
    searchKeyword.value
  );
});

/**
 * 获取平台标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getPlatformTagType = (platform) => {
  const p = globalPlatforms.find((p) => p.value === platform);
  return p ? p.badgeType : "info";
};

/**
 * 获取平台标签
 */

/**
 * 获取状态标签类型
 */
const getStatusTagType = (status) => {
  const typeMap = {
    completed: "success",
    success: "success",
    failed: "danger",
    error: "danger",
    running: "warning",
    processing: "warning",
    pending: "info",
  };
  return typeMap[status] || "info";
};

/**
 * 获取状态标签
 */
const getStatusLabel = (status) => {
  const labelMap = {
    completed: "已完成",
    success: "成功",
    failed: "失败",
    error: "错误",
    running: "进行中",
    processing: "处理中",
    pending: "待处理",
  };
  return labelMap[status] || status;
};

/**
 * 获取采集策略标签
 */
const getStrategyLabel = (strategy) => {
  const labels = {
    auto: "自动",
    api_only: "API",
    ai_only: "AI",
    hybrid: "混合",
  };
  return labels[strategy] || strategy;
};

/**
 * 获取采集方式标签
 * Requirements: 4.1, 4.3 - 显示实际使用的采集方式
 */
const getMethodLabel = (sourceType) => {
  const labels = {
    api: "API",
    crawler: "爬虫",
    ai: "AI",
    rsshub: "RSSHub",
    fallback: "降级",
    auto: "自动",
  };
  return labels[sourceType] || sourceType || "未知";
};

/**
 * 获取采集方式标签类型
 * Requirements: 4.1, 4.3 - 不同采集方式使用不同颜色标识
 */
const getMethodTagType = (sourceType) => {
  const typeMap = {
    api: "success",
    crawler: "primary",
    ai: "warning",
    rsshub: "info",
    fallback: "danger",
    auto: "info",
  };
  return typeMap[sourceType] || "info";
};

/**
 * 获取采集方式图标
 * Requirements: 4.1 - 使用图标增强可视化
 */
const getMethodIcon = (sourceType) => {
  const iconMap = {
    api: Connection,
    crawler: Monitor,
    ai: Cpu,
    rsshub: Promotion,
    fallback: WarningFilled,
    auto: Operation,
  };
  return iconMap[sourceType] || null;
};

/**
 * 判断是否为降级方式
 * Requirements: 4.2 - 降级时显示警告提示
 */
const isFallbackMethod = (row) => {
  // 检查 source_type 是否为 fallback
  if (row.source_type === "fallback") return true;

  // 检查 metadata 中的 is_fallback 标记
  if (row.metadata?.is_fallback) return true;

  // 检查 is_fallback 字段
  if (row.is_fallback) return true;

  return false;
};

/**
 * 获取采集方式提示信息
 * Requirements: 4.2 - 降级时显示警告提示，说明降级原因
 */
const getMethodTooltip = (row) => {
  if (!isFallbackMethod(row)) return "";

  // 获取降级原因
  const fallbackReason =
    row.fallback_reason || row.metadata?.fallback_reason || "主要采集方式失败";

  return `⚠️ 降级采集\n原因: ${fallbackReason}\n当前显示的是热门话题，非关键词搜索结果`;
};

/**
 * 判断是否有图片
 */
const hasImage = (row) => {
  return (
    (row.featured_image && row.featured_image.url) ||
    (row.images && row.images.length > 0)
  );
};

/**
 * 内容截断配置
 * Requirements: 3.1, 3.2 - 内容预览截断显示
 * - 列表显示最多100字符
 * - 悬停提示显示最多300字符
 */
const CONTENT_TRUNCATE_CONFIG = {
  maxLength: 100, // 列表显示最大长度 (Requirements: 3.1)
  tooltipMaxLength: 300, // 悬停提示最大长度 (Requirements: 3.2)
  ellipsis: "...", // 省略号
};

/**
 * 截断内容文本
 * Requirements: 5.2 - 长内容截断显示，悬停显示完整内容
 *
 * @param {string} content - 原始内容
 * @param {number} maxLength - 最大显示长度
 * @param {string} ellipsis - 省略号字符
 * @returns {string} - 截断后的内容
 */
const truncateContent = (
  content,
  maxLength = CONTENT_TRUNCATE_CONFIG.maxLength,
  ellipsis = CONTENT_TRUNCATE_CONFIG.ellipsis,
) => {
  if (!content || typeof content !== "string") return "";
  const trimmedContent = content.trim();
  if (trimmedContent.length <= maxLength) return trimmedContent;
  return trimmedContent.substring(0, maxLength) + ellipsis;
};

/**
 * 获取内容预览（列表显示）
 * Requirements: 3.1 - 内容截断显示（最多100字符）
 */
const getContentPreview = (content) => {
  if (!content) return "暂无内容";
  return truncateContent(
    content,
    CONTENT_TRUNCATE_CONFIG.maxLength,
    CONTENT_TRUNCATE_CONFIG.ellipsis,
  );
};

/**
 * 获取悬停提示内容
 * Requirements: 3.2 - 悬停提示显示更多内容（最多300字符）
 */
const getTooltipContent = (content) => {
  if (!content) return "暂无内容";
  return truncateContent(
    content,
    CONTENT_TRUNCATE_CONFIG.tooltipMaxLength,
    CONTENT_TRUNCATE_CONFIG.ellipsis,
  );
};

/**
 * 格式化日期（保留用于其他地方）
 */
const formatDate = (dateString) => {
  if (!dateString) return "-";
  const date = new Date(dateString);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

/**
 * 格式化完整日期（用于tooltip显示）
 */
const formatFullDate = (dateString) => {
  if (!dateString) return "-";
  const date = new Date(dateString);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
};

/**
 * 格式化相对时间（更友好的显示方式）
 */
const formatRelativeTime = (dateString) => {
  if (!dateString) return "-";
  const date = new Date(dateString);
  const now = new Date();
  const diff = now - date;

  // 小于1分钟
  if (diff < 60000) {
    return "刚刚";
  }

  // 小于1小时
  if (diff < 3600000) {
    const minutes = Math.floor(diff / 60000);
    return `${minutes}分钟前`;
  }

  // 小于24小时
  if (diff < 86400000) {
    const hours = Math.floor(diff / 3600000);
    return `${hours}小时前`;
  }

  // 判断是否是今天
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const dateDay = new Date(date);
  dateDay.setHours(0, 0, 0, 0);

  if (dateDay.getTime() === today.getTime()) {
    return `今天 ${date.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`;
  }

  // 判断是否是昨天
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);
  if (dateDay.getTime() === yesterday.getTime()) {
    return `昨天 ${date.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`;
  }

  // 判断是否是本周
  const weekAgo = new Date(today);
  weekAgo.setDate(weekAgo.getDate() - 7);
  if (date > weekAgo) {
    const days = Math.floor(diff / 86400000);
    return `${days}天前`;
  }

  // 判断是否是今年
  if (date.getFullYear() === now.getFullYear()) {
    return date.toLocaleDateString("zh-CN", { month: "short", day: "numeric" });
  }

  // 其他情况显示完整日期
  return date.toLocaleDateString("zh-CN", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
};

/**
 * 即时筛选 - 筛选条件变化时立即触发
 */
const handleInstantFilter = () => {
  // 更新筛选结果计数
  filteredCount.value = props.data.length;

  // 触发筛选变化事件
  emit("filter-change", {
    ...localFilters.value,
    keyword: searchKeyword.value,
  });

  // 触发搜索
  emit("search");
};

/**
 * 搜索输入处理 - 使用防抖
 */
const handleSearchInput = useDebounceFn(() => {
  handleInstantFilter();
}, 300);

/**
 * 清除单个筛选条件
 */
const clearFilter = (filterKey) => {
  if (filterKey === "keyword") {
    searchKeyword.value = "";
  } else if (filterKey === "dateRange") {
    localFilters.value.dateRange = null;
  } else {
    localFilters.value[filterKey] = "";
  }
  handleInstantFilter();
};

/**
 * 清空所有筛选条件
 */
const clearAllFilters = () => {
  searchKeyword.value = "";
  localFilters.value.platform = "";
  localFilters.value.status = "";
  localFilters.value.dateRange = null;
  filteredCount.value = null;
  handleInstantFilter();
};

/**
 * 处理选择变化
 */
const handleSelectionChange = (selection) => {
  selectedItems.value = selection;
};

/**
 * 处理排序变化 - Requirements: 5.4
 * 点击表头按该列排序，支持升序/降序切换
 */
const handleSortChange = ({ prop, order }) => {
  sortState.value = { prop: prop || "", order: order || "" };
};

/**
 * 处理刷新
 */
const handleRefresh = () => {
  emit("refresh");
};

/**
 * 处理搜索
 */
const handleSearch = () => {
  emit("search");
};

/**
 * 处理查看
 * 注意：只在组件内部显示详情弹框，不再触发父组件的view事件
 * 避免出现两个弹框的问题
 */
const handleView = (row) => {
  currentDetailItem.value = row;
  detailDialogVisible.value = true;
};

/**
 * 处理行点击 - Requirements: 1.1 点击列表项打开内容详情弹窗
 * @param {Object} row - 点击的行数据
 * @param {Object} column - 点击的列
 * @param {Event} event - 点击事件
 */
const handleRowClick = (row, column, event) => {
  // 如果点击的是选择框列或操作列，不触发查看
  if (column && (column.type === "selection" || column.label === "操作")) {
    return;
  }

  // 更新当前行索引
  const index = sortedData.value.findIndex((item) => item.id === row.id);
  currentRowIndex.value = index;

  // 打开详情弹窗
  handleView(row);
};

/**
 * 获取行的CSS类名 - 用于键盘导航高亮
 * @param {Object} param - 行参数
 * @returns {string} - CSS类名
 */
const getRowClassName = ({ row, rowIndex }) => {
  if (rowIndex === currentRowIndex.value) {
    return "current-row-highlight";
  }
  return "";
};

/**
 * 处理表格键盘事件 - Requirements: 1.1 支持键盘导航
 * @param {KeyboardEvent} event - 键盘事件
 */
const handleTableKeydown = (event) => {
  const { key } = event;
  const dataLength = sortedData.value.length;

  if (dataLength === 0) return;

  switch (key) {
    case "ArrowDown":
      event.preventDefault();
      // 向下移动
      if (currentRowIndex.value < dataLength - 1) {
        currentRowIndex.value++;
      } else {
        currentRowIndex.value = 0; // 循环到第一行
      }
      scrollToCurrentRow();
      break;

    case "ArrowUp":
      event.preventDefault();
      // 向上移动
      if (currentRowIndex.value > 0) {
        currentRowIndex.value--;
      } else {
        currentRowIndex.value = dataLength - 1; // 循环到最后一行
      }
      scrollToCurrentRow();
      break;

    case "Enter":
    case " ":
      event.preventDefault();
      // 打开当前选中行的详情
      if (currentRowIndex.value >= 0 && currentRowIndex.value < dataLength) {
        const currentRow = sortedData.value[currentRowIndex.value];
        handleView(currentRow);
      }
      break;

    case "Home":
      event.preventDefault();
      // 跳转到第一行
      currentRowIndex.value = 0;
      scrollToCurrentRow();
      break;

    case "End":
      event.preventDefault();
      // 跳转到最后一行
      currentRowIndex.value = dataLength - 1;
      scrollToCurrentRow();
      break;
  }
};

/**
 * 滚动到当前选中的行
 */
const scrollToCurrentRow = () => {
  if (tableRef.value && currentRowIndex.value >= 0) {
    const tableEl = tableRef.value.$el;
    const rows = tableEl.querySelectorAll(".el-table__body-wrapper tbody tr");
    if (rows[currentRowIndex.value]) {
      rows[currentRowIndex.value].scrollIntoView({
        behavior: "smooth",
        block: "nearest",
      });
    }
  }
};

/**
 * 检查是否有元数据
 */
const hasMetadata = (item) => {
  return (
    item.strategy ||
    item.ai_optimized ||
    item.cost ||
    (item.keywords && item.keywords.length > 0) ||
    item.summary
  );
};

/**
 * 检查是否有详情图片
 */
const hasDetailImages = (item) => {
  return (
    (item.featured_image && item.featured_image.url) ||
    (item.images && item.images.length > 0)
  );
};

/**
 * 获取图片数量
 */
const getImageCount = (item) => {
  let count = 0;
  if (item.featured_image && item.featured_image.url) count++;
  if (item.images && item.images.length > 0) count += item.images.length;
  return count;
};

/**
 * 获取所有图片URL
 */
const getAllImageUrls = (item) => {
  const urls = [];
  if (item.featured_image && item.featured_image.url) {
    urls.push(item.featured_image.url);
  }
  if (item.images && item.images.length > 0) {
    urls.push(...item.images.map((img) => img.url));
  }
  return urls;
};

/**
 * 打开源链接
 */
const openSourceUrl = (url) => {
  window.open(url, "_blank");
};

/**
 * 复制内容
 */
const copyContent = async (content) => {
  try {
    // 移除HTML标签
    const text = content.replace(/<[^>]*>/g, "");
    await navigator.clipboard.writeText(text);
    ElMessage.success("内容已复制到剪贴板");
  } catch (error) {
    log.error("复制失败:", error);
    ElMessage.error("复制失败，请手动复制");
  }
};

/**
 * 导出单个项目
 */
const exportSingleItem = (item) => {
  const exportData = [
    {
      平台: getPlatformLabel(item.source),
      标题: item.title,
      内容: item.content || "",
      作者: item.author || "",
      链接: item.source_url || "",
      关键词: item.keywords ? item.keywords.join(", ") : "",
      采集时间: formatDate(item.created_at),
      状态: getStatusLabel(item.status),
    },
  ];

  const headers = Object.keys(exportData[0]);
  const csvContent = [
    headers.join(","),
    headers
      .map((header) => {
        const value = exportData[0][header] || "";
        return `"${String(value).replace(/"/g, '""')}"`;
      })
      .join(","),
  ].join("\n");

  const BOM = "\uFEFF";
  const blob = new Blob([BOM + csvContent], {
    type: "text/csv;charset=utf-8;",
  });
  const link = document.createElement("a");
  const url = URL.createObjectURL(blob);
  link.setAttribute("href", url);
  link.setAttribute("download", `${item.title}_${new Date().getTime()}.csv`);
  link.style.visibility = "hidden";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  ElMessage.success("导出成功");
};

/**
 * 从详情页删除
 */
const deleteFromDetail = () => {
  if (currentDetailItem.value) {
    detailDialogVisible.value = false;
    handleDelete(currentDetailItem.value);
  }
};

/**
 * 处理删除
 */
const handleDelete = (row) => {
  emit("delete", row);
};

/**
 * 全选
 */
const selectAll = () => {
  // 这需要通过ref访问表格组件
  // 由于我们没有直接的ref，我们通过事件通知父组件
  ElMessage.info("请在表格中使用全选复选框");
};

/**
 * 清除选择
 */
const clearSelection = () => {
  selectedItems.value = [];
};

/**
 * 显示批量删除确认对话框
 */
const showBatchDeleteConfirm = () => {
  if (selectedItems.value.length === 0) {
    ElMessage.warning("请先选择要删除的记录");
    return;
  }
  batchDeleteDialogVisible.value = true;
};

/**
 * 确认批量删除
 */
const confirmBatchDelete = async () => {
  try {
    batchDeleting.value = true;
    const ids = selectedItems.value.map((item) => item.id);
    emit("batch-delete", ids);

    // 等待一小段时间让父组件处理
    await new Promise((resolve) => setTimeout(resolve, 500));

    batchDeleteDialogVisible.value = false;
    selectedItems.value = [];
    ElMessage.success(`成功删除 ${ids.length} 条记录`);
  } catch (error) {
    ElMessage.error("批量删除失败：" + error.message);
  } finally {
    batchDeleting.value = false;
  }
};

/**
 * 处理批量删除（旧方法，保持兼容）
 */
const handleBatchDelete = () => {
  showBatchDeleteConfirm();
};

/**
 * 批量导出
 */
const handleBatchExport = async () => {
  if (selectedItems.value.length === 0) {
    ElMessage.warning("请先选择要导出的记录");
    return;
  }

  try {
    batchExporting.value = true;

    // 准备导出数据
    const exportData = selectedItems.value.map((item) => ({
      平台: getPlatformLabel(item.source),
      标题: item.title,
      内容: item.content || "",
      作者: item.author || "",
      链接: item.source_url || "",
      关键词: item.keywords ? item.keywords.join(", ") : "",
      采集时间: formatDate(item.created_at),
      状态: getStatusLabel(item.status),
    }));

    // 转换为CSV格式
    const headers = Object.keys(exportData[0]);
    const csvContent = [
      headers.join(","),
      ...exportData.map((row) =>
        headers
          .map((header) => {
            const value = row[header] || "";
            // 处理包含逗号或换行的字段
            return `"${String(value).replace(/"/g, '""')}"`;
          })
          .join(","),
      ),
    ].join("\n");

    // 添加BOM以支持中文
    const BOM = "\uFEFF";
    const blob = new Blob([BOM + csvContent], {
      type: "text/csv;charset=utf-8;",
    });

    // 创建下载链接
    const link = document.createElement("a");
    const url = URL.createObjectURL(blob);
    link.setAttribute("href", url);
    link.setAttribute("download", `采集数据导出_${new Date().getTime()}.csv`);
    link.style.visibility = "hidden";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);

    ElMessage.success(`成功导出 ${selectedItems.value.length} 条记录`);
  } catch (error) {
    log.error("导出失败:", error);
    ElMessage.error("导出失败：" + error.message);
  } finally {
    batchExporting.value = false;
  }
};

/**
 * 批量发送到AI生成
 * Requirements: 5.3 - 支持批量发送到AI生成
 */
const handleBatchSendToAI = async () => {
  if (selectedItems.value.length === 0) {
    ElMessage.warning("请先选择要发送的记录");
    return;
  }

  try {
    batchSendingToAI.value = true;

    // 准备发送到AI生成的数据
    const contentData = selectedItems.value.map((item) => ({
      id: item.id,
      title: item.title,
      content: item.content || "",
      source: item.source,
      source_url: item.source_url || "",
      keywords: item.keywords || [],
    }));

    // 发送事件给父组件处理
    emit("batch-send-to-ai", contentData);

    ElMessage.success(
      `已选择 ${selectedItems.value.length} 条记录发送到AI生成`,
    );

    // 跳转到AI生成页面
    router.push({
      path: "/ai-generation",
      query: {
        source: "collection",
        count: selectedItems.value.length,
      },
    });
  } catch (error) {
    log.error("发送到AI生成失败:", error);
    ElMessage.error("发送失败：" + error.message);
  } finally {
    batchSendingToAI.value = false;
  }
};

/**
 * 处理筛选条件变化
 */
const handleFilterChange = () => {
  emit("filter-change", localFilters.value);
};

/**
 * 处理页面大小变化
 */
const handleSizeChange = (size) => {
  const newPagination = { ...localPagination.value, pageSize: size };
  emit("page-change", newPagination);
};

/**
 * 处理当前页变化
 */
const handleCurrentChange = (page) => {
  const newPagination = { ...localPagination.value, currentPage: page };
  emit("page-change", newPagination);
};

/**
 * 处理开始采集（从空状态）
 */
const handleStartCollection = () => {
  // 滚动到页面顶部的采集表单
  window.scrollTo({ top: 0, behavior: "smooth" });
  ElMessage.info("请在上方表单中配置采集参数");
};

/**
 * 查看使用指南
 */
const handleViewGuide = () => {
  ElMessageBox.alert(
    `
    <div style="text-align: left; line-height: 1.8;">
      <h4 style="margin-bottom: 12px;">📚 数据采集使用指南</h4>
      <ol style="padding-left: 20px;">
        <li><strong>选择平台：</strong>在采集表单中选择一个或多个平台</li>
        <li><strong>输入关键词：</strong>输入您想要搜索的关键词</li>
        <li><strong>配置选项：</strong>可选择采集数量、日期范围等高级选项</li>
        <li><strong>开始采集：</strong>点击"开始采集"按钮</li>
        <li><strong>查看结果：</strong>采集完成后，结果会显示在历史记录中</li>
      </ol>
      <p style="margin-top: 16px; color: #909399;">
        💡 提示：首次使用建议先配置API服务，以获得更好的采集效果。
      </p>
    </div>
    `,
    "使用指南",
    {
      dangerouslyUseHTMLString: true,
      confirmButtonText: "我知道了",
    },
  );
};

/**
 * 加载示例
 */
const loadExample = (type) => {
  if (type === "trending") {
    ElMessage.info("热门话题示例：选择平台后，系统会自动推荐当前热门话题");
  } else if (type === "keyword") {
    ElMessage.info('关键词搜索示例：输入"人工智能"、"新能源"等关键词进行搜索');
  }
  // 滚动到顶部
  window.scrollTo({ top: 0, behavior: "smooth" });
};

// ==================== 关键词匹配相关方法 - Requirements: 3.2, 3.3 ====================

/**
 * 检查是否有关键词匹配信息
 * @param {Object} item - 数据项
 * @returns {boolean} 是否有关键词匹配信息
 */
const hasKeywordMatchInfo = (item) => {
  if (!item) return false;

  // 检查是否有匹配的关键词
  const hasMatchedKeywords =
    item.matched_keywords && item.matched_keywords.length > 0;

  // 检查是否有搜索关键词
  const hasSearchKeywords = item.keywords && item.keywords.length > 0;

  // 检查是否有相关性评分
  const hasRelevanceScore =
    item.relevance_score !== undefined && item.relevance_score !== null;

  // 检查是否为降级数据
  const isFallback = isFallbackMethod(item);

  return (
    hasMatchedKeywords || hasSearchKeywords || hasRelevanceScore || isFallback
  );
};

/**
 * 获取匹配的关键词
 * @param {Object} item - 数据项
 * @returns {Array<string>} 匹配的关键词列表
 */
const getMatchedKeywords = (item) => {
  if (!item) return [];

  // 优先使用 matched_keywords 字段
  if (item.matched_keywords && item.matched_keywords.length > 0) {
    return item.matched_keywords;
  }

  // 如果没有 matched_keywords，尝试从内容中匹配关键词
  if (item.keywords && item.keywords.length > 0) {
    const title = (item.title || "").toLowerCase();
    const content = (item.content || "").toLowerCase();

    return item.keywords.filter((keyword) => {
      const kw = keyword.toLowerCase();
      return title.includes(kw) || content.includes(kw);
    });
  }

  return [];
};

/**
 * 获取未匹配的关键词
 * @param {Object} item - 数据项
 * @returns {Array<string>} 未匹配的关键词列表
 */
const getUnmatchedKeywords = (item) => {
  if (!item || !item.keywords || item.keywords.length === 0) return [];

  const matchedKeywords = getMatchedKeywords(item);
  const matchedSet = new Set(matchedKeywords.map((k) => k.toLowerCase()));

  return item.keywords.filter(
    (keyword) => !matchedSet.has(keyword.toLowerCase()),
  );
};

/**
 * 获取相关性评分标签类型
 * @param {number} score - 相关性评分 (0-1)
 * @returns {string} Element Plus tag type
 */
const getRelevanceTagType = (score) => {
  if (score >= 0.8) return "success";
  if (score >= 0.5) return "warning";
  return "info";
};

/**
 * 格式化相关性评分
 * @param {number} score - 相关性评分 (0-1)
 * @returns {string} 格式化后的评分文本
 */
const formatRelevanceScore = (score) => {
  if (score === undefined || score === null) return "-";
  return `${Math.round(score * 100)}%`;
};

/**
 * 高亮内容中的关键词
 * @param {string} content - 原始内容
 * @param {Array<string>} keywords - 要高亮的关键词
 * @returns {string} 高亮后的HTML内容
 */
const highlightKeywords = (content, keywords) => {
  if (!content || !keywords || keywords.length === 0) return content;

  let highlightedContent = content;

  // 对每个关键词进行高亮处理
  keywords.forEach((keyword) => {
    if (!keyword) return;

    // 转义正则表达式特殊字符
    const escapedKeyword = keyword.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

    // 创建不区分大小写的正则表达式
    const regex = new RegExp(`(${escapedKeyword})`, "gi");

    // 替换为高亮的HTML
    highlightedContent = highlightedContent.replace(
      regex,
      '<span class="keyword-highlight">$1</span>',
    );
  });

  return highlightedContent;
};

/**
 * 获取高亮后的内容
 * @param {Object} item - 数据项
 * @returns {string} 高亮后的HTML内容
 */
const getHighlightedContent = (item) => {
  if (!item) return "";

  const content = item.content || item.full_content || "";
  const keywords = getMatchedKeywords(item);

  if (keywords.length === 0) return content;

  return highlightKeywords(content, keywords);
};
</script>

<style scoped>
.collection-history {
  margin-top: 0;
}

.collection-history :deep(.el-card__body) {
  padding: 12px 14px;
}

.filters-enhanced {
  margin-bottom: 12px;
}

/* 给筛选器行添加行间距 */
.filters-enhanced :deep(.el-row) {
  row-gap: 12px;
}

.filters-enhanced .el-select,
.filters-enhanced .el-input {
  width: 100%;
}

.filter-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-icon {
  font-size: 12px;
}

.platform-badge {
  margin-left: auto;
}

.status-icon {
  font-size: 14px;
}

.status-icon.success {
  color: var(--el-color-success);
}

.status-icon.failed {
  color: var(--el-color-danger);
}

.status-icon.running {
  color: var(--el-color-warning);
}

.active-filters {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  flex-wrap: wrap;
}

.dark .active-filters {
  background: rgba(255, 255, 255, 0.05);
}

.filter-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  font-weight: 500;
}

.active-filters .el-tag {
  margin: 0;
}

.table-actions-enhanced {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0;
  min-height: 40px;
}

.actions-left {
  display: flex;
  gap: 12px;
  align-items: center;
  flex: 1;
}

.batch-selection-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: var(--el-color-primary-light-9);
  border-radius: 8px;
  border: 1px solid var(--el-color-primary-light-7);
}

.dark .batch-selection-info {
  background: rgba(64, 158, 255, 0.1);
  border-color: rgba(64, 158, 255, 0.3);
}

.selection-icon {
  color: var(--el-color-primary);
  font-size: 16px;
}

.selection-text {
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.selection-text strong {
  color: var(--el-color-primary);
  font-weight: 600;
}

.batch-actions {
  display: flex;
  gap: 0;
}

.result-count {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.dark .result-count {
  background: rgba(255, 255, 255, 0.05);
}

/* 批量删除对话框样式 */
.batch-delete-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.alert-title {
  font-size: 15px;
}

.danger-text {
  color: var(--el-color-danger);
  font-size: 18px;
}

.delete-preview {
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  padding: 12px;
  background: var(--el-fill-color-lighter);
}

.dark .delete-preview {
  background: rgba(255, 255, 255, 0.02);
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  margin-bottom: 12px;
  color: var(--el-text-color-primary);
}

.preview-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.preview-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  background: var(--el-bg-color);
  border-radius: 6px;
  font-size: 13px;
}

.preview-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--el-text-color-primary);
}

.preview-date {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.preview-more {
  text-align: center;
  padding: 8px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.warning-alert {
  margin-top: 8px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* 淡入淡出动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 内容预览样式 - Requirements: 5.2 长内容截断显示 */
.content-preview {
  padding: 4px 0;
  max-width: 100%;
  overflow: hidden;
}

.content-text {
  line-height: 1.5;
  word-break: break-word;
  color: var(--el-text-color-regular);
}

.content-text.truncated {
  cursor: pointer;
  position: relative;
}

.content-text.truncated::after {
  content: "";
  position: absolute;
  right: 0;
  bottom: 0;
  width: 20px;
  height: 100%;
  background: linear-gradient(to right, transparent, var(--el-bg-color));
  pointer-events: none;
}

/* 内容预览tooltip样式 */
:global(.content-preview-tooltip) {
  max-width: 400px !important;
  word-break: break-word;
  line-height: 1.6;
}

:global(.content-preview-tooltip .el-tooltip__content) {
  padding: 12px 16px;
  font-size: 13px;
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

/* 暗色主题内容预览样式 */
.dark .content-text.truncated::after {
  background: linear-gradient(to right, transparent, var(--el-bg-color));
}

/* 图片数量徽章样式 - Requirements: 3.3 */
.image-count-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: var(--el-color-primary-light-9);
  border-radius: 12px;
  font-size: 12px;
  color: var(--el-color-primary);
  font-weight: 500;
}

.dark .image-count-badge {
  background: rgba(64, 158, 255, 0.15);
}

.image-count-badge .image-icon {
  font-size: 14px;
}

.image-count-badge .image-count {
  font-weight: 600;
}

.no-image-text {
  color: var(--el-text-color-placeholder);
  font-size: 12px;
}

/* 表格行点击和键盘导航样式 - Requirements: 1.1 */
.collection-history :deep(.el-table) {
  cursor: pointer;
}

.collection-history :deep(.el-table__row) {
  transition: background-color 0.2s ease;
}

.collection-history :deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-light) !important;
}

.collection-history :deep(.el-table__row.current-row-highlight) {
  background-color: var(--el-color-primary-light-9) !important;
}

.dark .collection-history :deep(.el-table__row.current-row-highlight) {
  background-color: rgba(64, 158, 255, 0.15) !important;
}

.collection-history :deep(.el-table:focus) {
  outline: 2px solid var(--el-color-primary);
  outline-offset: -2px;
}

.collection-history :deep(.el-table:focus-visible) {
  outline: 2px solid var(--el-color-primary);
  outline-offset: -2px;
}

/* 采集方式显示样式 - Requirements: 4.1, 4.3 */
.collection-method-display {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.collection-method-display .method-icon {
  font-size: 12px;
  margin-right: 2px;
}

.collection-method-display .el-tag {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.fallback-tag {
  border-style: dashed !important;
}

.fallback-warning-tag {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 11px;
  padding: 0 6px;
  height: 18px;
  animation: pulse-warning 2s infinite;
}

@keyframes pulse-warning {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}

.dark .fallback-warning-tag {
  background: rgba(230, 162, 60, 0.2);
  border-color: rgba(230, 162, 60, 0.4);
}

.collection-info-enhanced {
  display: flex;
  flex-direction: column;
  gap: 4px;
  align-items: center;
}

.info-row {
  display: flex;
  gap: 3px;
  flex-wrap: wrap;
  justify-content: center;
}

.info-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.cost-info-enhanced {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.cost-icon {
  color: var(--el-color-warning);
}

.cost-value {
  font-weight: 600;
}

.keywords-list-enhanced {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.keyword-tag-enhanced {
  font-size: 12px;
}

.more-keywords-enhanced {
  font-size: 12px;
  color: var(--el-color-primary);
  cursor: pointer;
}

.summary-preview {
  display: flex;
  align-items: center;
  gap: 4px;
}

.summary-icon {
  color: var(--el-color-info);
}

.summary-text {
  flex: 1;
}

.no-data {
  color: var(--el-text-color-placeholder);
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.button-row {
  display: flex;
  gap: 4px;
}

.pagination {
  margin-top: 12px;
  display: flex;
  justify-content: center;
}

/* 显示条数 - 内联样式 */
.result-count-col {
  display: flex;
  align-items: center;
  justify-content: flex-end;
}

.result-count-inline {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
  padding: 8px 0;
}

.result-count-inline .el-icon {
  font-size: 14px;
}

/* 详情对话框样式 - 内容样式 */
/* 注意: 对话框容器样式在全局样式中定义（因为使用了append-to-body） */

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.detail-header-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.dark .detail-header-card {
  background: linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%);
}

.detail-header-card :deep(.el-card__body) {
  padding: 16px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.header-left {
  display: flex;
  gap: 12px;
  align-items: center;
}

.platform-tag-large {
  font-size: 14px;
  padding: 8px 16px;
  font-weight: 600;
}

.header-right {
  display: flex;
  gap: 8px;
}

.detail-section {
  border-radius: 12px;
}

.detail-section :deep(.el-card__header) {
  padding: 12px 16px;
  background: var(--el-fill-color-light);
}

.dark .detail-section :deep(.el-card__header) {
  background: rgba(255, 255, 255, 0.05);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
}

.section-header .el-button {
  margin-left: auto;
}

.image-count {
  margin-left: auto;
}

.detail-title {
  font-size: 16px;
  font-weight: 600;
  line-height: 1.6;
  color: var(--el-text-color-primary);
}

.keywords-display {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.keyword-tag {
  font-size: 13px;
}

.summary-display {
  line-height: 1.8;
  color: var(--el-text-color-regular);
}

.images-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.image-item {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--el-border-color);
  background: var(--el-fill-color-lighter);
}

.image-item.featured {
  grid-column: span 2;
}

.detail-image {
  width: 100%;
  height: 200px;
  cursor: pointer;
}

.image-item.featured .detail-image {
  height: 300px;
}

.image-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--el-text-color-placeholder);
  gap: 8px;
}

.image-label {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 8px;
  background: rgba(0, 0, 0, 0.7);
  color: white;
  font-size: 12px;
  text-align: center;
}

.content-display {
  padding: 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  line-height: 1.8;
  color: var(--el-text-color-regular);
  max-height: 400px;
  overflow-y: auto;
}

.dark .content-display {
  background: rgba(255, 255, 255, 0.02);
}

.content-display :deep(p) {
  margin-bottom: 12px;
}

.content-display :deep(img) {
  max-width: 100%;
  border-radius: 4px;
  margin: 12px 0;
}

/* 空状态样式 */
/* 空状态设计 - Requirements 9.3, 5.5 */
.empty-state {
  padding: 80px 20px;
  text-align: center;
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.02) 0%,
    rgba(118, 75, 162, 0.02) 100%
  );
  border-radius: 16px;
  margin: 20px 0;
}

.empty-state-content {
  max-width: 600px;
  margin: 0 auto;
}

/* 空状态图标 - 友好的视觉设计 */
.empty-icon {
  font-size: 120px;
  color: var(--el-color-info-light-5);
  margin-bottom: 24px;
  animation: float 3s ease-in-out infinite;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 160px;
  height: 160px;
  margin-left: auto;
  margin-right: auto;
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.1) 0%,
    rgba(118, 75, 162, 0.1) 100%
  );
  border-radius: 50%;
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
}

.dark .empty-icon {
  color: var(--el-color-info-dark-2);
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.15) 0%,
    rgba(118, 75, 162, 0.15) 100%
  );
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.25);
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-10px);
  }
}

/* 空状态标题 - 清晰的下一步指引 */
.empty-title {
  font-size: 24px;
  font-weight: 700;
  color: var(--el-text-color-primary);
  margin-bottom: 12px;
  letter-spacing: 0.5px;
}

.empty-description {
  font-size: 15px;
  color: var(--el-text-color-secondary);
  line-height: 1.8;
  margin-bottom: 32px;
  letter-spacing: 0.3px;
}

/* 空状态操作按钮 - 视觉吸引力 */
.empty-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-bottom: 40px;
  flex-wrap: wrap;
}

.empty-actions .el-button {
  min-width: 140px;
  height: 40px;
  font-size: 14px;
  font-weight: 600;
  border-radius: 10px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.empty-actions .el-button--primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.empty-actions .el-button--primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(102, 126, 234, 0.4);
}

.empty-actions .el-button--default {
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color);
  color: var(--el-text-color-regular);
}

.empty-actions .el-button--default:hover {
  background: var(--el-fill-color);
  border-color: #667eea;
  color: #667eea;
}

/* 快速入门提示 - 友好的引导设计 */
.quick-start-tips {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.08) 0%,
    rgba(82, 196, 26, 0.05) 100%
  );
  border: 1px solid rgba(103, 194, 58, 0.2);
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 24px;
  text-align: left;
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.1);
}

.dark .quick-start-tips {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.12) 0%,
    rgba(82, 196, 26, 0.08) 100%
  );
  border-color: rgba(103, 194, 58, 0.3);
  box-shadow: 0 2px 12px rgba(103, 194, 58, 0.15);
}

.tips-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 700;
  color: #67c23a;
  margin-bottom: 16px;
  letter-spacing: 0.5px;
}

.tips-header .el-icon {
  font-size: 18px;
}

/* 快速入门列表 - 清晰的步骤指引 */
.tips-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tip-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 10px;
  border: 1px solid rgba(103, 194, 58, 0.1);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.dark .tip-item {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(103, 194, 58, 0.15);
}

.tip-item:hover {
  transform: translateX(8px);
  background: rgba(255, 255, 255, 0.8);
  border-color: rgba(103, 194, 58, 0.2);
  box-shadow: 0 2px 12px rgba(103, 194, 58, 0.12);
}

.dark .tip-item:hover {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(103, 194, 58, 0.25);
  box-shadow: 0 2px 12px rgba(103, 194, 58, 0.2);
}

/* 步骤编号 - 视觉吸引力 */
.tip-number {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  background: linear-gradient(135deg, #67c23a 0%, #52c41a 100%);
  color: white;
  border-radius: 50%;
  font-weight: 700;
  font-size: 14px;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.3);
}

.dark .tip-number {
  background: linear-gradient(135deg, #52c41a 0%, #3a9013 100%);
  box-shadow: 0 2px 12px rgba(103, 194, 58, 0.4);
}

/* 步骤文本 - 清晰易读 */
.tip-text {
  flex: 1;
  color: var(--el-text-color-regular);
  font-size: 14px;
  font-weight: 500;
  line-height: 1.5;
}

.example-links {
  display: flex;
  gap: 24px;
  justify-content: center;
  padding-top: 16px;
  border-top: 1px dashed var(--el-border-color);
}

.example-links .el-link {
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .images-grid {
    grid-template-columns: 1fr;
  }

  .image-item.featured {
    grid-column: span 1;
  }

  .detail-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .header-right {
    width: 100%;
  }

  .header-right .el-button {
    flex: 1;
  }

  .empty-icon {
    font-size: 80px;
  }

  .empty-title {
    font-size: 20px;
  }

  .empty-actions {
    flex-direction: column;
  }

  .empty-actions .el-button {
    width: 100%;
  }

  .example-links {
    flex-direction: column;
    gap: 12px;
  }
}

/* 紧凑模式样式 */
.compact-empty-state {
  padding: 24px 0;
  text-align: center;
}

.compact-list-wrapper {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.compact-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 100px;
}

.compact-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  border: 1px solid transparent;
}

.compact-item:hover {
  background: var(--el-fill-color-light);
  border-color: var(--el-border-color);
  transform: translateX(4px);
}

.dark .compact-item {
  background: rgba(255, 255, 255, 0.03);
}

.dark .compact-item:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: var(--el-border-color);
}

.compact-item-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
}

.compact-platform-tag {
  flex-shrink: 0;
}

.compact-item-title {
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.compact-item-right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.compact-method-tag {
  font-size: 11px;
}

.compact-item-time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 4px 8px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
  cursor: default;
  transition: all 0.2s ease;
}

.compact-item-time:hover {
  background: var(--el-fill-color);
  color: var(--el-color-primary);
}

.compact-time-icon {
  font-size: 12px;
  color: var(--el-color-primary-light-3);
}

.dark .compact-item-time {
  background: rgba(255, 255, 255, 0.05);
}

.dark .compact-item-time:hover {
  background: rgba(255, 255, 255, 0.08);
}

.compact-footer {
  margin-top: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
  text-align: center;
}

.view-all-btn {
  font-size: 14px;
  padding: 8px 16px;
}

.view-all-btn .el-icon {
  margin-left: 4px;
  transition: transform 0.2s ease;
}

.view-all-btn:hover .el-icon {
  transform: translateX(4px);
}

/* 紧凑模式响应式 */
@media (max-width: 768px) {
  .compact-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .compact-item-right {
    width: 100%;
    justify-content: space-between;
  }
}

/* 时间单元格样式 - 优化显示 */
.time-cell {
  display: flex;
  align-items: center;
  justify-content: flex-start;
}

.time-display {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-color-success-light-9) 100%
  );
  border-radius: 16px;
  border: 1px solid var(--el-color-primary-light-7);
  cursor: default;
  transition: all 0.2s ease;
}

.time-display:hover {
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-8) 0%,
    var(--el-color-success-light-8) 100%
  );
  border-color: var(--el-color-primary-light-5);
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(var(--el-color-primary-rgb), 0.15);
}

.time-icon {
  font-size: 14px;
  color: var(--el-color-primary);
  flex-shrink: 0;
}

.time-text {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  white-space: nowrap;
}

/* 暗色主题时间样式 */
.dark .time-display {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.15) 0%,
    rgba(103, 194, 58, 0.1) 100%
  );
  border-color: rgba(64, 158, 255, 0.3);
}

.dark .time-display:hover {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.2) 0%,
    rgba(103, 194, 58, 0.15) 100%
  );
  border-color: rgba(64, 158, 255, 0.4);
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.2);
}

.dark .time-icon {
  color: var(--el-color-primary-light-3);
}

.dark .time-text {
  color: var(--el-text-color-primary);
}

/* 紧凑时间显示样式 - 用于表格第一列 */
.time-display-compact {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-color-success-light-9) 100%
  );
  border-radius: 12px;
  border: 1px solid var(--el-color-primary-light-7);
  cursor: default;
  transition: all 0.2s ease;
}

.time-display-compact:hover {
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-8) 0%,
    var(--el-color-success-light-8) 100%
  );
  border-color: var(--el-color-primary-light-5);
}

.time-display-compact .time-icon {
  font-size: 12px;
  color: var(--el-color-primary);
}

.time-display-compact .time-text {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  white-space: nowrap;
}

/* 暗色主题紧凑时间样式 */
.dark .time-display-compact {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.15) 0%,
    rgba(103, 194, 58, 0.1) 100%
  );
  border-color: rgba(64, 158, 255, 0.3);
}

.dark .time-display-compact:hover {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.2) 0%,
    rgba(103, 194, 58, 0.15) 100%
  );
  border-color: rgba(64, 158, 255, 0.4);
}

.dark .time-display-compact .time-icon {
  color: var(--el-color-primary-light-3);
}

.dark .time-display-compact .time-text {
  color: var(--el-text-color-primary);
}

/* ==================== 关键词匹配样式 - Requirements: 3.2, 3.3 ==================== */

/* 关键词匹配内容区域 */
.keyword-match-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 匹配的关键词区域 */
.matched-keywords-section,
.unmatched-keywords-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.match-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
}

.matched-keywords-list,
.unmatched-keywords-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 匹配的关键词标签 */
.matched-keyword-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  padding: 4px 10px;
  border-radius: 16px;
  background: var(--el-color-success-light-9);
  border: 1px solid var(--el-color-success-light-5);
  color: var(--el-color-success);
  transition: all 0.2s ease;
}

.matched-keyword-tag:hover {
  background: var(--el-color-success-light-8);
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.2);
}

.dark .matched-keyword-tag {
  background: rgba(103, 194, 58, 0.15);
  border-color: rgba(103, 194, 58, 0.3);
}

.dark .matched-keyword-tag:hover {
  background: rgba(103, 194, 58, 0.25);
  box-shadow: 0 2px 12px rgba(103, 194, 58, 0.3);
}

/* 未匹配的关键词标签 */
.unmatched-keyword-tag {
  font-size: 13px;
  padding: 4px 10px;
  border-radius: 16px;
  background: var(--el-fill-color-light);
  border: 1px dashed var(--el-border-color);
  color: var(--el-text-color-secondary);
}

.dark .unmatched-keyword-tag {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.15);
}

/* 相关度评分标签 */
.relevance-score-tag {
  margin-left: auto;
  font-weight: 600;
}

/* 降级警告提示 */
.fallback-alert {
  margin-top: 8px;
  border-radius: 8px;
}

.fallback-alert p {
  margin: 4px 0;
  font-size: 13px;
  line-height: 1.6;
}

.fallback-alert p:first-child {
  margin-top: 0;
}

.fallback-alert p:last-child {
  margin-bottom: 0;
}

/* 关键词高亮样式 */
.content-display :deep(.keyword-highlight) {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.3) 0%,
    rgba(82, 196, 26, 0.2) 100%
  );
  color: var(--el-color-success-dark-2);
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 600;
  border: 1px solid rgba(103, 194, 58, 0.3);
  transition: all 0.2s ease;
}

.content-display :deep(.keyword-highlight:hover) {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.4) 0%,
    rgba(82, 196, 26, 0.3) 100%
  );
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.25);
}

.dark .content-display :deep(.keyword-highlight) {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.25) 0%,
    rgba(82, 196, 26, 0.15) 100%
  );
  color: var(--el-color-success-light-3);
  border-color: rgba(103, 194, 58, 0.4);
}

.dark .content-display :deep(.keyword-highlight:hover) {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.35) 0%,
    rgba(82, 196, 26, 0.25) 100%
  );
  box-shadow: 0 2px 12px rgba(103, 194, 58, 0.35);
}

/* 响应式调整 */
@media (max-width: 768px) {
  .keyword-match-content {
    gap: 12px;
  }

  .matched-keywords-list,
  .unmatched-keywords-list {
    gap: 6px;
  }

  .matched-keyword-tag,
  .unmatched-keyword-tag {
    font-size: 12px;
    padding: 3px 8px;
  }
}

/* ==================== 骨架屏加载效果 - Requirements: 5.5 ==================== */
.table-skeleton {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
}

.skeleton-header {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
  gap: 12px;
}

.skeleton-row {
  display: flex;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  gap: 12px;
}

.skeleton-row:last-child {
  border-bottom: none;
}

.skeleton-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.skeleton-cell.checkbox {
  width: 55px;
  justify-content: center;
}
.skeleton-cell.time {
  width: 120px;
}
.skeleton-cell.platform {
  width: 100px;
  justify-content: center;
}
.skeleton-cell.title {
  flex: 1;
  min-width: 150px;
}
.skeleton-cell.content {
  flex: 2;
  min-width: 200px;
}
.skeleton-cell.keywords {
  width: 180px;
}
.skeleton-cell.status {
  width: 90px;
  justify-content: center;
}
.skeleton-cell.actions {
  width: 160px;
  justify-content: center;
}

.skeleton-box {
  background: linear-gradient(
    90deg,
    var(--el-fill-color) 25%,
    var(--el-fill-color-light) 50%,
    var(--el-fill-color) 75%
  );
  background-size: 200% 100%;
  border-radius: 4px;
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

.skeleton-box.small {
  width: 20px;
  height: 20px;
  border-radius: 4px;
}
.skeleton-box.medium {
  width: 80px;
  height: 24px;
}
.skeleton-box.large {
  width: 100%;
  height: 20px;
}
.skeleton-box.xlarge {
  width: 100%;
  height: 16px;
}
.skeleton-box.tag {
  width: 60px;
  height: 24px;
  border-radius: 12px;
}
.skeleton-box.button {
  width: 50px;
  height: 28px;
  border-radius: 4px;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

/* 暗色主题骨架屏样式 */
.dark .table-skeleton {
  border-color: rgba(255, 255, 255, 0.1);
}

.dark .skeleton-header {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.1);
}

.dark .skeleton-row {
  border-color: rgba(255, 255, 255, 0.1);
}

.dark .skeleton-box {
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0.08) 25%,
    rgba(255, 255, 255, 0.12) 50%,
    rgba(255, 255, 255, 0.08) 75%
  );
  background-size: 200% 100%;
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
}

.action-btn {
  width: 32px;
  height: 32px;
  border: none;
  transition: all 0.25s ease;
}

.action-btn .el-icon {
  font-size: 14px;
}

.action-btn--view {
  background: rgba(64, 158, 255, 0.1);
  color: var(--el-color-primary);
}

.action-btn--view:hover {
  background: var(--el-color-primary);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.35);
}

.action-btn--delete {
  background: rgba(245, 108, 108, 0.1);
  color: var(--el-color-danger);
}

.action-btn--delete:hover {
  background: var(--el-color-danger);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(245, 108, 108, 0.35);
}
</style>

<!-- 全局样式 - 用于append-to-body的对话框 -->
<style>
/* 详情对话框居中样式 - 全局作用域 */
.detail-dialog.el-dialog {
  max-width: 900px;
}

.detail-dialog .el-dialog__body {
  padding: 16px 20px 20px;
  max-height: 65vh;
  overflow-y: auto;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .detail-dialog.el-dialog {
    width: 95% !important;
  }
}
</style>
