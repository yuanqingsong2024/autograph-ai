import { enableAutoUnmount } from "@vue/test-utils";
import { afterEach, vi } from "vitest";

enableAutoUnmount(afterEach);

// Mock CSS imports - 解决 ESM 环境下的 CSS 加载问题
vi.mock("element-plus/dist/index.css", () => ({}));
vi.mock("element-plus/theme-chalk/base.css", () => ({}));

// Mock localStorage for Vitest 4 jsdom
const store: Record<string, string> = {};
const mockLocalStorage = {
  getItem: (key: string) => (key in store ? store[key] : null),
  setItem: (key: string, value: string) => {
    store[key] = value;
  },
  removeItem: (key: string) => {
    delete store[key];
  },
  clear: () => {
    for (const k in store) delete store[k];
  },
  key: (i: number) => Object.keys(store)[i] ?? null,
  get length() {
    return Object.keys(store).length;
  },
};

vi.stubGlobal("localStorage", mockLocalStorage);

// Mock window.getComputedStyle required by Vue transitions
vi.stubGlobal("getComputedStyle", () => ({
  getPropertyValue: () => "",
  getPropertyPriority: () => "",
  item: () => "",
  removeProperty: () => "",
  setProperty: () => "",
  length: 0,
  parentRule: null,
  cssText: "",
  display: "",
  opacity: "1",
  transition: "",
  transform: "",
  transitionProperty: "",
  transitionDuration: "",
  transitionTimingFunction: "",
  transitionDelay: "",
}));

// Mock window.matchMedia
vi.stubGlobal("matchMedia", (query: string) => ({
  matches: false,
  media: query,
  onchange: null,
  addListener: () => {},
  removeListener: () => {},
  addEventListener: () => {},
  removeEventListener: () => {},
  dispatchEvent: () => true,
}));

// Mock requestAnimationFrame and cancelAnimationFrame
// 直接赋值而非 vi.stubGlobal：spec 中 vi.restoreAllMocks() 会还原 stub，
// 但测试内残留的 setTimeout 定时器仍会调用 raf，导致 ReferenceError。
// 同时跟踪已调度的 id，在 afterEach 清理，防止测试文件 teardown 后
// Vue nextFrame 的悬挂定时器触发时 requestAnimationFrame 已被还原。
const rafTimerIds = new Set<ReturnType<typeof setTimeout>>();
globalThis.requestAnimationFrame = (cb: FrameRequestCallback) => {
  const id = setTimeout(() => {
    rafTimerIds.delete(id);
    cb(Date.now());
  }, 16);
  rafTimerIds.add(id);
  return id as unknown as number;
};
globalThis.cancelAnimationFrame = (id: number) => {
  rafTimerIds.delete(id as unknown as ReturnType<typeof setTimeout>);
  clearTimeout(id as unknown as ReturnType<typeof setTimeout>);
};

afterEach(() => {
  for (const id of rafTimerIds) clearTimeout(id);
  rafTimerIds.clear();
});

// Mock scrollTo
vi.stubGlobal("scrollTo", () => {});

// Mock window event methods required by Element Plus
const eventListeners: Record<string, Set<EventListener>> = {};

vi.stubGlobal("addEventListener", (type: string, listener: EventListener) => {
  if (!eventListeners[type]) {
    eventListeners[type] = new Set();
  }
  eventListeners[type].add(listener);
});

vi.stubGlobal(
  "removeEventListener",
  (type: string, listener: EventListener) => {
    if (eventListeners[type]) {
      eventListeners[type].delete(listener);
    }
  },
);

vi.stubGlobal("dispatchEvent", (event: Event) => {
  if (eventListeners[event.type]) {
    eventListeners[event.type].forEach((listener) => listener(event));
  }
  return true;
});

// Mock HTMLElement methods
vi.stubGlobal("scrollIntoView", () => {});
vi.stubGlobal("scrollIntoViewIfNeeded", () => {});

// jsdom 未实现 URL.createObjectURL / revokeObjectURL，而 src/utils/download.ts 的 saveAs
// 依赖它（geo store 生成 PDF 报告测试真实调用）。这里只补方法、不替换 URL 构造器，
// 避免破坏其它测试对 new URL(...) 的使用。
// 注意：jsdom 20+ 若命中 `<a download>` 真实下载会抛 "Not implemented"，但本仓库
// download.ts 的 link.click() 在 jsdom 中点击无导航（jsdom 对 click 默认 no-op），
// createElement/appendChild/click 均可安全执行，仅 createObjectURL 缺失会导致 TypeError。
if (typeof URL.createObjectURL !== "function") {
  (
    URL as unknown as { createObjectURL: (blob: Blob) => string }
  ).createObjectURL = (blob: Blob) =>
    `blob:vitest-${Math.random().toString(36).slice(2)}`;
}
if (typeof URL.revokeObjectURL !== "function") {
  (
    URL as unknown as { revokeObjectURL: (url: string) => void }
  ).revokeObjectURL = () => {};
}
