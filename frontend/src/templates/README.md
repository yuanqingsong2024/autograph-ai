# Component Refactoring Templates

This directory contains templates for creating new components, composables, and tests during the frontend component refactoring process.

## Available Templates

### 1. Vue Component Template (`component.template.vue`)

A complete Vue 3 component template using `<script setup>` syntax with:
- JSDoc documentation
- Props and emits definitions with descriptions
- Reactive state management
- Computed properties
- Methods
- Lifecycle hooks
- Scoped styles

**Usage:**
1. Copy the template to your target location
2. Rename the file to match your component name (e.g., `AIModelConfig.vue`)
3. Replace `ComponentName` with your actual component name
4. Update the JSDoc description
5. Define your props, emits, and logic

### 2. Composable Template (`composable.template.js`)

A composable function template following Vue 3 Composition API best practices:
- JSDoc documentation with parameters and return values
- Configuration options with defaults
- Reactive state (ref, reactive)
- Computed properties
- Async methods with error handling
- Watchers
- Clean public API

**Usage:**
1. Copy the template to your target location
2. Rename the file to match your composable name (e.g., `useSettingsData.js`)
3. Replace `useComposableName` with your actual composable name
4. Update the JSDoc description
5. Implement your logic

### 3. Component Test Template (`test.template.spec.js`)

A comprehensive test template for Vue components using Vitest and @vue/test-utils:
- Rendering tests
- Props validation
- Event emission tests
- User interaction tests
- Organized test suites

**Usage:**
1. Copy the template to your test location
2. Rename the file to match your component (e.g., `AIModelConfig.spec.js`)
3. Update the import path
4. Replace `ComponentName` with your actual component name
5. Add specific test cases

### 4. Composable Test Template (`composable-test.template.spec.js`)

A test template for composable functions:
- Initialization tests
- Computed property tests
- Method execution tests
- Error handling tests
- Reactivity tests

**Usage:**
1. Copy the template to your test location
2. Rename the file to match your composable (e.g., `useSettingsData.spec.js`)
3. Update the import path
4. Replace `useComposableName` with your actual composable name
5. Add specific test cases

## Best Practices

### Component Guidelines
- Keep components under 500 lines (300 for view components)
- Use `<script setup>` for better performance
- Always define prop types and defaults
- Document all props and emits with JSDoc
- Use scoped styles to avoid conflicts

### Composable Guidelines
- Name composables with `use` prefix
- Keep composables under 200 lines
- Return a clean, documented API
- Handle errors gracefully
- Use TypeScript-style JSDoc for better IDE support

### Testing Guidelines
- Test component rendering
- Test all props and their defaults
- Test event emissions
- Test user interactions
- Aim for 80%+ coverage on core components
- Use descriptive test names

## File Naming Conventions

- **Components**: PascalCase (e.g., `AIModelConfig.vue`)
- **Composables**: camelCase with `use` prefix (e.g., `useSettingsData.js`)
- **Tests**: Match the file being tested with `.spec.js` suffix (e.g., `AIModelConfig.spec.js`)

## Directory Structure

```
views/
  Settings/
    components/
      AIModelConfig.vue
      AIModelConfig.spec.js
    composables/
      useSettingsData.js
      useSettingsData.spec.js
    index.vue
```

## Quick Start

1. Choose the appropriate template
2. Copy it to your target location
3. Rename and customize
4. Implement your logic
5. Write tests
6. Run tests: `npm run test`

## Resources

- [Vue 3 Documentation](https://vuejs.org/)
- [Composition API Guide](https://vuejs.org/guide/extras/composition-api-faq.html)
- [Vitest Documentation](https://vitest.dev/)
- [Vue Test Utils](https://test-utils.vuejs.org/)
