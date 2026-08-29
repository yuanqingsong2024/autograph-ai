# Trending Resilience Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make trending data collection resilient to RSSHub/platform failures without turning Dashboard requests into 500 responses.

**Architecture:** Keep RSSHub as a source adapter, isolate failures per platform, persist successful results in the existing trending repository, and return stale/degraded data when live collection fails. The frontend will distinguish live, cached, degraded, and mock data. No new agent framework or external queue is introduced in Phase 1.

**Tech Stack:** FastAPI, aiohttp, asyncio, SQLite/PostgreSQL repository, Vue 3, Pinia, Vitest, pytest.

## Global Constraints

- Do not bypass source access controls or scrape authenticated/private data.
- Do not add a large Agent framework in Phase 1.
- Preserve existing API compatibility where possible.
- A single platform failure must not fail the whole trending request.
- Never claim live data when returning stale cache or mock data.
- All external calls require bounded timeouts and bounded retries.
- Tests must mock RSSHub and AI/external services; no real platform writes.

---

### Task 1: Establish trending failure behavior tests

**Files:**
- Create: `backend/tests/services/test_trending_resilience.py`
- Create or modify: `backend/tests/api/test_trending_resilience_routes.py`
- Inspect: `backend/services/trending_service.py`, `backend/routers/trending.py`, `backend/repositories/trending_repository.py`

- [ ] **Step 1: Add failing service tests** for one-platform timeout, partial success, stale cache fallback, and no-cache degraded response. Assert platform failures are represented in result metadata and no exception escapes for expected upstream failures.
- [ ] **Step 2: Add failing route tests** asserting `GET /trending/topics` returns HTTP 200 with `status=degraded` when all sources fail and returns successful topics plus failed-platform metadata when only one source fails.
- [ ] **Step 3: Run the focused tests** with `MINIO_ENABLED=false ./venv/bin/pytest backend/tests/services/test_trending_resilience.py backend/tests/api/test_trending_resilience_routes.py -q`; confirm failures describe the missing resilience behavior.

### Task 2: Harden RSSHub adapter

**Files:**
- Modify: `backend/services/collectors/rsshub_adapter.py`
- Test: `backend/tests/services/test_trending_resilience.py`

- [ ] **Step 1: Add bounded request configuration** with connect timeout 5 seconds, total/read timeout 10 seconds, and at most 2 retries for retryable network/5xx failures.
- [ ] **Step 2: Classify errors** into timeout, HTTP status, connection, and feed-parse failures; return a structured failure result or existing compatible empty result without raising for expected upstream failures.
- [ ] **Step 3: Ensure sessions/responses are closed** on success, timeout, retry exhaustion, and cancellation.
- [ ] **Step 4: Run adapter-focused tests** and verify timeout tests complete within the configured bound.

### Task 3: Add service-level fallback, lock, and degraded metadata

**Files:**
- Modify: `backend/services/trending_service.py`
- Modify: `backend/repositories/trending_repository.py` only where needed for stale/latest reads
- Test: `backend/tests/services/test_trending_resilience.py`

- [ ] **Step 1: Implement per-platform refresh locking** so concurrent requests do not launch duplicate refreshes for the same platform.
- [ ] **Step 2: Preserve successful database data** when a refresh fails; return stale data with `source=cache`, `is_stale=true`, `last_success_at`, and `failed_platforms` metadata.
- [ ] **Step 3: Handle partial success** with successful topics and explicit failed platforms; handle total failure with an empty degraded result instead of raising a 500.
- [ ] **Step 4: Fix metadata accounting** so exceptions from `asyncio.gather(..., return_exceptions=True)` are included in failed-platform state.
- [ ] **Step 5: Add tests for refresh lock and no duplicate concurrent fetches; run all service resilience tests.

### Task 4: Update trending API contract

**Files:**
- Modify: `backend/routers/trending.py`
- Test: `backend/tests/api/test_trending_resilience_routes.py`

- [ ] **Step 1: Define a stable response shape** containing `status`, `topics`, `source`, `is_stale`, `last_success_at`, `failed_platforms`, and `warning` under `data`.
- [ ] **Step 2: Return 200 degraded responses for expected upstream failures** while retaining 4xx responses for invalid platform/input parameters.
- [ ] **Step 3: Make `/trending/status` report cache/source freshness consistently with the service result.
- [ ] **Step 4: Run route tests and existing trending tests.

### Task 5: Update frontend trending state and UI

**Files:**
- Modify: `frontend/src/stores/hotTopics.ts`
- Modify: `frontend/src/components/HotTopics/HotTopicsPanel.vue`
- Test: `frontend/src/test/hotTopics.spec.ts`

- [ ] **Step 1: Add failing store tests** for live data, stale cache, degraded empty response, and mock fallback labeling.
- [ ] **Step 2: Consume the backend response metadata** without treating degraded data as a normal live success.
- [ ] **Step 3: Make manual refresh call the backend refresh endpoint, then reload/observe the result rather than only bypassing local cache.
- [ ] **Step 4: Display source and stale/degraded warning in the panel while preserving existing layout.
- [ ] **Step 5: Run `npm test` and the focused hot topics test.

### Task 6: Verify end-to-end behavior and regression gates

**Files:**
- Modify: `.github/workflows/ci.yml` only if the verified commands are compatible and scope is approved by existing project conventions.
- No production code changes unless required by failed verification.

- [ ] **Step 1: Run backend trending tests plus full backend suite with `MINIO_ENABLED=false`.
- [ ] **Step 2: Run SDK tests.
- [ ] **Step 3: Run frontend `vue-tsc --noEmit`, Vitest, `src` ESLint, and production build.
- [ ] **Step 4: Start local RSSHub/Browserless only when needed and verify a healthy source plus simulated upstream failure behavior.
- [ ] **Step 5: Record remaining limitations, especially platform-specific upstream blocks, without masking them as success.
