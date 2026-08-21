/**
 * Composable for detecting and managing reduced motion preferences
 * Implements Requirements 8.5: Animation respects user preferences
 */

import { ref, onMounted, onUnmounted, watch } from "vue";
import { createLogger } from "@/utils/logger";
const log = createLogger("useReducedMotion");

export function useReducedMotion() {
  const prefersReducedMotion = ref(false);
  const userPreference = ref<boolean | null>(null); // null = auto, true = enabled, false = disabled
  let mediaQuery: MediaQueryList | null = null;

  // Check system preference
  const checkSystemPreference = (): boolean => {
    if (typeof window === "undefined") return false;

    mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    return mediaQuery.matches;
  };

  // Load user preference from localStorage
  const loadUserPreference = (): void => {
    try {
      const stored = localStorage.getItem("reduce-motion-preference");
      if (stored !== null) {
        userPreference.value = JSON.parse(stored);
      }
    } catch (error) {
      log.error("Failed to load reduced motion preference:", error);
    }
  };

  // Save user preference to localStorage
  const saveUserPreference = (value: boolean | null): void => {
    try {
      if (value === null) {
        localStorage.removeItem("reduce-motion-preference");
      } else {
        localStorage.setItem("reduce-motion-preference", JSON.stringify(value));
      }
      userPreference.value = value;
    } catch (error) {
      log.error("Failed to save reduced motion preference:", error);
    }
  };

  // Update the effective reduced motion state
  const updateReducedMotionState = (): void => {
    // If user has set a preference, use that
    if (userPreference.value !== null) {
      prefersReducedMotion.value = userPreference.value;
    } else {
      // Otherwise, use system preference
      prefersReducedMotion.value = checkSystemPreference();
    }

    // Apply to document
    applyReducedMotion(prefersReducedMotion.value);
  };

  // Apply reduced motion class to document
  const applyReducedMotion = (enabled: boolean): void => {
    if (typeof document === "undefined") return;

    if (enabled) {
      document.documentElement.classList.add("reduce-motion");
    } else {
      document.documentElement.classList.remove("reduce-motion");
    }
  };

  // Handle system preference changes
  const handleMediaQueryChange = (event: MediaQueryListEvent): void => {
    // Only update if user hasn't set a manual preference
    if (userPreference.value === null) {
      prefersReducedMotion.value = event.matches;
      applyReducedMotion(event.matches);
    }
  };

  // Set reduced motion preference
  const setReducedMotion = (enabled: boolean): void => {
    saveUserPreference(enabled);
    updateReducedMotionState();
  };

  // Reset to system preference
  const resetToSystemPreference = (): void => {
    saveUserPreference(null);
    updateReducedMotionState();
  };

  // Check if animations should be disabled
  const shouldDisableAnimations = (): boolean => {
    return prefersReducedMotion.value;
  };

  // Get animation duration (returns minimal duration if reduced motion is enabled)
  const getAnimationDuration = (normalDuration = 300): number => {
    return prefersReducedMotion.value ? 1 : normalDuration;
  };

  // Get transition style with reduced motion support
  const getTransitionStyle = (
    property = "all",
    duration = 300,
    easing = "ease",
  ): string => {
    const actualDuration = getAnimationDuration(duration);
    return `${property} ${actualDuration}ms ${easing}`;
  };

  // Initialize
  onMounted(() => {
    loadUserPreference();
    updateReducedMotionState();

    // Listen for system preference changes
    if (mediaQuery) {
      mediaQuery.addEventListener("change", handleMediaQueryChange);
    }
  });

  // Cleanup
  onUnmounted(() => {
    if (mediaQuery) {
      mediaQuery.removeEventListener("change", handleMediaQueryChange);
    }
  });

  // Watch for user preference changes
  watch(userPreference, () => {
    updateReducedMotionState();
  });

  return {
    prefersReducedMotion,
    userPreference,
    setReducedMotion,
    resetToSystemPreference,
    shouldDisableAnimations,
    getAnimationDuration,
    getTransitionStyle,
  };
}

// Singleton instance for global access
let globalReducedMotionInstance: ReturnType<typeof useReducedMotion> | null = null;

export function useGlobalReducedMotion() {
  if (!globalReducedMotionInstance) {
    globalReducedMotionInstance = useReducedMotion();
  }
  return globalReducedMotionInstance;
}
