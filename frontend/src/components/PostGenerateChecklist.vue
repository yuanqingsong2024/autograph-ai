<template>
  <div class="post-generate-checklist">
    <el-card class="checklist-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>📋 发布前检查清单</span>
          <el-tag v-if="completedCount > 0" type="success" size="small">
            已完成 {{ completedCount }}/{{ totalCount }}
          </el-tag>
        </div>
      </template>

      <!-- 进度条 -->
      <el-progress
        :percentage="progressPercentage"
        :color="progressColor"
        :stroke-width="8"
        class="checklist-progress"
      />

      <!-- 检查项列表 -->
      <div class="checklist-items">
        <div
          v-for="item in items"
          :key="item.id"
          class="checklist-item"
          :class="{ completed: item.checked, 'auto-checked': item.autoChecked }"
        >
          <el-checkbox v-model="item.checked" @change="updateProgress">
            <div class="item-content">
              <div class="item-title">
                <span class="item-name">{{ item.name }}</span>
                <el-tag v-if="item.autoChecked" size="small" effect="plain" type="info">自动</el-tag>
              </div>
              <div class="item-desc">{{ item.description }}</div>
              <div v-if="item.actionLink" class="item-action">
                <el-button
                  size="small"
                  type="primary"
                  link
                  @click="navigateTo(item.actionLink)"
                >
                  <el-icon><ArrowRight /></el-icon>
                  {{ item.actionLabel || '去修复' }}
                </el-button>
              </div>
            </div>
          </el-checkbox>
        </div>
      </div>

      <!-- 完成提示 -->
      <div v-if="allCompleted" class="checklist-complete">
        <el-icon><CircleCheck /></el-icon>
        <span>所有检查项已完成，可以发布了！</span>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';
import { ArrowRight, CircleCheck } from '@element-plus/icons-vue';

interface ChecklistItem {
  id: string;
  name: string;
  description: string;
  checked: boolean;
  autoChecked?: boolean;
  actionLink?: string;
  actionLabel?: string;
}

const props = defineProps<{
  contentUrl?: string;
  hasAnswerBlock?: boolean;
  hasSchema?: boolean;
  hasStatistics?: boolean;
  hasImages?: boolean;
  hasInternalLinks?: boolean;
  wordCount?: number;
}>();

const router = useRouter();

const items = ref<ChecklistItem[]>([
  {
    id: 'title-h1',
    name: '标题与 H1 一致',
    description: '确保页面标题与 H1 标签内容一致',
    checked: false,
    actionLink: undefined,
    actionLabel: '检查标题'
  },
  {
    id: 'answer-block',
    name: '包含 Answer Block',
    description: '开头使用定义性段落回答核心问题',
    checked: props.hasAnswerBlock || false,
    autoChecked: props.hasAnswerBlock !== undefined,
    actionLink: '/geo/optimize',
    actionLabel: '优化 Answer Block'
  },
  {
    id: 'stats-data',
    name: '包含数据统计',
    description: '添加具体数字和统计数据增强可信度',
    checked: props.hasStatistics || false,
    autoChecked: props.hasStatistics !== undefined,
    actionLink: undefined,
    actionLabel: '添加数据'
  },
  {
    id: 'schema',
    name: '添加 Schema 结构',
    description: '生成 Article 或 FAQPage JSON-LD',
    checked: props.hasSchema || false,
    autoChecked: props.hasSchema !== undefined,
    actionLink: '/geo/citability',
    actionLabel: '生成 Schema'
  },
  {
    id: 'faq-section',
    name: '包含 FAQ 部分',
    description: '添加常见问题解答覆盖长尾问题',
    checked: false,
    actionLink: '/geo/citability',
    actionLabel: '生成 FAQ'
  },
  {
    id: 'author-date',
    name: '作者与日期',
    description: '明确标注作者信息和发布日期',
    checked: false,
    actionLink: undefined,
    actionLabel: '添加作者信息'
  },
  {
    id: 'images-alt',
    name: '图片 Alt 标签',
    description: '所有图片包含描述性 Alt 文本',
    checked: props.hasImages || false,
    autoChecked: props.hasImages !== undefined,
    actionLink: undefined,
    actionLabel: '添加 Alt'
  },
  {
    id: 'internal-links',
    name: '内部链接',
    description: '添加指向其他相关文章的内链',
    checked: props.hasInternalLinks || false,
    autoChecked: props.hasInternalLinks !== undefined,
    actionLink: undefined,
    actionLabel: '添加内链'
  },
  {
    id: 'word-count',
    name: '内容长度充足',
    description: `当前字数: ${props.wordCount || 0}，建议 1500+ 字`,
    checked: (props.wordCount || 0) >= 1500,
    autoChecked: true,
    actionLink: undefined,
    actionLabel: '扩展内容'
  },
  {
    id: 'citability-score',
    name: 'CITABILITY 复测',
    description: '使用可引用性评分验证内容优化效果',
    checked: false,
    actionLink: '/geo/citability',
    actionLabel: '去评分'
  }
]);

const totalCount = computed(() => items.value.length);
const completedCount = computed(() => items.value.filter(i => i.checked).length);
const progressPercentage = computed(() => Math.round((completedCount.value / totalCount.value) * 100));
const progressColor = computed(() => {
  if (progressPercentage.value >= 80) return '#67c23a';
  if (progressPercentage.value >= 50) return '#e6a23c';
  return '#409eff';
});
const allCompleted = computed(() => completedCount.value === totalCount.value);

function updateProgress() {
  // 可选：保存状态到 localStorage 或后端
  const state = items.value.map(i => ({ id: i.id, checked: i.checked }));
  localStorage.setItem('post-generate-checklist', JSON.stringify(state));
}

function navigateTo(link: string | undefined) {
  if (link) {
    router.push(link);
  }
}
</script>

<style scoped>
.post-generate-checklist {
  margin: 16px 0;
}

.checklist-card {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.checklist-progress {
  margin-bottom: 16px;
}

.checklist-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.checklist-item {
  padding: 12px;
  border-radius: 8px;
  transition: background-color 0.2s;
}

.checklist-item:hover {
  background: var(--el-fill-color-light);
}

.checklist-item.completed {
  opacity: 0.7;
}

.item-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.item-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.item-name {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.item-desc {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.item-action {
  margin-top: 4px;
}

.checklist-complete {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 16px;
  padding: 12px;
  background: var(--el-color-success-light-9);
  border-radius: 8px;
  color: var(--el-color-success);
  font-weight: 600;
}
</style>
