# Electron/Vite Security Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Apply only validated conservative frontend dependency security upgrades and report remaining major migrations.

**Architecture:** Inspect the existing lockfile and audit advisories, update vulnerable direct/transitive packages within compatible major lines, then validate the Vite/Electron build and existing tests. No business-code refactor is planned.

**Tech Stack:** npm, Vite, Electron, electron-builder, Vitest, Vue.

## Global Constraints

- Preserve existing working-tree changes and application behavior.
- Prefer patch/minor upgrades within current major versions.
- Do not perform destructive broad upgrades.
- Document major-version-only remediation instead of forcing it.

---

### Task 1: Baseline and targeted dependency remediation

**Files:**
- Modify: `/Volumes/software/new-code/autograph.ai/frontend/package.json`
- Modify: `/Volumes/software/new-code/autograph.ai/frontend/package-lock.json`

- [ ] Record runtime/tool versions and audit advisories.
- [ ] Use npm update/install only for audited vulnerable packages and compatible latest versions.
- [ ] Inspect the resulting dependency tree and ensure no unrelated manifest churn.

### Task 2: Validate frontend toolchain

**Files:**
- Inspect: `/Volumes/software/new-code/autograph.ai/frontend/vite.config.js`
- Inspect: `/Volumes/software/new-code/autograph.ai/frontend/vitest.config.ts`
- Inspect: `/Volumes/software/new-code/autograph.ai/frontend/electron/main.js`
- Inspect: `/Volumes/software/new-code/autograph.ai/frontend/electron/preload.js`
- Inspect: `/Volumes/software/new-code/autograph.ai/.github/workflows/ci.yml`

- [ ] Run `npm audit`, `npm run build`, `npm test`, `npm run typecheck`, and `npm run lint:ci` from `frontend`.
- [ ] Classify failures as baseline/environment issues or regressions.
- [ ] If configuration changes are required by a selected compatible upgrade, make the smallest targeted edit and rerun affected checks.

### Task 3: Final assessment

**Files:**
- Modify only files required by Tasks 1–2.

- [ ] Capture exact vulnerabilities, fixed versions, unresolved advisories, compatibility concerns, and staged major-migration recommendations.
- [ ] Verify the final diff does not include unrelated changes.
