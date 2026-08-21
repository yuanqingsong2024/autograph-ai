/**
 * Composable for keyboard navigation and focus management
 * Provides utilities for accessible keyboard interactions
 */

import { onMounted, onUnmounted, ref, type Ref } from "vue";

// ==================== 类型定义 ====================

/** 可聚焦元素 */
type FocusableElement = HTMLElement;

/** useKeyboardNavigation 配置选项 */
interface KeyboardNavigationOptions {
  enableShortcuts?: boolean;
  trapFocus?: boolean;
  container?: HTMLElement | null;
  onEscape?: () => void;
  onSave?: () => void;
  onEdit?: () => void;
}

/** useFocusTrap 配置选项 */
interface FocusTrapOptions {
  autoFocus?: boolean;
  returnFocus?: boolean;
  onEscape?: () => void;
}

/** 容器引用（可能是 ref 或直接元素） */
interface ContainerRefLike {
  value?: { querySelectorAll?: (selector: string) => NodeListOf<Element> } | null;
}

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  "textarea:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(", ");

export function useKeyboardNavigation(
  options: KeyboardNavigationOptions = {},
) {
  const {
    enableShortcuts = true,
    trapFocus = false,
    container = null,
  } = options;

  const focusableElements = ref<FocusableElement[]>([]);
  const currentFocusIndex = ref(-1);

  /**
   * Get all focusable elements within a container
   */
  const getFocusableElements = (
    containerEl: HTMLElement | null,
  ): FocusableElement[] => {
    if (!containerEl) return [];

    return Array.from(
      containerEl.querySelectorAll<FocusableElement>(FOCUSABLE_SELECTOR),
    ).filter((el) => {
      // Filter out hidden elements
      return (
        el.offsetParent !== null &&
        window.getComputedStyle(el).visibility !== "hidden"
      );
    });
  };

  /**
   * Focus trap for dialogs and modals
   */
  const handleFocusTrap = (event: KeyboardEvent): void => {
    if (!trapFocus || !container) return;

    const elements = getFocusableElements(container);
    if (elements.length === 0) return;

    const firstElement = elements[0];
    const lastElement = elements[elements.length - 1];

    // Tab key
    if (event.key === "Tab") {
      if (event.shiftKey) {
        // Shift + Tab
        if (document.activeElement === firstElement) {
          event.preventDefault();
          lastElement.focus();
        }
      } else {
        // Tab
        if (document.activeElement === lastElement) {
          event.preventDefault();
          firstElement.focus();
        }
      }
    }

    // Escape key to close
    if (event.key === "Escape") {
      event.preventDefault();
      // Emit escape event for parent to handle
      if (options.onEscape) {
        options.onEscape();
      }
    }
  };

  /**
   * Navigate through focusable elements with arrow keys
   */
  const handleArrowNavigation = (event: KeyboardEvent): void => {
    if (!enableShortcuts) return;

    const elements = getFocusableElements(container || document.body);
    if (elements.length === 0) return;

    const currentIndex = elements.indexOf(
      document.activeElement as HTMLElement,
    );

    if (event.key === "ArrowDown" || event.key === "ArrowRight") {
      event.preventDefault();
      const nextIndex = (currentIndex + 1) % elements.length;
      elements[nextIndex]?.focus();
    } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
      event.preventDefault();
      const prevIndex =
        currentIndex <= 0 ? elements.length - 1 : currentIndex - 1;
      elements[prevIndex]?.focus();
    }
  };

  /**
   * Handle keyboard shortcuts
   */
  const handleKeyboardShortcuts = (event: KeyboardEvent): void => {
    if (!enableShortcuts) return;

    // Ctrl/Cmd + S to save
    if ((event.ctrlKey || event.metaKey) && event.key === "s") {
      event.preventDefault();
      if (options.onSave) {
        options.onSave();
      }
    }

    // Ctrl/Cmd + E to edit
    if ((event.ctrlKey || event.metaKey) && event.key === "e") {
      event.preventDefault();
      if (options.onEdit) {
        options.onEdit();
      }
    }
  };

  /**
   * Main keyboard event handler
   */
  const handleKeyDown = (event: KeyboardEvent): void => {
    handleFocusTrap(event);
    handleArrowNavigation(event);
    handleKeyboardShortcuts(event);
  };

  /**
   * Focus first focusable element
   */
  const focusFirst = (): void => {
    const elements = getFocusableElements(container || document.body);
    if (elements.length > 0) {
      elements[0].focus();
    }
  };

  /**
   * Focus last focusable element
   */
  const focusLast = (): void => {
    const elements = getFocusableElements(container || document.body);
    if (elements.length > 0) {
      elements[elements.length - 1].focus();
    }
  };

  /**
   * Set up keyboard navigation
   */
  onMounted(() => {
    document.addEventListener("keydown", handleKeyDown);

    // Update focusable elements list
    focusableElements.value = getFocusableElements(container || document.body);
  });

  /**
   * Clean up
   */
  onUnmounted(() => {
    document.removeEventListener("keydown", handleKeyDown);
  });

  return {
    focusableElements,
    currentFocusIndex,
    getFocusableElements,
    focusFirst,
    focusLast,
    handleKeyDown,
  };
}

/**
 * Focus trap composable for dialogs
 */
export function useFocusTrap(
  containerRef: ContainerRefLike | Ref<HTMLElement | null>,
  options: FocusTrapOptions = {},
) {
  const { autoFocus = true, returnFocus = true } = options;
  const previousActiveElement = ref<HTMLElement | null>(null);

  const resolveContainer = (): HTMLElement | null => {
    const refValue = (
      containerRef as ContainerRefLike
    ).value as HTMLElement | null | undefined;
    return refValue ?? null;
  };

  const activate = (): void => {
    // Store current focus
    previousActiveElement.value = document.activeElement as HTMLElement;

    // Focus first element in container
    const containerEl = resolveContainer();
    if (autoFocus && containerEl && containerEl.querySelectorAll) {
      const elements =
        containerEl.querySelectorAll<FocusableElement>(FOCUSABLE_SELECTOR);
      if (elements.length > 0) {
        elements[0].focus();
      }
    }
  };

  const deactivate = (): void => {
    // Return focus to previous element
    if (returnFocus && previousActiveElement.value) {
      previousActiveElement.value.focus();
    }
  };

  const handleKeyDown = (event: KeyboardEvent): void => {
    const containerEl = resolveContainer();
    if (!containerEl || !containerEl.querySelectorAll) return;

    const focusableEls = Array.from(
      containerEl.querySelectorAll<FocusableElement>(FOCUSABLE_SELECTOR),
    ).filter((el) => el.offsetParent !== null);

    if (focusableEls.length === 0) return;

    const firstElement = focusableEls[0];
    const lastElement = focusableEls[focusableEls.length - 1];

    if (event.key === "Tab") {
      if (event.shiftKey) {
        if (document.activeElement === firstElement) {
          event.preventDefault();
          lastElement.focus();
        }
      } else {
        if (document.activeElement === lastElement) {
          event.preventDefault();
          firstElement.focus();
        }
      }
    }

    if (event.key === "Escape") {
      event.preventDefault();
      if (options.onEscape) {
        options.onEscape();
      }
    }
  };

  onMounted(() => {
    document.addEventListener("keydown", handleKeyDown);
  });

  onUnmounted(() => {
    document.removeEventListener("keydown", handleKeyDown);
  });

  return {
    activate,
    deactivate,
    handleKeyDown,
  };
}
