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
                'is-active': activeIndex === index,
              }"
              @click="handleItemClick(item, index)"
              @mouseenter="handleItemHover(item, index)"
              @mouseleave="handleItemLeave(index)"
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

              <!-- 子菜单 -->
              <Teleport to="body" v-if="activeIndex === index && item.children">
                <div
                  class="context-submenu"
                  :style="getSubmenuStyle(item, index)"
                  @mouseenter="keepSubmenuOpen(index)"
                  @mouseleave="closeSubmenu"
                >
                  <template v-for="(child, childIndex) in item.children" :key="childIndex">
                    <div v-if="child.divider" class="context-menu-divider"></div>
                    <div
                      v-else
                      class="context-menu-item"
                      :class="{
                        'is-disabled': child.disabled,
                        'is-danger': child.danger,
                      }"
                      @click="handleChildClick(child, item)"
                    >
                      <el-icon v-if="child.icon" class="item-icon">
                        <component :is="child.icon" />
                      </el-icon>
                      <span class="item-label">{{ child.label }}</span>
                      <span v-if="child.shortcut" class="item-shortcut">
                        {{ child.shortcut }}
                      </span>
                    </div>
                  </template>
                </div>
              </Teleport>
            </div>
          </template>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from "vue";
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
const activeIndex = ref(-1);
const hoverTimer = ref(null);
const keepOpenTimer = ref(null);

const menuStyle = computed(() => ({
  left: `${props.position.x}px`,
  top: `${props.position.y}px`,
}));

function handleItemClick(item, index) {
  if (item.disabled) return;

  // 如果有子菜单,不关闭也不触发选中
  if (item.children) {
    // 切换子菜单显示状态
    activeIndex.value = activeIndex.value === index ? -1 : index;
    return;
  }

  if (item.handler) {
    item.handler();
  }

  emit("select", item);
  emit("close");
}

function handleChildClick(child, parent) {
  if (child.disabled) return;

  if (child.handler) {
    child.handler();
  }

  emit("select", child);
  emit("close");
}

function handleItemHover(item, index) {
  if (!item.children) {
    activeIndex.value = -1;
    return;
  }

  // 清除之前的延时器
  if (hoverTimer.value) {
    clearTimeout(hoverTimer.value);
    hoverTimer.value = null;
  }

  // 延时显示子菜单，防止误触
  hoverTimer.value = setTimeout(() => {
    activeIndex.value = index;
  }, 150);
}

function handleItemLeave(index) {
  // 清除悬停延时器
  if (hoverTimer.value) {
    clearTimeout(hoverTimer.value);
    hoverTimer.value = null;
  }

  // 延时关闭，给进入子菜单的时间
  keepOpenTimer.value = setTimeout(() => {
    if (activeIndex.value === index) {
      activeIndex.value = -1;
    }
  }, 200);
}

function keepSubmenuOpen(index) {
  // 保持在子菜单上时不清除
  if (keepOpenTimer.value) {
    clearTimeout(keepOpenTimer.value);
    keepOpenTimer.value = null;
  }
  activeIndex.value = index;
}

function closeSubmenu() {
  // 延时关闭
  keepOpenTimer.value = setTimeout(() => {
    activeIndex.value = -1;
  }, 100);
}

function getSubmenuStyle(item, index) {
  if (!menuRef.value) {
    return { left: "100%", top: "0" };
  }

  const menuRect = menuRef.value.getBoundingClientRect();
  const itemElements = menuRef.value.querySelectorAll(".context-menu-item");
  const itemRect = itemElements[index]?.getBoundingClientRect() || { top: props.position.y, left: props.position.x };

  // 默认显示在右侧
  let left = itemRect.right + 4;
  let top = itemRect.top;

  // 如果右边空间不够，显示在左侧
  if (left + 180 > window.innerWidth) {
    left = itemRect.left - 184;
  }

  // 如果下方空间不够，向上对齐
  if (top + 200 > window.innerHeight) {
    top = Math.max(0, window.innerHeight - 204);
  }

  return {
    left: `${left}px`,
    top: `${top}px`,
  };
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
    } else if (!newVal) {
      // 关闭时重置状态
      activeIndex.value = -1;
    }
  },
);

// 组件卸载时清理定时器
onUnmounted(() => {
  if (hoverTimer.value) {
    clearTimeout(hoverTimer.value);
  }
  if (keepOpenTimer.value) {
    clearTimeout(keepOpenTimer.value);
  }
});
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

.context-menu-item.is-active {
  background: #f3f4f6;
}

.context-menu-item.has-submenu:hover {
  background: #f3f4f6;
}

.item-arrow {
  font-size: 14px;
  color: #9ca3af;
  flex-shrink: 0;
}

/* 子菜单样式 */
.context-submenu {
  position: fixed;
  z-index: 10000;
  min-width: 180px;
  max-width: 300px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  padding: 4px 0;
  user-select: none;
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

/* 子菜单暗色主题 */
.dark .context-submenu {
  background: #1e293b;
  border-color: #334155;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.dark .context-submenu .context-menu-item:hover:not(.is-disabled) {
  background: #334155;
}

.dark .context-submenu .item-label {
  color: #e2e8f0;
}

.dark .context-submenu .item-icon {
  color: #94a3b8;
}

.dark .context-submenu .item-arrow {
  color: #64748b;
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
