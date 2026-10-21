<template>
  <div class="post-generate-checklist" data-testid="post-generate-checklist">
    <el-card class="checklist-card" shadow="never">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <span>📋 发布前检查清单</span>
            <el-tag v-if="completedCount > 0" type="success" size="small">
              已完成 {{ completedCount }}/{{ totalCount }}
            </el-tag>
          </div>
          <el-button text size="small" @click="toggleCollapsed">
            {{ collapsed ? '展开' : '收起' }}
            <el-icon>
              <component :is="collapsed ? 'ArrowDown' : 'ArrowUp'" />
            </el-icon>
          </el-button>
        </div>
      </template>

      <template v-if="!collapsed">
        <!-- 进度条 -->
        <el-progress
          :percentage="progressPercentage"
          :color="progressColor"
          :stroke-width="8"
          class="checklist-progress"
        />

        <!-- 检测状态提示 -->
        <div v-if="detectStatus === 'detecting'" class="detect-status detecting">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span>正在检测内容...</span>
        </div>

        <!-- 检查项列表 -->
        <div class="checklist-items">
          <div
            v-for="item in computedItems"
            :key="item.id"
            class="checklist-item"
            :class="{
              completed: item.state === 'done',
              overridden: item.state === 'done' && item.autoDetected
            }"
          >
            <div class="item-main" @click="toggleItem(item.id)">
              <el-checkbox
                :model-value="item.state === 'done'"
                @click.stop
                @change="() => toggleItem(item.id)"
              >
                <div class="item-content">
                  <div class="item-title">
                    <span class="item-name">{{ item.label }}</span>
                    <el-tag
                      v-if="item.state === 'done' && item.autoDetected"
                      size="small"
                      effect="plain"
                      type="success"
                    >
                      已手动确认
                    </el-tag>
                    <el-tag
                      v-else-if="item.autoDetected"
                      size="small"
                      effect="plain"
                      type="info"
                    >
                      {{ item.autoStatus === 'pass' ? '自动通过' : item.autoStatus === 'fail' ? '自动未通过' : '需人工确认' }}
                    </el-tag>
                    <el-tag v-else size="small" effect="plain" type="info">
                      需人工确认
                    </el-tag>
                  </div>
                  <div class="item-desc">{{ item.hint }}</div>
                </div>
              </el-checkbox>
            </div>
            <div v-if="item.action" class="item-action">
              <el-button
                size="small"
                type="primary"
                link
                @click.stop="handleAction(item)"
              >
                <el-icon><ArrowRight /></el-icon>
                {{ item.actionLabel }}
              </el-button>
            </div>
          </div>
        </div>

        <!-- 完成提示 -->
        <div v-if="allCompleted" class="checklist-complete">
          <el-icon><CircleCheck /></el-icon>
          <span>所有检查项已完成，可以发布了！</span>
        </div>

        <!-- 免责声明 -->
        <div class="disclaimer">
          <el-icon><InfoFilled /></el-icon>
          <span>自动检测为启发式规则，仅检查正文文本，无法看到你最终发布页面的 HTML/Schema。</span>
        </div>
      </template>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * PostGenerateChecklist - 发布前检查清单组件
 *
 * 功能：
 * - 嵌入生成结果区，显示在「立即发布」按钮之前
 * - 按内容自动检测清单项（启发式规则）
 * - 深链跳转到 Citability / E-E-A-T / Schema 生成器
 * - 状态按 contentId 持久化到 localStorage
 * - 不阻断发布
 *
 * @see §4 设计文档
 */
import { ref, computed, watch, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ArrowRight, ArrowDown, ArrowUp, CircleCheck, InfoFilled, Loading } from '@element-plus/icons-vue';
import { detectSignals, type SignalStatus, CHECKLIST_ITEMS } from '@/composables/usePostGenerateSignals';
import { putHandoff } from '@/utils/handoff';

// Props
interface Props {
  /** 内容 ID（用于状态持久化） */
  contentId: string | number;
  /** 标题（可选，用于 H1 对比） */
  title?: string;
  /** 正文内容 */
  content: string;
}

const props = defineProps<Props>();

const router = useRouter();

// 清单项动作定义
interface ChecklistItemConfig {
  id: string;
  label: string;
  hint: string;
  action?: {
    path: string;
    actionLabel: string;
    queryParams?: Record<string, string>;
  };
}

const ITEM_CONFIGS: ChecklistItemConfig[] = [
  {
    id: 'title-h1',
    label: '标题与正文 H1 一致',
    hint: '确保页面标题与 H1 标签内容一致',
    // 无跳转动作
  },
  {
    id: 'answer-block',
    label: '开头有直接回答段',
    hint: '开头使用定义性段落回答核心问题，吸引 AI 引用',
    action: {
      path: '/geo/optimize',
      actionLabel: '优化 Answer Block',
      queryParams: { tab: 'answer' },
    },
  },
  {
    id: 'stats-data',
    label: '含数据/统计',
    hint: '添加具体数字和统计数据增强可信度',
    action: {
      path: '/geo/citability',
      actionLabel: '去评分',
      queryParams: { mode: 'text' },
    },
  },
  {
    id: 'sources',
    label: '标注来源',
    hint: '添加参考链接或来源说明',
    action: {
      path: '/geo/eeat',
      actionLabel: '补 E-E-A-T',
    },
  },
  {
    id: 'faq-section',
    label: '含 FAQ 段落',
    hint: '添加常见问题解答覆盖长尾问题',
    action: {
      path: '/geo/schema',
      actionLabel: '生成 FAQ Schema',
      queryParams: { type: 'FAQPage' },
    },
  },
  {
    id: 'schema',
    label: '添加 Schema 结构',
    hint: '生成 Article 或 FAQPage JSON-LD 并部署到页面',
    action: {
      path: '/geo/schema',
      actionLabel: '生成 Schema',
      queryParams: { type: 'Article' },
    },
  },
  {
    id: 'author-date',
    label: '作者与日期',
    hint: '明确标注作者信息和发布日期',
    action: {
      path: '/geo/eeat',
      actionLabel: '补 E-E-A-T',
    },
  },
  {
    id: 'images-alt',
    label: '图片 Alt 标签',
    hint: '所有图片包含描述性 Alt 文本',
    // 无跳转动作
  },
  {
    id: 'internal-links',
    label: '内部链接',
    hint: '添加指向其他相关文章的内链',
    // 无跳转动作（不知道站点域名）
  },
  {
    id: 'word-count',
    label: '内容长度充足',
    hint: '建议 1500 字以上',
    // 无跳转动作
  },
  // F11 AI 可读结构检测
  {
    id: 'first-sentence-direct',
    label: '首句直接回答',
    hint: '首句直接切入主题，避免指代词开头',
    action: {
      path: '/geo/citability',
      actionLabel: '查看规则检测',
    },
  },
  {
    id: 'fact-blocks',
    label: '事实块',
    hint: '含数据+来源的段落，提升可信度',
    action: {
      path: '/geo/citability',
      actionLabel: '查看规则检测',
    },
  },
  {
    id: 'self-contained-paras',
    label: '段落自包含',
    hint: '段落不依赖指代词，可独立理解',
    action: {
      path: '/geo/citability',
      actionLabel: '查看规则检测',
    },
  },
  {
    id: 'quotable-sentences',
    label: '可摘句',
    hint: '存在含数据或定义的短句，便于 AI 引用',
    action: {
      path: '/geo/citability',
      actionLabel: '查看规则检测',
    },
  },
  {
    id: 'tldr-summary',
    label: '含 TL;DR / 摘要',
    hint: '文首或文末包含摘要段落，帮助 AI 理解全文',
    action: {
      path: '/geo/citability',
      actionLabel: '查看规则检测',
    },
  },
];

// 状态
type ItemState = 'todo' | 'done';

// localStorage 相关
const STORAGE_PREFIX = 'pgc:v2:';
const MAX_STORAGE_KEYS = 50;

interface StoredState {
  version: number;
  overrides: Record<string, boolean>; // itemId -> 是否已完成
  collapsed: boolean;
  updatedAt: string;
}

function getStorageKey(contentId: string | number): string {
  return `${STORAGE_PREFIX}${contentId}`;
}

/**
 * 清理旧版 localStorage key
 */
function cleanupOldStorageKeys(): void {
  const keysToDelete: string[] = [];

  // 清理旧版 key
  if (localStorage.getItem('post-generate-checklist')) {
    localStorage.removeItem('post-generate-checklist');
    keysToDelete.push('post-generate-checklist');
  }

  // LRU 清理：超过 MAX_STORAGE_KEYS 个后删除最旧的
  const allKeys = Object.keys(localStorage).filter(k => k.startsWith(STORAGE_PREFIX));
  if (allKeys.length > MAX_STORAGE_KEYS) {
    // 按 updatedAt 排序，删除最旧的（不含当前 key）
    const sorted = allKeys
      .filter(k => k !== getStorageKey(props.contentId))
      .map(k => {
        try {
          const stored: StoredState = JSON.parse(localStorage.getItem(k) || '{}');
          return { key: k, updatedAt: stored.updatedAt || '0' };
        } catch {
          return { key: k, updatedAt: '0' };
        }
      })
      .sort((a, b) => a.updatedAt.localeCompare(b.updatedAt));

    const toDelete = sorted.slice(0, allKeys.length - MAX_STORAGE_KEYS + 1);
    toDelete.forEach(({ key }) => {
      localStorage.removeItem(key);
      keysToDelete.push(key);
    });
  }

  return;
}

function loadState(): StoredState {
  const raw = localStorage.getItem(getStorageKey(props.contentId));
  if (raw) {
    try {
      const state: StoredState = JSON.parse(raw);
      if (state.version === 2) {
        return state;
      }
    } catch {
      // 无效数据
    }
  }
  return { version: 2, overrides: {}, collapsed: false, updatedAt: new Date().toISOString() };
}

function saveState(state: StoredState): void {
  state.updatedAt = new Date().toISOString();
  localStorage.setItem(getStorageKey(props.contentId), JSON.stringify(state));
  cleanupOldStorageKeys();
}

// 组件状态
const collapsed = ref(false);
const autoDetections = ref<Record<string, SignalStatus>>({});
const overrides = ref<Record<string, boolean>>({});
const detectStatus = ref<'idle' | 'detecting' | 'done'>('idle');

// 计算属性
const computedItems = computed(() => {
  return ITEM_CONFIGS.map(config => {
    const autoStatus = autoDetections.value[config.id] || 'manual';
    const isOverridden = overrides.value[config.id] !== undefined;
    const isDone = isOverridden ? overrides.value[config.id] : (autoStatus === 'pass');

    return {
      id: config.id,
      label: config.label,
      hint: config.hint,
      action: config.action,
      actionLabel: config.action?.actionLabel || '去处理',
      autoStatus,
      autoDetected: isOverridden || (autoStatus !== 'manual'),
      state: isDone ? 'done' : 'todo',
    };
  });
});

const totalCount = computed(() => computedItems.value.length);
const completedCount = computed(() => computedItems.value.filter(i => i.state === 'done').length);
const progressPercentage = computed(() =>
  totalCount.value > 0 ? Math.round((completedCount.value / totalCount.value) * 100) : 0
);
const progressColor = computed(() => {
  if (progressPercentage.value >= 80) return 'var(--el-color-success)';
  if (progressPercentage.value >= 50) return 'var(--el-color-warning)';
  return 'var(--el-color-primary)';
});
const allCompleted = computed(() => completedCount.value === totalCount.value);

// 方法
function toggleCollapsed(): void {
  collapsed.value = !collapsed.value;
  const state = loadState();
  state.collapsed = collapsed.value;
  saveState(state);
}

function toggleItem(itemId: string): void {
  const current = overrides.value[itemId] !== undefined
    ? overrides.value[itemId]
    : (autoDetections.value[itemId] === 'pass');

  overrides.value = { ...overrides.value, [itemId]: !current };

  const state = loadState();
  state.overrides = overrides.value;
  saveState(state);
}

function runDetection(): void {
  if (!props.content) {
    detectStatus.value = 'idle';
    autoDetections.value = {};
    return;
  }

  detectStatus.value = 'detecting';

  // 下一帧执行，避免阻塞 UI
  requestAnimationFrame(() => {
    try {
      autoDetections.value = detectSignals(props.content, props.title);
      detectStatus.value = 'done';
    } catch (error) {
      console.warn('[PostGenerateChecklist] 检测失败，降级为全部需人工确认:', error);
      // 检测失败时全部标记为 manual
      const result: Record<string, SignalStatus> = {};
      for (const item of CHECKLIST_ITEMS) {
        result[item.id] = 'manual';
      }
      autoDetections.value = result;
      detectStatus.value = 'done';
    }
  });
}

/**
 * 导航到目标页，并携带正文 handoff
 */
function navigateWithHandoff(item: typeof computedItems.value[number]): void {
  if (!item.action) return;

  try {
    const handoffKey = putHandoff({
      content: props.content,
      title: props.title,
      source: 'post_generate',
      contentId: props.contentId,
    });

    const query: Record<string, string> = {
      ...(item.action.queryParams || {}),
      handoff: handoffKey,
    };

    router.push({
      path: item.action.path,
      query,
    });
  } catch (error) {
    // 正文过长，用户需手动复制
    ElMessage.warning('正文过长，请手动粘贴到目标页面');
    router.push(item.action.path);
  }
}

function handleAction(item: typeof computedItems.value[number]): void {
  navigateWithHandoff(item);
}

// 监听 content 变化，重新检测
watch(() => props.content, () => {
  runDetection();
}, { immediate: false });

// 初始化
onMounted(() => {
  // 读取持久化状态
  const state = loadState();
  overrides.value = state.overrides || {};
  collapsed.value = state.collapsed;

  // 启动检测
  runDetection();
});

// 暴露给外部（用于测试）
defineExpose({
  runDetection,
  autoDetections,
  overrides,
});
</script>

<script lang="ts">
import { ElMessage } from 'element-plus';
export default { name: 'PostGenerateChecklist' };
</script>

<style scoped lang="scss">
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

  .header-left {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.checklist-progress {
  margin-bottom: 16px;
}

.detect-status {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  margin-bottom: 12px;
  border-radius: 6px;
  font-size: 13px;

  &.detecting {
    background: var(--el-color-primary-light-9);
    color: var(--el-color-primary);
  }
}

.checklist-items {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.checklist-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 8px;
  transition: background-color 0.2s;

  &:hover {
    background: var(--el-fill-color-light);
  }

  &.completed {
    opacity: 0.75;

    .item-name {
      text-decoration: line-through;
      color: var(--el-text-color-secondary);
    }
  }

  &.overridden.completed {
    opacity: 1;

    .item-name {
      text-decoration: none;
      color: var(--el-color-success);
    }
  }

  .item-main {
    flex: 1;
    cursor: pointer;
  }

  .item-action {
    flex-shrink: 0;
    margin-left: 8px;
    padding-top: 4px;
  }
}

.item-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.item-title {
  display: flex;
  align-items: center;
  gap: 6px;
}

.item-name {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.item-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 2px;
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
  font-weight: 500;
}

.disclaimer {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 12px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);

  .el-icon {
    flex-shrink: 0;
    margin-top: 1px;
  }
}
</style>
