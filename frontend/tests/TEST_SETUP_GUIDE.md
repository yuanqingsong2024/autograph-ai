# Test Environment Setup Guide

This document describes the test environment configuration for the frontend component refactoring project.

## Overview

The test environment is configured with:
- **Vitest** - Fast unit test framework for Vite projects
- **@vue/test-utils** - Official testing utilities for Vue 3
- **jsdom** - DOM implementation for Node.js
- **Coverage reporting** - v8 provider with multiple report formats

## Configuration

### Vitest Configuration (`vitest.config.js`)

The test configuration includes:

```javascript
{
  environment: 'jsdom',           // Browser-like environment
  globals: true,                  // Global test APIs (describe, it, expect)
  setupFiles: ['./tests/setup.js'], // Setup file for mocks
  css: true,                      // Process CSS imports
  coverage: {
    provider: 'v8',
    reporter: ['text', 'json', 'html', 'lcov'],
    lines: 80,                    // 80% line coverage target
    functions: 80,                // 80% function coverage target
    branches: 80,                 // 80% branch coverage target
    statements: 80                // 80% statement coverage target
  }
}
```

### Setup File (`tests/setup.js`)

Global mocks and configuration:
- CSS/SCSS imports are mocked
- Element Plus components are stubbed
- `window.matchMedia` is mocked
- `IntersectionObserver` is mocked
- `ResizeObserver` is mocked

## Test Helpers

### Component Test Utilities (`tests/helpers/test-utils.js`)

Utilities for testing Vue components:

- `createWrapper(component, options)` - Create fully mounted component
- `createShallowWrapper(component, options)` - Create shallow mounted component
- `wait(ms)` - Wait for async operations
- `triggerEvent(element, event)` - Trigger events with waiting
- `setInputValue(input, value)` - Set input values
- `findByTestId(wrapper, testId)` - Find elements by test ID
- `mockApiResponse(data)` - Mock API responses
- `mockApiError(message, status)` - Mock API errors

### Composable Test Utilities (`tests/helpers/composable-utils.js`)

Utilities for testing composables:

- `testComposable(composable, options)` - Test composable in isolation
- `testAsyncComposable(composable, action)` - Test async composable
- `waitForReactivity()` - Wait for reactive updates
- `mockFetch(data, options)` - Mock fetch API
- `mockAxios(responses)` - Mock axios instance
- `mockLocalStorage()` - Mock localStorage
- `mockElMessage()` - Mock Element Plus message
- `createMockRouter(options)` - Create mock router

## Running Tests

### Run All Tests

```bash
npm run test
```

### Run Tests in Watch Mode

```bash
npm run test:watch
```

### Run Tests with Coverage

```bash
npm run test -- --coverage
```

### Run Specific Test File

```bash
npm run test -- tests/unit/MyComponent.spec.js
```

### Run Tests Matching Pattern

```bash
npm run test -- --grep "should render"
```

## Writing Tests

### Component Test Example

```javascript
import { describe, it, expect } from 'vitest'
import { createWrapper, findByTestId } from '@/tests/helpers'
import MyComponent from '@/components/MyComponent.vue'

describe('MyComponent', () => {
  it('should render correctly', () => {
    const wrapper = createWrapper(MyComponent, {
      props: { title: 'Test Title' }
    })
    
    expect(wrapper.text()).toContain('Test Title')
  })
  
  it('should emit event on button click', async () => {
    const wrapper = createWrapper(MyComponent)
    
    await findByTestId(wrapper, 'submit-btn').trigger('click')
    
    expect(wrapper.emitted('submit')).toBeTruthy()
  })
})
```

### Composable Test Example

```javascript
import { describe, it, expect } from 'vitest'
import { testComposable, waitForReactivity } from '@/tests/helpers'
import { useMyComposable } from '@/composables/useMyComposable'

describe('useMyComposable', () => {
  it('should initialize with default state', () => {
    const { result } = testComposable(useMyComposable)
    
    expect(result.state.value).toBeNull()
    expect(result.loading.value).toBe(false)
  })
  
  it('should update state reactively', async () => {
    const { result } = testComposable(useMyComposable)
    
    result.state.value = 'new value'
    await waitForReactivity()
    
    expect(result.computedValue.value).toBe('new value')
  })
})
```

## Coverage Reports

Coverage reports are generated in multiple formats:

- **Text** - Console output during test run
- **HTML** - Interactive report in `coverage/index.html`
- **JSON** - Machine-readable format in `coverage/coverage-final.json`
- **LCOV** - For CI/CD integration in `coverage/lcov.info`

### Viewing HTML Coverage Report

After running tests with coverage:

```bash
npm run test -- --coverage
```

Open `coverage/index.html` in your browser to view the interactive report.

## Coverage Targets

The project aims for 80% coverage across all metrics:

- **Lines**: 80%
- **Functions**: 80%
- **Branches**: 80%
- **Statements**: 80%

### Excluded from Coverage

- `node_modules/`
- `tests/`
- Test files (`*.spec.js`, `*.test.js`)
- Templates (`templates/**`)
- Build output (`dist/`, `dist-electron/`)
- Configuration files (`*.config.js`)
- Mock data and constants

## Best Practices

### 1. Test Organization

```
tests/
  ├── helpers/           # Test utilities
  ├── unit/             # Unit tests
  │   ├── components/   # Component tests
  │   └── composables/  # Composable tests
  └── setup.js          # Global setup
```

### 2. Test File Naming

- Component tests: `ComponentName.spec.js`
- Composable tests: `useComposableName.spec.js`
- Place tests near the code they test or in `tests/unit/`

### 3. Test Structure

```javascript
describe('ComponentName', () => {
  describe('Feature Group', () => {
    it('should do something specific', () => {
      // Arrange
      const wrapper = createWrapper(Component)
      
      // Act
      wrapper.vm.doSomething()
      
      // Assert
      expect(wrapper.vm.state).toBe('expected')
    })
  })
})
```

### 4. Use Test IDs

Add `data-test-id` attributes to important elements:

```vue
<template>
  <button data-test-id="submit-btn" @click="submit">
    Submit
  </button>
</template>
```

Then use in tests:

```javascript
const button = findByTestId(wrapper, 'submit-btn')
```

### 5. Mock External Dependencies

Always mock:
- API calls
- Router navigation
- LocalStorage
- External libraries
- Time-dependent functions

### 6. Test User Interactions

Focus on testing from the user's perspective:

```javascript
// Good - tests user interaction
await setInputValue(wrapper.find('input'), 'user input')
await wrapper.find('button').trigger('click')
expect(wrapper.emitted('submit')).toBeTruthy()

// Avoid - tests implementation details
wrapper.vm.internalMethod()
expect(wrapper.vm.internalState).toBe('value')
```

### 7. Async Testing

Always wait for async operations:

```javascript
// Wait for promises
await wrapper.vm.asyncMethod()

// Wait for reactivity
await waitForReactivity()

// Wait for DOM updates
await wrapper.vm.$nextTick()
```

## Troubleshooting

### Tests Fail with "Cannot find module"

Make sure path aliases are configured in `vitest.config.js`:

```javascript
resolve: {
  alias: {
    '@': resolve(__dirname, 'src')
  }
}
```

### CSS Parsing Errors

CSS imports are mocked in `tests/setup.js`. If you see CSS errors, verify the setup file is loaded.

### Element Plus Components Not Rendering

Element Plus components are auto-imported. Make sure `unplugin-vue-components` is configured in `vitest.config.js`.

### Tests Timeout

Increase timeout for slow tests:

```javascript
it('slow test', async () => {
  // test code
}, 10000) // 10 second timeout
```

## CI/CD Integration

### GitHub Actions Example

```yaml
- name: Run Tests
  run: npm run test -- --coverage

- name: Upload Coverage
  uses: codecov/codecov-action@v3
  with:
    files: ./coverage/lcov.info
```

## Resources

- [Vitest Documentation](https://vitest.dev/)
- [Vue Test Utils](https://test-utils.vuejs.org/)
- [Testing Library Best Practices](https://kentcdodds.com/blog/common-mistakes-with-react-testing-library)
- [Vue Testing Handbook](https://lmiller1990.github.io/vue-testing-handbook/)

## Verification

To verify the test environment is set up correctly, run:

```bash
npm run test -- tests/unit/example.spec.js
```

All 5 tests should pass, confirming:
- ✓ Basic assertions work
- ✓ Async operations work
- ✓ Test helpers are available
- ✓ Vue components can be tested
- ✓ Test environment is properly configured
