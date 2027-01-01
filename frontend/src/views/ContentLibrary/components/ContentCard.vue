<template>
  <div
    :class="['content-card', { selected }]"
    @click="handleClick"
    @contextmenu="handleContextMenu"
  >
    <!-- 选择框 -->
    <div class="card-checkbox" @click.stop>
      <el-checkbox :model-value="selected" @change="handleSelect" />
    </div>

    <!-- 缩略图 -->
    <div class="card-thumbnail">
      <img
        v-if="item.thumbnail"
        :src="item.thumbnail"
        :alt="item.title"
        @error="handleImageError"
      />
      <div v-else class="thumbnail-placeholder">
        <el-icon :size="32">
          <component :is="getTypeIcon(item.type)" />
        </el-icon>
      </div>
    </div>

    <!-- 内容信息 -->
    <div class="card-content">
      <h4 class="card-title" :title="item.title">{{ item.title }}</h4>
      <div class="card-meta">
        <el-tag :type="getTypeTagType(item.type)" size="small">
          {{ getTypeLabel(item.type) }}
        </el-tag>
        <span v-if="item.platform" class="card-platform">
          {{ getPlatformLabel(item.platform) }}
        </span>
        <span class="card-date">{{ formatDate(item.createdAt) }}</span>
      </div>
    </div>

    <!-- 快捷操作 -->
    <div class="card-actions" @click.stop>
      <el-dropdown trigger="click" @command="handleAction">
        <el-button type="primary" link>
          <el-icon><MoreFilled /></el-icon>
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="edit">
              <el-icon><Edit /></el-icon>
              编辑
            </el-dropdown-item>
            <el-dropdown-item
              v-if="item.type === 'collected'"
              command="generate"
            >
              <el-icon><MagicStick /></el-icon>
              生成内容
            </el-dropdown-item>
            <el-dropdown-item
              v-if="item.type === 'generated'"
              command="publish"
            >
              <el-icon><Share /></el-icon>
              发布
            </el-dropdown-item>
            <el-dropdown-item command="delete" divided>
              <el-icon><Delete /></el-icon>
              删除
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </div>
</template>

<script setup>
/**
 * ContentCard - 内容卡片组件
 * 显示单个内容项的缩略图、标题、类型和操作
 *
 * @component
 */
import { ref } from "vue";
import {
  MoreFilled,
  Edit,
  Delete,
  MagicStick,
  Share,
  Collection,
  Document,
  Promotion,
} from "@element-plus/icons-vue";

const props = defineProps({
  item: {
    type: Object,
    required: true,
  },
  selected: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["select", "click", "action", "contextmenu"]);

// 图片加载失败时的回退
const imageError = ref(false);

/**
 * 获取类型图标
 */
const getTypeIcon = (type) => {
  const icons = {
    collected: Collection,
    generated: Document,
    published: Promotion,
  };
  return icons[type] || Document;
};

/**
 * 获取类型标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getTypeTagType = (type) => {
  const types = {
    collected: "info",
    generated: "success",
    published: "warning",
  };
  return types[type] || "info";
};

/**
 * 获取类型标签
 */
const getTypeLabel = (type) => {
  const labels = {
    collected: "采集",
    generated: "生成",
    published: "已发布",
  };
  return labels[type] || type;
};

/**
 * 获取平台标签
 */
const getPlatformLabel = (platform) => {
  const labels = {
    weibo: "微博",
    zhihu: "知乎",
    douyin: "抖音",
  };
  return labels[platform] || platform;
};

/**
 * 格式化日期
 */
const formatDate = (date) => {
  if (!date) return "";
  const d = new Date(date);
  return d.toLocaleDateString("zh-CN", {
    month: "short",
    day: "numeric",
  });
};

/**
 * 处理图片加载错误
 */
const handleImageError = () => {
  imageError.value = true;
};

/**
 * 处理选择
 */
const handleSelect = (val) => {
  emit("select", props.item.selectionKey, val);
};

/**
 * 处理点击
 */
const handleClick = () => {
  emit("click", props.item);
};

/**
 * 处理操作
 */
const handleAction = (action) => {
  emit("action", action, props.item);
};

/**
 * 处理右键菜单 (需求 4.3)
 */
const handleContextMenu = (event) => {
  event.preventDefault();
  event.stopPropagation();
  emit("contextmenu", event, props.item);
};
</script>

<style lang="scss" scoped>
.content-card {
  position: relative;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: var(--el-color-primary-light-5);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);

    .card-actions {
      opacity: 1;
    }
  }

  &.selected {
    border-color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }

  .dark & {
    background: rgba(31, 41, 55, 0.8);
    border-color: rgba(75, 85, 99, 0.5);

    &:hover {
      border-color: var(--el-color-primary);
    }
  }
}

.card-checkbox {
  position: absolute;
  top: 8px;
  left: 8px;
  z-index: 10;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 4px;
  padding: 2px;

  .dark & {
    background: rgba(31, 41, 55, 0.9);
  }
}

.card-thumbnail {
  width: 100%;
  height: 140px;
  overflow: hidden;
  background: var(--el-fill-color-light);

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
}

.thumbnail-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-placeholder);
}

.card-content {
  padding: 12px;
}

.card-title {
  margin: 0 0 8px;
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.card-platform {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.card-date {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.card-actions {
  position: absolute;
  top: 8px;
  right: 8px;
  opacity: 0;
  transition: opacity 0.2s;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 4px;

  .dark & {
    background: rgba(31, 41, 55, 0.9);
  }
}
</style>
