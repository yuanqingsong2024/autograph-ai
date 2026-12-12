/**
 * 全屏切换 composable
 *
 * D-S1 根因（2026-12-12 复盘）：
 * 此前 Navbar 直接把 `requestFullscreen()` 当成唯一真相，并在调用成功后**乐观地**
 * 把 `isFullscreen` 置 true；一旦浏览器实际没进全屏（Safari 只有
 * `webkitRequestFullscreen`、iframe 缺 `allowfullscreen`、权限策略拒绝等），
 * 视觉状态（图标切换成「退出全屏」）与真实全屏状态就会分裂，用户看到的是
 * 「提示失败了 / 或者看着像成功但实际没全屏」。
 *
 * 本 composable 的三条硬规则：
 * 1) **厂商前缀兼容**：标准 API 缺失时依次回退 webkit / moz / ms（Safari 走 webkit），
 *    不因为「标准 API 不存在」就判定浏览器不支持。
 * 2) **唯一真相源**：进入/退出后一律读 `fullscreenElement`（含前缀）判定真实状态，
 *    绝不用「请求没抛错」推断已全屏。
 * 3) **三态结果**：`success / rejected / unsupported`，调用方据此给出不同文案，
 *    避免把「浏览器不支持」和「浏览器拒绝」混成一句含糊提示。
 */
import { onMounted, onUnmounted, ref } from "vue";

export type FullscreenFailureReason = "unsupported" | "rejected";

export type FullscreenResult =
  | { ok: true; active: boolean }
  | { ok: false; reason: FullscreenFailureReason; error?: unknown };

/** 带厂商前缀的 Document（Safari/旧 Edge 的字段不在标准类型里） */
interface FullscreenDocument extends Document {
  webkitFullscreenElement?: Element | null;
  mozFullScreenElement?: Element | null;
  msFullscreenElement?: Element | null;
  webkitFullscreenEnabled?: boolean;
  mozFullScreenEnabled?: boolean;
  msFullscreenEnabled?: boolean;
  webkitExitFullscreen?: () => Promise<void> | void;
  mozCancelFullScreen?: () => Promise<void> | void;
  msExitFullscreen?: () => Promise<void> | void;
}

/** 带厂商前缀的 Element */
interface FullscreenElement extends HTMLElement {
  webkitRequestFullscreen?: () => Promise<void> | void;
  mozRequestFullScreen?: () => Promise<void> | void;
  msRequestFullscreen?: () => Promise<void> | void;
}

/** 当前真正处于全屏的元素（标准字段优先，其次前缀字段） */
const readFullscreenElement = (): Element | null => {
  if (typeof document === "undefined") return null;
  const doc = document as FullscreenDocument;
  return (
    doc.fullscreenElement ||
    doc.webkitFullscreenElement ||
    doc.mozFullScreenElement ||
    doc.msFullscreenElement ||
    null
  );
};

/** 浏览器是否允许全屏（含前缀字段；`undefined` 视为允许，交给真实请求去判定） */
const readFullscreenEnabled = (): boolean => {
  if (typeof document === "undefined") return false;
  const doc = document as FullscreenDocument;
  const enabled =
    doc.fullscreenEnabled ??
    doc.webkitFullscreenEnabled ??
    doc.mozFullScreenEnabled ??
    doc.msFullscreenEnabled;
  // 某些环境（jsdom / 老浏览器）没有该字段：不当成「不支持」，交由 request 真实结果判定
  return enabled !== false;
};

export function useFullscreen(target?: () => HTMLElement | null) {
  /** 真实全屏状态（只由 fullscreenElement 推导，不做乐观赋值） */
  const isFullscreen = ref<boolean>(readFullscreenElement() !== null);
  /** 是否支持全屏（供 UI 做「保留降级提示」） */
  const supported = ref<boolean>(readFullscreenEnabled());

  const resolveTarget = (): FullscreenElement | null => {
    const el = (target?.() ?? document.documentElement) as
      | FullscreenElement
      | null;
    return el ?? null;
  };

  /** 从真实状态同步一次（全屏事件、退出后都会调用） */
  const syncState = () => {
    isFullscreen.value = readFullscreenElement() !== null;
    supported.value = readFullscreenEnabled();
  };

  /**
   * 等待一次 fullscreenchange（含前缀事件）。
   *
   * 为什么需要：规范里 requestFullscreen() 的 Promise 在「全屏步骤」完成后 resolve，
   * 但 fullscreenElement 的可见更新与 fullscreenchange 事件派发是随后的任务。
   * 部分浏览器（含 Chromium 的某些版本）在 Promise resolve 时读到的
   * fullscreenElement 仍为 null ⇒ 若直接 syncState() 会把「已进入全屏」误判成
   * active:false，进而让调用方以为失败。这里给一次事件机会，超时则回落读状态。
   */
  const waitForChange = (timeout = 400): Promise<void> =>
    new Promise((resolve) => {
      let done = false;
      const finish = () => {
        if (done) return;
        done = true;
        document.removeEventListener("fullscreenchange", finish);
        document.removeEventListener("webkitfullscreenchange", finish);
        resolve();
      };
      document.addEventListener("fullscreenchange", finish);
      document.addEventListener("webkitfullscreenchange", finish);
      setTimeout(finish, timeout);
    });

  const enter = async (): Promise<FullscreenResult> => {
    const el = resolveTarget();
    if (!el) return { ok: false, reason: "unsupported" };

    // 标准 API → webkit（Safari）→ moz → ms；全部缺失才算不支持
    const request =
      el.requestFullscreen?.bind(el) ??
      el.webkitRequestFullscreen?.bind(el) ??
      el.mozRequestFullScreen?.bind(el) ??
      el.msRequestFullscreen?.bind(el);

    if (!request) {
      supported.value = false;
      return { ok: false, reason: "unsupported" };
    }

    try {
      // 前缀版本可能返回 undefined，统一包成 Promise 再 await
      await Promise.resolve(request());
    } catch (error) {
      syncState();
      return { ok: false, reason: "rejected", error };
    }

    // 不乐观赋值：以 document 的真实状态为准。先等一次 fullscreenchange，
    // 再读 fullscreenElement；若仍未进入全屏则如实返回失败（不谎报成功）。
    await waitForChange();
    syncState();
    if (!isFullscreen.value) {
      return {
        ok: false,
        reason: "rejected",
        error: new Error("浏览器未进入全屏（fullscreenElement 为空）"),
      };
    }
    return { ok: true, active: true };
  };

  const exit = async (): Promise<FullscreenResult> => {
    const doc = document as FullscreenDocument;
    const quit =
      doc.exitFullscreen?.bind(doc) ??
      doc.webkitExitFullscreen?.bind(doc) ??
      doc.mozCancelFullScreen?.bind(doc) ??
      doc.msExitFullscreen?.bind(doc);

    if (!quit) {
      supported.value = false;
      return { ok: false, reason: "unsupported" };
    }

    try {
      await Promise.resolve(quit());
    } catch (error) {
      syncState();
      return { ok: false, reason: "rejected", error };
    }

    await waitForChange();
    syncState();
    if (isFullscreen.value) {
      return {
        ok: false,
        reason: "rejected",
        error: new Error("浏览器未退出全屏（fullscreenElement 仍存在）"),
      };
    }
    return { ok: true, active: false };
  };

  /** 切换：已全屏则退出，否则进入 */
  const toggle = async (): Promise<FullscreenResult> =>
    readFullscreenElement() !== null ? exit() : enter();

  const onChange = () => syncState();

  onMounted(() => {
    // 用户按 Esc、或浏览器/系统接管全屏时，状态必须跟着真实状态走
    document.addEventListener("fullscreenchange", onChange);
    document.addEventListener("webkitfullscreenchange", onChange);
    syncState();
  });

  onUnmounted(() => {
    document.removeEventListener("fullscreenchange", onChange);
    document.removeEventListener("webkitfullscreenchange", onChange);
  });

  return { isFullscreen, supported, toggle, enter, exit, syncState };
}
