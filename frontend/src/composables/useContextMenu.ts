/**
 * 右键菜单 Composable
 * 提供右键菜单的显示、隐藏和位置计算功能
 */

import { ref, onMounted, onUnmounted } from "vue";

export function useContextMenu() {
  const visible = ref(false);
  const position = ref({ x: 0, y: 0 });
  const targetElement = ref<HTMLElement | null>(null);
  const targetData = ref<unknown>(null);

  /**
   * 显示右键菜单
   * @param {MouseEvent} event - 鼠标事件
   * @param {HTMLElement} target - 目标元素
   * @param {any} data - 关联数据
   */
  const show = (event: MouseEvent, target: HTMLElement | null = null, data: unknown = null) => {
    event.preventDefault();
    event.stopPropagation();

    targetElement.value = target;
    targetData.value = data;

    // 计算菜单位置
    const { clientX, clientY } = event;
    const menuWidth = 200; // 预估菜单宽度
    const menuHeight = 300; // 预估菜单高度

    let x = clientX;
    let y = clientY;

    // 防止菜单超出屏幕右侧
    if (x + menuWidth > window.innerWidth) {
      x = window.innerWidth - menuWidth - 10;
    }

    // 防止菜单超出屏幕左侧
    if (x < 10) {
      x = 10;
    }

    // 防止菜单超出屏幕底部
    if (y + menuHeight > window.innerHeight) {
      y = window.innerHeight - menuHeight - 10;
    }

    // 防止菜单超出屏幕顶部
    if (y < 10) {
      y = 10;
    }

    position.value = { x, y };
    visible.value = true;
  };

  /**
   * 隐藏右键菜单
   */
  const hide = () => {
    visible.value = false;
    setTimeout(() => {
      targetElement.value = null;
      targetData.value = null;
    }, 200); // 等待动画完成
  };

  /**
   * 点击其他地方关闭菜单
   */
  const handleClickOutside = (event: MouseEvent) => {
    if (visible.value) {
      hide();
    }
  };

  /**
   * ESC键关闭菜单
   */
  const handleEscape = (event: KeyboardEvent) => {
    if (event.key === "Escape" && visible.value) {
      hide();
    }
  };

  /**
   * 滚动时关闭菜单
   */
  const handleScroll = () => {
    if (visible.value) {
      hide();
    }
  };

  /**
   * 窗口大小改变时关闭菜单
   */
  const handleResize = () => {
    if (visible.value) {
      hide();
    }
  };

  onMounted(() => {
    document.addEventListener("click", handleClickOutside);
    document.addEventListener("keydown", handleEscape);
    window.addEventListener("scroll", handleScroll, true);
    window.addEventListener("resize", handleResize);
  });

  onUnmounted(() => {
    document.removeEventListener("click", handleClickOutside);
    document.removeEventListener("keydown", handleEscape);
    window.removeEventListener("scroll", handleScroll, true);
    window.removeEventListener("resize", handleResize);
  });

  return {
    visible,
    position,
    targetElement,
    targetData,
    show,
    hide,
  };
}
