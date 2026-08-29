# Hot Topic Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Analyze already-collected trending topics with the existing AI provider stack and return traceable SEO/GEO recommendations without affecting topic availability.

**Architecture:** Add a small service that accepts normalized topic records and asks the existing content generator for structured JSON. Add a protected trending endpoint with degraded responses on provider failure. Add a lightweight frontend action only after the backend contract is tested.

**Tech Stack:** FastAPI, Pydantic, existing ContentGenerator/AIModelManager, Vue 3, Pinia, Vitest, pytest.

## Global Constraints

- Never fetch webpages from the analysis service.
- Preserve each source title and URL in every analysis result.
- Do not introduce CrewAI, LangGraph, or another agent framework.
- Mock AI providers in tests; never call external providers.
- AI failures must not make the trending list unavailable.
- Do not expose API keys or provider secrets in responses.

---

### Task 1: Backend analysis service and tests

**Files:**
- Create: `backend/services/hot_topic_analysis_service.py`
- Create: `backend/tests/services/test_hot_topic_analysis_service.py`

- [ ] Add failing tests for structured successful analysis, empty input, malformed model output, per-topic failure isolation, and provider unavailable.
- [ ] Implement typed input/output models and a service using the existing content generator abstraction.
- [ ] Parse JSON defensively and attach original source title/url to each result.
- [ ] Return explicit `analysis_status` values (`completed`, `partial`, `unavailable`) without raising for expected provider failures.
- [ ] Run focused service tests.

### Task 2: Trending analysis API

**Files:**
- Modify: `backend/routers/trending.py`
- Create: `backend/tests/api/test_hot_topic_analysis_routes.py`

- [ ] Add failing route tests for authenticated success, empty topics, unavailable provider, and malformed request validation.
- [ ] Add `POST /analyze` under the existing trending router and authenticate it with the project’s current dependency.
- [ ] Return structured analyses, provider/model metadata without secrets, and HTTP 200 degraded responses for provider failures.
- [ ] Run route tests and existing trending tests.

### Task 3: Frontend analysis action and display

**Files:**
- Modify: `frontend/src/api/modules/system.ts` or the existing trending API module
- Modify: `frontend/src/stores/hotTopics.ts`
- Modify: `frontend/src/components/HotTopics/HotTopicsPanel.vue`
- Create: `frontend/src/test/hotTopicAnalysis.spec.ts`

- [ ] Add failing tests for invoking analysis, loading state, completed result, and degraded warning.
- [ ] Add a typed API method and store action that sends only currently loaded normalized topics.
- [ ] Add a non-blocking “AI 分析” action and render summary/SEO/GEO suggestions with source links.
- [ ] Keep the original topic list visible while analysis runs or fails.
- [ ] Run Vitest and vue-tsc.

### Task 4: Full verification

**Files:**
- No additional production files unless verification exposes a defect.

- [ ] Run backend full pytest with `MINIO_ENABLED=false`.
- [ ] Run SDK tests.
- [ ] Run frontend vue-tsc, Vitest, ESLint, build, and Playwright.
- [ ] Run `git diff --check` and review secret exposure in new responses.
