import { createApp, nextTick } from "vue";
import { createPinia } from "pinia";
import { vi } from "vitest";

/**
 * Test a composable function in isolation
 * @param {Function} composable - Composable function to test
 * @param {Object} options - Test options
 * @returns {Object} Composable return value and utilities
 */
export function testComposable(composable, options = {}) {
  let result;
  let app;

  // Create a test app
  app = createApp({
    setup() {
      result = composable(options.args);
      return {};
    },
  });

  // Add pinia if needed
  if (options.withPinia !== false) {
    const pinia = createPinia();
    app.use(pinia);
  }

  // Mount to a div
  const el = document.createElement("div");
  app.mount(el);

  return {
    result,
    app,
    unmount: () => app.unmount(),
  };
}

/**
 * Wait for reactive updates
 * @returns {Promise<void>}
 */
export async function waitForReactivity() {
  await nextTick();
  await new Promise((resolve) => setTimeout(resolve, 0));
}

/**
 * Mock fetch API
 * @param {any} data - Response data
 * @param {Object} options - Mock options
 * @returns {Function} Mock fetch function
 */
export function mockFetch(data, options = {}) {
  const { status = 200, delay = 0, error = false } = options;

  return vi.fn(() => {
    return new Promise((resolve, reject) => {
      setTimeout(() => {
        if (error) {
          reject(new Error(data));
        } else {
          resolve({
            ok: status >= 200 && status < 300,
            status,
            json: () => Promise.resolve(data),
            text: () => Promise.resolve(JSON.stringify(data)),
          });
        }
      }, delay);
    });
  });
}

/**
 * Mock axios instance
 * @param {Object} responses - Response configuration
 * @returns {Object} Mock axios instance
 */
export function mockAxios(responses = {}) {
  const createMockMethod = (method) => {
    return vi.fn((url, ...args) => {
      const key = `${method}:${url}`;
      const response = responses[key] || responses[url] || { data: {} };

      if (response.error) {
        return Promise.reject(response.error);
      }

      return Promise.resolve(response);
    });
  };

  return {
    get: createMockMethod("get"),
    post: createMockMethod("post"),
    put: createMockMethod("put"),
    delete: createMockMethod("delete"),
    patch: createMockMethod("patch"),
    request: createMockMethod("request"),
  };
}

/**
 * Create a mock ref that tracks changes
 * @param {any} initialValue - Initial value
 * @returns {Object} Mock ref with change tracking
 */
export function createTrackedRef(initialValue) {
  const changes = [];
  let value = initialValue;

  return {
    get value() {
      return value;
    },
    set value(newValue) {
      changes.push({ from: value, to: newValue });
      value = newValue;
    },
    changes,
    reset() {
      changes.length = 0;
      value = initialValue;
    },
  };
}

/**
 * Test async composable behavior
 * @param {Function} composable - Composable function
 * @param {Function} action - Action to test
 * @param {Object} options - Test options
 * @returns {Promise<Object>} Test results
 */
export async function testAsyncComposable(composable, action, options = {}) {
  const { result, unmount } = testComposable(composable, options);

  try {
    await action(result);
    await waitForReactivity();
    return result;
  } finally {
    if (options.autoUnmount !== false) {
      unmount();
    }
  }
}

/**
 * Mock localStorage
 * @returns {Object} Mock localStorage with spy methods
 */
export function mockLocalStorage() {
  const storage = {};

  return {
    getItem: vi.fn((key) => storage[key] || null),
    setItem: vi.fn((key, value) => {
      storage[key] = String(value);
    }),
    removeItem: vi.fn((key) => {
      delete storage[key];
    }),
    clear: vi.fn(() => {
      Object.keys(storage).forEach((key) => delete storage[key]);
    }),
    get length() {
      return Object.keys(storage).length;
    },
    key: vi.fn((index) => {
      const keys = Object.keys(storage);
      return keys[index] || null;
    }),
    _storage: storage,
  };
}

/**
 * Mock Element Plus message
 * @returns {Object} Mock ElMessage
 */
export function mockElMessage() {
  return {
    success: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
    error: vi.fn(),
  };
}

/**
 * Mock Element Plus notification
 * @returns {Object} Mock ElNotification
 */
export function mockElNotification() {
  return {
    success: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
    error: vi.fn(),
  };
}

/**
 * Create a mock router
 * @param {Object} options - Router options
 * @returns {Object} Mock router
 */
export function createMockRouter(options = {}) {
  return {
    currentRoute: {
      value: {
        path: "/",
        params: {},
        query: {},
        ...options.currentRoute,
      },
    },
    push: vi.fn(),
    replace: vi.fn(),
    go: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    ...options,
  };
}
