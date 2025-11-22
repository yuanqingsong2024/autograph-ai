# Test Helpers

This directory contains utility functions to simplify testing Vue components and composables.

## Component Test Utilities (`test-utils.js`)

### `createWrapper(component, options)`

Creates a fully mounted component wrapper with common test configuration.

```javascript
import { createWrapper } from '@/tests/helpers'
import MyComponent from '@/components/MyComponent.vue'

const wrapper = createWrapper(MyComponent, {
  props: { title: 'Test' },
  route: { path: '/test' },
  router: { push: vi.fn() }
})
```

### `createShallowWrapper(component, options)`

Creates a shallow mounted component (child components are stubbed).

```javascript
const wrapper = createShallowWrapper(MyComponent, {
  props: { title: 'Test' }
})
```

### `wait(ms)`

Wait for a specified time or next tick.

```javascript
await wait(100) // Wait 100ms
await wait() // Wait for next tick
```

### `triggerEvent(element, event, options)`

Trigger an event and wait for updates.

```javascript
await triggerEvent(wrapper.find('button'), 'click')
```

### `setInputValue(input, value)`

Set input value and trigger input event.

```javascript
await setInputValue(wrapper.find('input'), 'new value')
```

### `findByTestId(wrapper, testId)`

Find element by data-test-id attribute.

```javascript
const button = findByTestId(wrapper, 'submit-button')
```

### `mockApiResponse(data, delay)`

Mock a successful API response.

```javascript
const mockGet = vi.fn(() => mockApiResponse({ id: 1, name: 'Test' }))
```

### `mockApiError(message, status, delay)`

Mock an API error response.

```javascript
const mockGet = vi.fn(() => mockApiError('Not found', 404))
```

## Composable Test Utilities (`composable-utils.js`)

### `testComposable(composable, options)`

Test a composable in isolation.

```javascript
import { testComposable } from '@/tests/helpers'
import { useMyComposable } from '@/composables/useMyComposable'

const { result, unmount } = testComposable(useMyComposable, {
  args: { param: 'value' }
})

expect(result.state.value).toBe('initial')
unmount()
```

### `testAsyncComposable(composable, action, options)`

Test async composable behavior.

```javascript
const result = await testAsyncComposable(
  useDataCollection,
  async (composable) => {
    await composable.startCollection()
  }
)

expect(result.collecting.value).toBe(false)
```

### `waitForReactivity()`

Wait for all reactive updates to complete.

```javascript
state.value = 'new value'
await waitForReactivity()
expect(computed.value).toBe('new value')
```

### `mockFetch(data, options)`

Mock the fetch API.

```javascript
global.fetch = mockFetch({ success: true }, { delay: 100 })
```

### `mockAxios(responses)`

Mock axios instance with predefined responses.

```javascript
const axios = mockAxios({
  '/api/users': { data: [{ id: 1 }] },
  'post:/api/users': { data: { id: 2 } }
})
```

### `mockLocalStorage()`

Mock localStorage with spy methods.

```javascript
const localStorage = mockLocalStorage()
global.localStorage = localStorage

localStorage.setItem('key', 'value')
expect(localStorage.getItem('key')).toBe('value')
```

### `mockElMessage()`

Mock Element Plus message component.

```javascript
import { ElMessage } from 'element-plus'
vi.mock('element-plus', () => ({
  ElMessage: mockElMessage()
}))
```

### `createMockRouter(options)`

Create a mock Vue Router instance.

```javascript
const router = createMockRouter({
  currentRoute: { path: '/test' }
})
```

## Usage Examples

### Testing a Component

```javascript
import { describe, it, expect } from 'vitest'
import { createWrapper, findByTestId, setInputValue } from '@/tests/helpers'
import LoginForm from '@/components/LoginForm.vue'

describe('LoginForm', () => {
  it('should submit form with valid data', async () => {
    const wrapper = createWrapper(LoginForm)
    
    await setInputValue(findByTestId(wrapper, 'username'), 'testuser')
    await setInputValue(findByTestId(wrapper, 'password'), 'password123')
    await findByTestId(wrapper, 'submit-button').trigger('click')
    
    expect(wrapper.emitted('submit')).toBeTruthy()
  })
})
```

### Testing a Composable

```javascript
import { describe, it, expect } from 'vitest'
import { testComposable, waitForReactivity } from '@/tests/helpers'
import { useCounter } from '@/composables/useCounter'

describe('useCounter', () => {
  it('should increment counter', async () => {
    const { result, unmount } = testComposable(useCounter)
    
    result.increment()
    await waitForReactivity()
    
    expect(result.count.value).toBe(1)
    unmount()
  })
})
```

### Testing Async Operations

```javascript
import { describe, it, expect, vi } from 'vitest'
import { testAsyncComposable, mockAxios } from '@/tests/helpers'
import { useDataFetcher } from '@/composables/useDataFetcher'

describe('useDataFetcher', () => {
  it('should fetch data successfully', async () => {
    const axios = mockAxios({
      '/api/data': { data: { items: [1, 2, 3] } }
    })
    
    const result = await testAsyncComposable(
      () => useDataFetcher(axios),
      async (composable) => {
        await composable.fetchData()
      }
    )
    
    expect(result.data.value).toEqual({ items: [1, 2, 3] })
    expect(result.loading.value).toBe(false)
  })
})
```

## Best Practices

1. **Use `createWrapper` for integration tests** - Tests component with all dependencies
2. **Use `createShallowWrapper` for unit tests** - Tests component in isolation
3. **Always wait for async operations** - Use `wait()`, `waitForReactivity()`, or `flushPromises()`
4. **Use test IDs for stable selectors** - Add `data-test-id` attributes to important elements
5. **Mock external dependencies** - Use mock utilities to avoid real API calls
6. **Clean up after tests** - Call `unmount()` when testing composables
7. **Test user interactions** - Use `triggerEvent` and `setInputValue` for realistic tests

## Coverage Configuration

Test coverage is configured in `vitest.config.js`:

- **Target**: 80% coverage for lines, functions, branches, and statements
- **Reports**: Text, JSON, HTML, and LCOV formats
- **Excluded**: node_modules, tests, config files, templates

Run tests with coverage:

```bash
npm run test -- --coverage
```

## Additional Resources

- [Vitest Documentation](https://vitest.dev/)
- [Vue Test Utils](https://test-utils.vuejs.org/)
- [Testing Library Best Practices](https://kentcdodds.com/blog/common-mistakes-with-react-testing-library)
