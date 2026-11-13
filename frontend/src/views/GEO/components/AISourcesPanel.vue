<template>
  <div class="ai-sources-panel">
    <div class="ai-sources-panel__header">
      <h3 class="ai-sources-panel__title">来源</h3>
      <div class="ai-sources-panel__filters">
        <el-select
          :model-value="groupBy"
          size="small"
          style="width: 120px"
          data-testid="sources-group-by"
          @update:model-value="emit('update:group-by', $event)"
        >
          <el-option label="按 URL" value="url" />
          <el-option label="按域名" value="domain" />
        </el-select>
        <el-select
          :model-value="ownership"
          size="small"
          style="width: 110px"
          data-testid="sources-ownership"
          @update:model-value="emit('update:ownership', $event)"
        >
          <el-option label="全部归属" value="all" />
          <el-option label="自有" value="own" />
          <el-option label="竞品" value="competitor" />
          <el-option label="其他" value="other" />
        </el-select>
      </div>
    </div>

    <div class="ai-sources-panel__body">
      <el-skeleton v-if="loading" :rows="4" animated />
      <el-alert
        v-else-if="error"
        :title="error"
        type="error"
        class="ai-sources-panel__error"
      >
        <template #default>
          <el-button size="small" @click="emit('retry')">重试</el-button>
        </template>
      </el-alert>
      <div
        v-else-if="rows.length === 0"
        class="ai-sources-panel__empty"
        data-testid="sources-empty"
      >
        <p class="ai-sources-panel__empty-title">暂无来源数据</p>
        <p class="ai-sources-panel__empty-desc">
          当前选中的运行缺少可从 AI 答案中提取的来源；有回答的行才可能产生来源。
        </p>
      </div>
      <el-table
        v-else
        :data="rows"
        size="small"
        class="ai-sources-panel__table"
        data-testid="sources-table"
      >
        <el-table-column label="链接" min-width="220">
          <template #default="{ row }">
            <a
              :href="row.url"
              target="_blank"
              rel="noopener noreferrer"
              class="ai-sources-panel__url"
            >
              <span class="ai-sources-panel__domain">{{ row.domain }}</span>
              <span class="ai-sources-panel__path">{{ pathOf(row.url) }}</span>
            </a>
            <div v-if="row.title" class="ai-sources-panel__title">
              {{ row.title }}
            </div>
            <div v-else class="ai-sources-panel__title">{{ row.url }}</div>
            <div
              v-if="groupBy === 'domain' && countOf(row)"
              class="ai-sources-panel__count"
            >
              收录 {{ countOf(row) }}
            </div>
          </template>
        </el-table-column>
        <el-table-column label="域名" width="160">
          <template #default="{ row }">{{ row.domain }}</template>
        </el-table-column>
        <el-table-column label="位次" width="70" align="center">
          <template #default="{ row }">{{ row.position ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="归属" width="90" align="center">
          <template #default="{ row }">
            <span
              class="ai-ownership-badge"
              :class="ownershipClass(row.ownership)"
            >
              {{ OWNERSHIP_LABELS[row.ownership] ?? "其他" }}
            </span>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { SourceRow } from "@/api/modules/aiVisibility";
import { OWNERSHIP_LABELS } from "@/views/GEO/aiVisibilityConstants";

const props = defineProps<{
  rows: SourceRow[];
  loading?: boolean;
  error?: string | null;
  groupBy: "url" | "domain";
  ownership: "all" | "own" | "competitor" | "other";
}>();

const emit = defineEmits<{
  (e: "update:group-by", value: "url" | "domain"): void;
  (e: "update:ownership", value: "all" | "own" | "competitor" | "other"): void;
  (e: "retry"): void;
}>();

function pathOf(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname === "/" ? "" : u.pathname;
  } catch {
    return "";
  }
}

function countOf(row: SourceRow): number {
  return row.count ?? 1;
}

function ownershipClass(ownership: string): string {
  const map: Record<string, string> = {
    own: "ai-ownership-badge--own",
    competitor: "ai-ownership-badge--competitor",
    other: "ai-ownership-badge--other",
  };
  return map[ownership] ?? "ai-ownership-badge--other";
}
</script>

<style scoped lang="scss">
.ai-sources-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-sources-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.ai-sources-panel__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.ai-sources-panel__filters {
  display: flex;
  gap: 8px;
}

.ai-sources-panel__body {
  min-height: 80px;
}

.ai-sources-panel__error {
  margin: 0;
}

.ai-sources-panel__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 32px 16px;
  border: 1px dashed var(--el-border-color-lighter);
  border-radius: 12px;
}

.ai-sources-panel__empty-title {
  margin: 0;
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.ai-sources-panel__empty-desc {
  margin: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
  max-width: 420px;
}

.ai-sources-panel__url {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  color: #667eea;
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}

.ai-sources-panel__domain {
  font-weight: 600;
}

.ai-sources-panel__path {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 180px;
}

.ai-sources-panel__title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 320px;
}

.ai-sources-panel__count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-ownership-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.6;

  &--own {
    background: rgba(102, 126, 234, 0.14);
    color: #667eea;
  }

  &--competitor {
    background: rgba(245, 158, 11, 0.14);
    color: #b45309;
  }

  &--other {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }
}
</style>
