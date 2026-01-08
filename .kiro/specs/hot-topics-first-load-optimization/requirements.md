# Requirements Document

## Introduction

本功能旨在优化热门话题（Hot Topics）首次加载的用户体验。当前问题是用户首次点击"热门话题"按钮时会有明显的加载延迟，即使数据库中已有缓存数据。

根本原因分析：
1. 前端 `useHotTopics` composable 不是全局单例，每次组件挂载都会创建新实例
2. 前端 localStorage 缓存 TTL 只有 5 分钟，过期后需要重新请求
3. 组件挂载时才开始获取数据，没有预加载机制

## Glossary

- **Hot_Topics_System**: 热门话题系统，负责从各平台获取、缓存和展示热门话题数据
- **useHotTopics**: 前端 Vue composable，管理热门话题的获取、缓存和刷新逻辑
- **localStorage_Cache**: 浏览器本地存储缓存，用于持久化热门话题数据
- **Memory_Cache**: 内存缓存，用于在组件实例间共享数据
- **Preload**: 预加载机制，在用户需要数据之前提前获取
- **Cache_TTL**: 缓存有效期（Time To Live）

## Requirements

### Requirement 1

**User Story:** As a user, I want hot topics to load instantly when I click the button, so that I can quickly browse trending content without waiting.

#### Acceptance Criteria

1. WHEN a user clicks the hot topics button AND memory cache contains valid data THEN the Hot_Topics_System SHALL display topics within 50 milliseconds
2. WHEN a user clicks the hot topics button AND memory cache is empty BUT localStorage cache is valid THEN the Hot_Topics_System SHALL display topics within 100 milliseconds
3. WHEN the application starts THEN the Hot_Topics_System SHALL preload hot topics data in the background within 3 seconds of page load
4. WHEN preloading completes THEN the Hot_Topics_System SHALL store data in both memory cache and localStorage cache

### Requirement 2

**User Story:** As a user, I want cached hot topics data to remain available for a reasonable time, so that I don't experience unnecessary loading delays during my session.

#### Acceptance Criteria

1. WHEN hot topics data is cached THEN the Hot_Topics_System SHALL maintain memory cache validity for 30 minutes
2. WHEN hot topics data is cached THEN the Hot_Topics_System SHALL maintain localStorage cache validity for 30 minutes
3. WHEN cache expires THEN the Hot_Topics_System SHALL refresh data in the background without blocking the UI
4. WHEN background refresh fails THEN the Hot_Topics_System SHALL continue displaying stale cached data with a visual indicator

### Requirement 3

**User Story:** As a developer, I want the hot topics state to be shared across all components, so that data is not fetched multiple times unnecessarily.

#### Acceptance Criteria

1. WHEN multiple components use useHotTopics THEN the Hot_Topics_System SHALL share the same data instance across all components
2. WHEN one component triggers a refresh THEN the Hot_Topics_System SHALL update data in all components using the shared state
3. WHEN the user navigates between pages THEN the Hot_Topics_System SHALL preserve cached data in memory

### Requirement 4

**User Story:** As a user, I want to see a loading indicator only when data is truly being fetched, so that I understand the system state accurately.

#### Acceptance Criteria

1. WHEN displaying cached data THEN the Hot_Topics_System SHALL NOT show a loading indicator
2. WHEN fetching fresh data in the background THEN the Hot_Topics_System SHALL display a subtle refresh indicator without blocking content display
3. WHEN an error occurs during fetch THEN the Hot_Topics_System SHALL display an error message while preserving any cached data

### Requirement 5

**User Story:** As a user, I want to view detailed content of hot topics, so that I can understand the topic before using it for content creation.

#### Acceptance Criteria

1. WHEN a topic has description or content data THEN the Hot_Topics_System SHALL display a view detail button for that topic
2. WHEN a user clicks the view detail button THEN the Hot_Topics_System SHALL display a dialog showing the topic title, platform, heat index, and full description
3. WHEN the backend stores topic data THEN the Hot_Topics_System SHALL preserve the description field from RSSHub feed data
4. WHEN the backend returns topic data THEN the Hot_Topics_System SHALL include both description and content fields in the API response

