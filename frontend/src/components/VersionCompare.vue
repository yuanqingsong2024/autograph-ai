<template>
  <div class="version-compare">
    <el-alert
      title="版本对比"
      type="info"
      :closable="false"
      show-icon
      class="compare-alert"
    >
      <template #default>
        对比版本 <el-tag size="small">{{ versionFrom }}</el-tag> 和
        <el-tag size="small" type="success">{{ versionTo }}</el-tag> 的差异
      </template>
    </el-alert>

    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="5" animated />
    </div>

    <div v-else-if="compareResult" class="compare-content">
      <!-- 统计信息 -->
      <el-row :gutter="16" class="stats-row">
        <el-col :span="8">
          <el-statistic title="新增行数" :value="compareResult.additions_count">
            <template #prefix>
              <el-icon color="#67C23A"><Plus /></el-icon>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="删除行数" :value="compareResult.deletions_count">
            <template #prefix>
              <el-icon color="#F56C6C"><Minus /></el-icon>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic
            title="修改行数"
            :value="compareResult.modifications_count"
          >
            <template #prefix>
              <el-icon color="#E6A23C"><Edit /></el-icon>
            </template>
          </el-statistic>
        </el-col>
      </el-row>

      <el-divider />

      <!-- 差异摘要 -->
      <div class="diff-summary">
        <h4>差异摘要</h4>
        <p>{{ compareResult.diff_summary }}</p>
      </div>

      <!-- 标题对比 -->
      <div v-if="compareResult.diff_data.title.changed" class="title-diff">
        <h4>标题变更</h4>
        <el-row :gutter="16">
          <el-col :span="12">
            <div class="diff-box old-version">
              <div class="diff-label">版本 {{ versionFrom }}</div>
              <div class="diff-content">
                {{ compareResult.diff_data.title.from }}
              </div>
            </div>
          </el-col>
          <el-col :span="12">
            <div class="diff-box new-version">
              <div class="diff-label">版本 {{ versionTo }}</div>
              <div class="diff-content">
                {{ compareResult.diff_data.title.to }}
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- 内容对比 -->
      <div class="content-diff">
        <h4>内容变更</h4>

        <!-- 切换视图模式 -->
        <el-radio-group
          v-model="viewMode"
          size="small"
          class="view-mode-switch"
        >
          <el-radio-button label="unified">统一视图</el-radio-button>
          <el-radio-button label="split">分屏视图</el-radio-button>
        </el-radio-group>

        <!-- 统一视图 -->
        <div v-if="viewMode === 'unified'" class="unified-view">
          <div class="diff-lines">
            <div
              v-for="(line, index) in compareResult.diff_data.content
                .diff_lines"
              :key="index"
              :class="getDiffLineClass(line)"
              class="diff-line"
            >
              <span class="line-marker">{{ getDiffLineMarker(line) }}</span>
              <span class="line-content">{{ getDiffLineContent(line) }}</span>
            </div>
          </div>
        </div>

        <!-- 分屏视图 -->
        <div v-else class="split-view">
          <el-row :gutter="16">
            <el-col :span="12">
              <div class="diff-box old-version">
                <div class="diff-label">版本 {{ versionFrom }}</div>
                <div class="diff-content split-content">
                  <div
                    v-for="(line, index) in getOldLines()"
                    :key="index"
                    :class="{ 'deleted-line': line.deleted }"
                    class="split-line"
                  >
                    {{ line.content }}
                  </div>
                </div>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="diff-box new-version">
                <div class="diff-label">版本 {{ versionTo }}</div>
                <div class="diff-content split-content">
                  <div
                    v-for="(line, index) in getNewLines()"
                    :key="index"
                    :class="{ 'added-line': line.added }"
                    class="split-line"
                  >
                    {{ line.content }}
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
        </div>
      </div>

      <!-- 元数据对比 -->
      <div class="metadata-diff">
        <h4>元数据对比</h4>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="版本号">
            {{ compareResult.diff_data.metadata.version_from }} →
            {{ compareResult.diff_data.metadata.version_to }}
          </el-descriptions-item>
          <el-descriptions-item label="字数变化">
            {{ compareResult.diff_data.metadata.word_count_from }} →
            {{ compareResult.diff_data.metadata.word_count_to }}
            <el-tag
              :type="getWordCountChangeType()"
              size="small"
              style="margin-left: 8px"
            >
              {{ getWordCountChange() }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </div>

    <div v-else-if="error" class="error-container">
      <el-alert title="加载失败" type="error" :description="error" show-icon />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, computed } from "vue";
import { ElMessage } from "element-plus";
import { Plus, Minus, Edit } from "@element-plus/icons-vue";
import axios from "axios";

const props = defineProps({
  contentId: {
    type: Number,
    required: true,
  },
  versionFrom: {
    type: Number,
    required: true,
  },
  versionTo: {
    type: Number,
    required: true,
  },
});

const loading = ref(false);
const compareResult = ref(null);
const error = ref(null);
const viewMode = ref("unified");

// 获取对比结果
const fetchCompareResult = async () => {
  loading.value = true;
  error.value = null;

  try {
    const response = await axios.get(
      `/api/versions/compare/${props.contentId}`,
      {
        params: {
          version_from: props.versionFrom,
          version_to: props.versionTo,
        },
      },
    );

    if (response.data.success) {
      compareResult.value = response.data.data;
    }
  } catch (err) {
    error.value = err.response?.data?.detail || err.message;
    ElMessage.error("获取对比结果失败：" + error.value);
  } finally {
    loading.value = false;
  }
};

// 获取差异行的类名
const getDiffLineClass = (line) => {
  if (line.startsWith("+ ")) return "added-line";
  if (line.startsWith("- ")) return "deleted-line";
  if (line.startsWith("? ")) return "hint-line";
  return "unchanged-line";
};

// 获取差异行的标记
const getDiffLineMarker = (line) => {
  if (line.startsWith("+ ")) return "+";
  if (line.startsWith("- ")) return "-";
  if (line.startsWith("? ")) return "?";
  return " ";
};

// 获取差异行的内容
const getDiffLineContent = (line) => {
  return line.substring(2);
};

// 获取旧版本行（用于分屏视图）
const getOldLines = () => {
  if (!compareResult.value) return [];

  const lines = [];
  const diffLines = compareResult.value.diff_data.content.diff_lines;

  for (const line of diffLines) {
    if (line.startsWith("- ")) {
      lines.push({ content: line.substring(2), deleted: true });
    } else if (!line.startsWith("+ ") && !line.startsWith("? ")) {
      lines.push({ content: line.substring(2), deleted: false });
    }
  }

  return lines;
};

// 获取新版本行（用于分屏视图）
const getNewLines = () => {
  if (!compareResult.value) return [];

  const lines = [];
  const diffLines = compareResult.value.diff_data.content.diff_lines;

  for (const line of diffLines) {
    if (line.startsWith("+ ")) {
      lines.push({ content: line.substring(2), added: true });
    } else if (!line.startsWith("- ") && !line.startsWith("? ")) {
      lines.push({ content: line.substring(2), added: false });
    }
  }

  return lines;
};

// 获取字数变化
const getWordCountChange = () => {
  if (!compareResult.value) return "";

  const from = compareResult.value.diff_data.metadata.word_count_from;
  const to = compareResult.value.diff_data.metadata.word_count_to;
  const change = to - from;

  if (change > 0) return `+${change}`;
  if (change < 0) return `${change}`;
  return "无变化";
};

// 获取字数变化类型
const getWordCountChangeType = () => {
  if (!compareResult.value) return "info";

  const from = compareResult.value.diff_data.metadata.word_count_from;
  const to = compareResult.value.diff_data.metadata.word_count_to;
  const change = to - from;

  if (change > 0) return "success";
  if (change < 0) return "warning";
  return "info";
};

// Cleanup: Cancel pending requests
let abortController = null;

onMounted(() => {
  fetchCompareResult();
});

onBeforeUnmount(() => {
  // Cancel any pending API requests
  if (abortController) {
    abortController.abort();
    abortController = null;
  }
  
  // Clear component references
  compareResult.value = null;
  error.value = null;
});
</script>

<style scoped lang="scss">
.version-compare {
  .compare-alert {
    margin-bottom: 20px;
  }

  .loading-container {
    padding: 20px;
  }

  .compare-content {
    .stats-row {
      margin-bottom: 20px;
    }

    .diff-summary {
      margin-bottom: 20px;

      h4 {
        margin-bottom: 12px;
        color: var(--el-text-color-primary);
      }

      p {
        color: var(--el-text-color-regular);
        line-height: 1.6;
      }
    }

    .title-diff,
    .content-diff,
    .metadata-diff {
      margin-bottom: 24px;

      h4 {
        margin-bottom: 16px;
        color: var(--el-text-color-primary);
      }
    }

    .diff-box {
      border: 1px solid var(--el-border-color);
      border-radius: 4px;
      overflow: hidden;

      .diff-label {
        padding: 8px 12px;
        font-size: 13px;
        font-weight: 500;
        background-color: var(--el-fill-color-light);
        border-bottom: 1px solid var(--el-border-color);
      }

      .diff-content {
        padding: 12px;
        background-color: var(--el-bg-color);
        min-height: 60px;
        line-height: 1.6;
      }

      &.old-version .diff-label {
        color: var(--el-color-danger);
      }

      &.new-version .diff-label {
        color: var(--el-color-success);
      }
    }

    .view-mode-switch {
      margin-bottom: 16px;
    }

    .unified-view {
      .diff-lines {
        border: 1px solid var(--el-border-color);
        border-radius: 4px;
        overflow: hidden;
        background-color: var(--el-bg-color);
        max-height: 500px;
        overflow-y: auto;

        .diff-line {
          display: flex;
          padding: 4px 12px;
          font-family: "Consolas", "Monaco", monospace;
          font-size: 13px;
          line-height: 1.5;

          .line-marker {
            width: 20px;
            flex-shrink: 0;
            font-weight: bold;
          }

          .line-content {
            flex: 1;
            white-space: pre-wrap;
            word-break: break-all;
          }

          &.added-line {
            background-color: #e6ffed;
            color: #24292e;

            .line-marker {
              color: #22863a;
            }
          }

          &.deleted-line {
            background-color: #ffeef0;
            color: #24292e;

            .line-marker {
              color: #d73a49;
            }
          }

          &.hint-line {
            background-color: #f1f8ff;
            color: #6a737d;
          }

          &.unchanged-line {
            color: var(--el-text-color-regular);
          }
        }
      }
    }

    .split-view {
      .split-content {
        max-height: 500px;
        overflow-y: auto;
        font-family: "Consolas", "Monaco", monospace;
        font-size: 13px;

        .split-line {
          padding: 4px 8px;
          line-height: 1.5;
          white-space: pre-wrap;
          word-break: break-all;

          &.added-line {
            background-color: #e6ffed;
            color: #24292e;
          }

          &.deleted-line {
            background-color: #ffeef0;
            color: #24292e;
          }
        }
      }
    }
  }

  .error-container {
    padding: 20px;
  }
}

// 暗色主题适配
.dark {
  .version-compare {
    .unified-view .diff-lines .diff-line {
      &.added-line {
        background-color: #1a3a1a;
        color: #adbac7;
      }

      &.deleted-line {
        background-color: #3a1a1a;
        color: #adbac7;
      }

      &.hint-line {
        background-color: #1a2a3a;
      }
    }

    .split-view .split-content .split-line {
      &.added-line {
        background-color: #1a3a1a;
        color: #adbac7;
      }

      &.deleted-line {
        background-color: #3a1a1a;
        color: #adbac7;
      }
    }
  }
}
</style>
