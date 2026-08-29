import { describe, expect, it } from 'vitest'
import viteConfig from '../../vite.config.mjs'

describe('Vite configuration', () => {
  it('uses ESM-safe paths without deprecated cjsInterop', () => {
    expect(viteConfig).not.toHaveProperty('cjsInterop')
    const aliases = viteConfig.resolve?.alias as Record<string, string>
    expect(aliases['@']).toMatch(/\/src$/)
  })

  it('preserves browser base and Sass modern compiler settings', () => {
    expect(viteConfig.base).toBe('/')
    const scss = viteConfig.css?.preprocessorOptions?.scss as { api?: string }
    expect(scss.api).toBe('modern-compiler')
  })

  it('keeps manual chunk routing semantics', () => {
    const output = viteConfig.build?.rollupOptions?.output as { manualChunks?: (id: string) => string | undefined }
    const manualChunks = output.manualChunks
    expect(typeof manualChunks).toBe('function')
    expect(manualChunks?.('/project/node_modules/vue/index.js')).toBe('vue-core')
    expect(manualChunks?.('/project/src/views/Publishing/index.js')).toBe('publishing')
  })
})
