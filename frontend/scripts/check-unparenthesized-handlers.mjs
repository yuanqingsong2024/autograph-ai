#!/usr/bin/env node
/**
 * FIX-R3 机械门禁：扫描全仓 .vue，检测「事件绑定无括号 ⇒ 事件对象污染函数实参」缺陷。
 *
 * ── 缺陷原理（与 FIX-R1 的 C-S2 同型）──────────────────────────────
 *   模板写 `@click="analyzeUrl"`（无括号）时，Vue 会把 MouseEvent 当作第一个实参
 *   传给 `analyzeUrl(forceRefresh = false)` ⇒ `force_refresh` 收到 MouseEvent
 *   ⇒ 请求体里 force_refresh 不是布尔值 ⇒ 后端 422。
 *
 * ── 判据（三段式，缺一不可）──────────────────────────────────────
 *   1) 模板里存在 `@事件[.修饰符]="标识符"` 形式的绑定（**无括号**、无点号、无表达式）；
 *   2) 同文件 script 段里能找到该标识符的**函数定义**，且**第一个形参不是事件名**
 *      （event / $event / e / evt / nativeEvent …）—— 即作者并不想接收事件对象；
 *   3) **且该绑定实际拿到的第一个载荷是 DOM Event 对象**
 *      —— 由「发射方（emitter）」决定：
 *        · 原生 HTML 元素 ⇒ 任何 @事件 都是 DOM Event；
 *        · Element Plus 组件 ⇒ 读其 emits 声明 / 源码 emit 调用的**第一个实参**
 *          （`emit("click", event)` 是事件；`emit("change", value)` 是业务载荷）；
 *        · 本地子组件 ⇒ 解析该子组件源码里的 `emit("evt", 第一个实参)`；
 *        · 无法解析 ⇒ **不判定**（保守，不误报）。
 *
 *   ⇒ 三者同时成立才报错。条件 3 是关键：若发射方交付的是业务载荷
 *     （如 `emit("select", props.item)`），无括号绑定是**正确写法**，不得误报。
 *
 * ── 白名单 ───────────────────────────────────────────────────────
 *   `components/ImageDisplay.vue` 的 `retryLoad(event)`：函数体主动调用
 *   `event?.stopPropagation()`，无括号是**故意的**（加括号会破坏 stopPropagation）。
 *   该文件同时被条件 2 排除（首形参名为 event），白名单只是双保险。
 *
 * 用法：
 *   node scripts/check-unparenthesized-handlers.mjs             # 扫描 frontend/src
 *   node scripts/check-unparenthesized-handlers.mjs --root <dir>
 *   node scripts/check-unparenthesized-handlers.mjs --json      # 机器可读输出
 *   node scripts/check-unparenthesized-handlers.mjs --explain   # 打印被排除项（调参用）
 *
 * 退出码：0 = 通过；1 = 有违规（门禁红）；2 = 用法/IO 错误。
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** 白名单：文件相对路径（POSIX 风格）→ 允许无括号的函数名集合 */
const ALLOWLIST = new Map([
  ["components/ImageDisplay.vue", new Set(["retryLoad"])],
]);

/**
 * 「首形参是事件对象」的合法命名。
 * ⛔ 这些名字出现时说明作者**有意**接收事件对象 ⇒ 无括号绑定正确，不报错。
 */
const EVENT_PARAM_NAMES = new Set([
  "event",
  "$event",
  "e",
  "evt",
  "domEvent",
  "nativeEvent",
  "mouseEvent",
  "keyboardEvent",
  "focusEvent",
  "dragEvent",
  "uiEvent",
]);

export { EVENT_PARAM_NAMES };

/** 判定「事件载荷」还是「业务载荷」 */
const EVENT_PAYLOAD = "event";
const DOMAIN_PAYLOAD = "domain";
const UNKNOWN_PAYLOAD = "unknown";

// ===========================================================================
// 通用工具
// ===========================================================================

/** 递归收集目录下的 .vue 文件（跳过 node_modules 与隐藏目录） */
export function collectVueFiles(root) {
  const out = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      if (entry.name === "node_modules" || entry.name.startsWith(".")) continue;
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.isFile() && entry.name.endsWith(".vue")) out.push(full);
    }
  };
  walk(root);
  return out.sort();
}

/**
 * 把形参列表切成顶层参数名列表（跳过默认值里的嵌套括号/大括号）。
 * 返回 null 表示形参不可解析（如含 destructuring 模式）⇒ 不判定。
 */
export function parseParamNames(paramText) {
  const names = [];
  let depth = 0;
  let current = "";
  const parts = [];
  for (const ch of paramText) {
    if (ch === "(" || ch === "[" || ch === "{") depth += 1;
    else if (ch === ")" || ch === "]" || ch === "}") depth -= 1;
    if (ch === "," && depth === 0) {
      parts.push(current);
      current = "";
    } else {
      current += ch;
    }
  }
  parts.push(current);
  for (const raw of parts) {
    const piece = raw.trim();
    if (!piece) continue;
    if (/^[{[]/.test(piece)) return null; // 解构参数无法用简单名字表达
    // 去掉 TS 类型标注与默认值：foo: number = 1 / foo?: string / foo = 1
    const name = piece.split(":")[0].split("=")[0].trim();
    if (!/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(name)) return null;
    names.push(name);
  }
  return names;
}

/**
 * 从 script 源码里提取「函数名 → 形参名数组」的映射。
 * 支持：function decl / const fn = (...) => / const fn = function (...) /
 *       对象方法简写 `name(args) {`。
 */
export function collectFunctionSignatures(script) {
  const map = new Map();
  const record = (name, paramText) => {
    if (!name) return;
    const names = parseParamNames(paramText);
    if (names === null) {
      if (!map.has(name)) map.set(name, { params: null });
      return;
    }
    if (!map.has(name)) map.set(name, { params: names });
  };

  const fnDeclRe =
    /\b(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(([^)]*)\)/g;
  for (const m of script.matchAll(fnDeclRe)) record(m[1], m[2]);

  const arrowRe =
    /\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=;]+)?=\s*(?:async\s*)?\(([^)]*)\)\s*(?::[^=]+)?=>/g;
  for (const m of script.matchAll(arrowRe)) record(m[1], m[2]);

  const fnExprRe =
    /\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=;]+)?=\s*(?:async\s*)?function\s*\*?\s*\(([^)]*)\)/g;
  for (const m of script.matchAll(fnExprRe)) record(m[1], m[2]);

  const methodRe = /(?:^|[\s,{])([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{/g;
  for (const m of script.matchAll(methodRe)) {
    const name = m[1];
    if (
      ["if", "for", "while", "switch", "catch", "function", "return"].includes(
        name,
      )
    )
      continue;
    record(name, m[2]);
  }

  return map;
}

/**
 * 取出 .vue 的 <template> 段与 <script> 段。
 *
 * ⚠️ 不能用非贪婪正则 `<template>([\s\S]*?)</template>`：SFC 里存在**嵌套**
 * `<template #slot>` 插槽标签（如 `<template #default="{ row }">`），非贪婪匹配会在
 * 第一个 `</template>` 处截断，导致后面几十行模板被漏扫、缺陷逃逸。
 * 这里改为「从根 `<template>` 起，按 `<template` / `</template>` 配对计数」扫描。
 */
export function splitSfc(source) {
  const rootRe = /<template(\s[^>]*)?>/g;
  const rootMatch = rootRe.exec(source);
  let template = "";
  if (rootMatch) {
    const start = rootMatch.index + rootMatch[0].length;
    let depth = 1;
    let cursor = start;
    const openRe = /<template(\s[^>]*)?>/g;
    const closeRe = /<\/template\s*>/g;
    while (depth > 0) {
      openRe.lastIndex = cursor;
      closeRe.lastIndex = cursor;
      const nextOpen = openRe.exec(source);
      const nextClose = closeRe.exec(source);
      if (!nextClose) break;
      if (nextOpen && nextOpen.index < nextClose.index) {
        depth += 1;
        cursor = nextOpen.index + nextOpen[0].length;
      } else {
        depth -= 1;
        cursor = nextClose.index + nextClose[0].length;
        if (depth === 0) template = source.slice(start, nextClose.index);
      }
    }
  }
  const scripts = [
    ...source.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g),
  ].map((m) => m[1]);
  return { template, script: scripts.join("\n") };
}

// ===========================================================================
// 模板侧：提取「无括号」绑定 + 宿主标签
// ===========================================================================

/** 提取模板里「无括号」的事件绑定（值必须是单个标识符） */
export function collectUnparenthesizedBindings(template) {
  const results = [];
  const attrRe = /@([A-Za-z][\w-]*(?:\.[\w-]+)*)\s*=\s*"([^"]*)"/g;
  for (const m of template.matchAll(attrRe)) {
    const value = m[2].trim();
    if (!/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(value)) continue;
    results.push({ event: m[1], handler: value, index: m.index });
  }
  return results;
}

/**
 * 提取每个「无括号绑定」所在的宿主标签名。
 * 用「标签栈」扫描模板，维护当前未闭合的标签栈，取最近的祖先标签。
 */
export function collectBindingHosts(template) {
  const hosts = new Map(); // binding.index → host tag
  const stack = [];
  const tagRe = /<(\/?)([A-Za-z][\w.-]*)((?:"[^"]*"|'[^']*'|[^>"'])*?)(\/?)>/g;
  const attrRe = /@([A-Za-z][\w-]*(?:\.[\w-]+)*)\s*=\s*"([^"]*)"/g;
  for (const m of template.matchAll(tagRe)) {
    const closing = m[1] === "/";
    const tag = m[2];
    const attrs = m[3] || "";
    if (!closing) {
      for (const am of attrs.matchAll(attrRe)) {
        const value = am[2].trim();
        if (!/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(value)) continue;
        hosts.set(m.index, {
          tag,
          event: am[1],
          handler: value,
          hostIndex: m.index,
        });
      }
      if (!m[4]) stack.push(tag);
    } else {
      const idx = stack.lastIndexOf(tag);
      if (idx !== -1) stack.length = idx;
    }
  }
  // 把「宿主标签」按 index 归属给最近的 binding
  const hostList = [...hosts.values()].sort(
    (a, b) => a.hostIndex - b.hostIndex,
  );
  const result = new Map();
  for (const binding of collectUnparenthesizedBindings(template)) {
    let found = null;
    for (const h of hostList) {
      if (h.hostIndex < binding.index) found = h;
      else break;
    }
    result.set(binding.index, found ? found.tag : null);
  }
  return result;
}

// ===========================================================================
// 发射方（emitter）解析：判断某事件交付的第一个载荷是不是 DOM Event
// ===========================================================================

/** 原生 HTML 标签集合（绑定在这些标签上 ⇒ 一定是 DOM Event） */
const NATIVE_TAGS = new Set(
  `a abbr address area article aside audio b base bdi bdo blockquote body br button canvas caption cite code col colgroup data datalist dd del details dfn dialog div dl dt em embed fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 head header hgroup hr html i iframe img input ins kbd label legend li link main map mark menu meta meter nav noscript object ol optgroup option output p param picture pre progress q rp rt ruby s samp script section select slot small source span strong style sub summary sup table tbody td template textarea tfoot th thead time title tr track u ul var video wbr`
    .split(/\s+/)
    .filter(Boolean),
);

/** 判断一个 emit 实参是不是「事件对象」 */
export function classifyPayloadArg(argText) {
  const t = (argText || "").trim();
  if (!t) return UNKNOWN_PAYLOAD;
  if (/instanceof\s+\w*Event/.test(t)) return EVENT_PAYLOAD;
  if (/^\(?\s*[A-Za-z_$][\w$]*\s*\)?\s*(\.|\?\.|$)/.test(t)) {
    const first = t.replace(/^\(?\s*/, "").split(/[.\s,)]/)[0];
    if (EVENT_PARAM_NAMES.has(first)) return EVENT_PAYLOAD;
    return DOMAIN_PAYLOAD;
  }
  if (/^new\s+\w*Event/.test(t)) return EVENT_PAYLOAD;
  return DOMAIN_PAYLOAD;
}

/**
 * 从一个组件源码里，抽取「事件名 → 第一个 emit 实参」的映射。
 *
 * 覆盖的写法：
 *   emit("evt", a, b)            —— 脚本里直接 emit
 *   ctx.emit("evt", a) / this.$emit("evt", a)
 *   table.emit("evt", a)         —— Element Plus 内部用 `xxx.emit(...)`
 *   emit([CHANGE_EVENT], a)      —— 计算属性键
 *   emit(CHANGE_EVENT, a)        —— 裸常量键
 *   emit(`row-${name}`, a, b)    —— 模板字符串键（前缀匹配 row-* / cell-*）
 *   @click="$emit('evt', a)"     —— **在模板里** emit（本地子组件常见写法）
 *
 * ⚠️ Element Plus 大量使用**计算属性键**：`emit([CHANGE_EVENT], value)`。
 * 这里先把 `[CONST_NAME]` 形式的键解析成字符串常量值（从 `constants/event.mjs`
 * 等模块抽取），否则这类 emit 会被漏判成「未知载荷」。
 */
export function collectEmitPayloads(source, constants = {}) {
  const map = new Map();
  const emitRe =
    /(?:\bemit|\$emit|\b[A-Za-z_$][\w$]*\.emit)\s*\(\s*(`[^`]+`|\[[A-Z_][A-Z0-9_]*\]|'[A-Z_][A-Z0-9_]*'|"[A-Z_][A-Z0-9_]*"|[A-Z_][A-Z0-9_]*|\[[^\]]+\]|'[^']+'|"[^"]+")\s*,\s*([^)]*)/g;
  for (const m of source.matchAll(emitRe)) {
    let event = m[1];
    let pattern = false;
    if (event.startsWith("`")) {
      // 模板字符串键：`row-${name}` ⇒ 记录为前缀模式 "row-*"
      const inner = event.slice(1, -1);
      const prefix = inner.split("${")[0];
      if (!prefix) continue;
      event = `${prefix}*`;
      pattern = true;
    } else if (event.startsWith("[")) {
      const name = event.slice(1, -1).replace(/^['"]|['"]$/g, "");
      event = constants[name] ?? event;
    }
    event = event.replace(/^['"]|['"]$/g, "");
    // 裸常量形式：`emit(CHANGE_EVENT, val)` ⇒ 用常量表解析成字符串事件名
    if (/^[A-Z_][A-Z0-9_]*$/.test(event)) {
      event = constants[event] ?? event;
    }
    const args = m[2];
    if (map.has(event)) continue; // 同名多次 emit：取第一次
    const firstArg = args.split(",")[0];
    map.set(event, classifyPayloadArg(firstArg));
    void pattern;
  }
  return map;
}

/**
 * 按事件名查载荷分类；支持 kebab-case ↔ camelCase 互转，以及前缀模式（row-*）。
 */
export function lookupEmitPayload(payloads, event) {
  if (payloads.has(event)) return payloads.get(event);
  // kebab-case → camelCase（Vue 模板里 @tab-change 对应 emit 名 tabChange）
  const camel = event.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
  if (camel !== event && payloads.has(camel)) return payloads.get(camel);
  // 前缀模式：`row-*` 覆盖 row-click / row-contextmenu / row-dblclick
  for (const [key, value] of payloads) {
    if (key.endsWith("*") && event.startsWith(key.slice(0, -1))) return value;
  }
  return undefined;
}

/** 抽取 Element Plus 事件常量表：{ CHANGE_EVENT: "change", ... } */
function loadEpEventConstants(frontendRoot) {
  const base = path.join(
    frontendRoot,
    "node_modules",
    "element-plus",
    "es",
    "constants",
    "event.mjs",
  );
  const constants = {};
  if (!fs.existsSync(base)) return constants;
  try {
    const src = fs.readFileSync(base, "utf8");
    const re = /const\s+([A-Z_][A-Z0-9_]*)\s*=\s*["']([^"']+)["']/g;
    for (const m of src.matchAll(re)) constants[m[1]] = m[2];
  } catch {
    /* 忽略 */
  }
  return constants;
}

/**
 * Element Plus 组件名 → 源码目录名（node_modules/element-plus/es/components/<dir>）。
 *
 * ⛔ 不写成硬编码表：Element Plus 组件多且会增删，硬编码必然漂移
 * （实测 `el-checkbox-group` / `el-input-number` 就曾因漏登记被判成「未知」）。
 * 这里改为**按标签名去掉 el- 前缀去目录里找**，并额外支持
 * 「目录名带连字符 / 组件名带 group、input 等后缀」的常见别名。
 */
const EP_DIR_ALIASES = {
  "radio-group": "radio",
  "radio-button": "radio",
  "time-picker": "date-picker",
  "time-select": "time-picker",
  "checkbox-group": "checkbox",
  "input-number": "input-number",
  "date-picker": "date-picker",
  "tree-select": "select",
  cascader: "cascader",
};

/** 解析 el-* 标签对应的 Element Plus 源码目录名；找不到返回 null */
function resolveEpDir(tag, availableDirs) {
  const base = tag.toLowerCase().replace(/^el-/, "");
  if (availableDirs.has(base)) return base;
  if (EP_DIR_ALIASES[base] && availableDirs.has(EP_DIR_ALIASES[base])) {
    return EP_DIR_ALIASES[base];
  }
  // 目录名可能带 ep- 前缀或不同分隔
  const alt = base.replace(/-/g, "");
  for (const d of availableDirs) {
    if (d.replace(/-/g, "") === alt) return d;
  }
  return null;
}

/** Element Plus 目录内源码的缓存 */
const epSourceCache = new Map();

function loadEpSources(frontendRoot) {
  if (epSourceCache.has(frontendRoot)) return epSourceCache.get(frontendRoot);
  const base = path.join(
    frontendRoot,
    "node_modules",
    "element-plus",
    "es",
    "components",
  );
  const result = new Map();
  if (fs.existsSync(base)) {
    for (const dir of fs.readdirSync(base, { withFileTypes: true })) {
      if (!dir.isDirectory()) continue;
      const srcDir = path.join(base, dir.name, "src");
      if (!fs.existsSync(srcDir)) continue;
      const chunks = [];
      const walk = (d) => {
        for (const f of fs.readdirSync(d, { withFileTypes: true })) {
          const full = path.join(d, f.name);
          if (f.isDirectory()) walk(full);
          else if (f.name.endsWith(".mjs")) {
            try {
              chunks.push(fs.readFileSync(full, "utf8"));
            } catch {
              /* 读不到就跳过 */
            }
          }
        }
      };
      walk(srcDir);
      result.set(dir.name, chunks.join("\n"));
    }
  }
  epSourceCache.set(frontendRoot, result);
  return result;
}

/** Element Plus 组件的事件载荷分类缓存 */
const epPayloadCache = new Map();

function classifyEpPayload(frontendRoot, tag, event) {
  const cacheKey = `${tag}::${event}`;
  if (epPayloadCache.has(cacheKey)) return epPayloadCache.get(cacheKey);
  const dir = resolveEpDir(tag, new Set(loadEpSources(frontendRoot).keys()));
  let result = UNKNOWN_PAYLOAD;
  if (dir) {
    const sources = loadEpSources(frontendRoot);
    const src = sources.get(dir);
    if (src) {
      const payloads = collectEmitPayloads(
        src,
        loadEpEventConstants(frontendRoot),
      );
      const found = lookupEmitPayload(payloads, event);
      if (found !== undefined) {
        result = found;
      } else {
        // emits 校验器形式：`click: (evt) => evt instanceof MouseEvent`
        const validatorRe = new RegExp(
          `['"]?${event.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}['"]?\\s*:\\s*\\(([^)]*)\\)\\s*=>\\s*\\(?([^)]*)\\)?`,
        );
        const vm = src.match(validatorRe);
        if (vm) {
          result = /instanceof\s+\w*Event/.test(vm[2])
            ? EVENT_PAYLOAD
            : DOMAIN_PAYLOAD;
        }
      }
    }
  }
  epPayloadCache.set(cacheKey, result);
  return result;
}

/** 解析本地子组件：标签名 → 组件文件绝对路径 */
function resolveLocalComponent(fromFile, tag, script, frontendRoot) {
  // 1) 优先用 script 里的 import 映射（最可靠）
  const importRe = /import\s+([A-Za-z_$][\w$]*)\s+from\s+(['"])([^'"]+)\2/g;
  for (const m of script.matchAll(importRe)) {
    if (m[1] !== tag) continue;
    const resolved = resolveComponentPath(m[3], fromFile, frontendRoot);
    if (resolved) return resolved;
  }
  // 2) defineAsyncComponent(() => import("./x.vue")) 形式
  const namedAsyncRe =
    /([A-Za-z_$][\w$]*)\s*=\s*defineAsyncComponent\s*\([\s\S]{0,80}?import\s*\(\s*(['"])([^'"]+)\2\s*\)/g;
  for (const m of script.matchAll(namedAsyncRe)) {
    if (m[1] !== tag) continue;
    const resolved = resolveComponentPath(m[3], fromFile, frontendRoot);
    if (resolved) return resolved;
  }
  // 3) 退化：同目录 / src/components 下的同名文件
  const guesses = [
    path.join(path.dirname(fromFile), `${tag}.vue`),
    path.join(frontendRoot, "src", "components", `${tag}.vue`),
    path.join(frontendRoot, "src", "components", tag, "index.vue"),
  ];
  for (const g of guesses) {
    if (fs.existsSync(g) && fs.statSync(g).isFile()) return g;
  }
  return null;
}

/** 把 import specifier 解析成磁盘上的 .vue 绝对路径（支持 @/ 别名与相对路径） */
function resolveComponentPath(spec, fromFile, frontendRoot) {
  let abs;
  if (spec.startsWith(".")) {
    abs = path.resolve(path.dirname(fromFile), spec);
  } else if (spec.startsWith("@/")) {
    abs = path.join(frontendRoot, "src", spec.slice(2));
  } else {
    return null;
  }
  const candidates = [abs, `${abs}.vue`, path.join(abs, "index.vue")];
  for (const c of candidates) {
    if (fs.existsSync(c) && fs.statSync(c).isFile()) return c;
  }
  return null;
}

/** 本地组件源码缓存 */
const localSourceCache = new Map();

function loadLocalPayloads(absPath) {
  if (localSourceCache.has(absPath)) return localSourceCache.get(absPath);
  let payloads = new Map();
  try {
    const src = fs.readFileSync(absPath, "utf8");
    // 脚本段 + 模板段都要扫：本地子组件常在**模板里**写 `@click="$emit('evt', arg)"`
    const { template, script } = splitSfc(src);
    payloads = collectEmitPayloads(script);
    for (const [k, v] of collectEmitPayloads(template)) {
      if (!payloads.has(k)) payloads.set(k, v);
    }
  } catch {
    /* 读不到 ⇒ 空 */
  }
  localSourceCache.set(absPath, payloads);
  return payloads;
}

// ===========================================================================
// 核心扫描
// ===========================================================================

/**
 * 判定某个绑定「实际交付的第一个载荷」是不是 DOM Event。
 * @returns {string} EVENT_PAYLOAD / DOMAIN_PAYLOAD / UNKNOWN_PAYLOAD
 */
export function classifyBindingPayload({
  tag,
  event,
  fromFile,
  script,
  frontendRoot,
}) {
  if (!tag) return UNKNOWN_PAYLOAD;
  const lower = tag.toLowerCase();
  if (NATIVE_TAGS.has(lower)) return EVENT_PAYLOAD;
  if (lower.startsWith("el-")) {
    const base = event.split(".")[0];
    return classifyEpPayload(frontendRoot, lower, base);
  }
  const abs = resolveLocalComponent(fromFile, tag, script, frontendRoot);
  if (!abs) return UNKNOWN_PAYLOAD;
  const payloads = loadLocalPayloads(abs);
  const found = lookupEmitPayload(payloads, event);
  return found === undefined ? UNKNOWN_PAYLOAD : found;
}

/**
 * 扫描单个文件，返回 { violations, skipped }。
 */
export function scanFile(absPath, relPath, frontendRoot) {
  const source = fs.readFileSync(absPath, "utf8");
  const { template, script } = splitSfc(source);
  if (!template) return { violations: [], skipped: [] };

  const bindings = collectUnparenthesizedBindings(template);
  if (bindings.length === 0) return { violations: [], skipped: [] };

  const hosts = collectBindingHosts(template);
  const signatures = collectFunctionSignatures(script);
  const allowed = ALLOWLIST.get(relPath) || new Set();
  const violations = [];
  const skipped = [];

  for (const binding of bindings) {
    const hostTag = hosts.get(binding.index) || null;
    const base = {
      file: relPath,
      line: source.slice(0, binding.index).split("\n").length,
      event: binding.event,
      handler: binding.handler,
      hostTag,
    };

    if (allowed.has(binding.handler)) {
      skipped.push({ ...base, reason: "白名单（有意为之的无括号绑定）" });
      continue;
    }
    const sig = signatures.get(binding.handler);
    if (!sig) {
      skipped.push({
        ...base,
        reason: "同文件内找不到函数定义（外部注入/组合式函数）",
      });
      continue;
    }
    if (sig.params === null) {
      skipped.push({ ...base, reason: "形参为解构写法，无法判定" });
      continue;
    }
    if (sig.params.length === 0) {
      skipped.push({ ...base, reason: "函数无形参，事件对象传进去也无害" });
      continue;
    }
    const first = sig.params[0];
    if (EVENT_PARAM_NAMES.has(first)) {
      skipped.push({
        ...base,
        reason: `首形参名为 ${first}（作者有意接收事件对象）`,
      });
      continue;
    }
    const payload = classifyBindingPayload({
      tag: hostTag,
      event: binding.event.split(".")[0],
      fromFile: absPath,
      script,
      frontendRoot,
    });
    if (payload === DOMAIN_PAYLOAD) {
      skipped.push({
        ...base,
        reason: "发射方交付的是业务载荷（非 DOM Event），无括号绑定正确",
      });
      continue;
    }
    if (payload === UNKNOWN_PAYLOAD) {
      skipped.push({ ...base, reason: "无法确定发射方载荷（保守不判定）" });
      continue;
    }
    violations.push({ ...base, params: sig.params });
  }
  return { violations, skipped };
}

/** 扫描整个根目录 */
export function scanRoot(root, frontendRoot = root) {
  const files = collectVueFiles(root);
  const violations = [];
  const skipped = [];
  for (const abs of files) {
    const rel = path.relative(root, abs).split(path.sep).join("/");
    const r = scanFile(abs, rel, frontendRoot);
    violations.push(...r.violations);
    skipped.push(...r.skipped);
  }
  return { files, violations, skipped };
}

// ===========================================================================
// CLI
// ===========================================================================

function parseArgs(argv) {
  const opts = { root: null, json: false, explain: false };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === "--root") opts.root = argv[i + 1];
    else if (argv[i] === "--json") opts.json = true;
    else if (argv[i] === "--explain") opts.explain = true;
    else if (argv[i] === "--help" || argv[i] === "-h") opts.help = true;
  }
  return opts;
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    console.log(
      "用法: node scripts/check-unparenthesized-handlers.mjs [--root <dir>] [--json] [--explain]",
    );
    return 0;
  }
  const frontendRoot = path.resolve(__dirname, "..");
  const defaultRoot = path.join(frontendRoot, "src");
  const root = opts.root ? path.resolve(opts.root) : defaultRoot;
  if (!fs.existsSync(root)) {
    console.error(`扫描根目录不存在: ${root}`);
    return 2;
  }

  const { files, violations, skipped } = scanRoot(root, frontendRoot);

  if (opts.json) {
    console.log(
      JSON.stringify(
        { root, scanned: files.length, violations, skipped },
        null,
        2,
      ),
    );
    return violations.length > 0 ? 1 : 0;
  }

  console.log(
    `[FIX-R3 门禁] 扫描 ${files.length} 个 .vue 文件（根目录: ${root}）`,
  );
  if (opts.explain) {
    console.log(`\n— 已排除 ${skipped.length} 项 —`);
    for (const s of skipped) {
      console.log(
        `   ${s.file}:${s.line} @${s.event}="${s.handler}" → ${s.reason}`,
      );
    }
  }
  if (violations.length === 0) {
    console.log("✅ 未发现「无括号事件绑定污染函数实参」缺陷");
    return 0;
  }
  console.error(
    `❌ 发现 ${violations.length} 处「无括号事件绑定 ⇒ 事件对象污染实参」缺陷：`,
  );
  for (const v of violations) {
    console.error(
      `   ${v.file}:${v.line}  <${v.hostTag ?? "?"}> @${v.event}="${v.handler}"  →  ${v.handler}(${v.params.join(", ")})`,
    );
    console.error(
      `      修法：模板写 @${v.event}="${v.handler}()"，或在函数内加形参类型防御`,
    );
  }
  return 1;
}

if (
  process.argv[1] &&
  fileURLToPath(import.meta.url) === path.resolve(process.argv[1])
) {
  process.exit(main());
}
