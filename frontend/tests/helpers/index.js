/**
 * Test Helpers Index
 *
 * Central export point for all test utilities
 */

// Component test utilities
export {
  createWrapper,
  createShallowWrapper,
  wait,
  triggerEvent,
  setInputValue,
  findByTestId,
  findAllByTestId,
  mockApiResponse,
  mockApiError,
  createMockStore,
  waitForElement,
  flushPromises,
} from "./test-utils";

// Composable test utilities
export {
  testComposable,
  waitForReactivity,
  mockFetch,
  mockAxios,
  createTrackedRef,
  testAsyncComposable,
  mockLocalStorage,
  mockElMessage,
  mockElNotification,
  createMockRouter,
} from "./composable-utils";
