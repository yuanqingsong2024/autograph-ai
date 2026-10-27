// 完全独立的 vitest 配置，不继承任何 ESM 依赖
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'node:path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

export default defineConfig({
  plugins: [
    vue(),
    AutoImport({
      resolvers: [ElementPlusResolver()],
      imports: ['vue', 'vue-router', 'pinia'],
      dts: true
    }),
    Components({
      resolvers: [ElementPlusResolver()],
      dts: true,
      // 对齐 vite.config.mjs 的构建配置：RichTextEditor 显式导出、目录命名空间、
      // 折叠同前缀 —— 否则 vitest 会用无 namespace 配置重新生成 components.d.ts，
      // 把扁平短别名写回（覆盖 build 清理过的产物，产生反复 diff 污染）
      exclude: [/[/\\]components[/\\]RichTextEditor[/\\].*/],
      directoryAsNamespace: true,
      collapseSamePrefixes: true
    }),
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
    exclude: ['e2e/**', 'node_modules/**'],
    // element-plus 的 ES 产物会 import .css，必须交给 vite 处理，否则 Node 报 Unknown file extension ".css"
    server: { deps: { inline: [/element-plus/] } },
  },
})
