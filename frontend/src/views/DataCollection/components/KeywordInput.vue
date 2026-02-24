<template>
  <div class="keyword-input-wrapper">
    <div
      class="keyword-tags-container"
      :class="{ 'is-focused': isFocused, 'has-tags': keywords.length > 0 }"
      @click="focusInput"
    >
      <!-- 已添加的关键词标签 -->
      <transition-group name="tag-fade" tag="div" class="tags-wrapper">
        <el-tag
          v-for="(keyword, index) in keywords"
          :key="keyword + index"
          closable
          :type="getTagType(keyword)"
          class="keyword-tag"
          :class="{ 'is-suggested': isSuggestedKeyword(keyword) }"
          @close="removeKeyword(index)"
        >
          <el-icon v-if="isSuggestedKeyword(keyword)" class="tag-icon"
            ><Star
          /></el-icon>
          {{ keyword }}
        </el-tag>
      </transition-group>

      <!-- 输入框 -->
      <el-input
        ref="inputRef"
        v-model="inputValue"
        :placeholder="keywords.length === 0 ? placeholder : '继续添加...'"
        class="keyword-input"
        size="small"
        @keydown.enter.prevent="addKeyword"
        @keydown.tab.prevent="addKeyword"
        @keydown.delete="handleBackspace"
        @keydown.down.prevent="navigateSuggestion(1)"
        @keydown.up.prevent="navigateSuggestion(-1)"
        @keydown.escape="closeSuggestions"
        @input="handleInput"
        @focus="handleFocus"
        @blur="handleBlur"
      />
    </div>

    <!-- 验证提示 -->
    <transition name="fade">
      <div
        v-if="validationMessage"
        class="validation-message"
        :class="validationStatus"
      >
        <el-icon>
          <component
            :is="validationStatus === 'success' ? SuccessFilled : WarningFilled"
          />
        </el-icon>
        <span>{{ validationMessage }}</span>
      </div>
    </transition>

    <!-- 关键词建议面板 -->
    <transition name="dropdown-fade">
      <div v-if="showSuggestions" class="suggestions-panel">
        <!-- 搜索匹配建议 -->
        <div
          v-if="inputValue && filteredSuggestions.length > 0"
          class="suggestions-section"
        >
          <div class="suggestions-header">
            <el-icon><Search /></el-icon>
            <span>匹配建议</span>
          </div>
          <div class="suggestions-list">
            <div
              v-for="(suggestion, index) in filteredSuggestions"
              :key="'filtered-' + index"
              class="suggestion-item"
              :class="{ 'is-active': activeSuggestionIndex === index }"
              @click="selectSuggestion(suggestion)"
              @mouseenter="activeSuggestionIndex = index"
            >
              <el-icon><Plus /></el-icon>
              <span
                class="suggestion-text"
                v-html="highlightMatch(suggestion)"
              ></span>
            </div>
          </div>
        </div>

        <!-- 常用关键词分类 -->
        <div
          v-if="!inputValue || filteredSuggestions.length === 0"
          class="suggestions-section"
        >
          <div class="suggestions-header">
            <el-icon><Promotion /></el-icon>
            <span>常用关键词</span>
            <el-tag size="small" type="info" class="category-count">
              {{ totalSuggestionsCount }} 个
            </el-tag>
          </div>

          <!-- 分类标签页 -->
          <div class="category-tabs">
            <div
              v-for="category in keywordCategories"
              :key="category.name"
              class="category-tab"
              :class="{ 'is-active': activeCategory === category.name }"
              @click="activeCategory = category.name"
            >
              <el-icon><component :is="category.icon" /></el-icon>
              <span>{{ category.label }}</span>
            </div>
          </div>

          <!-- 分类关键词列表 -->
          <div class="category-keywords">
            <div
              v-for="(keyword, index) in activeCategoryKeywords"
              :key="'category-' + index"
              class="keyword-chip"
              :class="{ 'is-selected': keywords.includes(keyword) }"
              @click="toggleKeyword(keyword)"
            >
              <el-icon v-if="keywords.includes(keyword)"><Check /></el-icon>
              <span>{{ keyword }}</span>
            </div>
          </div>
        </div>

        <!-- 快速操作 -->
        <div class="quick-actions">
          <el-button
            size="small"
            text
            type="primary"
            @click="addPopularKeywords"
          >
            <el-icon><TrendCharts /></el-icon>
            添加热门
          </el-button>
          <el-button
            v-if="keywords.length > 0"
            size="small"
            text
            type="danger"
            @click="clearAllKeywords"
          >
            <el-icon><Delete /></el-icon>
            清空全部
          </el-button>
        </div>
      </div>
    </transition>

    <!-- 帮助提示 -->
    <div class="keyword-hint">
      <el-icon><InfoFilled /></el-icon>
      <span
        >按 Enter 或 Tab 添加关键词，↑↓ 选择建议，最多
        {{ maxKeywords }} 个</span
      >
      <span v-if="keywords.length > 0" class="keyword-count">
        ({{ keywords.length }}/{{ maxKeywords }})
      </span>
    </div>
  </div>
</template>

<script setup>
/**
 * KeywordInput - 关键词标签输入组件
 *
 * 优化功能：
 * 1. 改进标签式输入交互 - 支持键盘导航、动画效果
 * 2. 增加常用关键词建议 - 分类展示、快速添加
 * 3. 支持批量操作 - 添加热门、清空全部
 *
 * @component
 * @example
 * <KeywordInput
 *   v-model="keywords"
 *   :suggestions="['热门', '科技', '娱乐']"
 *   :max-keywords="10"
 *   placeholder="输入关键词"
 * />
 */

import { ref, computed, watch, nextTick } from "vue";
import { ElMessage } from "element-plus";
import {
  SuccessFilled,
  WarningFilled,
  InfoFilled,
  Promotion,
  Plus,
  Search,
  Star,
  Check,
  Delete,
  TrendCharts,
  Goods,
  Film,
  Trophy,
  Money,
  Reading,
  FirstAidKit,
  Location,
  Food,
  ShoppingBag,
  Van,
  House,
  Picture,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 关键词数组 */
  modelValue: {
    type: Array,
    default: () => [],
  },
  /** 占位符文本 */
  placeholder: {
    type: String,
    default: "输入关键词，按 Enter 添加",
  },
  /** 最大关键词数量 */
  maxKeywords: {
    type: Number,
    default: 10,
  },
  /** 最小关键词长度 */
  minLength: {
    type: Number,
    default: 1,
  },
  /** 最大关键词长度 */
  maxLength: {
    type: Number,
    default: 20,
  },
  /** 关键词建议列表（外部传入，会与内置建议合并） */
  suggestions: {
    type: Array,
    default: () => [],
  },
  /** 是否允许重复 */
  allowDuplicates: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新关键词数组 */
  "update:modelValue": (value) => Array.isArray(value),
  /** 关键词变化 */
  change: (value) => Array.isArray(value),
  /** 添加关键词 */
  add: (keyword) => typeof keyword === "string",
  /** 移除关键词 */
  remove: (keyword) => typeof keyword === "string",
});

// 组件状态
const inputRef = ref();
const inputValue = ref("");
const showSuggestions = ref(false);
const validationMessage = ref("");
const validationStatus = ref("");
const isFocused = ref(false);
const activeSuggestionIndex = ref(-1);
const activeCategory = ref("hot");

// 关键词分类配置
const keywordCategories = [
  {
    name: "hot",
    label: "热门",
    icon: TrendCharts,
    keywords: ["热门", "热搜", "爆款", "火爆", "刷屏", "出圈"],
  },
  {
    name: "tech",
    label: "科技",
    icon: Goods,
    keywords: [
      "科技",
      "AI",
      "人工智能",
      "数码",
      "互联网",
      "5G",
      "芯片",
      "新能源",
    ],
  },
  {
    name: "entertainment",
    label: "娱乐",
    icon: Film,
    keywords: ["娱乐", "明星", "综艺", "电影", "电视剧", "音乐", "演唱会"],
  },
  {
    name: "sports",
    label: "体育",
    icon: Trophy,
    keywords: ["体育", "足球", "篮球", "NBA", "世界杯", "奥运会", "健身"],
  },
  {
    name: "finance",
    label: "财经",
    icon: Money,
    keywords: ["财经", "股票", "基金", "理财", "房价", "经济", "投资"],
  },
  {
    name: "education",
    label: "教育",
    icon: Reading,
    keywords: ["教育", "高考", "考研", "留学", "职场", "培训", "学习"],
  },
  {
    name: "health",
    label: "健康",
    icon: FirstAidKit,
    keywords: ["健康", "养生", "医疗", "疫情", "心理", "减肥", "睡眠"],
  },
  {
    name: "lifestyle",
    label: "生活",
    icon: Food,
    keywords: ["美食", "旅游", "时尚", "穿搭", "家居", "宠物", "摄影"],
  },
];

// 关键词列表
const keywords = computed({
  get: () => props.modelValue,
  set: (value) => {
    emit("update:modelValue", value);
    emit("change", value);
  },
});

// 所有建议关键词（合并外部传入和内置分类）
const allSuggestions = computed(() => {
  const categoryKeywords = keywordCategories.flatMap((c) => c.keywords);
  const merged = [...new Set([...props.suggestions, ...categoryKeywords])];
  return merged;
});

// 总建议数量
const totalSuggestionsCount = computed(() => allSuggestions.value.length);

// 当前分类的关键词
const activeCategoryKeywords = computed(() => {
  const category = keywordCategories.find(
    (c) => c.name === activeCategory.value,
  );
  return category ? category.keywords : [];
});

// 过滤后的建议列表（基于输入匹配）
const filteredSuggestions = computed(() => {
  if (!inputValue.value) return [];

  const input = inputValue.value.toLowerCase();
  return allSuggestions.value
    .filter(
      (s) => s.toLowerCase().includes(input) && !keywords.value.includes(s),
    )
    .slice(0, 8);
});

/**
 * 判断是否为建议的关键词
 */
const isSuggestedKeyword = (keyword) => {
  return allSuggestions.value.includes(keyword);
};

/**
 * 获取标签类型
 * @param {string} keyword - 关键词
 * @returns {string} 标签类型
 */
const getTagType = (keyword) => {
  if (isSuggestedKeyword(keyword)) return "success";
  if (keyword.length > 10) return "warning";
  return "";
};

/**
 * 高亮匹配文本
 */
const highlightMatch = (text) => {
  if (!inputValue.value) return text;
  const regex = new RegExp(`(${inputValue.value})`, "gi");
  return text.replace(regex, '<span class="highlight">$1</span>');
};

/**
 * 验证关键词
 * @param {string} keyword - 关键词
 * @returns {Object} 验证结果
 */
const validateKeyword = (keyword) => {
  const trimmed = keyword.trim();

  // 空值检查
  if (!trimmed) {
    return { valid: false, message: "" };
  }

  // 长度检查
  if (trimmed.length < props.minLength) {
    return {
      valid: false,
      message: `关键词长度不能少于 ${props.minLength} 个字符`,
    };
  }

  if (trimmed.length > props.maxLength) {
    return {
      valid: false,
      message: `关键词长度不能超过 ${props.maxLength} 个字符`,
    };
  }

  // 重复检查
  if (!props.allowDuplicates && keywords.value.includes(trimmed)) {
    return { valid: false, message: "关键词已存在" };
  }

  // 数量检查
  if (keywords.value.length >= props.maxKeywords) {
    return {
      valid: false,
      message: `最多只能添加 ${props.maxKeywords} 个关键词`,
    };
  }

  // 特殊字符检查
  const invalidChars = /[<>{}[\]\\\/]/;
  if (invalidChars.test(trimmed)) {
    return { valid: false, message: "关键词包含非法字符" };
  }

  return { valid: true, message: "关键词有效" };
};

/**
 * 添加关键词
 */
const addKeyword = () => {
  // 如果有选中的建议，使用建议
  if (
    activeSuggestionIndex.value >= 0 &&
    filteredSuggestions.value.length > 0
  ) {
    selectSuggestion(filteredSuggestions.value[activeSuggestionIndex.value]);
    return;
  }

  const keyword = inputValue.value.trim();

  if (!keyword) {
    validationMessage.value = "";
    validationStatus.value = "";
    return;
  }

  const validation = validateKeyword(keyword);

  if (validation.valid) {
    keywords.value = [...keywords.value, keyword];
    inputValue.value = "";
    validationMessage.value = "";
    validationStatus.value = "";
    activeSuggestionIndex.value = -1;
    emit("add", keyword);
  } else {
    validationMessage.value = validation.message;
    validationStatus.value = "error";

    // 3秒后清除错误提示
    setTimeout(() => {
      if (validationStatus.value === "error") {
        validationMessage.value = "";
        validationStatus.value = "";
      }
    }, 3000);
  }
};

/**
 * 移除关键词
 * @param {number} index - 索引
 */
const removeKeyword = (index) => {
  const removed = keywords.value[index];
  keywords.value = keywords.value.filter((_, i) => i !== index);
  emit("remove", removed);

  // 聚焦输入框
  nextTick(() => {
    inputRef.value?.focus();
  });
};

/**
 * 切换关键词（用于分类建议点击）
 */
const toggleKeyword = (keyword) => {
  if (keywords.value.includes(keyword)) {
    const index = keywords.value.indexOf(keyword);
    removeKeyword(index);
  } else {
    const validation = validateKeyword(keyword);
    if (validation.valid) {
      keywords.value = [...keywords.value, keyword];
      emit("add", keyword);
    } else {
      ElMessage.warning(validation.message);
    }
  }
};

/**
 * 处理退格键
 */
const handleBackspace = () => {
  if (inputValue.value === "" && keywords.value.length > 0) {
    removeKeyword(keywords.value.length - 1);
  }
};

/**
 * 处理输入
 */
const handleInput = () => {
  showSuggestions.value = true;
  activeSuggestionIndex.value = -1;

  // 清除之前的验证消息
  if (validationStatus.value === "error") {
    validationMessage.value = "";
    validationStatus.value = "";
  }
};

/**
 * 处理聚焦
 */
const handleFocus = () => {
  isFocused.value = true;
  showSuggestions.value = true;
};

/**
 * 处理失焦
 */
const handleBlur = () => {
  isFocused.value = false;
  // 延迟关闭建议面板，以便点击建议项
  setTimeout(() => {
    if (!isFocused.value) {
      showSuggestions.value = false;
      // 如果有输入内容，尝试添加
      if (inputValue.value.trim()) {
        addKeyword();
      }
    }
  }, 200);
};

/**
 * 导航建议列表
 */
const navigateSuggestion = (direction) => {
  if (filteredSuggestions.value.length === 0) return;

  const maxIndex = filteredSuggestions.value.length - 1;
  let newIndex = activeSuggestionIndex.value + direction;

  if (newIndex < 0) newIndex = maxIndex;
  if (newIndex > maxIndex) newIndex = 0;

  activeSuggestionIndex.value = newIndex;
};

/**
 * 关闭建议面板
 */
const closeSuggestions = () => {
  showSuggestions.value = false;
  activeSuggestionIndex.value = -1;
};

/**
 * 选择建议
 * @param {string} suggestion - 建议的关键词
 */
const selectSuggestion = (suggestion) => {
  const validation = validateKeyword(suggestion);

  if (validation.valid) {
    keywords.value = [...keywords.value, suggestion];
    inputValue.value = "";
    activeSuggestionIndex.value = -1;
    emit("add", suggestion);

    // 保持焦点
    nextTick(() => {
      inputRef.value?.focus();
    });
  } else {
    ElMessage.warning(validation.message);
  }
};

/**
 * 添加热门关键词
 */
const addPopularKeywords = () => {
  const hotKeywords =
    keywordCategories.find((c) => c.name === "hot")?.keywords || [];
  const available = hotKeywords.filter((k) => !keywords.value.includes(k));
  const toAdd = available.slice(0, props.maxKeywords - keywords.value.length);

  if (toAdd.length === 0) {
    ElMessage.info("热门关键词已全部添加或已达上限");
    return;
  }

  keywords.value = [...keywords.value, ...toAdd];
  toAdd.forEach((k) => emit("add", k));
  ElMessage.success(`已添加 ${toAdd.length} 个热门关键词`);
};

/**
 * 清空所有关键词
 */
const clearAllKeywords = () => {
  const removed = [...keywords.value];
  keywords.value = [];
  removed.forEach((k) => emit("remove", k));
  ElMessage.success("已清空所有关键词");

  nextTick(() => {
    inputRef.value?.focus();
  });
};

/**
 * 聚焦输入框
 */
const focus = () => {
  inputRef.value?.focus();
};

/**
 * 点击容器聚焦输入框
 */
const focusInput = () => {
  inputRef.value?.focus();
};

// 暴露方法给父组件
defineExpose({
  focus,
  addKeyword,
});
</script>

<style scoped>
.keyword-input-wrapper {
  position: relative;
}

.keyword-tags-container {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  min-height: 42px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-fill-color-blank);
  transition: all 0.3s ease;
  cursor: text;
}

.keyword-tags-container:hover {
  border-color: var(--el-color-primary-light-3);
}

.keyword-tags-container.is-focused {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.15);
}

.keyword-tags-container.has-tags {
  padding: 6px 10px;
}

.tags-wrapper {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.keyword-tag {
  font-size: 13px;
  padding: 0 10px;
  height: 28px;
  line-height: 28px;
  border-radius: 6px;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  gap: 4px;
}

.keyword-tag:hover {
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.keyword-tag.is-suggested {
  background: linear-gradient(
    135deg,
    var(--el-color-success-light-7),
    var(--el-color-success-light-5)
  );
  border-color: var(--el-color-success-light-3);
}

.keyword-tag .tag-icon {
  font-size: 12px;
}

/* 标签动画 */
.tag-fade-enter-active,
.tag-fade-leave-active {
  transition: all 0.3s ease;
}

.tag-fade-enter-from {
  opacity: 0;
  transform: scale(0.8);
}

.tag-fade-leave-to {
  opacity: 0;
  transform: scale(0.8) translateX(-10px);
}

.keyword-input {
  flex: 1;
  min-width: 120px;
}

.keyword-input :deep(.el-input__wrapper) {
  box-shadow: none !important;
  padding: 0;
  background: transparent;
}

.keyword-input :deep(.el-input__inner) {
  padding: 0;
  height: 28px;
  line-height: 28px;
}

/* 验证消息 */
.validation-message {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  font-size: 12px;
  transition: all 0.3s ease;
}

.validation-message.success {
  color: var(--el-color-success);
}

.validation-message.error {
  color: var(--el-color-danger);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 建议面板 */
.suggestions-panel {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  background: var(--el-bg-color-overlay);
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.12);
  z-index: 1000;
  max-height: 320px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.dropdown-fade-enter-active,
.dropdown-fade-leave-active {
  transition: all 0.3s ease;
}

.dropdown-fade-enter-from,
.dropdown-fade-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

.suggestions-section {
  flex: 1;
  overflow-y: auto;
}

.suggestions-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-light);
}

.suggestions-header .category-count {
  margin-left: auto;
}

.suggestions-list {
  padding: 6px;
}

.suggestion-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--el-text-color-primary);
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.2s ease;
}

.suggestion-item:hover,
.suggestion-item.is-active {
  background: var(--el-fill-color-light);
  color: var(--el-color-primary);
}

.suggestion-item.is-active {
  background: var(--el-color-primary-light-9);
}

.suggestion-item .el-icon {
  font-size: 14px;
  color: var(--el-color-primary);
}

.suggestion-text :deep(.highlight) {
  color: var(--el-color-primary);
  font-weight: 600;
}

/* 分类标签页 */
.category-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-lighter);
}

.category-tab {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color);
  border-radius: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.category-tab:hover {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.category-tab.is-active {
  color: #fff;
  background: var(--el-color-primary);
}

.category-tab .el-icon {
  font-size: 12px;
}

/* 分类关键词 */
.category-keywords {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 12px 14px;
  max-height: 140px;
  overflow-y: auto;
}

.keyword-chip {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 5px 12px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  background: var(--el-fill-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.keyword-chip:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary-light-5);
  background: var(--el-color-primary-light-9);
}

.keyword-chip.is-selected {
  color: #fff;
  background: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.keyword-chip .el-icon {
  font-size: 12px;
}

/* 快速操作 */
.quick-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 8px 14px;
  border-top: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-lighter);
}

/* 帮助提示 */
.keyword-hint {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.keyword-hint .el-icon {
  font-size: 12px;
}

.keyword-hint .keyword-count {
  margin-left: 4px;
  color: var(--el-color-primary);
  font-weight: 500;
}

/* 深色主题适配 */
.dark .keyword-tags-container {
  background: var(--el-fill-color-darker);
  border-color: var(--el-border-color-darker);
}

.dark .keyword-tags-container:hover,
.dark .keyword-tags-container.is-focused {
  border-color: var(--el-color-primary);
}

.dark .suggestions-panel {
  background: var(--el-bg-color-overlay);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4);
}

.dark .suggestions-header {
  background: rgba(255, 255, 255, 0.03);
}

.dark .category-tabs {
  background: rgba(255, 255, 255, 0.02);
}

.dark .category-tab {
  background: rgba(255, 255, 255, 0.05);
}

.dark .suggestion-item:hover,
.dark .suggestion-item.is-active {
  background: rgba(102, 126, 234, 0.15);
}

.dark .keyword-chip {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.1);
}

.dark .keyword-chip:hover {
  background: rgba(102, 126, 234, 0.15);
}

.dark .quick-actions {
  background: rgba(255, 255, 255, 0.02);
}
</style>
