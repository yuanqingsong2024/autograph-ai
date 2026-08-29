# Electron/Vite dependency security upgrade design

## Scope
Assess and remediate frontend Electron/Vite dependency vulnerabilities conservatively. Preserve existing working-tree changes and application behavior.

## Approach
1. Establish the current Node, Electron, Vite, Electron Builder, Vitest, and lockfile baseline.
2. Run npm audit and inspect dependency paths, distinguishing direct and transitive vulnerabilities.
3. Apply only patch/minor security upgrades that remain within the current major versions and are supported by the existing toolchain.
4. Avoid broad dependency refreshes. If a vulnerability requires a major migration, document the affected breaking changes and a staged follow-up plan without forcing that migration now.
5. Validate with audit, production build, Vitest, type checking, lint, and relevant Electron configuration checks where available.

## Compatibility and testing
Electron main/preload IPC, context isolation, OAuth helper, Vite config, Vitest config, CI Node versions, and electron-builder packaging will be reviewed. Existing behavior and unrelated uncommitted changes will not be overwritten. Failures will be reported as baseline/environment failures versus regressions.
