/**
 * Vitest Setup File
 * Global test configuration and setup
 */

import { vi } from 'vitest'

// Mock window.matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})

// Mock navigator.onLine
Object.defineProperty(navigator, 'onLine', {
  writable: true,
  value: true,
})

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
}
global.localStorage = localStorageMock

// Mock sessionStorage with actual storage functionality
const sessionStorageData = {}
const sessionStorageMock = {
  getItem: vi.fn((key) => sessionStorageData[key] || null),
  setItem: vi.fn((key, value) => {
    sessionStorageData[key] = String(value)
  }),
  removeItem: vi.fn((key) => {
    delete sessionStorageData[key]
  }),
  clear: vi.fn(() => {
    Object.keys(sessionStorageData).forEach(key => {
      delete sessionStorageData[key]
    })
  }),
}
global.sessionStorage = sessionStorageMock

// Suppress console errors in tests
global.console = {
  ...console,
  error: vi.fn(),
  warn: vi.fn(),
}
