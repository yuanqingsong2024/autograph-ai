import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import * as fc from 'fast-check'

// 缓存 TTL 常量 (30分钟)
const CACHE_DURATION = 30 * 60 * 1000

// 预加载超时常量 (10秒)
const PRELOAD_TIMEOUT = 10 * 1000

// Mock API - 使用 vi.hoisted 来确保 mock 函数在 vi.mock 之前定义
const { mockGetTopics } = vi.hoisted(() => {
  return {
    mockGetTopics: vi.fn()
  }
})

vi.mock('@/api', () => ({
  default: {
    trending: {
      getTopics: mockGetTopics
    }
  }
}))

import { useHotTopicsStore } from '../hotTopics'
import { useHotTopics } from '@/views/CreationCenter/composables/useHotTopics'

describe('Hot Topics Store - Property Tests', () => {
  beforeEach(() => {
    const pinia = createPinia()
    setActivePinia(pinia)
    vi.clearAllMocks()
    // 重置 mock 为默认行为
    mockGetTopics.mockResolvedValue({
      status: 'success',
      data: {
        topics: [],
        source: 'mock'
      }
    })
    vi.spyOn(localStorage, 'getItem').mockReturnValue(null)
    vi.spyOn(localStorage, 'setItem').mockImplementation(() => {})
    vi.spyOn(localStorage, 'removeItem').mockImplementation(() => {})
  })

  afterEach(() => {
    vi.clearAllMocks()
    vi.restoreAllMocks()
  })

  /**
   * **Feature: hot-topics-first-load-optimization, Property 3: Preload completes within timeout**
   * **Validates: Requirements 1.3, 1.4**
   * 
   * 预加载操作应在 10 秒内完成（成功或失败），并将结果存储到内存和 localStorage
   */
  describe('Property 3: Preload completes within timeout', () => {
    // 生成随机话题数据的 arbitrary
    const topicArbitrary = fc.record({
      id: fc.string({ minLength: 1, maxLength: 20 }),
      title: fc.string({ minLength: 1, maxLength: 100 }),
      platform: fc.constantFrom('weibo', 'zhihu', 'baidu', '36kr', 'ithome'),
      heatIndex: fc.integer({ min: 0, max: 100000 }),
      trend: fc.constantFrom('up', 'down', 'stable'),
      url: fc.constant('https://example.com/topic'),
      rank: fc.integer({ min: 1, max: 100 }),
      description: fc.string({ minLength: 0, maxLength: 500 }),
      content: fc.string({ minLength: 0, maxLength: 1000 })
    })
    const topicsArrayArbitrary = fc.array(topicArbitrary, { minLength: 1, maxLength: 20 })

    it('preload should complete within timeout for any API response time under limit', async () => {
      await fc.assert(
        fc.asyncProperty(
          // API 延迟时间 (0-100ms，模拟正常响应)
          fc.integer({ min: 0, max: 100 }),
          topicsArrayArbitrary,
          async (apiDelay, mockTopics) => {
            // 重置 store
            const pinia = createPinia()
            setActivePinia(pinia)
            
            // 配置 mock - 使用 mockImplementation 动态设置行为
            mockGetTopics.mockImplementation(async () => {
              if (apiDelay > 0) {
                await new Promise(resolve => setTimeout(resolve, apiDelay))
              }
              return {
                status: 'success',
                data: {
                  topics: mockTopics,
                  source: 'mock'
                }
              }
            })
            
            const store = useHotTopicsStore()
            
            // 记录开始时间
            const startTime = Date.now()
            
            // 执行预加载
            await store.preload()
            
            // 记录结束时间
            const endTime = Date.now()
            const duration = endTime - startTime
            
            // 验证：预加载应在 10 秒内完成
            expect(duration).toBeLessThan(PRELOAD_TIMEOUT)
            
            // 验证：预加载标志应被设置
            expect(store.isPreloaded).toBe(true)
            
            // 验证：数据应存储在内存中
            expect(store.topics).toEqual(mockTopics)
            expect(store.hasTopics).toBe(true)
            
            // 验证：lastFetchTime 应被设置
            expect(store.lastFetchTime).not.toBeNull()
            
            return true
          }
        ),
        { numRuns: 50 }
      )
    })

    it('preload should set isPreloaded flag even when API fails', async () => {
      await fc.assert(
        fc.asyncProperty(
          fc.integer({ min: 0, max: 50 }),
          async (apiDelay) => {
            // 重置 store
            const pinia = createPinia()
            setActivePinia(pinia)
            
            // 配置 mock 为失败
            mockGetTopics.mockImplementation(async () => {
              if (apiDelay > 0) {
                await new Promise(resolve => setTimeout(resolve, apiDelay))
              }
              throw new Error('API request failed')
            })
            
            const store = useHotTopicsStore()
            
            // 记录开始时间
            const startTime = Date.now()
            
            // 执行预加载（应该静默失败）
            await store.preload()
            
            // 记录结束时间
            const endTime = Date.now()
            const duration = endTime - startTime
            
            // 验证：预加载应在 10 秒内完成（即使失败）
            expect(duration).toBeLessThan(PRELOAD_TIMEOUT)
            
            // 验证：预加载标志应被设置（即使失败）
            expect(store.isPreloaded).toBe(true)
            
            return true
          }
        ),
        { numRuns: 50 }
      )
    })

    it('preload should use cache when available and skip API call', async () => {
      await fc.assert(
        fc.asyncProperty(
          topicsArrayArbitrary,
          fc.integer({ min: 0, max: CACHE_DURATION - 1 }),
          async (cachedTopics, cacheAge) => {
            // 重置 store
            const pinia = createPinia()
            setActivePinia(pinia)
            
            // 设置有效缓存
            const cacheTimestamp = Date.now() - cacheAge
            const cacheData = { data: cachedTopics, timestamp: cacheTimestamp }
            vi.spyOn(localStorage, 'getItem').mockReturnValue(JSON.stringify(cacheData))
            
            // 配置 mock（不应被调用）- 设置长延迟，如果被调用会超时
            mockGetTopics.mockImplementation(async () => {
              await new Promise(resolve => setTimeout(resolve, 5000))
              return { status: 'success', data: { topics: [], source: 'mock' } }
            })
            
            const store = useHotTopicsStore()
            
            // 记录开始时间
            const startTime = Date.now()
            
            // 执行预加载
            await store.preload()
            
            // 记录结束时间
            const endTime = Date.now()
            const duration = endTime - startTime
            
            // 验证：预加载应在 100ms 内完成（从缓存加载）
            expect(duration).toBeLessThan(100)
            
            // 验证：预加载标志应被设置
            expect(store.isPreloaded).toBe(true)
            
            // 验证：数据应从缓存加载
            expect(store.topics).toEqual(cachedTopics)
            expect(store.dataSource).toBe('cache')
            
            return true
          }
        ),
        { numRuns: 50 }
      )
    })

    it('preload should store data in both memory and localStorage on success', async () => {
      await fc.assert(
        fc.asyncProperty(
          topicsArrayArbitrary,
          async (mockTopics) => {
            // 重置 store
            const pinia = createPinia()
            setActivePinia(pinia)
            
            // 配置 mock
            mockGetTopics.mockResolvedValue({
              status: 'success',
              data: {
                topics: mockTopics,
                source: 'mock'
              }
            })
            
            // 跟踪 localStorage.setItem 调用
            const setItemSpy = vi.spyOn(localStorage, 'setItem')
            vi.spyOn(localStorage, 'getItem').mockReturnValue(null)
            
            const store = useHotTopicsStore()
            
            // 执行预加载
            await store.preload()
            
            // 验证：数据应存储在内存中（与 mock 返回的数据一致）
            expect(store.topics).toEqual(mockTopics)
            expect(store.hasTopics).toBe(mockTopics.length > 0)
            
            // 验证：数据应存储到 localStorage
            expect(setItemSpy).toHaveBeenCalled()
            const lastCall = setItemSpy.mock.calls[setItemSpy.mock.calls.length - 1]
            expect(lastCall[0]).toBe('hot-topics-cache')
            
            const savedData = JSON.parse(lastCall[1])
            expect(savedData.data).toEqual(mockTopics)
            expect(savedData.timestamp).toBeDefined()
            expect(typeof savedData.timestamp).toBe('number')
            
            return true
          }
        ),
        { numRuns: 50 }
      )
    })

    it('preload should not run twice if already preloaded', async () => {
      await fc.assert(
        fc.asyncProperty(
          topicsArrayArbitrary,
          async (mockTopics) => {
            // 重置 store
            const pinia = createPinia()
            setActivePinia(pinia)
            
            // 配置 mock
            mockGetTopics.mockImplementation(async () => {
              await new Promise(resolve => setTimeout(resolve, 10))
              return {
                status: 'success',
                data: {
                  topics: mockTopics,
                  source: 'mock'
                }
              }
            })
            
            const store = useHotTopicsStore()
            
            // 第一次预加载
            await store.preload()
            const firstFetchTime = store.lastFetchTime
            
            // 修改 mock 数据（如果第二次预加载执行，会返回不同的数据）
            mockGetTopics.mockResolvedValue({
              status: 'success',
              data: {
                topics: [{ id: 'new', title: 'New Topic', platform: 'weibo', heatIndex: 100, trend: 'up', url: 'https://example.com', rank: 1 }],
                source: 'mock'
              }
            })
            
            // 第二次预加载（应该跳过）
            await store.preload()
            
            // 验证：数据应该保持不变（第二次预加载被跳过）
            expect(store.topics).toEqual(mockTopics)
            expect(store.lastFetchTime).toBe(firstFetchTime)
            
            return true
          }
        ),
        { numRuns: 50 }
      )
    })
  })

  /**
   * **Feature: hot-topics-first-load-optimization, Property 4: Cache TTL consistency**
   * **Validates: Requirements 2.1, 2.2**
   */
  describe('Property 4: Cache TTL consistency', () => {
    const timeOffsetArbitrary = fc.integer({ min: 0, max: 60 * 60 * 1000 })

    it('cache should be valid within 30 minutes of storage', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 0, max: CACHE_DURATION - 1 }),
          (timeOffset) => {
            const store = useHotTopicsStore()
            store.lastFetchTime = Date.now() - timeOffset
            expect(store.isCacheValid).toBe(true)
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('cache should be invalid after 30 minutes', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: CACHE_DURATION, max: 60 * 60 * 1000 }),
          (timeOffset) => {
            const store = useHotTopicsStore()
            store.lastFetchTime = Date.now() - timeOffset
            expect(store.isCacheValid).toBe(false)
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('cache validity boundary test', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: -1000, max: 1000 }),
          (boundaryOffset) => {
            const store = useHotTopicsStore()
            const exactBoundary = CACHE_DURATION + boundaryOffset
            store.lastFetchTime = Date.now() - exactBoundary
            const expectedValid = exactBoundary < CACHE_DURATION
            expect(store.isCacheValid).toBe(expectedValid)
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('cache should be invalid when lastFetchTime is null', () => {
      const store = useHotTopicsStore()
      store.lastFetchTime = null
      expect(store.isCacheValid).toBe(false)
    })

    it('cacheRemainingTime consistency with isCacheValid', () => {
      fc.assert(
        fc.property(
          timeOffsetArbitrary,
          (timeOffset) => {
            const store = useHotTopicsStore()
            store.lastFetchTime = Date.now() - timeOffset
            const remainingTime = store.cacheRemainingTime
            if (store.isCacheValid) {
              expect(remainingTime).toBeGreaterThan(0)
            } else {
              expect(remainingTime).toBe(0)
            }
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('cacheRemainingTime decreases as time passes', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 0, max: CACHE_DURATION - 1000 }),
          fc.integer({ min: 1, max: 1000 }),
          (baseOffset, additionalOffset) => {
            const store = useHotTopicsStore()
            const now = Date.now()
            store.lastFetchTime = now - baseOffset
            const remainingTime1 = store.cacheRemainingTime
            store.lastFetchTime = now - (baseOffset + additionalOffset)
            const remainingTime2 = store.cacheRemainingTime
            expect(remainingTime2).toBeLessThanOrEqual(remainingTime1)
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('localStorage cache respects 30-minute TTL', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 0, max: 60 * 60 * 1000 }),
          fc.array(
            fc.record({
              id: fc.string({ minLength: 1, maxLength: 10 }),
              title: fc.string({ minLength: 1, maxLength: 50 }),
              platform: fc.constantFrom('weibo', 'zhihu', 'baidu'),
              heatIndex: fc.integer({ min: 0, max: 10000 }),
              trend: fc.constantFrom('up', 'down', 'stable'),
              url: fc.constant('https://example.com'),
              rank: fc.integer({ min: 1, max: 100 })
            }),
            { minLength: 1, maxLength: 5 }
          ),
          (timeOffset, mockTopics) => {
            const store = useHotTopicsStore()
            const cacheTimestamp = Date.now() - timeOffset
            const cacheData = { data: mockTopics, timestamp: cacheTimestamp }
            vi.spyOn(localStorage, 'getItem').mockReturnValue(JSON.stringify(cacheData))
            const loaded = store.loadFromCache()
            const expectedLoaded = timeOffset < CACHE_DURATION
            expect(loaded).toBe(expectedLoaded)
            if (loaded) {
              expect(store.topics).toEqual(mockTopics)
              expect(store.dataSource).toBe('cache')
            }
            return true
          }
        ),
        { numRuns: 100 }
      )
    })
  })

  /**
   * **Feature: hot-topics-first-load-optimization, Property 5: Singleton state sharing**
   * **Validates: Requirements 3.1, 3.2**
   */
  describe('Property 5: Singleton state sharing', () => {
    const topicArbitrary = fc.record({
      id: fc.string({ minLength: 1, maxLength: 20 }),
      title: fc.string({ minLength: 1, maxLength: 100 }),
      platform: fc.constantFrom('weibo', 'zhihu', 'baidu', '36kr', 'ithome'),
      heatIndex: fc.integer({ min: 0, max: 100000 }),
      trend: fc.constantFrom('up', 'down', 'stable'),
      url: fc.webUrl(),
      rank: fc.integer({ min: 1, max: 100 }),
      description: fc.string({ minLength: 0, maxLength: 500 }),
      content: fc.string({ minLength: 0, maxLength: 1000 })
    })
    const topicsArrayArbitrary = fc.array(topicArbitrary, { minLength: 0, maxLength: 50 })

    it('multiple store instances share the same state', () => {
      fc.assert(
        fc.property(topicsArrayArbitrary, (mockTopics) => {
          const store1 = useHotTopicsStore()
          const store2 = useHotTopicsStore()
          store1.topics = mockTopics
          store1.lastFetchTime = Date.now()
          store1.dataSource = 'test'
          expect(store2.topics).toEqual(mockTopics)
          expect(store2.lastFetchTime).toBe(store1.lastFetchTime)
          expect(store2.dataSource).toBe(store1.dataSource)
          return true
        }),
        { numRuns: 100 }
      )
    })

    it('useHotTopics composable shares state with store', () => {
      fc.assert(
        fc.property(topicsArrayArbitrary, (mockTopics) => {
          const store = useHotTopicsStore()
          const composable1 = useHotTopics()
          const composable2 = useHotTopics()
          store.topics = mockTopics
          store.lastFetchTime = Date.now()
          store.dataSource = 'test'
          store.loading = false
          store.error = null
          expect(composable1.topics.value).toEqual(mockTopics)
          expect(composable2.topics.value).toEqual(mockTopics)
          expect(composable1.hasTopics.value).toBe(mockTopics.length > 0)
          return true
        }),
        { numRuns: 100 }
      )
    })

    it('loading state syncs across all instances', () => {
      fc.assert(
        fc.property(fc.boolean(), (loadingState) => {
          const store = useHotTopicsStore()
          const composable1 = useHotTopics()
          const composable2 = useHotTopics()
          store.loading = loadingState
          expect(composable1.loading.value).toBe(loadingState)
          expect(composable2.loading.value).toBe(loadingState)
          return true
        }),
        { numRuns: 100 }
      )
    })

    it('isCacheValid getter consistent across all instances', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 0, max: 60 * 60 * 1000 }),
          (timeOffset) => {
            const store = useHotTopicsStore()
            const composable1 = useHotTopics()
            const composable2 = useHotTopics()
            store.lastFetchTime = Date.now() - timeOffset
            expect(composable1.isCacheValid.value).toBe(store.isCacheValid)
            expect(composable2.isCacheValid.value).toBe(store.isCacheValid)
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('state changes from one composable reflect in all others (Requirements 3.2)', () => {
      fc.assert(
        fc.property(topicsArrayArbitrary, (mockTopics) => {
          const store = useHotTopicsStore()
          const composable1 = useHotTopics()
          const composable2 = useHotTopics()
          const composable3 = useHotTopics()
          
          // 通过 store 直接修改状态（模拟刷新操作的结果）
          store.topics = mockTopics
          store.lastFetchTime = Date.now()
          store.dataSource = 'rsshub'
          store.error = null
          
          // 验证所有 composable 实例都能看到相同的更新
          expect(composable1.topics.value).toEqual(mockTopics)
          expect(composable2.topics.value).toEqual(mockTopics)
          expect(composable3.topics.value).toEqual(mockTopics)
          
          // 验证 hasTopics getter 在所有实例中一致
          const expectedHasTopics = mockTopics.length > 0
          expect(composable1.hasTopics.value).toBe(expectedHasTopics)
          expect(composable2.hasTopics.value).toBe(expectedHasTopics)
          expect(composable3.hasTopics.value).toBe(expectedHasTopics)
          
          // 验证 dataSource 在所有实例中一致
          expect(composable1.dataSource.value).toBe('rsshub')
          expect(composable2.dataSource.value).toBe('rsshub')
          expect(composable3.dataSource.value).toBe('rsshub')
          
          return true
        }),
        { numRuns: 100 }
      )
    })

    it('error state syncs across all instances', () => {
      fc.assert(
        fc.property(
          fc.option(fc.string({ minLength: 1, maxLength: 100 }), { nil: null }),
          (errorMessage) => {
            const store = useHotTopicsStore()
            const composable1 = useHotTopics()
            const composable2 = useHotTopics()
            
            store.error = errorMessage
            
            expect(composable1.error.value).toBe(errorMessage)
            expect(composable2.error.value).toBe(errorMessage)
            return true
          }
        ),
        { numRuns: 100 }
      )
    })

    it('isBackgroundRefreshing state syncs across all instances', () => {
      fc.assert(
        fc.property(fc.boolean(), (refreshingState) => {
          const store = useHotTopicsStore()
          const composable1 = useHotTopics()
          const composable2 = useHotTopics()
          
          store.isBackgroundRefreshing = refreshingState
          
          expect(composable1.isBackgroundRefreshing.value).toBe(refreshingState)
          expect(composable2.isBackgroundRefreshing.value).toBe(refreshingState)
          return true
        }),
        { numRuns: 100 }
      )
    })
  })
})
