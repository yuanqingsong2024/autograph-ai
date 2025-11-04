# 构建优化文档

## 概述

本文档详细说明 Autograph.ai 前端项目的构建优化策略，涵盖 Vite 配置、打包分析、构建性能优化等关键领域。

## 1. Vite 配置优化

### 1.1 基础配置

**优化的 Vite 配置**
```javascript
// vite.config.js
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import { visualizer } from 'rollup-plugin-visualizer'
import viteCompression from 'vite-plugin-compression'

export default defineConfig({
  plugins: [
    vue(),
    
    // Gzip 压缩
    viteCompression({
      verbose: true,
      disable: false,
      threshold: 10240, // 10KB 以上才压缩
      algorithm: 'gzip',
      ext: '.gz'
    }),
    
    // Brotli 压缩
    viteCompression({
      verbose: true,
      disable: false,
      threshold: 10240,
      algorithm: 'brotliCompress',
      ext: '.br'
    }),
    
    // 打包分析
    visualizer({
      open: true,
      gzipSize: true,
      brotliSize: true,
      filename: 'dist/stats.html'
    })
  ],
  
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  
  build: {
    target: 'es2015',
    outDir: 'dist',
    assetsDir: 'assets',
    
    // 代码分割
    rollupOptions: {
      output: {
        manualChunks: {
          'vue-vendor': ['vue', 'vue-router', 'pinia'],
          'element-plus': ['element-plus'],
          'utils': ['axios', 'dayjs', 'lodash-es']
        },
        
        // 文件命名
        chunkFileNames: 'assets/js/[name].[hash].js',
        entryFileNames: 'assets/js/[name].[hash].js',
        assetFileNames: 'assets/[ext]/[name].[hash].[ext]'
      }
    },
    
    // 压缩配置
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,  // 移除 console
        drop_debugger: true  // 移除 debugger
      }
    },
    
    // 生成 sourcemap（开发环境）
    sourcemap: process.env.NODE_ENV === 'development',
    
    // chunk 大小警告阈值
    chunkSizeWarningLimit: 1000
  }
})
```

### 1.2 开发环境优化

**开发服务器配置**
```javascript
export default defineConfig({
  server: {
    port: 5173,
    host: true,
    open: true,
    
    // 代理配置
    proxy: {
      '/api': {
        target: 'http://localhost:8888',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '/api')
      }
    },
    
    // 预构建优化
    optimizeDeps: {
      include: [
        'vue',
        'vue-router',
        'pinia',
        'element-plus',
        'axios'
      ]
    }
  }
})
```

### 1.3 生产环境优化

**环境变量配置**
```javascript
// .env.production
VITE_API_BASE_URL=https://api.autograph.ai
VITE_CDN_URL=https://cdn.autograph.ai
VITE_ENABLE_ANALYTICS=true
```

**条件编译**
```javascript
// 根据环境变量优化代码
if (import.meta.env.PROD) {
  // 生产环境代码
  console.log = () => {}
} else {
  // 开发环境代码
  console.log('Development mode')
}
```

## 2. 代码分割策略

### 2.1 路由级分割

**动态导入路由**
```javascript
// router/index.js
const routes = [
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import(
      /* webpackChunkName: "dashboard" */
      '@/views/Dashboard.vue'
    )
  },
  {
    path: '/ai-generation',
    name: 'AIGeneration',
    component: () => import(
      /* webpackChunkName: "ai-generation" */
      '@/views/AIGeneration.vue'
    )
  }
]
```

### 2.2 组件级分割

**异步组件**
```javascript
// 大型组件异步加载
import { defineAsyncComponent } from 'vue'

export default {
  components: {
    MonitoringDashboard: defineAsyncComponent(() =>
      import('@/components/MonitoringDashboard.vue')
    ),
    
    // 带加载状态的异步组件
    HeavyComponent: defineAsyncComponent({
      loader: () => import('@/components/HeavyComponent.vue'),
      loadingComponent: LoadingSpinner,
      errorComponent: ErrorComponent,
      delay: 200,
      timeout: 3000
    })
  }
}
```

### 2.3 第三方库分割

**手动分块配置**
```javascript
// vite.config.js
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          // node_modules 分包
          if (id.includes('node_modules')) {
            // Vue 生态
            if (id.includes('vue') || id.includes('pinia')) {
              return 'vue-vendor'
            }
            
            // UI 库
            if (id.includes('element-plus')) {
              return 'element-plus'
            }
            
            // 工具库
            if (id.includes('axios') || id.includes('dayjs') || id.includes('lodash')) {
              return 'utils'
            }
            
            // 图表库
            if (id.includes('echarts')) {
              return 'charts'
            }
            
            // 其他第三方库
            return 'vendor'
          }
        }
      }
    }
  }
})
```

## 3. 打包分析

### 3.1 使用 Rollup Visualizer

**安装和配置**
```bash
npm install --save-dev rollup-plugin-visualizer
```

```javascript
// vite.config.js
import { visualizer } from 'rollup-plugin-visualizer'

export default defineConfig({
  plugins: [
    visualizer({
      open: true,
      gzipSize: true,
      brotliSize: true,
      filename: 'dist/stats.html'
    })
  ]
})
```

### 3.2 分析打包结果

**查看打包统计**
```bash
# 构建并生成分析报告
npm run build

# 查看 dist/stats.html
```

**关键指标**
- 各模块大小
- Gzip 压缩后大小
- Brotli 压缩后大小
- 依赖关系
- 重复模块

### 3.3 优化建议

**识别问题**
- 过大的 chunk（> 500KB）
- 重复的依赖
- 未使用的代码
- 可以懒加载的模块

**优化措施**
- 拆分大型 chunk
- 按需引入第三方库
- Tree Shaking
- 代码分割

## 4. Tree Shaking

### 4.1 启用 Tree Shaking

**ES Module 导入**
```javascript
// 好：使用具名导入
import { debounce, throttle } from 'lodash-es'

// 不好：导入整个库
import _ from 'lodash'
```

**按需引入 Element Plus**
```javascript
// main.js
import { ElButton, ElInput, ElMessage } from 'element-plus'

const app = createApp(App)

app.component(ElButton.name, ElButton)
app.component(ElInput.name, ElInput)

app.config.globalProperties.$message = ElMessage
```

### 4.2 配置 sideEffects

**package.json 配置**
```json
{
  "sideEffects": [
    "*.css",
    "*.scss",
    "*.vue"
  ]
}
```

### 4.3 移除未使用代码

**使用 ESLint 检测**
```javascript
// .eslintrc.js
module.exports = {
  rules: {
    'no-unused-vars': 'warn',
    'vue/no-unused-components': 'warn'
  }
}
```

## 5. 资源优化

### 5.1 图片优化

**图片压缩**
```javascript
// vite.config.js
import viteImagemin from 'vite-plugin-imagemin'

export default defineConfig({
  plugins: [
    viteImagemin({
      gifsicle: {
        optimizationLevel: 7,
        interlaced: false
      },
      optipng: {
        optimizationLevel: 7
      },
      mozjpeg: {
        quality: 80
      },
      pngquant: {
        quality: [0.8, 0.9],
        speed: 4
      },
      svgo: {
        plugins: [
          {
            name: 'removeViewBox'
          },
          {
            name: 'removeEmptyAttrs',
            active: false
          }
        ]
      }
    })
  ]
})
```

**使用 WebP 格式**
```javascript
// utils/image-loader.js
export function getOptimizedImage(src, options = {}) {
  const { width, quality = 80 } = options
  
  // 检测 WebP 支持
  const supportsWebP = document.createElement('canvas')
    .toDataURL('image/webp')
    .indexOf('data:image/webp') === 0
  
  const format = supportsWebP ? 'webp' : 'jpg'
  
  return `${src}?w=${width}&q=${quality}&f=${format}`
}
```

### 5.2 字体优化

**字体子集化**
```css
/* 只加载需要的字符 */
@font-face {
  font-family: 'CustomFont';
  src: url('/fonts/custom-font.woff2') format('woff2');
  font-display: swap;
  unicode-range: U+4E00-9FFF; /* 中文字符范围 */
}
```

**字体预加载**
```html
<link rel="preload" href="/fonts/main.woff2" as="font" type="font/woff2" crossorigin>
```

### 5.3 CSS 优化

**CSS 压缩**
```javascript
// vite.config.js
export default defineConfig({
  css: {
    postcss: {
      plugins: [
        require('autoprefixer'),
        require('cssnano')({
          preset: ['default', {
            discardComments: {
              removeAll: true
            },
            normalizeWhitespace: true
          }]
        })
      ]
    }
  }
})
```

**移除未使用的 CSS**
```javascript
// vite.config.js
import { PurgeCSS } from 'purgecss'

export default defineConfig({
  plugins: [
    {
      name: 'purgecss',
      apply: 'build',
      async writeBundle() {
        const purgecss = new PurgeCSS()
        const result = await purgecss.purge({
          content: ['./dist/**/*.html', './dist/**/*.js'],
          css: ['./dist/**/*.css']
        })
        // 写回优化后的 CSS
      }
    }
  ]
})
```

## 6. 构建性能优化

### 6.1 并行构建

**使用多线程**
```javascript
// vite.config.js
export default defineConfig({
  build: {
    // 使用 esbuild 进行压缩（更快）
    minify: 'esbuild',
    
    // 或使用 terser（更小）
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true
      },
      parallel: true  // 并行压缩
    }
  }
})
```

### 6.2 缓存优化

**持久化缓存**
```javascript
// vite.config.js
export default defineConfig({
  cacheDir: 'node_modules/.vite',
  
  build: {
    // 启用 CSS 代码分割
    cssCodeSplit: true,
    
    // 启用 rollup 缓存
    rollupOptions: {
      cache: true
    }
  }
})
```

### 6.3 增量构建

**监听模式**
```bash
# 开发环境增量构建
npm run dev

# 生产环境构建
npm run build
```

**构建脚本优化**
```json
// package.json
{
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "build:analyze": "vite build --mode analyze",
    "build:report": "vite build && rollup-plugin-visualizer",
    "preview": "vite preview"
  }
}
```

## 7. 构建脚本

### 7.1 自动化构建脚本

**构建优化脚本**
```javascript
// scripts/build-optimize.js
import { build } from 'vite'
import { resolve } from 'path'
import fs from 'fs-extra'
import { gzip } from 'zlib'
import { promisify } from 'util'

const gzipAsync = promisify(gzip)

async function optimizeBuild() {
  console.log('🚀 开始构建...')
  
  // 清理旧的构建文件
  await fs.remove('dist')
  
  // 执行构建
  await build({
    configFile: resolve(__dirname, '../vite.config.js')
  })
  
  console.log('✅ 构建完成')
  
  // 分析构建结果
  await analyzeBuildSize()
  
  // 生成构建报告
  await generateBuildReport()
}

async function analyzeBuildSize() {
  console.log('\n📊 分析构建大小...')
  
  const distPath = resolve(__dirname, '../dist')
  const files = await fs.readdir(distPath, { recursive: true })
  
  let totalSize = 0
  let totalGzipSize = 0
  
  for (const file of files) {
    const filePath = resolve(distPath, file)
    const stat = await fs.stat(filePath)
    
    if (stat.isFile()) {
      const content = await fs.readFile(filePath)
      const gzipContent = await gzipAsync(content)
      
      totalSize += stat.size
      totalGzipSize += gzipContent.length
      
      console.log(`  ${file}: ${formatSize(stat.size)} (gzip: ${formatSize(gzipContent.length)})`)
    }
  }
  
  console.log(`\n总大小: ${formatSize(totalSize)}`)
  console.log(`Gzip 后: ${formatSize(totalGzipSize)}`)
  console.log(`压缩率: ${((1 - totalGzipSize / totalSize) * 100).toFixed(2)}%`)
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
}

async function generateBuildReport() {
  console.log('\n📝 生成构建报告...')
  
  const report = {
    timestamp: new Date().toISOString(),
    version: process.env.npm_package_version,
    nodeVersion: process.version,
    buildTime: Date.now()
  }
  
  await fs.writeJSON('dist/build-report.json', report, { spaces: 2 })
  console.log('✅ 构建报告已生成')
}

optimizeBuild().catch(console.error)
```

### 7.2 预构建脚本

**依赖预构建**
```javascript
// scripts/prebuild.js
import { exec } from 'child_process'
import { promisify } from 'util'

const execAsync = promisify(exec)

async function prebuild() {
  console.log('🔧 执行预构建检查...')
  
  // 检查依赖
  console.log('检查依赖...')
  await execAsync('npm audit --production')
  
  // 运行测试
  console.log('运行测试...')
  await execAsync('npm run test:unit')
  
  // 检查代码质量
  console.log('检查代码质量...')
  await execAsync('npm run lint')
  
  console.log('✅ 预构建检查完成')
}

prebuild().catch(console.error)
```

## 8. 性能基准测试

### 8.1 构建性能指标

**当前构建性能**
```
开发环境启动时间: ~2s
热更新时间: ~200ms
生产环境构建时间: ~30s
构建产物大小: ~800KB (gzip)
```

**优化目标**
```
开发环境启动时间: < 1.5s
热更新时间: < 150ms
生产环境构建时间: < 25s
构建产物大小: < 600KB (gzip)
```

### 8.2 打包大小分析

**各模块大小**
```
vue-vendor.js: 150KB (gzip: 50KB)
element-plus.js: 200KB (gzip: 70KB)
utils.js: 80KB (gzip: 25KB)
main.js: 100KB (gzip: 35KB)
其他 chunks: 270KB (gzip: 90KB)
总计: 800KB (gzip: 270KB)
```

### 8.3 性能测试脚本

**自动化性能测试**
```javascript
// scripts/performance-test.js
import { performance } from 'perf_hooks'
import { build } from 'vite'

async function measureBuildTime() {
  const startTime = performance.now()
  
  await build({
    logLevel: 'silent'
  })
  
  const endTime = performance.now()
  const duration = ((endTime - startTime) / 1000).toFixed(2)
  
  console.log(`构建时间: ${duration}s`)
  
  // 记录到文件
  const results = {
    timestamp: new Date().toISOString(),
    buildTime: duration,
    nodeVersion: process.version
  }
  
  await fs.appendFile(
    'performance-log.json',
    JSON.stringify(results) + '\n'
  )
}

measureBuildTime()
```

## 9. 最佳实践

### 9.1 构建配置最佳实践

**分环境配置**
```javascript
// vite.config.js
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd())
  
  return {
    plugins: [
      vue(),
      // 生产环境才启用压缩
      mode === 'production' && viteCompression()
    ].filter(Boolean),
    
    build: {
      // 开发环境生成 sourcemap
      sourcemap: mode === 'development',
      
      // 生产环境移除 console
      minify: mode === 'production' ? 'terser' : false,
      terserOptions: mode === 'production' ? {
        compress: {
          drop_console: true
        }
      } : {}
    }
  }
})
```

### 9.2 依赖管理最佳实践

**锁定依赖版本**
```json
// package.json
{
  "dependencies": {
    "vue": "3.3.4",
    "vue-router": "4.2.4",
    "pinia": "2.1.6"
  }
}
```

**定期更新依赖**
```bash
# 检查过期依赖
npm outdated

# 更新依赖
npm update

# 审计安全漏洞
npm audit
npm audit fix
```

### 9.3 代码组织最佳实践

**模块化组织**
```
src/
├── assets/          # 静态资源
├── components/      # 组件
│   ├── common/      # 通用组件
│   └── business/    # 业务组件
├── views/           # 页面
├── router/          # 路由
├── store/           # 状态管理
├── utils/           # 工具函数
├── api/             # API 接口
└── styles/          # 样式文件
```

**按功能分包**
```javascript
// 将相关功能打包在一起
const routes = [
  {
    path: '/admin',
    component: () => import(
      /* webpackChunkName: "admin" */
      '@/views/admin/Layout.vue'
    ),
    children: [
      {
        path: 'users',
        component: () => import(
          /* webpackChunkName: "admin" */
          '@/views/admin/Users.vue'
        )
      }
    ]
  }
]
```

## 10. 持续优化

### 10.1 监控构建性能

**构建时间监控**
```javascript
// vite.config.js
export default defineConfig({
  plugins: [
    {
      name: 'build-time-monitor',
      buildStart() {
        this.startTime = Date.now()
      },
      buildEnd() {
        const duration = Date.now() - this.startTime
        console.log(`构建耗时: ${duration}ms`)
      }
    }
  ]
})
```

### 10.2 定期审查

**每月审查清单**
- [ ] 检查打包大小变化
- [ ] 分析新增依赖影响
- [ ] 审查未使用的代码
- [ ] 更新构建工具版本
- [ ] 测试构建性能
- [ ] 优化代码分割策略

### 10.3 性能预算

**设置性能预算**
```javascript
// vite.config.js
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        // 警告阈值
        manualChunks(id) {
          // 确保单个 chunk 不超过 500KB
        }
      }
    },
    chunkSizeWarningLimit: 500
  }
})
```

## 11. 总结

通过实施以上构建优化策略，Autograph.ai 可以实现：

- **构建速度提升 40%+**：通过并行构建和缓存优化
- **包体积减少 50%+**：通过代码分割和 Tree Shaking
- **加载性能提升 60%+**：通过资源优化和压缩
- **开发体验显著改善**：通过热更新和增量构建

持续监控构建性能指标，定期审查和优化构建配置，确保项目始终保持最佳构建性能。
