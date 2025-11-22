import { ref, reactive, computed, watch } from "vue";

/**
 * useComposableName - Brief description of what this composable does
 *
 * @param {Object} options - Configuration options
 * @param {string} options.param1 - Description of param1
 * @returns {Object} Composable state and methods
 * @returns {Ref<any>} state - Description of state
 * @returns {Function} action - Description of action
 *
 * @example
 * const { state, action } = useComposableName({ param1: 'value' })
 *
 * // Use the composable
 * action()
 */
export function useComposableName(options = {}) {
  // Destructure options with defaults
  const { param1 = "default" } = options;

  // Reactive state
  const state = ref(null);
  const loading = ref(false);
  const error = ref(null);

  // Computed properties
  const computedValue = computed(() => {
    return state.value;
  });

  // Methods
  const action = async () => {
    try {
      loading.value = true;
      error.value = null;
      // Action logic here
    } catch (err) {
      error.value = err;
      console.error("Error in action:", err);
    } finally {
      loading.value = false;
    }
  };

  // Watchers
  watch(state, (newValue, oldValue) => {
    // React to state changes
  });

  // Return public API
  return {
    // State
    state,
    loading,
    error,

    // Computed
    computedValue,

    // Methods
    action,
  };
}
