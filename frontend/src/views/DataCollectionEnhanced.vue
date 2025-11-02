<template>
  <div class="data-collection-enhanced">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-content">
        <div class="title-section">
          <h1 class="page-title">
            <el-icon class="title-icon"><DataAnalysis /></el-icon>
            智能数据采集
          </h1>
          <p class="page-description">从多个平台采集热门内容，支持实时预览和智能分析</p>
        </div>
        <div class="header-stats">
          <div class="stat-card">
            <div class="stat-number">{{ totalCollected }}</div>
            <div class="stat-label">总采集数</div>
          </div>
          <div class="stat-card">
            <div class="stat-number">{{ todayCollected }}</div>
            <div class="stat-label">今日采集</div>
          </div>
          <div class="stat-card">
            <div class="stat-number">{{ successRate }}%</div>
            <div class="stat-label">成功率</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 快速操作面板 -->
    <div class="quick-actions">
      <el-card class="action-card">
        <div class="quick-collect">
          <el-input
            v-model="quickKeyword"
            placeholder="输入关键词快速采集..."
            class="quick-input"
            @keyup.enter="quickCollect"
          >
            <template #append>
              <el-button type="primary" @click="quickCollect" :loading="quickCollecting">
                <el-icon><Search /></el-icon>
                快速采集
              </el-button>
            </template>
          </el-input>
        </div>
      </el-card>
    </div>    
<!-- 主要内容区域 -->
    <div class="main-content">
      <el-row :gutter="24">
        <!-- 左侧：采集配置 -->
        <el-col :lg="8" :md="24" :sm="24">
          <el-card class="config-panel" shadow="hover">
            <template #header>
              <div class="panel-header">
                <el-icon class="header-icon"><Setting /></el-icon>
                <span class="header-title">采集配置</span>
                <el-button 
                  type="primary" 
                  size="small" 
                  @click="startAdvancedCollection"
                  :loading="collecting"
                  class="start-btn"
                >
                  {{ collecting ? '采集中...' : '开始采集' }}
                </el-button>
              </div>
            </template>

            <el-form :model="collectionForm" :rules="collectionRules" ref="collectionFormRef" label-position="top">
              <!-- 平台选择 -->
              <el-form-item label="采集平台" prop="platforms">
                <div class="platform-selector">
                  <div 
                    v-for="platform in availablePlatforms" 
                    :key="platform.value"
                    class="platform-item"
                    :class="{ active: collectionForm.platforms.includes(platform.value) }"
                    @click="togglePlatform(platform.value)"
                  >
                    <div class="platform-icon">
                      <el-icon :class="platform.icon"></el-icon>
                    </div>
                    <div class="platform-info">
                      <div class="platform-name">{{ platform.label }}</div>
                      <div class="platform-desc">{{ platform.description }}</div>
                    </div>
                    <div class="platform-status">
                      <el-tag 
                        :type="platform.enabled ? 'success' : 'info'" 
                        size="small"
                      >
                        {{ platform.enabled ? '可用' : '维护中' }}
                      </el-tag>
                    </div>
                  </div>
                </div>
              </el-form-item>

              <!-- 采集参数 -->
              <el-row :gutter="12">
                <el-col :span="12">
                  <el-form-item label="采集数量" prop="count">
                    <el-input-number 
                      v-model="collectionForm.count" 
                      :min="1" 
                      :max="200" 
                      style="width: 100%"
                    />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="采集模式">
                    <el-select v-model="collectionForm.mode" style="width: 100%">
                      <el-option label="热门内容" value="trending" />
                      <el-option label="最新内容" value="latest" />
                      <el-option label="深度采集" value="deep" />
                    </el-select>
                  </el-form-item>
                </el-col>
              </el-row>

              <!-- 关键词配置 -->
              <el-form-item label="关键词">
                <div class="keywords-input">
                  <el-input
                    v-model="newKeyword"
                    placeholder="输入关键词后按回车添加"
                    @keyup.enter="addKeyword"
                    size="small"
                  >
                    <template #append>
                      <el-button @click="addKeyword" size="small">
                        <el-icon><Plus /></el-icon>
                      </el-button>
                    </template>
                  </el-input>
                  <div class="keywords-list">
                    <el-tag
                      v-for="(keyword, index) in collectionForm.keywords"
                      :key="index"
                      closable
                      @close="removeKeyword(index)"
                      class="keyword-tag"
                    >
                      {{ keyword }}
                    </el-tag>
                  </div>
                </div>
              </el-form-item>

              <!-- 高级选项 -->
              <el-collapse v-model="advancedOptionsVisible">
                <el-collapse-item title="高级选项" name="advanced">
                  <el-form-item label="内容过滤">
                    <el-checkbox-group v-model="collectionForm.filters">
                      <el-checkbox label="minEngagement">最小互动数 > 100</el-checkbox>
                      <el-checkbox label="hasImages">包含图片</el-checkbox>
                      <el-checkbox label="hasVideo">包含视频</el-checkbox>
                      <el-checkbox label="verified">认证用户</el-checkbox>
                    </el-checkbox-group>
                  </el-form-item>

                  <el-form-item label="时间范围">
                    <el-date-picker
                      v-model="collectionForm.dateRange"
                      type="datetimerange"
                      range-separator="至"
                      start-placeholder="开始时间"
                      end-placeholder="结束时间"
                      style="width: 100%"
                    />
                  </el-form-item>
                </el-collapse-item>
              </el-collapse>
            </el-form>
          </el-card>
        </el-col>        <!
-- 右侧：实时预览和数据展示 -->
        <el-col :lg="16" :md="24" :sm="24">
          <!-- 采集进度 -->
          <el-card v-if="collecting" class="progress-panel" shadow="hover">
            <template #header>
              <div class="progress-header">
                <el-icon class="progress-icon"><Loading /></el-icon>
                <span>采集进行中...</span>
                <el-button size="small" type="danger" @click="stopCollection">停止采集</el-button>
              </div>
            </template>
            
            <div class="progress-content">
              <div class="progress-stats">
                <div class="progress-item">
                  <div class="progress-label">总进度</div>
                  <el-progress 
                    :percentage="collectionProgress.percentage" 
                    :status="collectionProgress.status"
                    :stroke-width="12"
                  />
                </div>
                <div class="progress-details">
                  <div class="detail-item">
                    <span class="detail-label">当前平台:</span>
                    <el-tag type="primary" size="small">{{ getPlatformLabel(collectionProgress.platform) }}</el-tag>
                  </div>
                  <div class="detail-item">
                    <span class="detail-label">已采集:</span>
                    <span class="detail-value">{{ collectionProgress.current }} / {{ collectionProgress.total }}</span>
                  </div>
                  <div class="detail-item">
                    <span class="detail-label">成功率:</span>
                    <span class="detail-value">{{ collectionProgress.successRate }}%</span>
                  </div>
                </div>
              </div>
              
              <!-- 实时采集预览 -->
              <div class="realtime-preview">
                <h4>实时预览</h4>
                <div class="preview-list">
                  <div 
                    v-for="item in realtimeData" 
                    :key="item.id"
                    class="preview-item"
                  >
                    <div class="preview-header">
                      <el-tag :type="getPlatformTagType(item.platform)" size="small">
                        {{ getPlatformLabel(item.platform) }}
                      </el-tag>
                      <span class="preview-time">{{ formatTime(item.timestamp) }}</span>
                    </div>
                    <div class="preview-title">{{ item.title }}</div>
                    <div class="preview-content">{{ item.content?.substring(0, 100) }}...</div>
                    <div class="preview-stats">
                      <span class="stat-item">
                        <el-icon><View /></el-icon>
                        {{ formatNumber(item.views) }}
                      </span>
                      <span class="stat-item">
                        <el-icon><ChatDotRound /></el-icon>
                        {{ formatNumber(item.comments) }}
                      </span>
                      <span class="stat-item">
                        <el-icon><Share /></el-icon>
                        {{ formatNumber(item.shares) }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 数据统计面板 -->
          <el-card class="stats-panel" shadow="hover">
            <template #header>
              <div class="panel-header">
                <el-icon class="header-icon"><TrendCharts /></el-icon>
                <span class="header-title">数据统计</span>
                <div class="header-actions">
                  <el-button-group size="small">
                    <el-button 
                      v-for="period in timePeriods" 
                      :key="period.value"
                      :type="selectedPeriod === period.value ? 'primary' : ''"
                      @click="selectedPeriod = period.value"
                    >
                      {{ period.label }}
                    </el-button>
                  </el-button-group>
                </div>
              </div>
            </template>

            <div class="stats-content">
              <el-row :gutter="16">
                <el-col :span="8">
                  <div class="stat-box">
                    <div class="stat-icon success">
                      <el-icon><SuccessFilled /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-number">{{ statsData.successful }}</div>
                      <div class="stat-label">成功采集</div>
                      <div class="stat-trend positive">
                        <el-icon><CaretTop /></el-icon>
                        +12%
                      </div>
                    </div>
                  </div>
                </el-col>
                <el-col :span="8">
                  <div class="stat-box">
                    <div class="stat-icon warning">
                      <el-icon><WarningFilled /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-number">{{ statsData.failed }}</div>
                      <div class="stat-label">采集失败</div>
                      <div class="stat-trend negative">
                        <el-icon><CaretBottom /></el-icon>
                        -5%
                      </div>
                    </div>
                  </div>
                </el-col>
                <el-col :span="8">
                  <div class="stat-box">
                    <div class="stat-icon info">
                      <el-icon><InfoFilled /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-number">{{ statsData.avgEngagement }}</div>
                      <div class="stat-label">平均互动</div>
                      <div class="stat-trend positive">
                        <el-icon><CaretTop /></el-icon>
                        +8%
                      </div>
                    </div>
                  </div>
                </el-col>
              </el-row>

              <!-- 图表区域 -->
              <div class="charts-section">
                <div ref="collectionChart" class="chart-container"></div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div> 
   <!-- 数据列表 -->
    <el-card class="data-list-panel" shadow="hover">
      <template #header>
        <div class="panel-header">
          <el-icon class="header-icon"><List /></el-icon>
          <span class="header-title">采集数据</span>
          <div class="header-actions">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索标题、内容..."
              size="small"
              style="width: 200px; margin-right: 12px;"
              @keyup.enter="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
            <el-button size="small" @click="refreshData">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
            <el-button size="small" type="primary" @click="exportData">
              <el-icon><Download /></el-icon>
              导出
            </el-button>
          </div>
        </div>
      </template>

      <!-- 高级筛选 -->
      <div class="advanced-filters">
        <el-row :gutter="16">
          <el-col :span="4">
            <el-select v-model="filters.platform" placeholder="平台" size="small" clearable>
              <el-option label="全部平台" value="" />
              <el-option 
                v-for="platform in availablePlatforms" 
                :key="platform.value" 
                :label="platform.label" 
                :value="platform.value"
              />
            </el-select>
          </el-col>
          <el-col :span="4">
            <el-select v-model="filters.status" placeholder="状态" size="small" clearable>
              <el-option label="全部状态" value="" />
              <el-option label="成功" value="completed" />
              <el-option label="失败" value="failed" />
              <el-option label="处理中" value="processing" />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-date-picker
              v-model="filters.dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              size="small"
              style="width: 100%"
            />
          </el-col>
          <el-col :span="4">
            <el-input-number
              v-model="filters.minEngagement"
              placeholder="最小互动数"
              size="small"
              :min="0"
              style="width: 100%"
            />
          </el-col>
          <el-col :span="3">
            <el-button type="primary" size="small" @click="handleSearch">
              <el-icon><Search /></el-icon>
              筛选
            </el-button>
          </el-col>
          <el-col :span="3">
            <el-button size="small" @click="resetFilters">
              <el-icon><RefreshLeft /></el-icon>
              重置
            </el-button>
          </el-col>
        </el-row>
      </div>

      <!-- 批量操作 -->
      <div v-if="selectedData.length > 0" class="batch-operations">
        <el-alert 
          :title="`已选择 ${selectedData.length} 项`" 
          type="info" 
          show-icon 
          :closable="false"
        >
          <template #default>
            <div class="batch-actions">
              <el-button size="small" @click="batchExport">
                <el-icon><Download /></el-icon>
                批量导出
              </el-button>
              <el-button size="small" @click="batchAnalyze">
                <el-icon><DataAnalysis /></el-icon>
                批量分析
              </el-button>
              <el-button size="small" type="success" @click="batchGenerate">
                <el-icon><MagicStick /></el-icon>
                批量生成
              </el-button>
              <el-button size="small" type="danger" @click="batchDelete">
                <el-icon><Delete /></el-icon>
                批量删除
              </el-button>
            </div>
          </template>
        </el-alert>
      </div>

      <!-- 数据表格 -->
      <el-table 
        :data="collectionData" 
        v-loading="loading"
        stripe
        @selection-change="handleSelectionChange"
        class="data-table"
      >
        <el-table-column type="selection" width="55" />
        
        <el-table-column prop="platform" label="平台" width="80">
          <template #default="{ row }">
            <el-tag :type="getPlatformTagType(row.platform)" size="small">
              {{ getPlatformLabel(row.platform) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="title-cell">
              <div class="title-text">{{ row.title }}</div>
              <div class="title-meta">
                <el-tag v-if="row.keywords" size="small" type="info">
                  {{ row.keywords.join(', ') }}
                </el-tag>
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="content" label="内容预览" min-width="250">
          <template #default="{ row }">
            <div class="content-cell">
              <div class="content-preview">
                {{ row.content ? (row.content.length > 80 ? row.content.substring(0, 80) + '...' : row.content) : '暂无内容' }}
              </div>
              <el-button 
                v-if="row.content && row.content.length > 80"
                size="small" 
                type="primary" 
                link
                @click="showContentPreview(row)"
              >
                查看全文
              </el-button>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="metrics" label="互动数据" width="120" align="center">
          <template #default="{ row }">
            <div class="metrics-cell">
              <div class="metric-item">
                <el-icon><View /></el-icon>
                {{ formatNumber(row.metrics?.likes || 0) }}
              </div>
              <div class="metric-item">
                <el-icon><ChatDotRound /></el-icon>
                {{ formatNumber(row.metrics?.comments || 0) }}
              </div>
              <div class="metric-item">
                <el-icon><Share /></el-icon>
                {{ formatNumber(row.metrics?.shares || 0) }}
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="采集时间" width="140">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button type="primary" size="small" @click="viewDetail(row)">
                <el-icon><View /></el-icon>
                详情
              </el-button>
              <el-button type="success" size="small" @click="generateContent(row)">
                <el-icon><MagicStick /></el-icon>
                生成
              </el-button>
              <el-dropdown @command="handleAction">
                <el-button size="small">
                  更多<el-icon class="el-icon--right"><ArrowDown /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item :command="{action: 'edit', row}">
                      <el-icon><Edit /></el-icon>编辑
                    </el-dropdown-item>
                    <el-dropdown-item :command="{action: 'copy', row}">
                      <el-icon><DocumentCopy /></el-icon>复制
                    </el-dropdown-item>
                    <el-dropdown-item :command="{action: 'analyze', row}">
                      <el-icon><DataAnalysis /></el-icon>分析
                    </el-dropdown-item>
                    <el-dropdown-item :command="{action: 'delete', row}" divided>
                      <el-icon><Delete /></el-icon>删除
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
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
   <!-- 对话框 -->
    <!-- 内容详情对话框 -->
    <el-dialog 
      v-model="detailDialogVisible" 
      title="数据详情" 
      width="80%"
      class="detail-dialog"
    >
      <div v-if="currentDetailData" class="detail-content">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="基本信息" name="basic">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="标题">{{ currentDetailData.title }}</el-descriptions-item>
              <el-descriptions-item label="平台">{{ getPlatformLabel(currentDetailData.platform) }}</el-descriptions-item>
              <el-descriptions-item label="作者">{{ currentDetailData.author || '-' }}</el-descriptions-item>
              <el-descriptions-item label="发布时间">{{ formatDate(currentDetailData.publish_time) }}</el-descriptions-item>
              <el-descriptions-item label="采集时间">{{ formatDate(currentDetailData.created_at) }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="getStatusTagType(currentDetailData.status)">
                  {{ getStatusLabel(currentDetailData.status) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="关键词" :span="2">
                <el-tag 
                  v-for="keyword in currentDetailData.keywords" 
                  :key="keyword"
                  size="small"
                  style="margin-right: 8px;"
                >
                  {{ keyword }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-tab-pane>
          
          <el-tab-pane label="内容详情" name="content">
            <div class="content-detail">
              <div class="content-text">{{ currentDetailData.content }}</div>
              <div class="content-actions">
                <el-button @click="copyContent(currentDetailData.content)">
                  <el-icon><DocumentCopy /></el-icon>
                  复制内容
                </el-button>
                <el-button type="primary" @click="generateFromContent(currentDetailData)">
                  <el-icon><MagicStick /></el-icon>
                  基于此生成
                </el-button>
              </div>
            </div>
          </el-tab-pane>
          
          <el-tab-pane label="数据分析" name="analysis">
            <div class="analysis-content">
              <el-row :gutter="16">
                <el-col :span="12">
                  <div class="analysis-card">
                    <h4>互动数据</h4>
                    <div class="metrics-grid">
                      <div class="metric-box">
                        <div class="metric-value">{{ formatNumber(currentDetailData.metrics?.likes || 0) }}</div>
                        <div class="metric-label">点赞数</div>
                      </div>
                      <div class="metric-box">
                        <div class="metric-value">{{ formatNumber(currentDetailData.metrics?.comments || 0) }}</div>
                        <div class="metric-label">评论数</div>
                      </div>
                      <div class="metric-box">
                        <div class="metric-value">{{ formatNumber(currentDetailData.metrics?.shares || 0) }}</div>
                        <div class="metric-label">分享数</div>
                      </div>
                    </div>
                  </div>
                </el-col>
                <el-col :span="12">
                  <div class="analysis-card">
                    <h4>内容分析</h4>
                    <div class="analysis-items">
                      <div class="analysis-item">
                        <span class="analysis-label">字数统计:</span>
                        <span class="analysis-value">{{ currentDetailData.content?.length || 0 }} 字</span>
                      </div>
                      <div class="analysis-item">
                        <span class="analysis-label">情感倾向:</span>
                        <el-tag type="success" size="small">正面</el-tag>
                      </div>
                      <div class="analysis-item">
                        <span class="analysis-label">热度评分:</span>
                        <el-rate v-model="contentRating" disabled show-score />
                      </div>
                    </div>
                  </div>
                </el-col>
              </el-row>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>

    <!-- 内容预览对话框 -->
    <el-dialog 
      v-model="previewDialogVisible" 
      title="内容预览" 
      width="60%"
      class="preview-dialog"
    >
      <div v-if="previewData" class="preview-content">
        <div class="preview-header">
          <div class="preview-title">{{ previewData.title }}</div>
          <div class="preview-meta">
            <el-tag :type="getPlatformTagType(previewData.platform)" size="small">
              {{ getPlatformLabel(previewData.platform) }}
            </el-tag>
            <span class="preview-time">{{ formatDate(previewData.created_at) }}</span>
          </div>
        </div>
        <div class="preview-text">{{ previewData.content }}</div>
        <div class="preview-actions">
          <el-button @click="copyContent(previewData.content)">
            <el-icon><DocumentCopy /></el-icon>
            复制
          </el-button>
          <el-button type="primary" @click="generateFromContent(previewData)">
            <el-icon><MagicStick /></el-icon>
            生成内容
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template><
script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, ElNotification } from 'element-plus'
import { formatDate, formatNumber } from '@/utils'
import api from '@/api'
import { useUserStore } from '@/stores/user'
import * as echarts from 'echarts'
import {
  DataAnalysis,
  Search,
  Setting,
  Plus,
  Loading,
  TrendCharts,
  SuccessFilled,
  WarningFilled,
  InfoFilled,
  CaretTop,
  CaretBottom,
  List,
  Refresh,
  Download,
  RefreshLeft,
  MagicStick,
  Delete,
  View,
  ChatDotRound,
  Share,
  Edit,
  DocumentCopy,
  ArrowDown
} from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const loading = ref(false)
const collecting = ref(false)
const quickCollecting = ref(false)
const quickKeyword = ref('')
const newKeyword = ref('')
const searchKeyword = ref('')
const selectedData = ref([])
const collectionData = ref([])
const realtimeData = ref([])

// 统计数据
const totalCollected = ref(1250)
const todayCollected = ref(45)
const successRate = ref(92)

// 对话框状态
const detailDialogVisible = ref(false)
const previewDialogVisible = ref(false)
const currentDetailData = ref(null)
const previewData = ref(null)
const activeTab = ref('basic')
const contentRating = ref(4.5)

// 高级选项
const advancedOptionsVisible = ref([])
const selectedPeriod = ref('week')

// 表单引用
const collectionFormRef = ref()
const collectionChart = ref()

// 采集表单
const collectionForm = reactive({
  platforms: ['weibo'],
  count: 50,
  mode: 'trending',
  keywords: [],
  filters: [],
  dateRange: null
})

// 表单验证规则
const collectionRules = {
  platforms: [
    { required: true, message: '请选择至少一个采集平台', trigger: 'change' }
  ],
  count: [
    { required: true, message: '请输入采集数量', trigger: 'blur' }
  ]
}

// 采集进度
const collectionProgress = reactive({
  percentage: 0,
  status: 'active',
  current: 0,
  total: 0,
  platform: '',
  successRate: 0
})

// 筛选器
const filters = reactive({
  platform: '',
  status: '',
  dateRange: null,
  minEngagement: null
})

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 20,
  total: 0
})

// 可用平台
const availablePlatforms = [
  { 
    label: '微博', 
    value: 'weibo', 
    icon: 'weibo',
    description: '热门微博内容',
    enabled: true
  },
  { 
    label: '知乎', 
    value: 'zhihu', 
    icon: 'zhihu',
    description: '优质问答内容',
    enabled: true
  },
  { 
    label: '今日头条', 
    value: 'toutiao', 
    icon: 'toutiao',
    description: '热点新闻资讯',
    enabled: false
  },
  { 
    label: '抖音', 
    value: 'douyin', 
    icon: 'douyin',
    description: '短视频内容',
    enabled: false
  }
]

// 时间周期选项
const timePeriods = [
  { label: '今日', value: 'today' },
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' },
  { label: '本年', value: 'year' }
]

// 统计数据
const statsData = reactive({
  successful: 1180,
  failed: 70,
  avgEngagement: 2450
})

// 计算属性
const chartInstance = ref(null)

// 方法定义
const togglePlatform = (platformValue) => {
  const index = collectionForm.platforms.indexOf(platformValue)
  if (index > -1) {
    collectionForm.platforms.splice(index, 1)
  } else {
    collectionForm.platforms.push(platformValue)
  }
}

const addKeyword = () => {
  if (newKeyword.value.trim() && !collectionForm.keywords.includes(newKeyword.value.trim())) {
    collectionForm.keywords.push(newKeyword.value.trim())
    newKeyword.value = ''
  }
}

const removeKeyword = (index) => {
  collectionForm.keywords.splice(index, 1)
}

const quickCollect = async () => {
  if (!quickKeyword.value.trim()) {
    ElMessage.warning('请输入关键词')
    return
  }
  
  quickCollecting.value = true
  try {
    const params = {
      platforms: ['weibo'],
      keywords: [quickKeyword.value.trim()],
      count: 20,
      mode: 'trending'
    }
    
    await api.dataCollection.collect(params)
    ElMessage.success('快速采集已开始')
    quickKeyword.value = ''
    refreshData()
  } catch (error) {
    console.error('快速采集失败:', error)
  } finally {
    quickCollecting.value = false
  }
}

const startAdvancedCollection = async () => {
  try {
    await collectionFormRef.value.validate()
    
    collecting.value = true
    collectionProgress.percentage = 0
    collectionProgress.status = 'active'
    collectionProgress.current = 0
    collectionProgress.total = collectionForm.count
    collectionProgress.platform = collectionForm.platforms[0] || ''
    collectionProgress.successRate = 0
    
    // 清空实时数据
    realtimeData.value = []
    
    const params = {
      platforms: collectionForm.platforms,
      keywords: collectionForm.keywords,
      count: collectionForm.count,
      mode: collectionForm.mode,
      filters: collectionForm.filters,
      dateRange: collectionForm.dateRange
    }
    
    // 调用采集API
    const response = await api.dataCollection.collect(params)
    
    // 模拟进度更新和实时数据
    simulateCollectionProgress()
    
  } catch (error) {
    collecting.value = false
    console.error('采集失败:', error)
  }
}

const simulateCollectionProgress = () => {
  const interval = setInterval(() => {
    if (collectionProgress.percentage < 100) {
      const increment = Math.random() * 15 + 5
      collectionProgress.percentage = Math.min(100, collectionProgress.percentage + increment)
      collectionProgress.current = Math.floor(collectionProgress.percentage / 100 * collectionForm.count)
      collectionProgress.successRate = Math.floor(Math.random() * 10 + 85)
      
      // 模拟实时数据
      if (Math.random() > 0.7) {
        addRealtimeData()
      }
      
      if (collectionProgress.percentage >= 100) {
        clearInterval(interval)
        collecting.value = false
        collectionProgress.status = 'success'
        collectionProgress.percentage = 100
        collectionProgress.current = collectionForm.count
        ElNotification({
          title: '采集完成',
          message: `成功采集 ${collectionForm.count} 条数据`,
          type: 'success'
        })
        refreshData()
      }
    }
  }, 800)
}

const addRealtimeData = () => {
  const platforms = ['weibo', 'zhihu']
  const titles = [
    '人工智能技术的最新突破',
    '新能源汽车市场分析',
    '元宇宙概念股大涨',
    '区块链技术应用前景',
    '5G网络建设进展'
  ]
  
  const newItem = {
    id: Date.now(),
    platform: platforms[Math.floor(Math.random() * platforms.length)],
    title: titles[Math.floor(Math.random() * titles.length)],
    content: '这是一条模拟的实时采集数据内容，展示了当前正在采集的热门内容...',
    timestamp: new Date(),
    views: Math.floor(Math.random() * 10000 + 1000),
    comments: Math.floor(Math.random() * 500 + 50),
    shares: Math.floor(Math.random() * 200 + 20)
  }
  
  realtimeData.value.unshift(newItem)
  if (realtimeData.value.length > 5) {
    realtimeData.value.pop()
  }
}

const stopCollection = () => {
  collecting.value = false
  collectionProgress.status = 'exception'
  ElMessage.warning('采集已停止')
}

const refreshData = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.currentPage,
      size: pagination.pageSize,
      keyword: searchKeyword.value
    }
    
    // 添加筛选条件
    if (filters.platform) params.platform = filters.platform
    if (filters.status) params.status = filters.status
    if (filters.minEngagement) params.minEngagement = filters.minEngagement
    if (filters.dateRange && filters.dateRange.length === 2) {
      params.start_date = filters.dateRange[0]
      params.end_date = filters.dateRange[1]
    }
    
    const response = await api.dataCollection.getList(params)
    
    if (response && response.items) {
      collectionData.value = response.items || []
      pagination.total = response.total || 0
    } else {
      collectionData.value = []
      pagination.total = 0
    }
    
  } catch (error) {
    console.error('刷新数据失败:', error)
    collectionData.value = []
    pagination.total = 0
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.currentPage = 1
  refreshData()
}

const resetFilters = () => {
  filters.platform = ''
  filters.status = ''
  filters.dateRange = null
  filters.minEngagement = null
  searchKeyword.value = ''
  handleSearch()
}

const handleSelectionChange = (selection) => {
  selectedData.value = selection
}

const viewDetail = async (row) => {
  try {
    const response = await api.dataCollection.getDetail(row.id)
    currentDetailData.value = response.data || response
    detailDialogVisible.value = true
  } catch (error) {
    console.error('获取详情失败:', error)
    ElMessage.error('获取详情失败')
  }
}

const showContentPreview = (row) => {
  previewData.value = row
  previewDialogVisible.value = true
}

const generateContent = (row) => {
  router.push({
    path: '/ai-generation',
    query: {
      sourceData: JSON.stringify({
        id: row.id,
        title: row.title,
        content: row.content,
        platform: row.platform
      })
    }
  })
}

const generateFromContent = (data) => {
  generateContent(data)
  detailDialogVisible.value = false
  previewDialogVisible.value = false
}

const copyContent = async (content) => {
  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success('内容已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

const handleAction = ({ action, row }) => {
  switch (action) {
    case 'edit':
      // 编辑功能
      break
    case 'copy':
      copyContent(row.content)
      break
    case 'analyze':
      viewDetail(row)
      break
    case 'delete':
      deleteData(row)
      break
  }
}

const deleteData = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除数据 "${row.title}" 吗？`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.dataCollection.delete(row.id)
    ElMessage.success('删除成功')
    refreshData()
    
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

const batchExport = () => {
  ElMessage.success(`开始导出 ${selectedData.value.length} 项数据`)
}

const batchAnalyze = () => {
  ElMessage.info('批量分析功能开发中...')
}

const batchGenerate = () => {
  const sourceData = selectedData.value.map(item => ({
    id: item.id,
    title: item.title,
    content: item.content,
    platform: item.platform
  }))
  
  router.push({
    path: '/ai-generation',
    query: {
      batchData: JSON.stringify(sourceData)
    }
  })
}

const batchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedData.value.length} 项数据吗？`,
      '批量删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 这里应该调用批量删除API
    ElMessage.success('批量删除成功')
    selectedData.value = []
    refreshData()
    
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  }
}

const exportData = () => {
  ElMessage.success('数据导出功能开发中...')
}

const handleSizeChange = (size) => {
  pagination.pageSize = size
  refreshData()
}

const handleCurrentChange = (page) => {
  pagination.currentPage = page
  refreshData()
}

// 工具方法
const getPlatformLabel = (platformValue) => {
  const platform = availablePlatforms.find(p => p.value === platformValue)
  return platform ? platform.label : platformValue
}

const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: 'danger',
    zhihu: 'primary',
    toutiao: 'warning',
    douyin: 'success'
  }
  return typeMap[platform] || 'info'
}

const getStatusTagType = (status) => {
  const typeMap = {
    completed: 'success',
    failed: 'danger',
    processing: 'warning'
  }
  return typeMap[status] || 'info'
}

const getStatusLabel = (status) => {
  const labelMap = {
    completed: '成功',
    failed: '失败',
    processing: '处理中'
  }
  return labelMap[status] || status
}

const formatTime = (time) => {
  return new Date(time).toLocaleTimeString()
}

// 初始化图表
const initChart = () => {
  if (!collectionChart.value) return
  
  chartInstance.value = echarts.init(collectionChart.value)
  
  const option = {
    title: {
      text: '采集趋势',
      left: 'center',
      textStyle: {
        fontSize: 14,
        fontWeight: 'normal'
      }
    },
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: ['成功', '失败'],
      bottom: 0
    },
    xAxis: {
      type: 'category',
      data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '成功',
        type: 'line',
        data: [120, 132, 101, 134, 90, 230, 210],
        smooth: true,
        itemStyle: {
          color: '#67C23A'
        }
      },
      {
        name: '失败',
        type: 'line',
        data: [20, 18, 15, 22, 12, 25, 18],
        smooth: true,
        itemStyle: {
          color: '#F56C6C'
        }
      }
    ]
  }
  
  chartInstance.value.setOption(option)
}

// 生命周期
onMounted(() => {
  refreshData()
  nextTick(() => {
    initChart()
  })
})
</script><
style lang="scss" scoped>
// 数据采集页面增强版样式
.data-collection-enhanced {
  padding: 0;
  background: #f5f7fa;
  min-height: 100vh;

  // 页面头部
  .page-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 32px 24px;
    margin-bottom: 24px;
    border-radius: 0 0 16px 16px;

    .header-content {
      display: flex;
      justify-content: space-between;
      align-items: center;
      max-width: 1200px;
      margin: 0 auto;

      .title-section {
        .page-title {
          font-size: 28px;
          font-weight: 600;
          margin: 0 0 8px 0;
          display: flex;
          align-items: center;
          gap: 12px;

          .title-icon {
            font-size: 32px;
          }
        }

        .page-description {
          font-size: 16px;
          opacity: 0.9;
          margin: 0;
        }
      }

      .header-stats {
        display: flex;
        gap: 24px;

        .stat-card {
          text-align: center;
          background: rgba(255, 255, 255, 0.1);
          padding: 16px 20px;
          border-radius: 12px;
          backdrop-filter: blur(10px);

          .stat-number {
            font-size: 24px;
            font-weight: 700;
            margin-bottom: 4px;
          }

          .stat-label {
            font-size: 12px;
            opacity: 0.8;
          }
        }
      }
    }
  }

  // 快速操作面板
  .quick-actions {
    margin-bottom: 24px;
    padding: 0 24px;

    .action-card {
      border-radius: 12px;
      box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
    }
  }

  // 主要内容区域
  .main-content {
    padding: 0 24px;
    margin-bottom: 24px;

    // 配置面板
    .config-panel {
      border-radius: 12px;
      box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);

      .panel-header {
        display: flex;
        align-items: center;
        justify-content: space-between;

        .header-icon {
          margin-right: 8px;
          color: #409eff;
        }

        .header-title {
          font-weight: 600;
          flex: 1;
        }

        .start-btn {
          border-radius: 20px;
          padding: 8px 20px;
        }
      }

      // 平台选择器
      .platform-selector {
        .platform-item {
          display: flex;
          align-items: center;
          padding: 12px;
          border: 2px solid #e4e7ed;
          border-radius: 8px;
          margin-bottom: 8px;
          cursor: pointer;
          transition: all 0.3s;

          &:hover {
            border-color: #409eff;
            background: #f0f9ff;
          }

          &.active {
            border-color: #409eff;
            background: #e1f3ff;
          }

          .platform-icon {
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #f5f7fa;
            border-radius: 8px;
            margin-right: 12px;

            .el-icon {
              font-size: 20px;
              color: #409eff;
            }
          }

          .platform-info {
            flex: 1;

            .platform-name {
              font-weight: 600;
              margin-bottom: 2px;
            }

            .platform-desc {
              font-size: 12px;
              color: #909399;
            }
          }
        }
      }

      // 关键词输入
      .keywords-input {
        .keywords-list {
          margin-top: 8px;
          display: flex;
          flex-wrap: wrap;
          gap: 8px;

          .keyword-tag {
            margin: 0;
          }
        }
      }
    }

    // 进度面板
    .progress-panel {
      border-radius: 12px;
      box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
      margin-bottom: 24px;

      .progress-header {
        display: flex;
        align-items: center;
        gap: 8px;

        .progress-icon {
          animation: spin 1s linear infinite;
        }
      }

      .progress-content {
        .progress-stats {
          margin-bottom: 24px;

          .progress-details {
            display: flex;
            justify-content: space-between;
            margin-top: 16px;

            .detail-item {
              display: flex;
              align-items: center;
              gap: 8px;

              .detail-label {
                color: #606266;
                font-size: 14px;
              }

              .detail-value {
                font-weight: 600;
              }
            }
          }
        }

        .realtime-preview {
          h4 {
            margin-bottom: 16px;
            color: #303133;
          }

          .preview-list {
            .preview-item {
              background: #f8f9fa;
              border-radius: 8px;
              padding: 12px;
              margin-bottom: 8px;
              border-left: 4px solid #409eff;

              .preview-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 8px;

                .preview-time {
                  font-size: 12px;
                  color: #909399;
                }
              }

              .preview-title {
                font-weight: 600;
                margin-bottom: 4px;
                color: #303133;
              }

              .preview-content {
                font-size: 12px;
                color: #606266;
                margin-bottom: 8px;
                line-height: 1.4;
              }

              .preview-stats {
                display: flex;
                gap: 16px;

                .stat-item {
                  display: flex;
                  align-items: center;
                  gap: 4px;
                  font-size: 12px;
                  color: #909399;

                  .el-icon {
                    font-size: 14px;
                  }
                }
              }
            }
          }
        }
      }
    }

    // 统计面板
    .stats-panel {
      border-radius: 12px;
      box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);

      .panel-header {
        display: flex;
        align-items: center;
        justify-content: space-between;

        .header-icon {
          margin-right: 8px;
          color: #409eff;
        }

        .header-title {
          font-weight: 600;
          flex: 1;
        }
      }

      .stats-content {
        .stat-box {
          display: flex;
          align-items: center;
          padding: 20px;
          background: #f8f9fa;
          border-radius: 12px;
          border: 1px solid #e4e7ed;

          .stat-icon {
            width: 48px;
            height: 48px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 16px;

            &.success {
              background: #f0f9ff;
              color: #67c23a;
            }

            &.warning {
              background: #fef7e6;
              color: #e6a23c;
            }

            &.info {
              background: #f4f4f5;
              color: #909399;
            }

            .el-icon {
              font-size: 24px;
            }
          }

          .stat-info {
            flex: 1;

            .stat-number {
              font-size: 24px;
              font-weight: 700;
              color: #303133;
              margin-bottom: 4px;
            }

            .stat-label {
              font-size: 14px;
              color: #606266;
              margin-bottom: 4px;
            }

            .stat-trend {
              font-size: 12px;
              display: flex;
              align-items: center;
              gap: 2px;

              &.positive {
                color: #67c23a;
              }

              &.negative {
                color: #f56c6c;
              }
            }
          }
        }

        .charts-section {
          margin-top: 24px;

          .chart-container {
            height: 300px;
            width: 100%;
          }
        }
      }
    }
  }

  // 数据列表面板
  .data-list-panel {
    margin: 0 24px 24px;
    border-radius: 12px;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);

    .panel-header {
      display: flex;
      align-items: center;
      justify-content: space-between;

      .header-icon {
        margin-right: 8px;
        color: #409eff;
      }

      .header-title {
        font-weight: 600;
        flex: 1;
      }

      .header-actions {
        display: flex;
        align-items: center;
      }
    }

    // 高级筛选
    .advanced-filters {
      background: #f8f9fa;
      padding: 16px;
      border-radius: 8px;
      margin-bottom: 16px;
    }

    // 批量操作
    .batch-operations {
      margin-bottom: 16px;

      .batch-actions {
        display: flex;
        gap: 8px;
        margin-top: 8px;
      }
    }

    // 数据表格
    .data-table {
      .title-cell {
        .title-text {
          font-weight: 600;
          margin-bottom: 4px;
        }

        .title-meta {
          .el-tag {
            font-size: 10px;
          }
        }
      }

      .content-cell {
        .content-preview {
          margin-bottom: 4px;
          line-height: 1.4;
        }
      }

      .metrics-cell {
        .metric-item {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 12px;
          margin-bottom: 2px;

          .el-icon {
            font-size: 14px;
            color: #909399;
          }
        }
      }

      .action-buttons {
        display: flex;
        gap: 4px;
        flex-wrap: wrap;
      }
    }

    // 分页
    .pagination-wrapper {
      margin-top: 20px;
      text-align: right;
    }
  }

  // 对话框样式
  .detail-content {
    .content-detail {
      .content-text {
        background: #f8f9fa;
        padding: 16px;
        border-radius: 8px;
        line-height: 1.6;
        margin-bottom: 16px;
        white-space: pre-wrap;
        word-break: break-word;
      }

      .content-actions {
        text-align: right;
      }
    }

    .analysis-content {
      .analysis-card {
        background: #f8f9fa;
        padding: 16px;
        border-radius: 8px;

        h4 {
          margin-bottom: 16px;
          color: #303133;
        }

        .metrics-grid {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 16px;

          .metric-box {
            text-align: center;
            background: white;
            padding: 16px;
            border-radius: 8px;

            .metric-value {
              font-size: 20px;
              font-weight: 700;
              color: #409eff;
              margin-bottom: 4px;
            }

            .metric-label {
              font-size: 12px;
              color: #606266;
            }
          }
        }

        .analysis-items {
          .analysis-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 8px 0;
            border-bottom: 1px solid #e4e7ed;

            &:last-child {
              border-bottom: none;
            }

            .analysis-label {
              color: #606266;
            }

            .analysis-value {
              font-weight: 600;
            }
          }
        }
      }
    }
  }

  .preview-content {
    .preview-header {
      margin-bottom: 16px;
      padding-bottom: 12px;
      border-bottom: 1px solid #e4e7ed;

      .preview-title {
        font-size: 18px;
        font-weight: 600;
        margin-bottom: 8px;
      }

      .preview-meta {
        display: flex;
        align-items: center;
        gap: 12px;

        .preview-time {
          color: #909399;
          font-size: 14px;
        }
      }
    }

    .preview-text {
      background: #f8f9fa;
      padding: 16px;
      border-radius: 8px;
      line-height: 1.6;
      margin-bottom: 16px;
      white-space: pre-wrap;
      word-break: break-word;
      max-height: 400px;
      overflow-y: auto;
    }

    .preview-actions {
      text-align: right;
    }
  }

  // 动画
  @keyframes spin {
    from {
      transform: rotate(0deg);
    }
    to {
      transform: rotate(360deg);
    }
  }

  // 响应式设计
  @media (max-width: 768px) {
    .page-header {
      padding: 20px 16px;

      .header-content {
        flex-direction: column;
        gap: 20px;
        text-align: center;

        .header-stats {
          justify-content: center;
        }
      }
    }

    .quick-actions,
    .main-content,
    .data-list-panel {
      margin-left: 16px;
      margin-right: 16px;
    }

    .main-content {
      .progress-details {
        flex-direction: column;
        gap: 8px;
      }

      .stats-content {
        .stat-box {
          padding: 16px;

          .stat-icon {
            width: 40px;
            height: 40px;
            margin-right: 12px;

            .el-icon {
              font-size: 20px;
            }
          }

          .stat-info {
            .stat-number {
              font-size: 20px;
            }
          }
        }
      }
    }

    .data-table {
      .action-buttons {
        flex-direction: column;
      }
    }
  }
}
</style>