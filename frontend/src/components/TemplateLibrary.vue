<template>
  <div :class="['template-library', `mode-${mode}`]">
    <div class="library-content">
      <!-- 顶部操作栏 - 仅在 dialog 和 embedded 模式显示 -->
      <div v-if="mode !== 'sidebar'" class="top-actions">
        <el-button type="primary" size="default" @click="showCreateDialog">
          <el-icon><Plus /></el-icon>
          创建模板
        </el-button>
      </div>

      <!-- 搜索和筛选 -->
      <div class="filter-section">
        <el-row :gutter="16">
          <el-col :span="mode === 'sidebar' ? 24 : 8">
            <el-input
              v-model="filters.search"
              placeholder="搜索模板名称或描述"
              clearable
              :size="mode === 'sidebar' ? 'small' : 'default'"
              @input="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </el-col>
          <el-col v-if="mode !== 'sidebar'" :span="6">
            <el-select
              v-model="filters.categoryId"
              placeholder="选择分类"
              clearable
              @change="handleCategoryChange"
            >
              <el-option
                v-for="category in allCategories"
                :key="category.id"
                :label="category.name"
                :value="category.id"
              />
            </el-select>
          </el-col>
          <el-col v-if="mode !== 'sidebar'" :span="6">
            <el-select
              v-model="filters.sortBy"
              placeholder="排序方式"
              @change="handleFilterChange"
            >
              <el-option label="最新创建" value="created_at" />
              <el-option label="使用最多" value="usage_count" />
              <el-option label="评分最高" value="rating" />
            </el-select>
          </el-col>
          <el-col v-if="mode !== 'sidebar'" :span="4">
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

        <!-- 分类标签筛选 - sidebar 模式 -->
        <div v-if="mode === 'sidebar'" class="category-tabs">
          <el-tag
            v-for="category in allCategories"
            :key="category.id"
            :type="filters.categoryId === category.id ? 'primary' : 'info'"
            :effect="filters.categoryId === category.id ? 'dark' : 'plain'"
            class="category-tag"
            @click="handleCategoryClick(category.id)"
          >
            {{ category.name }}
          </el-tag>
        </div>

        <!-- 标签筛选 - 非 sidebar 模式 -->
        <div
          v-if="mode !== 'sidebar' && popularTags.length > 0"
          class="tag-filter"
        >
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
        <el-row
          v-if="viewMode === 'grid' || mode === 'sidebar'"
          :gutter="mode === 'sidebar' ? 12 : 16"
        >
          <el-col
            v-for="template in displayedTemplates"
            :key="template.id"
            :xs="24"
            :sm="mode === 'sidebar' ? 24 : 12"
            :md="mode === 'sidebar' ? 24 : 8"
            :lg="mode === 'sidebar' ? 24 : 6"
          >
            <el-card
              :class="['template-card', { compact: mode === 'sidebar' }]"
              shadow="hover"
              @click="handleCardClick(template)"
            >
              <!-- 缩略图 - 非 sidebar 模式 -->
              <div v-if="mode !== 'sidebar'" class="template-thumbnail">
                <img
                  v-if="template.thumbnail"
                  :src="template.thumbnail"
                  :alt="template.name"
                />
                <div
                  v-else
                  class="placeholder-thumbnail"
                  :class="getTemplateGradient(template)"
                >
                  <el-icon size="48"><Document /></el-icon>
                </div>
                <!-- 系统模板标签 -->
                <div
                  v-if="template.type === 'system'"
                  class="template-badge system-badge"
                >
                  <el-tag type="success" size="small" effect="dark"
                    >系统</el-tag
                  >
                </div>
                <div v-else-if="template.is_featured" class="template-badge">
                  <el-tag type="warning" size="small">推荐</el-tag>
                </div>
              </div>

              <div class="template-info">
                <div class="template-header">
                  <h4 class="template-name">{{ template.name }}</h4>
                  <!-- sidebar 模式的系统标签 -->
                  <el-tag
                    v-if="mode === 'sidebar' && template.type === 'system'"
                    type="success"
                    size="small"
                    effect="plain"
                  >
                    系统
                  </el-tag>
                </div>
                <p class="template-desc">{{ template.description }}</p>
                <div class="template-meta">
                  <span v-if="template.rating">
                    <el-icon><Star /></el-icon>
                    {{ (template.rating || 0).toFixed(1) }}
                  </span>
                  <span>
                    <el-icon><View /></el-icon>
                    {{ template.usageCount || template.usage_count || 0 }}
                  </span>
                  <span v-if="template.category" class="category-label">
                    {{ template.category }}
                  </span>
                </div>
                <div v-if="mode !== 'sidebar'" class="template-tags">
                  <el-tag
                    v-for="tag in (template.tags || []).slice(0, 3)"
                    :key="tag"
                    size="small"
                    type="info"
                  >
                    {{ tag }}
                  </el-tag>
                </div>
                <div class="template-actions">
                  <el-button
                    v-if="mode !== 'sidebar'"
                    size="small"
                    @click.stop="previewTemplate(template)"
                  >
                    预览
                  </el-button>
                  <el-button
                    size="small"
                    type="primary"
                    @click.stop="handleApplyTemplate(template)"
                  >
                    {{ mode === "sidebar" ? "使用" : "使用模板" }}
                  </el-button>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>

        <!-- 列表视图 - 仅非 sidebar 模式 -->
        <el-table
          v-if="viewMode === 'list' && mode !== 'sidebar'"
          :data="displayedTemplates"
          stripe
        >
          <el-table-column label="类型" width="80">
            <template #default="{ row }">
              <el-tag v-if="row.type === 'system'" type="success" size="small">
                系统
              </el-tag>
              <el-tag v-else type="info" size="small">用户</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="模板名称" min-width="200" />
          <el-table-column prop="category" label="分类" width="120" />
          <el-table-column label="标签" width="200">
            <template #default="{ row }">
              <el-tag
                v-for="tag in (row.tags || []).slice(0, 2)"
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
              <span class="rating-display">
                <el-icon><Star /></el-icon>
                {{ (row.rating || 0).toFixed(1) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="使用次数" width="100">
            <template #default="{ row }">
              {{ row.usageCount || row.usage_count || 0 }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="previewTemplate(row)">
                预览
              </el-button>
              <el-button
                size="small"
                type="primary"
                @click="handleApplyTemplate(row)"
              >
                使用
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 优化的空状态 -->
        <div
          v-if="!loading && displayedTemplates.length === 0"
          class="empty-state"
        >
          <div class="empty-icon">
            <el-icon size="64"><Document /></el-icon>
          </div>
          <h3 class="empty-title">
            {{ filters.search ? "未找到匹配的模板" : "暂无模板" }}
          </h3>
          <p class="empty-desc">
            {{
              filters.search
                ? "尝试使用其他关键词搜索，或浏览系统推荐模板"
                : "创建您的第一个模板，或使用系统预设模板快速开始"
            }}
          </p>
          <div class="empty-actions">
            <el-button v-if="filters.search" @click="clearSearch">
              清除搜索
            </el-button>
            <el-button type="primary" @click="showCreateDialog">
              <el-icon><Plus /></el-icon>
              创建模板
            </el-button>
          </div>

          <!-- 推荐系统模板 -->
          <div
            v-if="recommendedTemplates.length > 0"
            class="recommended-section"
          >
            <h4 class="recommended-title">推荐系统模板</h4>
            <div class="recommended-list">
              <div
                v-for="template in recommendedTemplates"
                :key="template.id"
                class="recommended-item"
                @click="handleApplyTemplate(template)"
              >
                <div
                  class="recommended-icon"
                  :class="getTemplateGradient(template)"
                >
                  <el-icon><Document /></el-icon>
                </div>
                <div class="recommended-info">
                  <span class="recommended-name">{{ template.name }}</span>
                  <span class="recommended-category">{{
                    template.category
                  }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 - 仅非 sidebar 模式 -->
      <div
        v-if="mode !== 'sidebar' && displayedTemplates.length > 0"
        class="pagination-wrapper"
      >
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[12, 24, 48, 96]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="handleFilterChange"
          @size-change="handleFilterChange"
        />
      </div>

      <!-- sidebar 模式的更多按钮 -->
      <div v-if="mode === 'sidebar' && hasMoreTemplates" class="more-templates">
        <el-button text type="primary" @click="$emit('open-full-library')">
          查看全部模板
          <el-icon><ArrowRight /></el-icon>
        </el-button>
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
/**
 * TemplateLibrary - 增强版模板库组件
 *
 * 支持三种显示模式：
 * - dialog: 弹窗模式，完整功能
 * - sidebar: 侧边栏模式，紧凑布局
 * - embedded: 内嵌模式，完整功能
 *
 * @component
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("TemplateLibrary");
import {
  ref,
  reactive,
  onMounted,
  onBeforeUnmount,
  computed,
  watch,
} from "vue";
import { ElMessage } from "element-plus";
import {
  Plus,
  Search,
  Grid,
  List,
  Document,
  Star,
  View,
  ArrowRight,
} from "@element-plus/icons-vue";
import TemplatePreview from "./TemplatePreview.vue";
import TemplateEditor from "./TemplateEditor.vue";
import { templateApi } from "@/api/template";
import { handleApiError, showSuccess } from "@/utils/error-handler";
import {
  SYSTEM_TEMPLATES,
  TEMPLATE_CATEGORIES,
  getPopularSystemTemplates,
} from "@/config/systemTemplates";
import {
  filterTemplatesByCategory,
  searchTemplates,
  mergeTemplates,
  sortTemplatesByUsage,
  sortTemplatesByRating,
} from "@/utils/templateUtils";
import { useTemplatePreferences } from "@/composables/useTemplatePreferences";

// Props
const props = defineProps({
  /** 显示模式: dialog | sidebar | embedded */
  mode: {
    type: String,
    default: "dialog",
    validator: (value) => ["dialog", "sidebar", "embedded"].includes(value),
  },
  /** 是否显示系统模板 */
  showSystemTemplates: {
    type: Boolean,
    default: true,
  },
  /** 预选分类 */
  selectedCategory: {
    type: String,
    default: null,
  },
  /** 最大显示数量（sidebar 模式） */
  maxItems: {
    type: Number,
    default: 6,
  },
});

// Emits
const emit = defineEmits(["apply", "close", "open-full-library"]);

// 偏好管理
const { addToRecent, setLastCategory, getLastCategory } =
  useTemplatePreferences();

// 状态
const loading = ref(false);
const userTemplates = ref([]);
const viewMode = ref("grid");
const selectedTemplate = ref(null);
const previewDialogVisible = ref(false);
const createDialogVisible = ref(false);

// 筛选条件
const filters = reactive({
  search: "",
  categoryId: props.selectedCategory || getLastCategory() || "all",
  tags: [],
  sortBy: "usage_count",
  sortOrder: "DESC",
});

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 12,
  total: 0,
});

// 热门标签
const popularTags = ref(["营销", "教程", "新闻", "社交媒体", "产品发布"]);

// 计算属性：所有分类
const allCategories = computed(() => {
  return TEMPLATE_CATEGORIES;
});

// 计算属性：合并后的模板列表
const allTemplates = computed(() => {
  if (props.showSystemTemplates) {
    return mergeTemplates(userTemplates.value);
  }
  return userTemplates.value;
});

// 计算属性：筛选和排序后的模板
const filteredTemplates = computed(() => {
  let result = allTemplates.value;

  // 分类筛选
  if (filters.categoryId && filters.categoryId !== "all") {
    result = filterTemplatesByCategory(result, filters.categoryId);
  }

  // 搜索筛选
  if (filters.search) {
    result = searchTemplates(result, filters.search);
  }

  // 标签筛选
  if (filters.tags.length > 0) {
    result = result.filter(
      (t) => t.tags && filters.tags.some((tag) => t.tags.includes(tag)),
    );
  }

  // 排序
  if (filters.sortBy === "usage_count") {
    result = sortTemplatesByUsage(result, "desc");
  } else if (filters.sortBy === "rating") {
    result = sortTemplatesByRating(result, "desc");
  }

  return result;
});

// 计算属性：显示的模板（考虑分页和 maxItems）
const displayedTemplates = computed(() => {
  if (props.mode === "sidebar") {
    return filteredTemplates.value.slice(0, props.maxItems);
  }

  const start = (pagination.page - 1) * pagination.pageSize;
  const end = start + pagination.pageSize;
  return filteredTemplates.value.slice(start, end);
});

// 计算属性：是否有更多模板
const hasMoreTemplates = computed(() => {
  return filteredTemplates.value.length > props.maxItems;
});

// 计算属性：推荐模板
const recommendedTemplates = computed(() => {
  return getPopularSystemTemplates(3);
});

// 更新分页总数
watch(
  filteredTemplates,
  (newVal) => {
    pagination.total = newVal.length;
  },
  { immediate: true },
);

// 加载用户模板
const loadUserTemplates = async () => {
  loading.value = true;
  try {
    const params = {
      limit: 100,
      offset: 0,
    };

    const response = await templateApi.getTemplates(params);
    if (response && response.success) {
      userTemplates.value = (response.data?.templates || []).map((t) => ({
        ...t,
        type: "user",
        usageCount: t.usage_count || 0,
      }));
    }
  } catch (error) {
    // API 失败时使用空列表，系统模板仍然可用
    log.warn("加载用户模板失败，使用系统模板:", error);
    userTemplates.value = [];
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
  }, 300);
};

// 清除搜索
const clearSearch = () => {
  filters.search = "";
  filters.categoryId = "all";
  filters.tags = [];
  pagination.page = 1;
};

// 分类变更
const handleCategoryChange = () => {
  pagination.page = 1;
  setLastCategory(filters.categoryId);
};

// 分类点击（sidebar 模式）
const handleCategoryClick = (categoryId) => {
  filters.categoryId = filters.categoryId === categoryId ? "all" : categoryId;
  setLastCategory(filters.categoryId);
};

// 筛选变更
const handleFilterChange = () => {
  pagination.page = 1;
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
};

// 卡片点击
const handleCardClick = (template) => {
  if (props.mode === "sidebar") {
    handleApplyTemplate(template);
  }
};

// 预览模板
const previewTemplate = async (template) => {
  // 系统模板直接使用本地数据
  if (template.type === "system") {
    selectedTemplate.value = template;
    previewDialogVisible.value = true;
    return;
  }

  try {
    const response = await templateApi.getTemplateDetail(template.id);
    if (response) {
      selectedTemplate.value = { ...response, type: "user" };
      previewDialogVisible.value = true;
    }
  } catch (error) {
    handleApiError(error, `预览模板"${template.name}"`);
  }
};

// 应用模板
const handleApplyTemplate = (template) => {
  // 记录使用历史
  addToRecent(template.id);

  // 触发事件
  emit("apply", { template, variables: {} });

  ElMessage.success(`已应用模板：${template.name}`);
};

// 从预览对话框应用模板
const handleApplyFromPreview = (template, variables) => {
  previewDialogVisible.value = false;
  addToRecent(template.id);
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
  loadUserTemplates();
};

// 获取模板渐变色
const getTemplateGradient = (template) => {
  const gradients = {
    文章: "gradient-blue",
    社交媒体: "gradient-pink",
    营销: "gradient-orange",
    视频: "gradient-purple",
    新闻: "gradient-green",
    博客: "gradient-cyan",
  };
  return gradients[template.category] || "gradient-default";
};

// 初始化
onMounted(() => {
  loadUserTemplates();
});

onBeforeUnmount(() => {
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
  userTemplates.value = [];
  selectedTemplate.value = null;
});
</script>
