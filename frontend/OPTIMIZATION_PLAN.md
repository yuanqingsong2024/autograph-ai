# Protocol: Phase 2 - UI Beautification (Glassmorphism)

Based on the successfully initialized Design System (Phase 1), this phase focuses on applying "Glassmorphism" and "Micro-interactions" to the core layout components to achieve a premium look.

## 1. Goal
Apply the new `glass.css` tokens to the application shell (Sidebar, Navbar) and key visual components to create a depth-rich, modern interface.

## 2. Proposed Changes

### 2.1 Core Layout (`frontend/src/layout`)

#### [MODIFY] `Layout.vue`
- Update `.app-layout` background execution to use new `colors.css` gradients.
- Ensure global content area respects the transparency of overlaying headers.

#### [MODIFY] `components/Sidebar.vue` & `components/Navbar.vue`
- Apply `glass-panel` or `glass-panel-subtle` classes (from `glass.css`).
- Replace hardcoded `rgba` values with CSS variables (e.g., `var(--bg-glass-default)`).
- Add `backdrop-filter` support for all modern browsers.

### 2.2 Component Polish

#### [MODIFY] `PublishHistory.vue`
- Replace inline/local `rgba` styles with `glass.css` tokens.
- Ensure the card hover effects use `var(--shadow-lg)` from `shadows.css`.

### 2.3 Micro-interactions
- Add `transition-all` (from `common.css` or new tokens) to interactive elements in Sidebar/Navbar.
- Implement subtle scale/glow effects on hover for primary actionable items.

## 3. Verification Plan

### Automated
- `npm run dev`: Ensure build passes (critical after `PublishHistory` fix).

### Manual Verification
1. **Glass Effect**: Open the app, scroll content behind the Navbar/Sidebar (if overlay). Verify the blur effect is visible.
2. **Dark Mode**: Switch themes. Verify `var(--bg-glass-*)` adapts correctly (darker glass in dark mode).
3. **Responsiveness**: Check if glass effects persist or gracefully degrade on mobile.
