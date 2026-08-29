# Topic-to-Content Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users move an analyzed hot topic into CreationCenter, generate an editable draft, and prefill SEO/GEO optimization pages without automatic publishing.

**Architecture:** Store a typed topic draft seed in the existing Pinia workflow store. HotTopicsPanel writes the seed and navigates to the generation tab; AIGenerationTab consumes it without creating fake collection records. SEO and GEO pages consume the same transient context and keep the draft editable. Existing API calls and authentication remain unchanged.

**Tech Stack:** Vue 3, Pinia, TypeScript/JavaScript, existing AI/SEO/GEO APIs, Vitest, Playwright.

## Global Constraints

- Do not auto-publish or create fake collected-data records.
- Preserve original topic title, platform, URL, summary, and analysis suggestions.
- If analysis is unavailable, use the original topic title and content direction.
- If generation or optimization fails, preserve editable user input.
- Do not add database schema changes in this phase.
- Tests must mock API calls and must not call real providers.

---

### Task 1: Add typed workflow draft context

**Files:**
- Modify: `frontend/src/stores/workflow.ts`
- Test: `frontend/src/test/workflow.spec.ts` (create if absent)

- [ ] Add a `TopicDraftSeed` type with source topic, suggested title, summary, keywords, GEO suggestions, and optional generated content.
- [ ] Add `setTopicDraftSeed(seed)` and `consumeTopicDraftSeed()` actions; persist only in existing in-memory workflow state unless the existing persistence mechanism is required for navigation.
- [ ] Add tests for setting, reading, and consuming the seed without changing collection IDs.
- [ ] Run the focused workflow tests.

### Task 2: Connect HotTopicsPanel to CreationCenter generation

**Files:**
- Modify: `frontend/src/components/HotTopics/HotTopicsPanel.vue`
- Modify: `frontend/src/views/CreationCenter/composables/useHotTopics.js`
- Test: `frontend/src/test/hotTopics.spec.ts`

- [ ] Add a visible `使用此热点创作` action in the completed-analysis area and a fallback action for a topic without analysis.
- [ ] Build a seed from the selected topic and current analysis, call `workflowStore.setTopicDraftSeed`, and navigate to `/creation-center?tab=generation`.
- [ ] Keep the existing keyword/collection action unchanged.
- [ ] Add tests for seed contents, navigation, and fallback behavior.
- [ ] Run the focused frontend tests.

### Task 3: Prefill AI GenerationTab and retain source attribution

**Files:**
- Modify: `frontend/src/views/CreationCenter/components/AIGenerationTab.vue`
- Modify: `frontend/src/stores/workflow.ts` only if additional typed result state is needed
- Test: `frontend/src/test/topic-content-workflow.spec.ts`

- [ ] On mount, read and consume the topic seed, fill title/content direction/keywords/platform fields using existing form state, and do not fabricate `source_data_ids`.
- [ ] Include the seed summary and keywords in the existing generation request only through supported form/context fields; preserve compatibility with the current `generateContent` API.
- [ ] Display source topic title and a safe external source link near the draft result.
- [ ] Preserve title/summary/keywords when generation fails.
- [ ] Add unit tests for prefill, generation request mapping, source attribution, and failure preservation.
- [ ] Run focused tests and type checking.

### Task 4: Prefill SEO and GEO optimization pages

**Files:**
- Modify: `frontend/src/views/SEO/Optimize.vue`
- Modify: `frontend/src/views/GEO/GEOOptimize.vue`
- Modify: `frontend/src/stores/seo.ts` or `frontend/src/stores/workflow.ts` only if required for context consumption
- Test: `frontend/src/test/topic-content-workflow.spec.ts`

- [ ] Consume generated content and topic analysis context when pages mount.
- [ ] Prefill SEO content/title/keywords and GEO content/title/platform/enhancement guidance without automatically submitting optimization requests.
- [ ] Keep fields editable and preserve values if an optimization call fails.
- [ ] Add tests for context consumption and no-auto-submit behavior.
- [ ] Run focused tests and vue-tsc.

### Task 5: Add end-to-end workflow coverage

**Files:**
- Modify: `frontend/e2e/auth.spec.ts` only if shared fixtures are extracted
- Create: `frontend/e2e/topic-content-workflow.spec.ts`
- Modify: `frontend/playwright.config.ts` only if a stable fixture is needed

- [ ] Mock authentication, trending topics, analysis, generation, SEO, and GEO APIs with non-secret test data.
- [ ] Verify the user can load a topic, analyze it, click `使用此热点创作`, arrive at generation, and see prefilled fields/source attribution.
- [ ] Verify unavailable analysis still permits creation with the original topic.
- [ ] Verify generation failure leaves the editable seed fields visible.
- [ ] Run Playwright against the local frontend.

### Task 6: Full verification

**Files:**
- No additional production files unless a failed test exposes a defect.

- [ ] Run backend full pytest and SDK tests.
- [ ] Run frontend vue-tsc, Vitest, ESLint, build, and all Playwright tests.
- [ ] Run `git diff --check` and inspect that no secrets or fake records were introduced.
