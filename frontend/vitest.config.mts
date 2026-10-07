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
      dts: true
    }),
  ],
  resolve: {
    alias: {
      '@': resolve(import.meta.dirname, 'src'),
      'vue-echarts': resolve(import.meta.dirname, 'src/test/__mocks__/vue-echarts.ts'),
      'echarts': resolve(import.meta.dirname, 'src/test/__mocks__/echarts.ts'),
      'element-plus/theme-chalk/base.css': resolve(import.meta.dirname, 'src/test/__mocks__/empty.ts'),
      'element-plus/dist/index.css': resolve(import.meta.dirname, 'src/test/__mocks__/empty.ts'),
    }
  },
  optimizeDeps: {
    exclude: ['element-plus']
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
    exclude: ['e2e/**', 'node_modules/**'],
  },
})
