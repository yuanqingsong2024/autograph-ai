<template>
  <div class="template-library">
    <div class="library-content">
      <!-- 顶部操作栏 -->
      <div class="top-actions">
        <el-button type="primary" size="default" @click="showCreateDialog">
          <el-icon><Plus /></el-icon>
          创建模板
        </el-button>
      </div>

      <!-- 搜索和筛选 -->
      <div class="filter-section">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-input
              v-model="filters.search"
              placeholder="搜索模板名称或描述"
              clearable
              @input="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </el-col>
          <el-col :span="6">
            <el-select
              v-model="filters.categoryId"
              placeholder="选择分类"
              clearable
              @change="loadTemplates"
            >
              <el-option
                v-for="category in categories"
                :key="category.id"
                :label="category.name"
                :value="category.id"
              />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-select
              v-model="filters.sortBy"
              placeholder="排序方式"
              @change="loadTemplates"
            >
              <el-option label="最新创建" value="created_at" />
              <el-option label="使用最多" value="usage_count" />
              <el-option label="评分最高" value="rating" />
            </el-select>
          </el-col>
          <el-col :span="4">
            <el-button-group>
              <el-button
                :type="viewMode === 'grid' ? 'primary' : ''"
                @click="viewMode = 'grid'"
              >
                <el-icon><Grid /></el-icon>
              </el-button>
              <el-button
                :type="viewMode === 'list' ? 'primary' : ''"
                @click="viewMode = 'list'"
              >
                <el-icon><List /></el-icon>
              </el-button>
            </el-button-group>
          </el-col>
        </el-row>

        <!-- 标签筛选 -->
        <div v-if="popularTags.length > 0" class="tag-filter">
          <el-tag
            v-for="tag in popularTags"
            :key="tag"
            :type="filters.tags.includes(tag) ? 'primary' : 'info'"
            style="cursor: pointer; margin-right: 8px"
            @click="toggleTag(tag)"
          >
            {{ tag }}
          </el-tag>
        </div>
      </div>

      <!-- 模板列表 -->
      <div v-loading="loading" class="template-list">
        <!-- 网格视图 -->
        <el-row v-if="viewMode === 'grid'" :gutter="16">
          <el-col
            v-for="template in templates"
            :key="template.id"
            :xs="24"
            :sm="12"
            :md="8"
            :lg="6"
          >
            <el-card class="template-card" shadow="hover">
              <div class="template-thumbnail">
                <img
                  v-if="template.thumbnail"
                  :src="template.thumbnail"
                  :alt="template.name"
                />
                <div v-else class="placeholder-thumbnail">
                  <el-icon size="48"><Document /></el-icon>
                </div>
                <div v-if="template.is_featured" class="template-badge">
                  <el-tag type="warning" size="small">推荐</el-tag>
                </div>
              </div>
              <div class="template-info">
                <h4 class="template-name">{{ template.name }}</h4>
                <p class="template-desc">{{ template.description }}</p>
                <div class="template-meta">
                  <span>
                    <el-icon><Star /></el-icon>
                    {{ template.rating.toFixed(1) }}
                  </span>
                  <span>
                    <el-icon><View /></el-icon>
                    {{ template.usage_count }}
                  </span>
                </div>
                <div class="template-tags">
                  <el-tag
                    v-for="tag in template.tags.slice(0, 3)"
                    :key="tag"
                    size="small"
                    type="info"
                  >
                    {{ tag }}
                  </el-tag>
                </div>
                <div class="template-actions">
                  <el-button size="small" @click="previewTemplate(template)">
                    预览
                  </el-button>
                  <el-button
                    size="small"
                    type="primary"
                    @click="applyTemplate(template)"
                  >
                    使用
                  </el-button>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>

        <!-- 列表视图 -->
        <el-table v-else :data="templates" stripe>
          <el-table-column prop="name" label="模板名称" min-width="200" />
          <el-table-column prop="category_name" label="分类" width="120" />
          <el-table-column label="标签" width="200">
            <template #default="{ row }">
              <el-tag
                v-for="tag in row.tags.slice(0, 2)"
                :key="tag"
                size="small"
                style="margin-right: 4px"
              >
                {{ tag }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="评分" width="100">
            <template #default="{ row }">
              <el-rate
                v-model="row.rating"
                disabled
                show-score
                text-color="#ff9900"
              />
            </template>
          </el-table-column>
          <el-table-column prop="usage_count" label="使用次数" width="100" />
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="previewTemplate(row)">
                预览
              </el-button>
              <el-button
                size="small"
                type="primary"
                @click="applyTemplate(row)"
              >
                使用
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 空状态 -->
        <el-empty
          v-if="!loading && templates.length === 0"
          description="暂无模板"
        />
      </div>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[12, 24, 48, 96]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="loadTemplates"
          @size-change="loadTemplates"
        />
      </div>
    </div>

    <!-- 模板预览对话框 -->
    <el-dialog
      v-model="previewDialogVisible"
      title="模板预览"
      width="800px"
      destroy-on-close
    >
      <template-preview
        v-if="selectedTemplate"
        :template="selectedTemplate"
        @apply="handleApplyFromPreview"
      />
    </el-dialog>

    <!-- 创建模板对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建模板"
      width="900px"
      destroy-on-close
    >
      <template-editor
        @success="handleCreateSuccess"
        @cancel="createDialogVisible = false"
      />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount, computed } from "vue";
import { ElMessage } from "element-plus";
import {
  Collection,
  Plus,
  Search,
  Grid,
  List,
  Document,
  Star,
  View,
} from "@element-plus/icons-vue";
import TemplatePreview from "./TemplatePreview.vue";
import TemplateEditor from "./TemplateEditor.vue";
import { templateApi } from "@/api/template";
import { handleApiError, showSuccess } from "@/utils/error-handler";

// 状态
const loading = ref(false);
const templates = ref([]);
const categories = ref([]);
const popularTags = ref(["营销", "教程", "新闻", "社交媒体", "产品发布"]);
const viewMode = ref("grid");
const selectedTemplate = ref(null);
const previewDialogVisible = ref(false);
const createDialogVisible = ref(false);

// 筛选条件
const filters = reactive({
  search: "",
  categoryId: null,
  tags: [],
  sortBy: "created_at",
  sortOrder: "DESC",
});

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 12,
  total: 0,
});

// 加载分类
const loadCategories = async () => {
  try {
    const response = await templateApi.getCategories();
    if (response.success) {
      categories.value = response.data;
    } else {
      throw new Error(response.message || "获取模板分类失败");
    }
  } catch (error) {
    handleApiError(error, "加载内容模板分类", loadCategories);
  }
};

// 加载模板列表
const loadTemplates = async () => {
  loading.value = true;
  try {
    const params = {
      category_id: filters.categoryId,
      tags: filters.tags.join(","),
      search: filters.search,
      sort_by: filters.sortBy,
      sort_order: filters.sortOrder,
      limit: pagination.pageSize,
      offset: (pagination.page - 1) * pagination.pageSize,
    };

    const response = await templateApi.getTemplates(params);
    if (response.success) {
      templates.value = response.data.templates;
      pagination.total = response.data.total;
    } else {
      throw new Error(response.message || "获取模板列表失败");
    }
  } catch (error) {
    handleApiError(error, "加载内容模板列表", loadTemplates);
  } finally {
    loading.value = false;
  }
};

// 搜索防抖
let searchTimer = null;
const handleSearch = () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    pagination.page = 1;
    loadTemplates();
  }, 500);
};

// 切换标签
const toggleTag = (tag) => {
  const index = filters.tags.indexOf(tag);
  if (index > -1) {
    filters.tags.splice(index, 1);
  } else {
    filters.tags.push(tag);
  }
  pagination.page = 1;
  loadTemplates();
};

// 预览模板
const previewTemplate = async (template) => {
  try {
    const response = await templateApi.getTemplateDetail(template.id);
    if (response) {
      selectedTemplate.value = response;
      previewDialogVisible.value = true;
    } else {
      throw new Error("模板详情数据为空");
    }
  } catch (error) {
    handleApiError(error, `预览模板"${template.name || template.title}"`, () =>
      previewTemplate(template),
    );
  }
};

// 应用模板
const applyTemplate = (template) => {
  previewTemplate(template);
};

// 从预览对话框应用模板
const handleApplyFromPreview = (template, variables) => {
  previewDialogVisible.value = false;
  // 触发事件，让父组件处理
  emit("apply", { template, variables });
};

// 显示创建对话框
const showCreateDialog = () => {
  createDialogVisible.value = true;
};

// 创建成功
const handleCreateSuccess = () => {
  createDialogVisible.value = false;
  showSuccess("内容模板创建成功");
  loadTemplates();
};

// 定义事件
const emit = defineEmits(["apply"]);

// Cleanup: Cancel pending requests and timers
let abortController = null;

// 初始化
onMounted(() => {
  loadCategories();
  loadTemplates();
});

onBeforeUnmount(() => {
  // Cancel any pending API requests
  if (abortController) {
    abortController.abort();
    abortController = null;
  }

  // Clear search timer
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }

  // Clear component references
  templates.value = [];
  categories.value = [];
  selectedTemplate.value = null;
});
</script>

<style scoped>
.template-library {
  background: var(--color-bg-light);
  min-height: 75vh;
  max-height: 75vh;
  overflow-y: auto;
}

.library-content {
  padding: 20px 24px;
}

.top-actions {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 16px;
}

.filter-section {
  margin-bottom: 16px;
  background: white;
  padding: 16px;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.tag-filter {
  margin-top: 12px;
}

.template-list {
  min-height: 300px;
}

.template-card {
  margin-bottom: 16px;
  cursor: pointer;
  transition: all 0.3s ease;
  border-radius: 8px;
  overflow: hidden;
}

.template-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.15);
}

.template-thumbnail {
  position: relative;
  width: 100%;
  height: 120px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.template-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.placeholder-thumbnail {
  color: rgba(255, 255, 255, 0.8);
}

.template-badge {
  position: absolute;
  top: 8px;
  right: 8px;
}

.template-info {
  padding: 12px 0;
}

.template-name {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 8px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.template-desc {
  font-size: 13px;
  color: var(--color-text-regular);
  margin: 0 0 12px 0;
  height: 40px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.template-meta {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  font-size: 14px;
  color: #4b5563;
  font-weight: 500;
}

.template-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.template-tags {
  margin-bottom: 12px;
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.template-actions {
  display: flex;
  gap: 8px;
}

.template-actions .el-button {
  flex: 1;
}

.pagination-wrapper {
  margin-top: 20px;
  padding: 16px;
  background: white;
  border-radius: 8px;
  display: flex;
  justify-content: center;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

/* 暗色主题 */
.dark .template-library {
  background: #0f172a;
}

.dark .library-content {
  background: #0f172a;
}

.dark .filter-section {
  background: #1e293b;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}

.dark .template-card {
  background: #1e293b;
  border: 1px solid #334155;
}

.dark .template-card:hover {
  border-color: #475569;
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.4);
}

.dark .template-name {
  color: #f1f5f9;
}

.dark .template-desc {
  color: #cbd5e1;
}

.dark .template-meta {
  color: #94a3b8;
}

.dark .pagination-wrapper {
  background: #1e293b;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}

/* 响应式 */
@media (max-width: 768px) {
  .library-content {
    padding: 16px;
  }

  .filter-section .el-col {
    margin-bottom: 12px;
  }

  .template-card {
    margin-bottom: 12px;
  }

  .template-thumbnail {
    height: 100px;
  }
}

/* 滚动条样式 */
.template-library::-webkit-scrollbar {
  width: 8px;
}

.template-library::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 4px;
}

.template-library::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 4px;
}

.template-library::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}

.dark .template-library::-webkit-scrollbar-track {
  background: #1e293b;
}

.dark .template-library::-webkit-scrollbar-thumb {
  background: #475569;
}

.dark .template-library::-webkit-scrollbar-thumb:hover {
  background: #64748b;
}
</style>
