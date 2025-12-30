# Theme Transitions Quick Reference

## Overview

This guide provides quick reference for using the theme switching and transition animation systems.

## Theme Switching

### Basic Usage

```javascript
import { themeTransitionManager } from '@/utils/theme-transition-manager'

// Switch theme with smooth transition
await themeTransitionManager.switchTheme('dark', (theme) => {
  document.documentElement.setAttribute('data-theme', theme)
})
```

### API Reference

#### `switchTheme(newTheme, applyThemeFn)`
Switches theme with smooth transition animation.

```javascript
await themeTransitionManager.switchTheme('dark', (theme) => {
  // Apply theme logic
  document.documentElement.setAttribute('data-theme', theme)
})
```

**Parameters:**
- `newTheme` (string): 'light' or 'dark'
- `applyThemeFn` (function): Function to apply the theme

**Returns:** Promise that resolves when transition completes

#### `switchThemeImmediate(newTheme, applyThemeFn)`
Switches theme immediately without animation.

```javascript
themeTransitionManager.switchThemeImmediate('light', (theme) => {
  document.documentElement.setAttribute('data-theme', theme)
})
```

#### `preventFlash(getThemeFn, applyThemeFn)`
Prevents flash on page load by applying saved theme immediately.

```javascript
themeTransitionManager.preventFlash(
  () => localStorage.getItem('theme') || 'light',
  (theme) => document.documentElement.setAttribute('data-theme', theme)
)
```

#### `addListener(callback)`
Listen to theme changes.

```javascript
themeTransitionManager.addListener((event, data) => {
  if (event === 'theme-switched') {
    console.log('Theme switched to:', data.theme)
  }
})
```

#### `setTransitionDuration(duration)`
Configure transition duration (0-1000ms).

```javascript
themeTransitionManager.setTransitionDuration(500) // 500ms
```

#### `getCurrentTheme()`
Get current theme.

```javascript
const theme = themeTransitionManager.getCurrentTheme() // 'light' or 'dark'
```

#### `isInTransition()`
Check if transition is in progress.

```javascript
if (themeTransitionManager.isInTransition()) {
  console.log('Theme transition in progress')
}
```

## Transition Animations

### CSS Classes

#### Standard Transitions

```html
<!-- All properties, 0.3s ease -->
<div class="transition-all">Content</div>

<!-- All properties, 0.15s ease -->
<div class="transition-fast">Content</div>

<!-- All properties, 0.5s ease -->
<div class="transition-slow">Content</div>

<!-- All properties, 0.8s ease -->
<div class="transition-slower">Content</div>

<!-- No transition -->
<div class="transition-none">Content</div>
```

#### Specific Property Transitions

```html
<!-- Color properties -->
<div class="transition-colors">Content</div>

<!-- Background color only -->
<div class="transition-bg">Content</div>

<!-- Text color only -->
<div class="transition-text">Content</div>

<!-- Border color only -->
<div class="transition-border">Content</div>

<!-- Transform only -->
<div class="transition-transform">Content</div>

<!-- Opacity only -->
<div class="transition-opacity">Content</div>

<!-- Shadow only -->
<div class="transition-shadow">Content</div>

<!-- Width and height -->
<div class="transition-size">Content</div>
```

#### State Transitions

```html
<!-- Hover state with lift effect -->
<button class="state-hover">Hover me</button>

<!-- Active state -->
<div class="state-active is-active">Active</div>

<!-- Disabled state -->
<button class="state-disabled" disabled>Disabled</button>

<!-- Loading state -->
<div class="state-loading is-loading">Loading...</div>

<!-- Error state -->
<input class="state-error is-error" />

<!-- Success state -->
<div class="state-success is-success">Success!</div>

<!-- Warning state -->
<div class="state-warning is-warning">Warning</div>
```

#### Page Transitions

```html
<!-- Page enter (fade + slide up) -->
<div class="page-enter-active">Page content</div>

<!-- Page leave (fade + slide down) -->
<div class="page-leave-active">Page content</div>

<!-- Fade in only -->
<div class="page-fade-enter-active">Content</div>

<!-- Fade out only -->
<div class="page-fade-leave-active">Content</div>

<!-- Slide in from right -->
<div class="page-slide-enter-active">Content</div>

<!-- Slide out to left -->
<div class="page-slide-leave-active">Content</div>
```

#### Component Transitions

```html
<!-- Modal enter/leave -->
<div class="modal-enter-active">Modal</div>
<div class="modal-leave-active">Modal</div>

<!-- Dropdown enter/leave -->
<div class="dropdown-enter-active">Dropdown</div>
<div class="dropdown-leave-active">Dropdown</div>

<!-- Notification enter/leave -->
<div class="notification-enter-active">Notification</div>
<div class="notification-leave-active">Notification</div>

<!-- Collapse enter/leave -->
<div class="collapse-enter-active">Collapsed content</div>
<div class="collapse-leave-active">Collapsed content</div>
```

### JavaScript API

#### `createTransition(properties, duration, easing)`
Create a CSS transition string.

```javascript
import { unifiedTransitionManager } from '@/utils/unified-transitions'

const transition = unifiedTransitionManager.createTransition(
  ['background-color', 'color'],
  300,
  'ease'
)
// Returns: "background-color 300ms ease, color 300ms ease"
```

#### `applyTransition(element, className, duration)`
Apply transition to element.

```javascript
const element = document.querySelector('.my-element')
unifiedTransitionManager.applyTransition(element, 'transition-all', 300)
```

#### `removeTransition(element, className)`
Remove transition from element.

```javascript
unifiedTransitionManager.removeTransition(element, 'transition-all')
```

#### `waitForTransition(element, timeout)`
Wait for transition to complete.

```javascript
const element = document.querySelector('.my-element')
await unifiedTransitionManager.waitForTransition(element, 1000)
console.log('Transition completed')
```

#### `getActiveTransitionCount()`
Get number of active transitions.

```javascript
const count = unifiedTransitionManager.getActiveTransitionCount()
console.log(`${count} transitions active`)
```

## Configuration

### Transition Durations

```javascript
import { TRANSITION_CONFIG } from '@/utils/unified-transitions'

TRANSITION_CONFIG.DURATION.INSTANT   // 0ms
TRANSITION_CONFIG.DURATION.FAST      // 150ms
TRANSITION_CONFIG.DURATION.NORMAL    // 300ms
TRANSITION_CONFIG.DURATION.SLOW      // 500ms
TRANSITION_CONFIG.DURATION.SLOWER    // 800ms
```

### Easing Functions

```javascript
import { TRANSITION_CONFIG } from '@/utils/unified-transitions'

TRANSITION_CONFIG.EASING.LINEAR      // linear
TRANSITION_CONFIG.EASING.EASE        // ease
TRANSITION_CONFIG.EASING.EASE_IN     // ease-in
TRANSITION_CONFIG.EASING.EASE_OUT    // ease-out
TRANSITION_CONFIG.EASING.EASE_IN_OUT // ease-in-out
TRANSITION_CONFIG.EASING.SMOOTH      // cubic-bezier(0.4, 0, 0.2, 1)
TRANSITION_CONFIG.EASING.BOUNCE      // cubic-bezier(0.68, -0.55, 0.265, 1.55)
TRANSITION_CONFIG.EASING.SPRING      // cubic-bezier(0.175, 0.885, 0.32, 1.275)
```

### CSS Variables

```css
/* Durations */
--transition-duration-instant: 0ms;
--transition-duration-fast: 150ms;
--transition-duration-normal: 300ms;
--transition-duration-slow: 500ms;
--transition-duration-slower: 800ms;

/* Easing functions */
--transition-timing-linear: linear;
--transition-timing-ease: ease;
--transition-timing-ease-in: ease-in;
--transition-timing-ease-out: ease-out;
--transition-timing-ease-in-out: ease-in-out;
--transition-timing-smooth: cubic-bezier(0.4, 0, 0.2, 1);
--transition-timing-bounce: cubic-bezier(0.68, -0.55, 0.265, 1.55);
--transition-timing-spring: cubic-bezier(0.175, 0.885, 0.32, 1.275);
```

## Accessibility

### Reduced Motion Support

The system automatically respects the `prefers-reduced-motion` media query:

```css
@media (prefers-reduced-motion: reduce) {
  /* Animations are reduced to 1ms */
}
```

Users who prefer reduced motion will see instant transitions instead of animations.

## Performance Tips

1. **Use GPU-accelerated properties**
   - Prefer `transform` and `opacity`
   - Avoid transitioning layout properties (width, height)

2. **Limit active transitions**
   - Monitor active transition count
   - Avoid too many simultaneous animations

3. **Use appropriate durations**
   - Fast (150ms) for micro-interactions
   - Normal (300ms) for standard transitions
   - Slow (500ms) for important state changes

4. **Combine with will-change**
   ```css
   .gpu-accelerated {
     transform: translateZ(0);
     will-change: transform;
   }
   ```

## Common Patterns

### Theme Toggle Button

```vue
<template>
  <button @click="toggleTheme" class="transition-all">
    {{ isDark ? '☀️' : '🌙' }}
  </button>
</template>

<script setup>
import { ref } from 'vue'
import { themeTransitionManager } from '@/utils/theme-transition-manager'

const isDark = ref(false)

const toggleTheme = async () => {
  const newTheme = isDark.value ? 'light' : 'dark'
  await themeTransitionManager.switchTheme(newTheme, (theme) => {
    document.documentElement.setAttribute('data-theme', theme)
    isDark.value = theme === 'dark'
  })
}
</script>
```

### Animated State Change

```vue
<template>
  <div class="state-active" :class="{ 'is-active': isActive }">
    Content
  </div>
</template>

<script setup>
import { ref } from 'vue'

const isActive = ref(false)

const toggleActive = () => {
  isActive.value = !isActive.value
}
</script>

<style scoped>
.state-active {
  transition: all 0.3s ease;
}

.state-active.is-active {
  color: var(--theme-primary);
  border-color: var(--theme-primary);
}
</style>
```

### Page Transition

```vue
<template>
  <Transition name="page">
    <div :key="route.path" class="page-content">
      <RouterView />
    </div>
  </Transition>
</template>

<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<style scoped>
.page-enter-active {
  animation: pageEnter 0.3s ease forwards;
}

.page-leave-active {
  animation: pageLeave 0.3s ease forwards;
}

@keyframes pageEnter {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes pageLeave {
  from {
    opacity: 1;
    transform: translateY(0);
  }
  to {
    opacity: 0;
    transform: translateY(-10px);
  }
}
</style>
```

## Troubleshooting

### Transitions not working

1. Check if element has `transition` property set
2. Verify CSS class is applied
3. Check browser console for errors
4. Ensure element is in DOM before applying transition

### Flicker on theme switch

1. Use `preventFlash()` on page load
2. Ensure theme is applied before rendering
3. Check for conflicting CSS rules

### Performance issues

1. Reduce number of active transitions
2. Use GPU-accelerated properties
3. Check `getActiveTransitionCount()`
4. Profile with browser DevTools

## Resources

- [MDN: CSS Transitions](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Transitions)
- [MDN: prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)
- [Web Animations API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API)
