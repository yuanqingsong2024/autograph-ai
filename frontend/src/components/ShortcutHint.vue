<template>
  <div class="shortcut-hint" @click="toggle">
    <span class="ti ti-keyboard"></span>
  </div>

  <el-dialog
    v-model="visible"
    title="快捷键"
    width="400px"
    :close-on-click-modal="true"
  >
    <div class="shortcut-list">
      <div v-for="group in shortcuts" :key="group.title" class="shortcut-group">
        <div class="group-title">{{ group.title }}</div>
        <div v-for="item in group.items" :key="item.key" class="shortcut-item">
          <div class="shortcut-key">
            <kbd>{{ item.key }}</kbd>
          </div>
          <div class="shortcut-desc">{{ item.desc }}</div>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref } from "vue";

const visible = ref(false);

const shortcuts = [
  {
    title: "全局",
    items: [
      { key: "Ctrl/Cmd + K", desc: "打开命令面板" },
      { key: "Ctrl/Cmd + /", desc: "显示/隐藏快捷键" },
      { key: "Esc", desc: "关闭弹窗" },
    ],
  },
  {
    title: "创作",
    items: [
      { key: "Ctrl/Cmd + Enter", desc: "提交/分析" },
      { key: "Ctrl/Cmd + S", desc: "保存内容" },
      { key: "Ctrl/Cmd + N", desc: "新建内容" },
    ],
  },
  {
    title: "导航",
    items: [
      { key: "G D", desc: "前往仪表盘" },
      { key: "G C", desc: "前往创作中心" },
      { key: "G S", desc: "前往 SEO" },
      { key: "G G", desc: "前往 GEO" },
    ],
  },
];

function toggle() {
  visible.value = !visible.value;
}

// 暴露给全局
defineExpose({ toggle });
</script>

<style scoped lang="scss">
.shortcut-hint {
  position: fixed;
  bottom: 20px;
  right: 20px;
  width: 40px;
  height: 40px;
  background: white;
  border: 1px solid #e2e6ea;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all 0.2s;
  z-index: 100;

  .ti {
    font-size: 20px;
    color: #4a90d9;
  }

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(74, 144, 217, 0.2);
  }
}

.shortcut-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.shortcut-group {
  .group-title {
    font-size: 12px;
    font-weight: 600;
    color: #8a97a8;
    text-transform: uppercase;
    margin-bottom: 8px;
    padding-bottom: 4px;
    border-bottom: 1px solid #e2e6ea;
  }
}

.shortcut-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
}

.shortcut-key {
  min-width: 120px;

  kbd {
    display: inline-block;
    padding: 4px 8px;
    background: #f5f6f8;
    border: 1px solid #e2e6ea;
    border-radius: 6px;
    font-family: monospace;
    font-size: 12px;
    color: #2d3748;
  }
}

.shortcut-desc {
  font-size: 13px;
  color: #5a6778;
}
</style>
