import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
// import viteCompression from 'vite-plugin-compression'
import { VitePWA } from 'vite-plugin-pwa'
import { visualizer } from 'rollup-plugin-visualizer'

// https://vitejs.dev/config/
export default defineConfig({
  css: {
    preprocessorOptions: {
      scss: {
        // 使用新的Sass API，解决legacy-js-api警告
        additionalData: `@use "sass:math";`
      }
    }
  },
  plugins: [
    vue({
      template: {
        compilerOptions: {
          // 移除生产环境中的注释
          comments: false
        }
      }
    }),
    AutoImport({
      resolvers: [ElementPlusResolver()],
      imports: [
        'vue',
        'vue-router',
        'pinia',
        '@vueuse/core'
      ],
      dts: true
    }),
    Components({
      resolvers: [ElementPlusResolver()],
      dts: true
    }),
    // 压缩插件暂时禁用以解决兼容性问题
    // viteCompression({
    //   algorithm: 'gzip',
    //   ext: '.gz',
    //   deleteOriginFile: false
    // }),
    // PWA 支持
    VitePWA({
      registerType: 'autoUpdate',
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,webp}'],
        runtimeCaching: [
          {
            urlPattern: /^https:\/\/fonts\.googleapis\.com\/.*/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'google-fonts-cache',
              expiration: {
                maxEntries: 10,
                maxAgeSeconds: 60 * 60 * 24 * 365 // 1 year
              },
              cacheKeyWillBeUsed: async ({ request }) => {
                return `${request.url}?${Date.now()}`;
              }
            }
          },
          {
            urlPattern: /^https:\/\/fonts\.gstatic\.com\/.*/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'gstatic-fonts-cache',
              expiration: {
                maxEntries: 10,
                maxAgeSeconds: 60 * 60 * 24 * 365 // 1 year
              }
            }
          }
        ]
      },
      manifest: {
        name: 'Autograph.ai Publishing',
        short_name: 'Autograph',
        description: 'AI-powered content publishing platform',
        theme_color: '#667eea',
        background_color: '#ffffff',
        display: 'standalone',
        icons: [
          {
            src: 'logo.png',
            sizes: '192x192',
            type: 'image/png'
          }
        ]
      }
    }),
    // 构建分析器
    process.env.ANALYZE && visualizer({
      filename: 'dist/stats.html',
      open: true,
      gzipSize: true,
      brotliSize: true
    })
  ],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    port: 5173,
    strictPort: true,
    host: true,
    open: false,
    proxy: {
      '/api': {
        target: 'http://localhost:8888',
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    sourcemap: false,
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,
        drop_debugger: true
      }
    },
    rollupOptions: {
      output: {
        manualChunks: (id) => {
          // 核心框架
          if (id.includes('vue') || id.includes('pinia') || id.includes('vue-router')) {
            return 'vendor-core';
          }
          // UI 组件库
          if (id.includes('element-plus')) {
            return 'ui-components';
          }
          // 图表库
          if (id.includes('echarts') || id.includes('vue-echarts')) {
            return 'charts';
          }
          // 工具库
          if (id.includes('@vueuse') || id.includes('dayjs') || id.includes('axios')) {
            return 'utils';
          }
          // 设计系统相关
          if (id.includes('/design-system/') || id.includes('/config/')) {
            return 'design-system';
          }
          // 动画相关
          if (id.includes('/utils/') && (
            id.includes('animation') || 
            id.includes('micro-interactions') || 
            id.includes('page-animations')
          )) {
            return 'animations';
          }
          // 主题相关
          if (id.includes('/utils/') && (
            id.includes('theme') || 
            id.includes('brand-consistency')
          )) {
            return 'themes';
          }
          // 响应式相关
          if (id.includes('/utils/') && (
            id.includes('responsive') || 
            id.includes('mobile') || 
            id.includes('tablet') || 
            id.includes('cross-device')
          )) {
            return 'responsive';
          }
          // 样式文件
          if (id.includes('.css') || id.includes('.scss')) {
            return 'styles';
          }
          // node_modules 中的其他包
          if (id.includes('node_modules')) {
            return 'vendor-libs';
          }
        },
        chunkFileNames: (chunkInfo) => {
          const facadeModuleId = chunkInfo.facadeModuleId ? chunkInfo.facadeModuleId.split('/').pop() : 'chunk';
          return `js/[name]-[hash].js`;
        },
        entryFileNames: 'js/[name]-[hash].js',
        assetFileNames: (assetInfo) => {
          const info = assetInfo.name.split('.');
          const ext = info[info.length - 1];
          if (/\.(mp4|webm|ogg|mp3|wav|flac|aac)(\?.*)?$/i.test(assetInfo.name)) {
            return `media/[name]-[hash].${ext}`;
          }
          if (/\.(png|jpe?g|gif|svg|webp|avif)(\?.*)?$/i.test(assetInfo.name)) {
            return `images/[name]-[hash].${ext}`;
          }
          if (/\.(woff2?|eot|ttf|otf)(\?.*)?$/i.test(assetInfo.name)) {
            return `fonts/[name]-[hash].${ext}`;
          }
          return `assets/[name]-[hash].${ext}`;
        }
      }
    },
    chunkSizeWarningLimit: 1000,
    assetsInlineLimit: 4096
  },
  base: process.env.NODE_ENV === 'production' ? './' : '/',
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.js']
  }
})