import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
// import viteCompression from 'vite-plugin-compression'
// import { VitePWA } from 'vite-plugin-pwa'
import { visualizer } from 'rollup-plugin-visualizer'

// https://vitejs.dev/config/
export default defineConfig({
  // 抑制 CJS 弃用警告
  cjsInterop: true,
  // 依赖优化配置
  optimizeDeps: {
    // 排除 dist-electron 目录，避免扫描 Electron 打包文件
    exclude: ['dist-electron'],
    // 强制预构建这些依赖，解决 ESM 导出问题
    include: [
      '@element-plus/icons-vue',
      'element-plus',
      'vue',
      'vue-router',
      'pinia',
      'axios',
      'dayjs',
      'echarts',
      'vue-echarts'
    ],
    // 强制重新预构建
    force: false
  },
  css: {
    preprocessorOptions: {
      scss: {
        // 使用新的Sass API，解决legacy-js-api警告
        api: 'modern-compiler',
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
      dts: true,
      // 抑制组件命名冲突警告
      directoryAsNamespace: true,
      collapseSamePrefixes: true
    }),
    // 压缩插件暂时禁用以解决兼容性问题
    // viteCompression({
    //   algorithm: 'gzip',
    //   ext: '.gz',
    //   deleteOriginFile: false
    // }),
    // PWA 支持 - 禁用，因为桌面应用不支持 Service Worker
    // VitePWA({
    //   registerType: 'autoUpdate',
    //   workbox: {
    //     globPatterns: ['**/*.{js,css,html,ico,png,svg,webp}'],
    //     maximumFileSizeToCacheInBytes: 5 * 1024 * 1024, // 5 MB
    //     runtimeCaching: [
    //       {
    //         urlPattern: /^https:\/\/fonts\.googleapis\.com\/.*/i,
    //         handler: 'CacheFirst',
    //         options: {
    //           cacheName: 'google-fonts-cache',
    //           expiration: {
    //             maxEntries: 10,
    //             maxAgeSeconds: 60 * 60 * 24 * 365 // 1 year
    //           }
    //         }
    //       },
    //       {
    //         urlPattern: /^https:\/\/fonts\.gstatic\.com\/.*/i,
    //         handler: 'CacheFirst',
    //         options: {
    //           cacheName: 'gstatic-fonts-cache',
    //           expiration: {
    //             maxEntries: 10,
    //             maxAgeSeconds: 60 * 60 * 24 * 365 // 1 year
    //           }
    //         }
    //       }
    //     ]
    //   },
    //   manifest: {
    //     name: 'Autograph.ai Publishing',
    //     short_name: 'Autograph',
    //     description: 'AI-powered content publishing platform',
    //     theme_color: '#667eea',
    //     background_color: '#ffffff',
    //     display: 'standalone',
    //     icons: [
    //       {
    //         src: 'logo.png',
    //         sizes: '192x192',
    //         type: 'image/png'
    //       }
    //     ]
    //   }
    // }),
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
    },
    fs: {
      // 排除 dist-electron 目录
      deny: ['dist-electron']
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
        // 优化代码分割策略 - 为数据采集模块优化
        manualChunks: (id) => {
          // 将 node_modules 分离为 vendor chunk
          if (id.includes('node_modules')) {
            // Element Plus 单独打包
            if (id.includes('element-plus')) {
              return 'element-plus';
            }
            // Vue 核心库单独打包
            if (id.includes('vue') || id.includes('@vue')) {
              return 'vue-core';
            }
            // 其他第三方库
            return 'vendor';
          }
          
          // 数据采集模块单独打包
          if (id.includes('/views/DataCollection/')) {
            return 'data-collection';
          }
          
          // 设置页面模块单独打包
          if (id.includes('/views/Settings/')) {
            return 'settings';
          }
          
          // AI生成模块单独打包
          if (id.includes('/views/AIGeneration/')) {
            return 'ai-generation';
          }
          
          // 发布模块单独打包
          if (id.includes('/views/Publishing/')) {
            return 'publishing';
          }
        },
        entryFileNames: 'js/[name]-[hash].js',
        chunkFileNames: 'js/[name]-[hash].js',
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
    chunkSizeWarningLimit: 2000,
    assetsInlineLimit: 4096,
    target: ['es2020', 'edge88', 'firefox78', 'chrome87', 'safari14']
  },
  base: process.env.NODE_ENV === 'production' ? './' : '/',
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.js'],
    css: {
      modules: {
        classNameStrategy: 'non-scoped'
      }
    }
  }
})