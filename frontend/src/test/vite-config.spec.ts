// @vitest-environment node
// vite.config.mjs 加载依赖 esbuild（Vite 内部），esbuild 要求 TextEncoder 与 Node
// Uint8Array 同 realm；jsdom 环境的 TextEncoder 跨 realm 导致
// "new TextEncoder().encode("") instanceof Uint8Array" 为 false。
// 本测试只检查纯配置对象，不需要 DOM，指定 node 环境运行。
import { describe, expect, it } from "vitest";
import viteConfig from "../../vite.config.mjs";

describe("Vite configuration", () => {
  it("uses ESM-safe paths without deprecated cjsInterop", () => {
    expect(viteConfig).not.toHaveProperty("cjsInterop");
    const aliases = viteConfig.resolve?.alias as Record<string, string>;
    expect(aliases["@"]).toMatch(/\/src$/);
  });

  it("preserves browser base and Sass modern compiler settings", () => {
    expect(viteConfig.base).toBe("/");
    const scss = viteConfig.css?.preprocessorOptions?.scss as { api?: string };
    expect(scss.api).toBe("modern-compiler");
  });

  it("keeps manual chunk routing semantics", () => {
    const output = viteConfig.build?.rollupOptions?.output as {
      manualChunks?: (id: string) => string | undefined;
    };
    const manualChunks = output.manualChunks;
    expect(typeof manualChunks).toBe("function");
    expect(manualChunks?.("/project/node_modules/vue/index.js")).toBe(
      "vue-core",
    );
    expect(manualChunks?.("/project/src/views/Publishing/index.js")).toBe(
      "publishing",
    );
  });
});
