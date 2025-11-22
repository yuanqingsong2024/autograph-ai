# Frontend Component Refactoring - Quick Start Guide

## 🎯 Overview

This guide helps you get started with the frontend component refactoring project. All infrastructure is set up and ready to use.

## 📁 Directory Structure

```
frontend/src/
├── views/                    # Page-level components
│   ├── Settings/
│   │   ├── components/      # Settings-specific components
│   │   └── composables/     # Settings-specific composables
│   ├── DataCollection/
│   ├── AIGeneration/
│   ├── Publishing/
│   └── Dashboard/
├── components/              # Global reusable components
│   └── APIConfig/
│       └── components/
├── composables/             # Global composables
├── utils/                   # Utility functions
│   ├── api/                # API utilities
│   ├── format/             # Formatting utilities
│   ├── validation/         # Validation utilities
│   └── helpers/            # Helper functions
└── templates/              # Code templates
```

## 🚀 Quick Start

### 1. Create a New Component

```bash
# Copy the component template
cp frontend/src/templates/component.template.vue \
   frontend/src/views/Settings/components/AIModelConfig.vue
```

Then customize:
- Replace `ComponentName` with your component name
- Update JSDoc description
- Define props and emits
- Implement your logic

### 2. Create a New Composable

```bash
# Copy the composable template
cp frontend/src/templates/composable.template.js \
   frontend/src/views/Settings/composables/useSettingsData.js
```

Then customize:
- Replace `useComposableName` with your composable name
- Update JSDoc description
- Implement your logic

### 3. Write Tests

```bash
# Copy the test template
cp frontend/src/templates/test.template.spec.js \
   frontend/tests/unit/AIModelConfig.spec.js
```

Then customize:
- Update import paths
- Replace component name
- Add specific test cases

### 4. Run Tests

```bash
# Run all tests
npm run test

# Run with coverage
npm run test -- --coverage

# Run specific test
npm run test -- tests/unit/AIModelConfig.spec.js

# Watch mode
npm run test:watch
```

## 📝 Templates Available

### Component Template
- **Location**: `frontend/src/templates/component.template.vue`
- **Features**: `<script setup>`, JSDoc, props/emits, reactive state
- **Use for**: Vue components

### Composable Template
- **Location**: `frontend/src/templates/composable.template.js`
- **Features**: JSDoc, error handling, reactive state
- **Use for**: Reusable logic

### Test Templates
- **Component Test**: `frontend/src/templates/test.template.spec.js`
- **Composable Test**: `frontend/src/templates/composable-test.template.spec.js`
- **Use for**: Unit tests

## 🧪 Test Helpers

Import test utilities:

```javascript
import {
  createWrapper,
  findByTestId,
  setInputValue,
  mockApiResponse
} from '@/tests/helpers'
```

### Component Testing

```javascript
const wrapper = createWrapper(MyComponent, {
  props: { title: 'Test' }
})

const button = findByTestId(wrapper, 'submit-btn')
await button.trigger('click')

expect(wrapper.emitted('submit')).toBeTruthy()
```

### Composable Testing

```javascript
import { testComposable } from '@/tests/helpers'

const { result, unmount } = testComposable(useMyComposable)

expect(result.state.value).toBe('initial')
unmount()
```

## 📚 Documentation

- **Templates**: `frontend/src/templates/README.md`
- **Test Helpers**: `frontend/tests/helpers/README.md`
- **Test Setup**: `frontend/tests/TEST_SETUP_GUIDE.md`
- **Design Doc**: `.kiro/specs/frontend-component-refactoring/design.md`
- **Requirements**: `.kiro/specs/frontend-component-refactoring/requirements.md`

## ✅ Best Practices

### Component Guidelines
- ✅ Keep components under 500 lines (300 for views)
- ✅ Use `<script setup>` syntax
- ✅ Add JSDoc comments
- ✅ Define prop types
- ✅ Use scoped styles
- ✅ Add `data-test-id` for testable elements

### Composable Guidelines
- ✅ Name with `use` prefix
- ✅ Keep under 200 lines
- ✅ Handle errors gracefully
- ✅ Return clean API
- ✅ Add JSDoc comments

### Testing Guidelines
- ✅ Test user interactions
- ✅ Mock external dependencies
- ✅ Use test IDs for selectors
- ✅ Aim for 80% coverage
- ✅ Test async operations properly

## 🎯 Refactoring Workflow

1. **Analyze** the large component
2. **Identify** functional modules
3. **Create** sub-components using templates
4. **Extract** logic to composables
5. **Write** tests for each component
6. **Update** parent component
7. **Verify** all functionality works
8. **Run** tests with coverage

## 📊 Coverage Targets

- Lines: 80%
- Functions: 80%
- Branches: 80%
- Statements: 80%

## 🔧 Useful Commands

```bash
# Development
npm run dev

# Build
npm run build

# Lint
npm run lint

# Format
npm run format

# Test
npm run test
npm run test:watch
npm run test -- --coverage

# Electron
npm run electron-dev
```

## 🆘 Need Help?

- Check the templates in `frontend/src/templates/`
- Read the test setup guide in `frontend/tests/TEST_SETUP_GUIDE.md`
- Review the design document in `.kiro/specs/frontend-component-refactoring/design.md`
- Look at existing components for examples

## 📋 Next Tasks

The following tasks are ready to be implemented:

1. **Task 2**: Settings组件重构 (Settings.vue - 5443 lines)
2. **Task 3**: DataCollection组件重构 (DataCollection.vue - 4444 lines)
3. **Task 4**: AIGeneration组件重构 (AIGeneration.vue - 4048 lines)
4. **Task 5**: APIConfig组件重构 (APIConfig.vue - 2699 lines)
5. **Task 6**: Publishing组件重构 (Publishing.vue - 2108 lines)
6. **Task 7**: Dashboard组件重构 (Dashboard.vue - 1791 lines)

See `.kiro/specs/frontend-component-refactoring/tasks.md` for the complete task list.

## ✨ Success!

You're all set to start refactoring! The infrastructure is ready, templates are available, and tests are configured. Happy coding! 🚀
