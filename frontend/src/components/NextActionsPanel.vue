<template>
  <div class="next-actions-panel">
    <el-card class="panel-card" shadow="hover">
      <template #header>
        <div class="unified-card-header gradient-info">
          <h3 class="header-title">
            <el-icon><Guide /></el-icon>
            建议下一步
          </h3>
          <div class="header-actions">
            <el-tooltip content="基于你的使用情况推荐">
              <el-icon class="help-icon"><QuestionFilled /></el-icon>
            </el-tooltip>
          </div>
        </div>
      </template>

      <!-- 加载状态 -->
      <div v-if="loading" class="actions-loading">
        <el-skeleton :rows="3" animated />
      </div>

      <!-- 行动列表 -->
      <div v-else-if="actions.length > 0" class="actions-list">
        <div
          v-for="action in actions"
          :key="action.id"
          class="action-item"
          @click="handleActionClick(action)"
        >
          <div class="action-icon">
            <el-icon>
              <component :is="getIcon(action.icon)" />
            </el-icon>
          </div>
          <div class="action-content">
            <h4 class="action-title">{{ action.title }}</h4>
            <p class="action-reason">{{ action.reason }}</p>
            <!-- CI-28-03：有信号时展示一行证据摘要；无 evidence 时不渲染，避免空白占位 -->
            <p v-if="action.evidence" class="action-evidence">
              {{ action.evidence }}
            </p>
          </div>
          <div class="action-arrow">
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <el-empty
        v-else
        description="暂无建议"
        :image-size="80"
        class="empty-state"
      >
        <template #image>
          <el-icon :size="60" color="var(--el-text-color-placeholder)">
            <Guide />
          </el-icon>
        </template>
      </el-empty>

      <!--
        A-S4 / N-D：审计报告探测失败时的**如实但不打扰**说明。
        审计任务没跑成 ⇒ 后端 400。这是预期内的失败（不是服务故障），
        所以不再升级成全局 Toast（那会每次登录都弹一次「数据验证失败」），
        但也不能吞掉 —— 这里用一行弱化的提示条如实告知「为什么没有 Top issue 摘要」。
      -->
      <p
        v-if="auditNotice"
        class="audit-probe-notice"
        role="status"
        data-testid="next-actions-audit-notice"
      >
        {{ auditNotice }}
      </p>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, computed } from "vue";
import {
  Guide,
  ArrowRight,
  QuestionFilled,
  Aim,
  DataLine,
  Tools,
  Document,
  TrendCharts,
  List,
} from "@element-plus/icons-vue";
import { useNextActions, type NextAction } from "@/composables/useNextActions";

const { loading, actions, signals, loadSignals, navigateToAction } =
  useNextActions();

// A-S4 / N-D：审计报告探测失败的如实说明（只在确实失败时出现，成功时为空）
// ⚠️ 对 signals 做防御性访问：面板挂载在仪表盘首屏，composable 形状漂移时
//    绝不能把整个仪表盘搞崩（那是比缺一条提示严重得多的回退）。
const auditNotice = computed(() => {
  const s = signals?.value;
  if (!s?.auditReportUnavailable) return "";
  return s.auditReportNotice || "最近一次审计没有可用报告，暂时只显示问题数量";
});

// 图标映射
const iconMap: Record<string, any> = {
  Aim,
  DataLine,
  Tools,
  Document,
  TrendCharts,
  List,
};

function getIcon(iconName: string) {
  return iconMap[iconName] || List;
}

function handleActionClick(action: NextAction) {
  navigateToAction(action);
}

// 挂载时加载信号
onMounted(() => {
  loadSignals();
});
</script>

<style scoped lang="scss">
.next-actions-panel {
  width: 100%;
}

.panel-card {
  border: none !important;
  box-shadow: none !important;
  background: transparent;

  :deep(.el-card__header) {
    padding: 0 0 12px 0;
    border-bottom: none;
  }
}

.unified-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);

  .el-icon {
    font-size: 18px;
    color: var(--action-primary);
  }
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.help-icon {
  font-size: 16px;
  color: var(--text-muted);
  cursor: help;
}

/* A-G1：原实现给 `.unified-card-header.gradient-info` 再叠一层
   `rgba(64,158,255,.08) → rgba(103,194,58,.08)` 的浅蓝/浅绿渐变覆盖，
   而共享样式里 `.unified-card-header .header-title` 是 `color:#fff !important`，
   ⇒ 白字压在近白底上，实测对比度约 1.1:1，等于读不出来（走查 A-G1 复现点）。
   这里删掉这层浅色覆盖，只保留圆角与内边距，底色统一回到
   `card-header-unified.css` 里对比度 ≥4.5:1 的深色令牌 `--card-header-gradient`。
   ⛔ 不要在这里再写 background，否则会把共享令牌重新盖掉。 */
.gradient-info {
  border-radius: 8px;
  padding: 8px 12px;
}

.actions-loading {
  padding: 16px 0;
}

.actions-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.action-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: var(--action-primary);
    background: var(--surface-sunken);
    transform: translateX(4px);
    box-shadow: 0 2px 8px
      color-mix(in srgb, var(--action-primary) 10%, transparent);

    .action-arrow {
      opacity: 1;
      transform: translateX(4px);
    }
  }

  &:active {
    transform: translateX(2px) scale(0.99);
  }
}

.action-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: linear-gradient(
    135deg,
    var(--action-primary),
    var(--action-primary-active)
  );
  border-radius: 10px;
  flex-shrink: 0;

  .el-icon {
    font-size: 20px;
    color: #fff;
  }
}

.action-content {
  flex: 1;
  min-width: 0;
}

.action-title {
  margin: 0 0 4px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.3;
}

.action-reason {
  margin: 0;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* CI-28-03：证据摘要行，样式弱于 title（更小字号 + muted 色），一行内省略 */
.action-evidence {
  margin: 2px 0 0 0;
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.4;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.action-arrow {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
  opacity: 0.5;
  transition: all 0.2s ease;
  flex-shrink: 0;

  .el-icon {
    font-size: 16px;
  }
}

.empty-state {
  padding: 24px 0;

  :deep(.el-empty__description) {
    margin-top: 8px;
  }
}

/*
 * A-S4 / N-D：审计探测失败的提示条。
 * 刻意弱化（次级文字色、小字号、无边框底色），做到「如实但不打扰」——
 * 不是 Toast、不是弹窗，只是把「为什么没有 Top issue 摘要」讲清楚。
 */
.audit-probe-notice {
  margin: 10px 0 0 0;
  padding: 8px 10px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-muted);
  background: var(--surface-sunken);
  border-radius: 8px;
  word-break: break-word;
}
</style>
