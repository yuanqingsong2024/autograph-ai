# Style Consolidation and Unification Guide

## Overview

This guide outlines the strategy for consolidating and unifying CSS styles across the data collection module to improve maintainability and reduce duplication.

## Current Issues

### 1. Multiple Dark Theme Files

- `dark-theme-global.css` - Global dark theme
- `dark-theme-optimization.css` - Optimized dark theme
- `dark-theme-text-optimization.css` - Text color optimization
- `page-header-dark-theme.css` - Page header dark theme
- `publishing-dark-theme.css` - Publishing page dark theme
- `publishing-dark-theme-force.css` - Publishing page dark theme (forced)
- `profile-dark-theme-fix.css` - Profile page dark theme
- `unified-dark-theme-headers.css` - Unified header dark theme

**Action**: Consolidate into a single `themes/dark.css` file

### 2. Component-Specific Fixes

- `dashboard-stats-layout-fix.css`
- `dashboard-stats-overview-dark-fix.css`
- `dashboard-charts-spacing-fix.css`
- `cost-monitor-light-theme-fix.css`
- `profile-card-header-ultra-fix.css`
- `profile-layout-shift-prevention.css`
- `profile-settings-compact.css`
- `profile-settings-animations.css`
- `profile-responsive.css`
- `profile-enhanced.css`
- `profile-final-polish.css`
- `profile-accessibility.css`

**Action**: Consolidate into component-specific scoped styles

### 3. Duplicate Definitions

- Border radius definitions in multiple files
- Shadow definitions in multiple files
- Spacing definitions in multiple files
- Color definitions in multiple files

**Action**: Use CSS variables from `tokens/` directory

## Consolidation Strategy

### Phase 1: Centralize Design Tokens

**File**: `frontend/src/styles/tokens/colors.css`

```css
/* Dark Theme Colors */
:root {
  --dark-bg-primary: #1f2937;
  --dark-bg-secondary: #111827;
  --dark-text-primary: #f3f4f6;
  --dark-text-secondary: #e5e7eb;
  --dark-border: #374151;
  --dark-border-light: #4b5563;
  --dark-icon: #a5b4fc;
  --dark-icon-light: #c4b5fd;
}

/* Light Theme Colors */
:root {
  --light-bg-primary: #ffffff;
  --light-bg-secondary: #f9fafb;
  --light-text-primary: #111827;
  --light-text-secondary: #6b7280;
  --light-border: #e5e7eb;
  --light-border-light: #f3f4f6;
  --light-icon: #6b7280;
  --light-icon-light: #9ca3af;
}
```

**File**: `frontend/src/styles/tokens/spacing.css`

```css
:root {
  --spacing-xs: 8px;
  --spacing-sm: 12px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 32px;
}
```

**File**: `frontend/src/styles/tokens/shadows.css`

```css
:root {
  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.1);
  --shadow-md: 0 4px 6px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.1);
}
```

**File**: `frontend/src/styles/tokens/radius.css`

```css
:root {
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 16px;
}
```

### Phase 2: Consolidate Theme Files

**File**: `frontend/src/styles/themes/dark.css`

Merge all dark theme files into a single comprehensive file:

```css
/* Dark Theme - Consolidated */

.dark {
  /* Backgrounds */
  --bg-primary: var(--dark-bg-primary);
  --bg-secondary: var(--dark-bg-secondary);
  
  /* Text Colors */
  --text-primary: var(--dark-text-primary);
  --text-secondary: var(--dark-text-secondary);
  
  /* Borders */
  --border-color: var(--dark-border);
  --border-color-light: var(--dark-border-light);
  
  /* Icons */
  --icon-color: var(--dark-icon);
  --icon-color-light: var(--dark-icon-light);
}

/* Apply dark theme to all elements */
.dark {
  background-color: var(--bg-primary);
  color: var(--text-primary);
}

.dark .card,
.dark .panel {
  background-color: var(--bg-secondary);
  border-color: var(--border-color);
}

.dark .header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  opacity: 0.95;
}

/* ... more dark theme styles ... */
```

**File**: `frontend/src/styles/themes/light.css`

```css
/* Light Theme - Consolidated */

:root {
  /* Backgrounds */
  --bg-primary: var(--light-bg-primary);
  --bg-secondary: var(--light-bg-secondary);
  
  /* Text Colors */
  --text-primary: var(--light-text-primary);
  --text-secondary: var(--light-text-secondary);
  
  /* Borders */
  --border-color: var(--light-border);
  --border-color-light: var(--light-border-light);
  
  /* Icons */
  --icon-color: var(--light-icon);
  --icon-color-light: var(--light-icon-light);
}

/* ... light theme styles ... */
```

### Phase 3: Component Styles

Move component-specific styles to scoped styles in components:

**Example**: `frontend/src/components/APIConfigNew/index.vue`

```vue
<style scoped>
.api-config-page {
  padding: 0;
  max-width: 100%;
  margin: 0;
  min-height: 100%;
}

.services-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: var(--spacing-md);
}

@media (max-width: 900px) {
  .services-grid {
    grid-template-columns: 1fr;
    gap: var(--spacing-sm);
  }
}
</style>
```

### Phase 4: Remove Duplicate Files

After consolidation, remove these files:

- `dark-theme-global.css`
- `dark-theme-optimization.css`
- `dark-theme-text-optimization.css`
- `page-header-dark-theme.css`
- `publishing-dark-theme.css`
- `publishing-dark-theme-force.css`
- `profile-dark-theme-fix.css`
- `unified-dark-theme-headers.css`
- `dashboard-stats-layout-fix.css`
- `dashboard-stats-overview-dark-fix.css`
- `dashboard-charts-spacing-fix.css`
- `cost-monitor-light-theme-fix.css`
- `profile-card-header-ultra-fix.css`
- `profile-layout-shift-prevention.css`
- `profile-settings-compact.css`
- `profile-settings-animations.css`
- `profile-responsive.css`
- `profile-enhanced.css`
- `profile-final-polish.css`
- `profile-accessibility.css`

## CSS Variables Usage

### Before (Inline Styles)

```css
.card {
  background-color: #1f2937;
  color: #f3f4f6;
  border: 1px solid #374151;
  border-radius: 12px;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
  padding: 16px;
  margin: 12px;
}
```

### After (CSS Variables)

```css
.card {
  background-color: var(--bg-secondary);
  color: var(--text-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  padding: var(--spacing-md);
  margin: var(--spacing-sm);
}
```

## Scoped Styles Best Practices

### 1. Use Scoped Styles in Components

```vue
<style scoped>
/* Component-specific styles */
.component-name {
  /* styles */
}
</style>
```

### 2. Reference CSS Variables

```css
.component-name {
  background-color: var(--bg-primary);
  color: var(--text-primary);
  padding: var(--spacing-md);
}
```

### 3. Use CSS Variables for Theming

```css
.dark .component-name {
  background-color: var(--dark-bg-primary);
  color: var(--dark-text-primary);
}
```

### 4. Avoid Inline Styles

❌ Bad:
```vue
<div style="background-color: #1f2937; padding: 16px;">
```

✅ Good:
```vue
<div class="component-name">
```

## Import Order

In `frontend/src/styles/index.css`:

```css
/* 1. Design Tokens */
@import './tokens/colors.css';
@import './tokens/spacing.css';
@import './tokens/shadows.css';
@import './tokens/radius.css';
@import './tokens/typography.css';

/* 2. Base Styles */
@import './base/normalize.css';
@import './base/reset.css';
@import './base/typography.css';

/* 3. Layout */
@import './layout/container.css';
@import './layout/grid.css';
@import './layout/spacing.css';
@import './layout/responsive.css';

/* 4. Components */
@import './components/buttons.css';
@import './components/forms.css';
@import './components/cards.css';
@import './components/tables.css';
@import './components/modals.css';
@import './components/navigation.css';
@import './components/page-header.css';
@import './components/stat-card.css';

/* 5. Utilities */
@import './utilities/display.css';
@import './utilities/flexbox.css';
@import './utilities/text.css';
@import './utilities/colors.css';
@import './utilities/borders.css';
@import './utilities/shadows.css';
@import './utilities/animations.css';
@import './utilities/helpers.css';

/* 6. Pages */
@import './pages/dashboard.css';
@import './pages/settings.css';
@import './pages/publishing.css';
@import './pages/profile.css';
@import './pages/data-collection.css';

/* 7. Themes (Last to override) */
@import './themes/theme-base.css';
@import './themes/light.css';
@import './themes/dark.css';
```

## Validation Checklist

- [ ] All colors use CSS variables
- [ ] All spacing uses CSS variables
- [ ] All shadows use CSS variables
- [ ] All border-radius uses CSS variables
- [ ] No inline styles in components
- [ ] No duplicate style definitions
- [ ] All dark theme styles in `themes/dark.css`
- [ ] All light theme styles in `themes/light.css`
- [ ] Component styles are scoped
- [ ] CSS variables are documented
- [ ] Theme switching works correctly
- [ ] No console errors or warnings

## Performance Impact

- **Reduced CSS file size**: Consolidation removes duplicates
- **Faster theme switching**: CSS variables update instantly
- **Better maintainability**: Single source of truth for styles
- **Easier debugging**: Clear style hierarchy

## Migration Path

1. Create new consolidated files
2. Update imports in components
3. Test theme switching
4. Verify all styles work correctly
5. Remove old files
6. Update documentation

## References

- [CSS Variables (Custom Properties)](https://developer.mozilla.org/en-US/docs/Web/CSS/--*)
- [CSS Scoped Styles in Vue](https://vue3.dev/guide/scoped-css.html)
- [BEM Naming Convention](http://getbem.com/)
- [CSS Architecture Best Practices](https://www.smashingmagazine.com/2018/11/css-architecture/)
