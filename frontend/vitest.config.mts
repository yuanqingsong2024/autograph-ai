// 完全独立的 vitest 配置，不继承任何 ESM 依赖
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'node:path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
import { sharedComponentsOptions } from './components.config.mjs'

export default defineConfig({
  plugins: [
    vue(),
    AutoImport({
      resolvers: [ElementPlusResolver()],
      imports: ['vue', 'vue-router', 'pinia'],
      dts: true
    }),
    Components(sharedComponentsOptions),
  ],
  resolve: {
    // 数组 + 正则：只拦截裸 'echarts'，'echarts/core' 等子路径仍解析到真实包
    alias: [
      { find: '@', replacement: resolve(import.meta.dirname, 'src') },
      { find: /^vue-echarts$/, replacement: resolve(import.meta.dirname, 'src/test/__mocks__/vue-echarts.ts') },
      { find: /^echarts$/, replacement: resolve(import.meta.dirname, 'src/test/__mocks__/echarts.ts') },
      { find: 'element-plus/theme-chalk/base.css', replacement: resolve(import.meta.dirname, 'src/test/__mocks__/empty.ts') },
      { find: 'element-plus/dist/index.css', replacement: resolve(import.meta.dirname, 'src/test/__mocks__/empty.ts') },
    ]
  },
  optimizeDeps: {
    exclude: ['element-plus']
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
    // 冷启动抖动：部分用例动态 import 1MB 级页面组件（DataCollection/index.vue、
    // 数据采集页渲染），首次 transform + collect 在冷缓存机器上稳定超过 vitest
    // 默认 5000ms ⇒ 报 "Test timed out" 而非断言失败。在基线 0cc7d86f 上同样可复现，
    // 属环境性超时而非代码缺陷。统一放宽到 20s：只消除抖动，不改变任何断言。
    testTimeout: 20000,
    // vitest 4（权威工具链）不再自动清空 spy 的调用记录：跨用例 mock.calls 会累加。
    // 本仓多个 spec（如 keywordsFanout.spec.ts）在 beforeEach 里只 spy/mockImplementation，
    // 然后断言 mock.calls[0]，隐含「每个用例从零开始」的假设 ⇒ 必须显式开启 clearMocks，
    // 恢复 vitest 1.6 时代的按用例隔离，否则后执行用例读到前序用例的 toast 文案。
    // 注：clearMocks 只清调用记录（mockClear 语义），不清实现，不影响 beforeEach 的 mock 注入。
    clearMocks: true,
    // FE-R1d：全量并发下单个用例的首次 transform + 动态 import（如 defineLazyView
    // 加载整页组件）会明显超过默认 5s，导致「随机某一条超时」的假失败
    // （同一用例单独跑必绿）。这里只放宽超时预算，断言强度不变。
    testTimeout: 20000,
    hookTimeout: 20000,
    exclude: ['e2e/**', 'node_modules/**'],
    // element-plus 的 ES 产物会 import .css，必须交给 vite 处理，否则 Node 报 Unknown file extension ".css"
    server: { deps: { inline: [/element-plus/] } },
  },
})
