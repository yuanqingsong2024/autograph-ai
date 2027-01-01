import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { basename, resolve } from "node:path";
import { cpSync, lstatSync } from "node:fs";
import AutoImport from "unplugin-auto-import/vite";
import Components from "unplugin-vue-components/vite";
import { ElementPlusResolver } from "unplugin-vue-components/resolvers";
import { sharedComponentsOptions } from "./components.config.mjs";
// import viteCompression from 'vite-plugin-compression'
// import { VitePWA } from 'vite-plugin-pwa'

// https://vitejs.dev/config/
export default defineConfig({
  // 依赖优化配置
  optimizeDeps: {
    // 排除 dist-electron 目录，避免扫描 Electron 打包文件
    exclude: ["dist-electron"],
    // 强制预构建这些依赖，解决 ESM 导出问题
    include: [
      "@element-plus/icons-vue",
      "element-plus",
      "vue",
      "vue-router",
      "pinia",
      "axios",
      "dayjs",
      "echarts",
      "vue-echarts",
    ],
    // 强制重新预构建
    force: false,
  },
  css: {
    preprocessorOptions: {
      scss: {
        // 使用新的Sass API，解决legacy-js-api警告
        api: "modern-compiler",
        additionalData: `@use "sass:math";`,
      },
    },
  },
  plugins: [
    {
      name: "stage-public-assets",
      apply: "build",
      writeBundle(options) {
        // Static files only: do not ship editor metadata or follow local symlinks.
        if (!options.dir) throw new Error("Missing build directory");
        cpSync(
          resolve(import.meta.dirname || process.cwd(), "public"),
          options.dir,
          {
            recursive: true,
            force: false,
            filter: (path) =>
              !basename(path).startsWith(".") &&
              !lstatSync(path).isSymbolicLink(),
          },
        );
      },
    },
    vue({
      template: {
        compilerOptions: {
          // 移除生产环境中的注释
          comments: false,
        },
      },
    }),
    AutoImport({
      resolvers: [ElementPlusResolver()],
      imports: ["vue", "vue-router", "pinia", "@vueuse/core"],
      dts: true,
    }),
    Components(sharedComponentsOptions),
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
  ],
  resolve: {
    alias: {
      "@": resolve(process.cwd(), "src"),
    },
  },
  server: {
    port: 8455,
    strictPort: true,
    host: true,
    open: false,
    proxy: {
      "/api": {
        target: "http://localhost:8488",
        changeOrigin: true,
      },
    },
    fs: {
      // 排除 dist-electron 目录
      deny: ["dist-electron"],
    },
  },
  build: {
    copyPublicDir: false,
    outDir: "dist",
    assetsDir: "assets",
    sourcemap: false,
    minify: "terser",
    terserOptions: {
      compress: {
        drop_console: true,
        drop_debugger: true,
      },
    },
    rollupOptions: {
      output: {
        // 优化代码分割策略 - 为数据采集模块优化
        manualChunks: (id) => {
          // 将 node_modules 分离为 vendor chunk
          if (id.includes("node_modules")) {
            // Element Plus 单独打包
            if (id.includes("element-plus")) {
              return "element-plus";
            }
            // Vue 核心库单独打包
            if (id.includes("vue") || id.includes("@vue")) {
              return "vue-core";
            }
            // 其他第三方库
            return "vendor";
          }

          // 数据采集模块单独打包
          if (id.includes("/views/DataCollection/")) {
            return "data-collection";
          }

          // 设置页面模块单独打包
          if (id.includes("/views/Settings/")) {
            return "settings";
          }

          // AI生成模块单独打包
          if (id.includes("/views/AIGeneration/")) {
            return "ai-generation";
          }

          // 发布模块单独打包
          if (id.includes("/views/Publishing/")) {
            return "publishing";
          }
        },
        entryFileNames: "js/[name]-[hash].js",
        chunkFileNames: "js/[name]-[hash].js",
        assetFileNames: (assetInfo) => {
          const info = assetInfo.name.split(".");
          const ext = info[info.length - 1];
          if (
            /\.(mp4|webm|ogg|mp3|wav|flac|aac)(\?.*)?$/i.test(assetInfo.name)
          ) {
            return `media/[name]-[hash].${ext}`;
          }
          if (/\.(png|jpe?g|gif|svg|webp|avif)(\?.*)?$/i.test(assetInfo.name)) {
            return `images/[name]-[hash].${ext}`;
          }
          if (/\.(woff2?|eot|ttf|otf)(\?.*)?$/i.test(assetInfo.name)) {
            return `fonts/[name]-[hash].${ext}`;
          }
          return `assets/[name]-[hash].${ext}`;
        },
      },
    },
    chunkSizeWarningLimit: 2000,
    assetsInlineLimit: 4096,
    target: ["es2020", "edge88", "firefox78", "chrome87", "safari14"],
  },
  // web 生产用绝对 base，保证深层路由（/geo/promotion 等）下资源正确加载；
  // Electron 通过 loadFile(file://) 加载，必须用相对 base。
  base: process.env.VITE_ELECTRON === "true" ? "./" : "/",
});
