/**
 * unplugin-vue-components 共享配置（vite 构建 + vitest 测试双源消除）
 *
 * 历史教训（为什么必须共享）：
 * - vite.config.mjs（build）与 vitest.config.mts（test）曾各自内联一份 Components({...})
 * - vitest 缺 exclude/directoryAsNamespace/collapseSamePrefixes 时，会用无 namespace
 *   配置重新生成 components.d.ts，把扁平短别名写回，覆盖 build 清理过的产物，
 *   产生反复 diff 污染（components.d.ts 反复出现 +17/-1 的根因）
 *
 * 方向甲（本文件）：共享模块 = 单一事实源；vite/vitest 各自 import，杜绝双源漂移
 * - 必须用 .mjs（纯 JS ESM）：.mts 能 import .mjs（vitest 用 esbuild 加载 config），
 *   但 .mjs 不能 import .ts（Node 原生不支持无转译 TS）—— 故选 .mjs
 *
 * 注意：components.d.ts 是构建产物，永不提交（历史 1d8a9826 为 Daniel 本人提交）
 */
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

/** Components({...}) 共享选项 —— 唯一事实源 */
export const sharedComponentsOptions = {
  resolvers: [ElementPlusResolver()],
  dts: true,
  // RichTextEditor 目录中的实现通过 index.js 显式导出，避免与同名根组件重复扫描
  exclude: [/[/\\]components[/\\]RichTextEditor[/\\].*/],
  directoryAsNamespace: true,
  collapseSamePrefixes: true,
}
