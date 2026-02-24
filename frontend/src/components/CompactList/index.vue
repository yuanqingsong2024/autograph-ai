<template>
  <div class="compact-list">
    <!-- 列表头部 -->
    <div v-if="showHeader" class="compact-list-header">
      <div class="header-left">
        <slot name="header-title">
          <span class="header-title">{{ title }}</span>
        </slot>
        <el-tag
          v-if="showTotal && totalCount > 0"
          type="info"
          size="small"
          class="total-tag"
        >
          共 {{ totalCount }} 条记录
        </el-tag>
      </div>
      <div class="header-right">
        <slot name="header-actions"></slot>
      </div>
    </div>

    <!-- 列表内容 -->
    <div class="compact-list-content">
      <!-- 空状态 -->
      <div v-if="displayData.length === 0" class="empty-state">
        <slot name="empty">
          <el-empty :description="emptyText" :image-size="80" />
        </slot>
      </div>

      <!-- 列表项 -->
      <div v-else class="list-items">
        <slot :data="displayData" :has-more="hasMore">
          <div
            v-for="(item, index) in displayData"
            :key="getItemKey(item, index)"
            class="list-item"
            @click="handleItemClick(item)"
          >
            <slot name="item" :item="item" :index="index">
              <div class="default-item">
                <span class="item-title">{{ getItemTitle(item) }}</span>
                <span class="item-time">{{ getItemTime(item) }}</span>
              </div>
            </slot>
          </div>
        </slot>
      </div>
    </div>

    <!-- 查看更多 -->
    <div v-if="hasMore && showViewMore" class="compact-list-footer">
      <slot name="footer">
        <el-button
          v-if="viewAllLink"
          type="primary"
          text
          class="view-more-btn"
          @click="handleViewAll"
        >
          {{ viewAllText }}
          <el-icon class="view-more-icon"><ArrowRight /></el-icon>
        </el-button>
        <el-button
          v-else
          type="primary"
          text
          class="view-more-btn"
          @click="handleViewMore"
        >
          {{ viewMoreText }}
          <el-icon class="view-more-icon"><ArrowDown /></el-icon>
        </el-button>
      </slot>
    </div>
  </div>
</template>

<script setup>
/**
 * CompactList - 紧凑列表组件
 *
 * 默认显示5条记录，支持"查看更多"功能
 *
 * @component
 * @example
 * <CompactList
 *   :data="historyData"
 *   :total-count="total"
 *   :default-limit="5"
 *   view-all-link="/data-collection"
 *   @view-all="handleViewAll"
 *   @item-click="handleItemClick"
 * >
 *   <template #item="{ item }">
 *     <div>{{ item.title }}</div>
 *   </template>
 * </CompactList>
 */
import { computed } from "vue";
import { useRouter } from "vue-router";
import { ArrowRight, ArrowDown } from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 数据列表 */
  data: {
    type: Array,
    default: () => [],
  },
  /** 默认显示条数 */
  defaultLimit: {
    type: Number,
    default: 5,
  },
  /** 是否显示总数量 */
  showTotal: {
    type: Boolean,
    default: true,
  },
  /** 总记录数（用于显示"共X条记录"） */
  totalCount: {
    type: Number,
    default: 0,
  },
  /** 查看全部的跳转链接 */
  viewAllLink: {
    type: String,
    default: "",
  },
  /** 查看全部的文本 */
  viewAllText: {
    type: String,
    default: "查看全部",
  },
  /** 查看更多的文本 */
  viewMoreText: {
    type: String,
    default: "查看更多",
  },
  /** 是否显示头部 */
  showHeader: {
    type: Boolean,
    default: false,
  },
  /** 列表标题 */
  title: {
    type: String,
    default: "",
  },
  /** 空状态文本 */
  emptyText: {
    type: String,
    default: "暂无数据",
  },
  /** 是否显示查看更多按钮 */
  showViewMore: {
    type: Boolean,
    default: true,
  },
  /** 数据项的唯一键字段 */
  itemKey: {
    type: String,
    default: "id",
  },
  /** 数据项的标题字段 */
  itemTitleField: {
    type: String,
    default: "title",
  },
  /** 数据项的时间字段 */
  itemTimeField: {
    type: String,
    default: "created_at",
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 点击查看全部 */
  "view-all": () => true,
  /** 点击查看更多 */
  "view-more": () => true,
  /** 点击列表项 */
  "item-click": (item) => true,
});

const router = useRouter();

/**
 * 计算显示的数据（截取前N条）
 */
const displayData = computed(() => {
  return props.data.slice(0, props.defaultLimit);
});

/**
 * 是否有更多数据
 */
const hasMore = computed(() => {
  // 优先使用 totalCount，如果没有则使用 data.length
  const total = props.totalCount > 0 ? props.totalCount : props.data.length;
  return total > props.defaultLimit;
});

/**
 * 获取列表项的唯一键
 */
const getItemKey = (item, index) => {
  return item[props.itemKey] || index;
};

/**
 * 获取列表项标题
 */
const getItemTitle = (item) => {
  return item[props.itemTitleField] || "";
};

/**
 * 获取列表项时间
 */
const getItemTime = (item) => {
  return item[props.itemTimeField] || "";
};

/**
 * 处理查看全部
 */
const handleViewAll = () => {
  emit("view-all");
  if (props.viewAllLink) {
    router.push(props.viewAllLink);
  }
};

/**
 * 处理查看更多
 */
const handleViewMore = () => {
  emit("view-more");
};

/**
 * 处理列表项点击
 */
const handleItemClick = (item) => {
  emit("item-click", item);
};

/**
 * 暴露给父组件的方法和属性
 */
defineExpose({
  displayData,
  hasMore,
});
</script>

<style scoped>
.compact-list {
  width: 100%;
}

.compact-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.total-tag {
  font-size: 12px;
}

.compact-list-content {
  min-height: 60px;
}

.empty-state {
  padding: 20px 0;
  text-align: center;
}

.list-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.list-item {
  cursor: pointer;
  transition: background-color 0.2s ease;
  border-radius: 6px;
}

.list-item:hover {
  background-color: var(--el-fill-color-light);
}

.default-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
}

.item-title {
  flex: 1;
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: 12px;
}

.item-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  flex-shrink: 0;
}

.compact-list-footer {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
  text-align: center;
}

.view-more-btn {
  font-size: 14px;
  padding: 8px 16px;
}

.view-more-icon {
  margin-left: 4px;
  transition: transform 0.2s ease;
}

.view-more-btn:hover .view-more-icon {
  transform: translateX(2px);
}

/* 暗色主题适配 */
.dark .compact-list-header {
  border-bottom-color: var(--el-border-color);
}

.dark .compact-list-footer {
  border-top-color: var(--el-border-color);
}

.dark .list-item:hover {
  background-color: var(--el-fill-color);
}
</style>
