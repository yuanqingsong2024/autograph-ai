/**
 * 右键菜单指令
 * 使用方式: v-contextmenu="{ items, handler }"
 *
 * @example
 * <div v-contextmenu="{ items: menuItems, handler: showMenu }">
 *   右键点击这里
 * </div>
 */

export const contextmenu = {
  mounted(el, binding) {
    const { items, handler, disabled } = binding.value || {};

    if (disabled) return;

    el._contextmenuHandler = (event) => {
      event.preventDefault();
      event.stopPropagation();

      if (handler) {
        handler(event, items, el);
      }
    };

    el.addEventListener("contextmenu", el._contextmenuHandler);

    // 添加视觉提示
    el.style.cursor = "context-menu";
  },

  updated(el, binding) {
    const { disabled } = binding.value || {};

    if (disabled) {
      if (el._contextmenuHandler) {
        el.removeEventListener("contextmenu", el._contextmenuHandler);
        el.style.cursor = "";
      }
    } else {
      if (!el._contextmenuHandler) {
        // 重新绑定
        const { items, handler } = binding.value || {};

        el._contextmenuHandler = (event) => {
          event.preventDefault();
          event.stopPropagation();

          if (handler) {
            handler(event, items, el);
          }
        };

        el.addEventListener("contextmenu", el._contextmenuHandler);
        el.style.cursor = "context-menu";
      }
    }
  },

  unmounted(el) {
    if (el._contextmenuHandler) {
      el.removeEventListener("contextmenu", el._contextmenuHandler);
      delete el._contextmenuHandler;
      el.style.cursor = "";
    }
  },
};

// 默认导出
export default contextmenu;
