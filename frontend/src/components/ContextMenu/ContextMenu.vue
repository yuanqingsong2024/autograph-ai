<template>
  <Teleport to="body">
    <Transition name="context-menu">
      <div
        v-if="visible"
        ref="menuRef"
        class="context-menu"
        :style="menuStyle"
        @click.stop
        @contextmenu.prevent
      >
        <div class="context-menu-content">
          <template v-for="(item, index) in items" :key="index">
            <!-- 分隔线 -->
            <div v-if="item.divider" class="context-menu-divider"></div>

            <!-- 菜单项 -->
            <div
              v-else
              class="context-menu-item"
              :class="{
                'is-disabled': item.disabled,
                'has-submenu': item.children,
                'is-danger': item.danger,
              }"
              @click="handleItemClick(item)"
              @mouseenter="handleItemHover(item, index)"
            >
              <el-icon v-if="item.icon" class="item-icon">
                <component :is="item.icon" />
              </el-icon>
              <span class="item-label">{{ item.label }}</span>
              <span v-if="item.shortcut" class="item-shortcut">
                {{ item.shortcut }}
              </span>
              <el-icon v-if="item.children" class="item-arrow">
                <ArrowRight />
              </el-icon>
            </div>
          </template>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from "vue";
import { ArrowRight } from "@element-plus/icons-vue";

const props = defineProps({
  visible: {
    type: Boolean,
    default: false,
  },
  position: {
    type: Object,
    default: () => ({ x: 0, y: 0 }),
  },
  items: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(["select", "close"]);

const menuRef = ref();

const menuStyle = computed(() => ({
  left: `${props.position.x}px`,
  top: `${props.position.y}px`,
}));

function handleItemClick(item) {
  if (item.disabled) return;

  // 如果有子菜单,不关闭
  if (item.children) {
    return;
  }

  if (item.handler) {
    item.handler();
  }

  emit("select", item);
  emit("close");
}

function handleItemHover(item, index) {
  // 子菜单需要：1) 渲染嵌套子菜单 DOM  2) 计算位置防溢出  3) 悬停延时防误触  4) 嵌套状态管理
  if (item.children) {
    // TODO: 显示子菜单（需独立子组件或递归渲染 + 位置计算 + 延时触发）
  }
}

// 监听visible变化,调整菜单位置
watch(
  () => props.visible,
  (newVal) => {
    if (newVal && menuRef.value) {
      // 确保菜单在可视区域内
      const rect = menuRef.value.getBoundingClientRect();
      const { x, y } = props.position;

      let adjustedX = x;
      let adjustedY = y;

      if (rect.right > window.innerWidth) {
        adjustedX = window.innerWidth - rect.width - 10;
      }

      if (rect.bottom > window.innerHeight) {
        adjustedY = window.innerHeight - rect.height - 10;
      }

      if (adjustedX !== x || adjustedY !== y) {
        // 通知父组件调整位置
        emit("adjust-position", { x: adjustedX, y: adjustedY });
      }
    }
  },
);
</script>

<style scoped>
.context-menu {
  position: fixed;
  z-index: 9999;
  min-width: 180px;
  max-width: 300px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  padding: 4px 0;
  user-select: none;
}

.context-menu-content {
  display: flex;
  flex-direction: column;
}

.context-menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 14px;
}

.context-menu-item:hover:not(.is-disabled) {
  background: #f3f4f6;
}

.context-menu-item.is-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.context-menu-item.is-danger {
  color: #ef4444;
}

.context-menu-item.is-danger:hover:not(.is-disabled) {
  background: #fee2e2;
}

.item-icon {
  font-size: 16px;
  color: #6b7280;
  flex-shrink: 0;
}

.context-menu-item.is-danger .item-icon {
  color: #ef4444;
}

.item-label {
  flex: 1;
  color: #374151;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.context-menu-item.is-danger .item-label {
  color: #ef4444;
}

.item-shortcut {
  font-size: 12px;
  color: #9ca3af;
  flex-shrink: 0;
}

.item-arrow {
  font-size: 14px;
  color: #9ca3af;
  flex-shrink: 0;
}

.context-menu-divider {
  height: 1px;
  background: #e5e7eb;
  margin: 4px 0;
}

/* 动画 */
.context-menu-enter-active {
  animation: context-menu-in 0.2s ease;
}

.context-menu-leave-active {
  animation: context-menu-out 0.15s ease;
}

@keyframes context-menu-in {
  from {
    opacity: 0;
    transform: scale(0.95) translateY(-10px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

@keyframes context-menu-out {
  from {
    opacity: 1;
    transform: scale(1);
  }
  to {
    opacity: 0;
    transform: scale(0.95);
  }
}

/* 暗色主题 */
.dark .context-menu {
  background: #1e293b;
  border-color: #334155;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.dark .context-menu-item:hover:not(.is-disabled) {
  background: #334155;
}

.dark .context-menu-item.is-danger:hover:not(.is-disabled) {
  background: #7f1d1d;
}

.dark .item-label {
  color: #e2e8f0;
}

.dark .item-icon {
  color: #94a3b8;
}

.dark .context-menu-divider {
  background: #334155;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .context-menu {
    min-width: 160px;
  }

  .context-menu-item {
    padding: 10px 12px;
  }
}
</style>
