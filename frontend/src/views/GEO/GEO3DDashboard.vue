<template>
  <div class="geo-dashboard">
    <el-row :gutter="24">
      <!-- 3D 雷达图 -->
      <el-col :xs="24" :lg="12">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>GEO 评分 3D 视图</span>
              <el-tag type="info">交互式</el-tag>
            </div>
          </template>
          <GEO3DRadar :dimensions="geoDimensions" :animated="true" />
        </el-card>
      </el-col>

      <!-- 评分详情 -->
      <el-col :xs="24" :lg="12">
        <el-card class="chart-card">
          <template #header>
            <span>评分详情</span>
          </template>
          <div class="score-list">
            <div 
              v-for="(item, index) in scoreItems" 
              :key="index"
              class="score-item"
            >
              <div class="score-header">
                <span class="score-label">{{ item.label }}</span>
                <span class="score-value">{{ item.value }}%</span>
              </div>
              <el-progress 
                :percentage="item.value" 
                :color="item.color"
                :stroke-width="8"
                :show-text="false"
              />
              <div class="score-desc">{{ item.description }}</div>
            </div>
          </div>

          <!-- 综合评分 -->
          <div class="overall-score">
            <div class="score-circle" :style="{ '--percentage': overallScore }">
              <span class="score-number">{{ overallScore }}</span>
              <span class="score-unit">分</span>
            </div>
            <div class="score-title">GEO 综合评分</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 优化建议 -->
    <el-row :gutter="24" class="mt-4">
      <el-col :span="24">
        <el-card>
          <template #header>
            <span>优化建议</span>
          </template>
          <el-tabs v-model="activeTab">
            <el-tab-pane label="Answer Block" name="answer">
              <div class="suggestion-content">
                <el-alert
                  v-if="geoDimensions.answerBlock < 70"
                  type="warning"
                  :closable="false"
                  show-icon
                >
                  <template #title>
                    <strong>提升 Answer Block 覆盖率</strong>
                  </template>
                  <template #default>
                    建议在内容中添加更多 FAQ 和 HowTo 格式的结构化内容，提高被 AI 搜索引擎选中的机会。
                  </template>
                </el-alert>
                <el-alert v-else type="success" :closable="false" show-icon>
                  Answer Block 优化良好，继续保持！
                </el-alert>
              </div>
            </el-tab-pane>

            <el-tab-pane label="结构与统计" name="structure">
              <div class="suggestion-content">
                <el-alert
                  v-if="geoDimensions.structure < 70 || geoDimensions.statistics < 70"
                  type="warning"
                  :closable="false"
                  show-icon
                >
                  <template #title>
                    <strong>增强内容结构</strong>
                  </template>
                  <template #default>
                    <ul>
                      <li>使用清晰的标题层级（H1, H2, H3）</li>
                      <li>添加数据统计和引用来源</li>
                      <li>使用列表和表格展示信息</li>
                    </ul>
                  </template>
                </el-alert>
                <el-alert v-else type="success" :closable="false" show-icon>
                  内容结构清晰，统计数据丰富！
                </el-alert>
              </div>
            </el-tab-pane>

            <el-tab-pane label="权威性" name="authority">
              <div class="suggestion-content">
                <el-alert
                  v-if="geoDimensions.authority < 60"
                  type="warning"
                  :closable="false"
                  show-icon
                >
                  <template #title>
                    <strong>提升内容权威性</strong>
                  </template>
                  <template #default>
                    <ul>
                      <li>添加作者介绍和专业背景</li>
                      <li>引用权威来源和数据</li>
                      <li>获取更多高质量外部链接</li>
                    </ul>
                  </template>
                </el-alert>
                <el-alert v-else type="success" :closable="false" show-icon>
                  内容权威性评分优秀！
                </el-alert>
              </div>
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
/**
 * GEO 仪表盘
 * 
 * 展示 GEO 评分的综合视图，包括：
 * - 3D 雷达图可视化
 * - 各维度评分详情
 * - 优化建议
 */
import { ref, computed } from 'vue'
import { GEO3DRadar } from '@/components/visualization'

interface GEODimensions {
  answerBlock: number
  selfContainment: number
  structure: number
  statistics: number
  authority: number
}

interface Props {
  dimensions?: GEODimensions
}

const props = withDefaults(defineProps<Props>(), {
  dimensions: () => ({
    answerBlock: 75,
    selfContainment: 68,
    structure: 82,
    statistics: 71,
    authority: 64
  })
})

const activeTab = ref('answer')

// 维度数据
const geoDimensions = computed(() => props.dimensions)

// 评分项
const scoreItems = computed(() => [
  {
    label: 'Answer Block',
    value: geoDimensions.value.answerBlock,
    color: '#6366f1',
    description: '内容被 AI 搜索引擎选为答案的可能性'
  },
  {
    label: 'Self-Containment',
    value: geoDimensions.value.selfContainment,
    color: '#8b5cf6',
    description: '内容是否完整、自包含，不依赖外部信息'
  },
  {
    label: 'Structure',
    value: geoDimensions.value.structure,
    color: '#a855f7',
    description: '标题层级、列表、表格等结构化元素'
  },
  {
    label: 'Statistics',
    value: geoDimensions.value.statistics,
    color: '#d946ef',
    description: '数据、统计、引用等可信度元素'
  },
  {
    label: 'Authority',
    value: geoDimensions.value.authority,
    color: '#ec4899',
    description: '内容权威性、来源可靠性'
  }
])

// 综合评分（加权平均）
const overallScore = computed(() => {
  const weights = [0.30, 0.25, 0.20, 0.15, 0.10]
  const values = [
    geoDimensions.value.answerBlock,
    geoDimensions.value.selfContainment,
    geoDimensions.value.structure,
    geoDimensions.value.statistics,
    geoDimensions.value.authority
  ]
  return Math.round(values.reduce((sum, v, i) => sum + v * weights[i], 0))
})
</script>

<style scoped>
.geo-dashboard {
  padding: 16px;
}

.chart-card {
  height: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.score-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-bottom: 24px;
}

.score-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.score-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.score-label {
  font-weight: 600;
  color: #374151;
}

.score-value {
  font-weight: 700;
  color: #6366f1;
}

.score-desc {
  font-size: 12px;
  color: #9ca3af;
}

.overall-score {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 20px;
  border-top: 1px solid #e5e7eb;
}

.score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  background: conic-gradient(
    #6366f1 0%,
    #8b5cf6 calc(var(--percentage) * 1%),
    #e5e7eb calc(var(--percentage) * 1%)
  );
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.score-circle::before {
  content: '';
  position: absolute;
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: white;
}

.score-number {
  position: relative;
  font-size: 32px;
  font-weight: 700;
  color: #6366f1;
}

.score-unit {
  position: relative;
  font-size: 14px;
  color: #9ca3af;
}

.score-title {
  margin-top: 12px;
  font-size: 16px;
  font-weight: 600;
  color: #374151;
}

.suggestion-content {
  min-height: 100px;
}

.mt-4 {
  margin-top: 24px;
}
</style>
