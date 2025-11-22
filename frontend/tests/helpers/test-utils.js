import { mount, shallowMount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { vi } from "vitest";

/**
 * Create a wrapper with common test configuration
 * @param {Component} component - Vue component to mount
 * @param {Object} options - Mount options
 * @returns {VueWrapper} Mounted component wrapper
 */
export function createWrapper(component, options = {}) {
  const pinia = createPinia();

  return mount(component, {
    global: {
      plugins: [pinia],
      stubs: {
        transition: false,
        "transition-group": false,
        "el-icon": true,
        ...options.stubs,
      },
      mocks: {
        $t: (key) => key,
        $route: {
          path: "/",
          params: {},
          query: {},
          ...options.route,
        },
        $router: {
          push: vi.fn(),
          replace: vi.fn(),
          go: vi.fn(),
          back: vi.fn(),
          ...options.router,
        },
        ...options.mocks,
      },
    },
    ...options,
  });
}

/**
 * Create a shallow wrapper (doesn't render child components)
 * @param {Component} component - Vue component to mount
 * @param {Object} options - Mount options
 * @returns {VueWrapper} Mounted component wrapper
 */
export function createShallowWrapper(component, options = {}) {
  const pinia = createPinia();

  return shallowMount(component, {
    global: {
      plugins: [pinia],
      stubs: {
        transition: false,
        "transition-group": false,
        ...options.stubs,
      },
      mocks: {
        $t: (key) => key,
        ...options.mocks,
      },
    },
    ...options,
  });
}

/**
 * Wait for async updates to complete
 * @param {number} ms - Milliseconds to wait
 * @returns {Promise<void>}
 */
export function wait(ms = 0) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Trigger an event and wait for updates
 * @param {DOMWrapper} element - Element to trigger event on
 * @param {string} event - Event name
 * @param {Object} options - Event options
 * @returns {Promise<void>}
 */
export async function triggerEvent(element, event, options = {}) {
  await element.trigger(event, options);
  await wait();
}

/**
 * Set input value and trigger input event
 * @param {DOMWrapper} input - Input element
 * @param {any} value - Value to set
 * @returns {Promise<void>}
 */
export async function setInputValue(input, value) {
  await input.setValue(value);
  await wait();
}

/**
 * Find element by test id
 * @param {VueWrapper} wrapper - Component wrapper
 * @param {string} testId - Test id attribute value
 * @returns {DOMWrapper}
 */
export function findByTestId(wrapper, testId) {
  return wrapper.find(`[data-test-id="${testId}"]`);
}

/**
 * Find all elements by test id
 * @param {VueWrapper} wrapper - Component wrapper
 * @param {string} testId - Test id attribute value
 * @returns {DOMWrapper[]}
 */
export function findAllByTestId(wrapper, testId) {
  return wrapper.findAll(`[data-test-id="${testId}"]`);
}

/**
 * Mock API response
 * @param {Object} data - Response data
 * @param {number} delay - Response delay in ms
 * @returns {Promise<Object>}
 */
export function mockApiResponse(data, delay = 0) {
  return new Promise((resolve) => {
    setTimeout(() => resolve({ data }), delay);
  });
}

/**
 * Mock API error
 * @param {string} message - Error message
 * @param {number} status - HTTP status code
 * @param {number} delay - Response delay in ms
 * @returns {Promise<never>}
 */
export function mockApiError(message = "API Error", status = 500, delay = 0) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      reject({
        response: {
          status,
          data: { message },
        },
      });
    }, delay);
  });
}

/**
 * Create mock store
 * @param {Object} state - Initial state
 * @param {Object} actions - Store actions
 * @returns {Object} Mock store
 */
export function createMockStore(state = {}, actions = {}) {
  return {
    state: { ...state },
    getters: {},
    actions: {
      ...Object.keys(actions).reduce((acc, key) => {
        acc[key] = vi.fn(actions[key]);
        return acc;
      }, {}),
    },
    mutations: {},
  };
}

/**
 * Wait for element to be visible
 * @param {VueWrapper} wrapper - Component wrapper
 * @param {string} selector - Element selector
 * @param {number} timeout - Timeout in ms
 * @returns {Promise<DOMWrapper>}
 */
export async function waitForElement(wrapper, selector, timeout = 1000) {
  const startTime = Date.now();

  while (Date.now() - startTime < timeout) {
    const element = wrapper.find(selector);
    if (element.exists()) {
      return element;
    }
    await wait(50);
  }

  throw new Error(`Element ${selector} not found within ${timeout}ms`);
}

/**
 * Flush all pending promises
 * @returns {Promise<void>}
 */
export function flushPromises() {
  return new Promise((resolve) => setImmediate(resolve));
}
