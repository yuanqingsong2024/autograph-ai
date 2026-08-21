/**
 * useTabNavigation - 标签页导航逻辑 composable
 * 管理标签页切换、键盘快捷键和状态保持
 *
 * @module composables/useTabNavigation
 */
import { ref, computed, onMounted, onUnmounted } from "vue";
import { useWorkflowStore } from "@/stores/workflow";

/**
 * 标签页导航逻辑
 * @returns {Object} 标签页导航状态和方法
 */
export function useTabNavigation() {
  const workflowStore = useWorkflowStore();

  // 标签页配置
  const tabs = [
    { key: "collection", label: "数据采集", shortcut: "1" },
    { key: "generation", label: "AI生成", shortcut: "2" },
    { key: "publishing", label: "内容发布", shortcut: "3" },
  ];

  // 当前标签页
  const activeTab = computed(() => workflowStore.currentTab);

  /**
   * 切换到指定标签页
   * @param {string} tabKey - 标签页key
   */
  const switchToTab = (tabKey) => {
    if (tabs.some((t) => t.key === tabKey)) {
      workflowStore.switchTab(tabKey);
    }
  };

  /**
   * 切换到下一个标签页
   */
  const nextTab = () => {
    const currentIndex = tabs.findIndex((t) => t.key === activeTab.value);
    const nextIndex = (currentIndex + 1) % tabs.length;
    switchToTab(tabs[nextIndex].key);
  };

  /**
   * 切换到上一个标签页
   */
  const prevTab = () => {
    const currentIndex = tabs.findIndex((t) => t.key === activeTab.value);
    const prevIndex = (currentIndex - 1 + tabs.length) % tabs.length;
    switchToTab(tabs[prevIndex].key);
  };

  /**
   * 键盘事件处理
   * @param {KeyboardEvent} event - 键盘事件
   */
  const handleKeydown = (event) => {
    // Ctrl+1/2/3 切换标签页
    if (event.ctrlKey && !event.shiftKey && !event.altKey) {
      const tab = tabs.find((t) => t.shortcut === event.key);
      if (tab) {
        event.preventDefault();
        switchToTab(tab.key);
      }
    }

    // Ctrl+Tab 切换到下一个标签页
    if (event.ctrlKey && event.key === "Tab") {
      event.preventDefault();
      if (event.shiftKey) {
        prevTab();
      } else {
        nextTab();
      }
    }
  };

  /**
   * 注册键盘快捷键
   */
  const registerShortcuts = () => {
    window.addEventListener("keydown", handleKeydown);
  };

  /**
   * 注销键盘快捷键
   */
  const unregisterShortcuts = () => {
    window.removeEventListener("keydown", handleKeydown);
  };

  // 生命周期钩子
  onMounted(() => {
    registerShortcuts();
  });

  onUnmounted(() => {
    unregisterShortcuts();
  });

  return {
    tabs,
    activeTab,
    switchToTab,
    nextTab,
    prevTab,
    registerShortcuts,
    unregisterShortcuts,
  };
}

export default useTabNavigation;
