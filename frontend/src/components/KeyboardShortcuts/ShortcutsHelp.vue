<template>
  <el-dialog
    v-model="visible"
    title="键盘快捷键"
    width="700px"
    :close-on-click-modal="true"
  >
    <div class="shortcuts-help">
      <el-input
        v-model="searchQuery"
        placeholder="搜索快捷键..."
        clearable
        class="search-input"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>

      <div class="shortcuts-list">
        <template v-for="group in filteredGroups" :key="group.name">
          <div class="group-section">
            <h3 class="group-title">{{ group.label }}</h3>
            <div class="shortcuts-grid">
              <div
                v-for="item in group.shortcuts"
                :key="item.shortcut"
                class="shortcut-item"
              >
                <span class="shortcut-description">{{ item.description }}</span>
                <kbd class="shortcut-keys">{{
                  formatShortcut(item.shortcut)
                }}</kbd>
              </div>
            </div>
          </div>
        </template>

        <div v-if="filteredGroups.length === 0" class="empty-state">
          <el-empty description="未找到匹配的快捷键" />
        </div>
      </div>
    </div>

    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed } from "vue";
import { Search } from "@element-plus/icons-vue";

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  shortcuts: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(["update:modelValue"]);

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit("update:modelValue", val),
});

const searchQuery = ref("");

// 按组分类快捷键
const groupedShortcuts = computed(() => {
  const groups = {};

  props.shortcuts.forEach((item) => {
    const groupName = item.group || "default";
    if (!groups[groupName]) {
      groups[groupName] = {
        name: groupName,
        label: getGroupLabel(groupName),
        shortcuts: [],
      };
    }
    groups[groupName].shortcuts.push(item);
  });

  return Object.values(groups);
});

// 过滤后的分组
const filteredGroups = computed(() => {
  if (!searchQuery.value) {
    return groupedShortcuts.value;
  }

  const query = searchQuery.value.toLowerCase();
  return groupedShortcuts.value
    .map((group) => ({
      ...group,
      shortcuts: group.shortcuts.filter(
        (item) =>
          item.description?.toLowerCase().includes(query) ||
          item.shortcut.toLowerCase().includes(query),
      ),
    }))
    .filter((group) => group.shortcuts.length > 0);
});

function getGroupLabel(groupName) {
  const labels = {
    default: "通用",
    navigation: "导航",
    editing: "编辑",
    formatting: "格式化",
    view: "视图",
    file: "文件",
  };
  return labels[groupName] || groupName;
}

function formatShortcut(shortcut) {
  return shortcut
    .split("+")
    .map((key) => {
      const keyMap = {
        ctrl: "⌃",
        alt: "⌥",
        shift: "⇧",
        meta: "⌘",
        cmd: "⌘",
      };
      return keyMap[key.toLowerCase()] || key.toUpperCase();
    })
    .join(" + ");
}
</script>

<style scoped>
.shortcuts-help {
  max-height: 60vh;
  overflow-y: auto;
}

.search-input {
  margin-bottom: 20px;
}

.shortcuts-list {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.group-section {
  border-bottom: 1px solid #e5e7eb;
  padding-bottom: 20px;
}

.group-section:last-child {
  border-bottom: none;
}

.group-title {
  font-size: 16px;
  font-weight: 600;
  color: #374151;
  margin: 0 0 12px 0;
}

.shortcuts-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 8px;
}

.shortcut-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f9fafb;
  border-radius: 6px;
  transition: background 0.2s ease;
}

.shortcut-item:hover {
  background: #f3f4f6;
}

.shortcut-description {
  font-size: 14px;
  color: #6b7280;
}

.shortcut-keys {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: white;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  font-size: 12px;
  font-family: "Monaco", "Menlo", "Consolas", monospace;
  color: #374151;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.empty-state {
  padding: 40px 0;
  text-align: center;
}

/* 暗色主题 */
.dark .group-section {
  border-color: #334155;
}

.dark .group-title {
  color: #e2e8f0;
}

.dark .shortcut-item {
  background: #1e293b;
}

.dark .shortcut-item:hover {
  background: #334155;
}

.dark .shortcut-description {
  color: #94a3b8;
}

.dark .shortcut-keys {
  background: #0f172a;
  border-color: #334155;
  color: #e2e8f0;
}
</style>
