/**
 * Composable for keyboard navigation and focus management
 * Provides utilities for accessible keyboard interactions
 */

import { onMounted, onUnmounted, ref } from "vue";

export function useKeyboardNavigation(options = {}) {
  const {
    enableShortcuts = true,
    trapFocus = false,
    container = null,
  } = options;

  const focusableElements = ref([]);
  const currentFocusIndex = ref(-1);

  /**
   * Get all focusable elements within a container
   */
  const getFocusableElements = (containerEl) => {
    if (!containerEl) return [];

    const selector = [
      "a[href]",
      "button:not([disabled])",
      "textarea:not([disabled])",
      "input:not([disabled])",
      "select:not([disabled])",
      '[tabindex]:not([tabindex="-1"])',
    ].join(", ");

    return Array.from(containerEl.querySelectorAll(selector)).filter((el) => {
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
  const handleFocusTrap = (event) => {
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
  const handleArrowNavigation = (event) => {
    if (!enableShortcuts) return;

    const elements = getFocusableElements(container || document.body);
    if (elements.length === 0) return;

    const currentIndex = elements.indexOf(document.activeElement);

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
  const handleKeyboardShortcuts = (event) => {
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
  const handleKeyDown = (event) => {
    handleFocusTrap(event);
    handleArrowNavigation(event);
    handleKeyboardShortcuts(event);
  };

  /**
   * Focus first focusable element
   */
  const focusFirst = () => {
    const elements = getFocusableElements(container || document.body);
    if (elements.length > 0) {
      elements[0].focus();
    }
  };

  /**
   * Focus last focusable element
   */
  const focusLast = () => {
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
export function useFocusTrap(containerRef, options = {}) {
  const { autoFocus = true, returnFocus = true } = options;
  const previousActiveElement = ref(null);

  const activate = () => {
    // Store current focus
    previousActiveElement.value = document.activeElement;

    // Focus first element in container
    if (
      autoFocus &&
      containerRef.value &&
      containerRef.value.querySelectorAll
    ) {
      const focusableElements = [
        "a[href]",
        "button:not([disabled])",
        "textarea:not([disabled])",
        "input:not([disabled])",
        "select:not([disabled])",
        '[tabindex]:not([tabindex="-1"])',
      ].join(", ");

      const elements = containerRef.value.querySelectorAll(focusableElements);
      if (elements.length > 0) {
        elements[0].focus();
      }
    }
  };

  const deactivate = () => {
    // Return focus to previous element
    if (returnFocus && previousActiveElement.value) {
      previousActiveElement.value.focus();
    }
  };

  const handleKeyDown = (event) => {
    if (!containerRef.value || !containerRef.value.querySelectorAll) return;

    const focusableElements = Array.from(
      containerRef.value.querySelectorAll(
        [
          "a[href]",
          "button:not([disabled])",
          "textarea:not([disabled])",
          "input:not([disabled])",
          "select:not([disabled])",
          '[tabindex]:not([tabindex="-1"])',
        ].join(", "),
      ),
    ).filter((el) => el.offsetParent !== null);

    if (focusableElements.length === 0) return;

    const firstElement = focusableElements[0];
    const lastElement = focusableElements[focusableElements.length - 1];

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
