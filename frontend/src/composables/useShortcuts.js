import { onMounted, onUnmounted } from "vue";

export function useShortcuts(shortcuts = []) {
  const handleKeydown = (event) => {
    // 忽略在输入框中的按键，除非是 Ctrl/Cmd 组合键
    const isInput = ["INPUT", "TEXTAREA"].includes(event.target.tagName);
    if (isInput && !event.ctrlKey && !event.metaKey) return;

    for (const shortcut of shortcuts) {
      const {
        key,
        ctrl,
        meta,
        shift,
        alt,
        handler,
        preventDefault = true,
      } = shortcut;

      const keyMatch = event.key.toLowerCase() === key.toLowerCase();
      const ctrlMatch = !!ctrl === event.ctrlKey;
      const metaMatch = !!meta === event.metaKey;
      const shiftMatch = !!shift === event.shiftKey;
      const altMatch = !!alt === event.altKey;

      if (keyMatch && ctrlMatch && metaMatch && shiftMatch && altMatch) {
        if (preventDefault) event.preventDefault();
        handler(event);
        return; // 只执行第一个匹配的快捷键
      }
    }
  };

  onMounted(() => {
    window.addEventListener("keydown", handleKeydown);
  });

  onUnmounted(() => {
    window.removeEventListener("keydown", handleKeydown);
  });
}

// 预定义的快捷键配置生成器
export const ShortcutConfig = {
  save: (handler) => ({ key: "s", ctrl: true, handler }),
  search: (handler) => ({ key: "k", ctrl: true, handler }),
  new: (handler) => ({ key: "n", alt: true, handler }),
  refresh: (handler) => ({
    key: "r",
    ctrl: true,
    handler,
    preventDefault: false,
  }), // 允许浏览器刷新
  confirm: (handler) => ({ key: "Enter", ctrl: true, handler }),
  escape: (handler) => ({ key: "Escape", handler }),
};
