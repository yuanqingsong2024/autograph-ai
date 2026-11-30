/**
 * 法务文档（用户协议 / 隐私政策）的渲染与元信息解析。
 *
 * 为什么把 Markdown 渲染放在这里而不是各页面各写一份：
 * 两个页面的排版、消毒白名单、元信息口径必须**完全一致**，
 * 否则「协议页能显示表格、隐私页把表格吞掉」这种漂移会直接变成线上事故。
 *
 * 为什么 html: false：
 * 正文来自 pm 交付的 Markdown，不允许其中出现裸 HTML —— 关掉原始 HTML
 * 让 markdown-it 自行转义，再叠一层 DOMPurify 白名单，双保险。
 * （渲染结果会进 v-html，这是本模块唯一的注入面，必须夹死。）
 *
 * 为什么关掉 fuzzyLink（BUG-LEGAL-01）：
 * 正文里的产品名「Autograph.ai」是一个**裸域名**，linkify-it 的 fuzzyLink
 * 会把它识别成链接并补成 `<a href="http://Autograph.ai">` —— 实测线上
 * /terms 与 /privacy 各 2 处（H1 标题 + 首段），点标题就会把读协议的用户
 * 带去归属未知的站外域名（仿冒/钓鱼风险），且 H1 内含链接不符合标题语义。
 * 关掉 fuzzyLink 后：裸域名一律保持纯文本；带协议的完整 URL（如
 * https://geoautograph.top/terms）与邮箱仍会被 linkify，正文可读性不变。
 */
import MarkdownIt from "markdown-it";
import DOMPurify from "dompurify";

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: false,
  typographer: false,
});

/**
 * 只保留「带协议的完整 URL / 邮箱」的自动识别，关掉「裸域名模糊识别」。
 * fuzzyLink = 给 `foo.com` 这种无协议文本补 http:// 并加链接的那条规则，
 * 正是本缺陷的来源；它是 linkify 实例级开关，因此在这里一次性设死。
 */
md.linkify.set({ fuzzyLink: false });

/**
 * 本产品的对外自称域名。
 *
 * ⚠️ 线上实际域名是 geoautograph.top，`autograph.ai` 只是产品名里出现的字样，
 * 归属不由我们控制 —— 任何指向它的链接都不能出现在协议正文里。
 */
const PRODUCT_DOMAIN = "autograph.ai";

/** 白名单：只保留排版必需的标签，div/span/style 一律不放行 */
const ALLOWED_TAGS = [
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "p",
  "br",
  "hr",
  "strong",
  "em",
  "del",
  "s",
  "a",
  "ul",
  "ol",
  "li",
  "blockquote",
  "code",
  "pre",
  "table",
  "thead",
  "tbody",
  "tr",
  "th",
  "td",
];

const ALLOWED_ATTR = ["href", "title", "target", "rel", "class"];

/**
 * href 是否指向产品自称域名（`autograph.ai` 及其子域）。
 *
 * 判据只取主机名，因此以下写法都会被命中：
 * `http://Autograph.ai`、`https://autograph.ai/terms`、`//www.autograph.ai`、
 * `autograph.ai/x`；而 `https://geoautograph.top`（自有线上域名）不会命中。
 */
function isProductDomainHref(href: string): boolean {
  const raw = (href ?? "").trim();
  if (!raw) return false;
  const host = raw
    // 去协议（http:、mailto: 等）与协议相对前缀 //
    .replace(/^[a-z][a-z0-9+.-]*:/i, "")
    .replace(/^\/\//, "")
    // 取 authority 段：到第一个 / ? # 为止
    .split(/[/?#]/)[0]
    // 去 userinfo（user@）与端口
    .replace(/^[^@]*@/, "")
    .replace(/:\d+$/, "")
    // 去 www. 前缀，最后统一小写
    .replace(/^www\./i, "")
    .toLowerCase();
  return host === PRODUCT_DOMAIN || host.endsWith(`.${PRODUCT_DOMAIN}`);
}

/**
 * 兜底：把指向产品自称域名的 `<a>` 摊平成纯文本（保留可见文字）。
 *
 * 为什么 fuzzyLink:false 之外还要这一层：
 * fuzzyLink 只挡「裸域名自动识别」，挡不住正文里**显式写成链接**的写法
 * （`[Autograph.ai](http://autograph.ai)`）。协议正文一旦出现这种链接，
 * 用户点击同样会被带离站外，而这一风险与它是自动识别还是手写无关。
 * 因此渲染层统一收口：凡是 href 落在 autograph.ai（含子域）的锚点，
 * 一律退化成纯文本。
 *
 * 只在**消毒之后**执行，摊平结果由 sanitize 产出的文本节点组成，不引入新的注入面。
 */
function unwrapProductDomainAnchors(html: string): string {
  // 绝大多数文档不含该域名：先做字符串短路，避免每个协议页都跑一遍 DOM 解析
  if (!new RegExp(PRODUCT_DOMAIN.replace(/\./g, "\\."), "i").test(html)) {
    return html;
  }
  // 非浏览器环境（SSR/Node）没有 DOM：此时保持 sanitize 产物，由下面的兜底不动它
  if (typeof document === "undefined" || !document.createElement) return html;

  const tpl = document.createElement("template");
  tpl.innerHTML = html;
  let changed = false;
  for (const anchor of Array.from(tpl.content.querySelectorAll("a[href]"))) {
    if (!isProductDomainHref(anchor.getAttribute("href") ?? "")) continue;
    // 用子节点替换 <a>：文字保留，链接外壳去掉
    anchor.replaceWith(...Array.from(anchor.childNodes));
    changed = true;
  }
  return changed ? tpl.innerHTML : html;
}

export interface LegalDocMeta {
  /** H1 标题（文档首行 `# xxx`）；缺失时回退为空串，由调用方决定展示口径 */
  title: string;
  /** 版本号（如 v1.0） */
  version: string;
  /** 生效日期（如 2026-11-29 / 2026年11月29日） */
  effectiveDate: string;
  /** 所有 `## ` 二级章节标题，供测试断言「章数与具体章节确实渲染出来了」 */
  sections: string[];
}

/** 把 Markdown 渲染成可直接 v-html 的安全 HTML */
export function renderLegalMarkdown(source: string): string {
  const html = md.render(source ?? "");
  const sanitized = DOMPurify.sanitize(html, {
    ALLOWED_TAGS,
    ALLOWED_ATTR,
    // 文档正文里不应出现脚本类协议，彻底禁掉
    FORBID_TAGS: ["script", "style", "iframe", "object", "embed", "form"],
    FORBID_ATTR: ["style", "onerror", "onload", "onclick"],
  });
  // BUG-LEGAL-01：产品名不得成为站外链接的最后一道闸
  return unwrapProductDomainAnchors(sanitized);
}

/** 取第一个匹配到的捕获组；全部不中则返回空串 */
function firstMatch(source: string, patterns: RegExp[]): string {
  for (const re of patterns) {
    const m = source.match(re);
    if (m && m[1]) return m[1].trim();
  }
  return "";
}

/**
 * 解析文档元信息。
 *
 * pm 的交付格式是 Markdown，版本号 / 生效日期可能写成
 * 「**版本号**：v1.0」「- 版本：1.0」「生效日期：2026-11-29」等多种形态，
 * 这里用宽松正则统一吸收，避免格式微调就整页空白。
 */
export function parseLegalDocMeta(source: string): LegalDocMeta {
  const text = (source ?? "").replace(/\r\n/g, "\n");

  const title = firstMatch(text, [/^\s*#\s+(.+?)\s*$/m]);

  // 捕获组排除 * _ ` 等 Markdown 强调符号：pm 交付里写的是「**版本号：v1.0**」，
  // 若不排除，捕获到的是 "v1.0**"，页面上就会带一串星号。
  const version = firstMatch(text, [
    // **版本号**：v1.0 / 版本：1.0 / 文档版本号：V1.0
    // 排除 ·：pm 有时写成「**版本号：v1.0 · 生效日期：2026-11-29**」同一行
    /(?:文档)?版本(?:号)?\s*[*_`]*\s*[:：]\s*[*_`]*\s*([^\n，,。;；|)）*_`·]+)/,
    // **版本号：v1.0**（冒号在强调符号内部）
    /(?:文档)?版本(?:号)?\s*[:：]\s*([^\n，,。;；|)）*_`·]+)/,
    // 「版本 v1.0」这种无冒号写法
    /(?:文档)?版\s*本\s+(v?\d+(?:\.\d+)*)/i,
  ]);

  const effectiveDate = firstMatch(text, [
    /生效(?:日期|时间)\s*[:：]\s*([^\n，,。;；|)）*_`]+)/,
    /生效(?:日期|时间)\s*[*_`]*\s*[:：]\s*[*_`]*\s*([^\n，,。;；|)）*_`]+)/,
    /(?:发布|更新)(?:日期|时间)\s*[:：]\s*([^\n，,。;；|)）*_`]+)/,
    /(?:发布|更新)(?:日期|时间)\s*[*_`]*\s*[:：]\s*[*_`]*\s*([^\n，,。;；|)）*_`]+)/,
  ]);

  const sections = Array.from(text.matchAll(/^\s*##\s+(.+?)\s*$/gm)).map((m) =>
    m[1].trim(),
  );

  return { title, version, effectiveDate, sections };
}

/**
 * 只在**内部**出现的章节标题特征。
 *
 * pm 的 Markdown 末尾带一节「待人工确认项（对外发布前需业务方补齐）」，
 * 那是给业务方的上线前 checklist（里面写着「后端未发现重置密码接口」
 * 「当前无自助注销接口」这类内部实现状态），**不属于对外协议正文**。
 * 直接渲染会把内部待办暴露给终端用户，因此在渲染层剔除，
 * 而内容文件本身保持 pm 交付原文不动（法务/业务仍可看到完整清单）。
 */
const INTERNAL_SECTION_PATTERNS = [
  /待人工确认/,
  /对外发布前/,
  /发布前需业务方/,
  /^内部/,
  /^附[：:]\s*内部/,
];

/** 章节标题是否属于「只给内部看」的章节 */
export function isInternalSection(title: string): boolean {
  const t = (title ?? "").trim();
  return INTERNAL_SECTION_PATTERNS.some((re) => re.test(t));
}

/**
 * 剔除**正文开头的版本元信息行**。
 *
 * 为什么需要：页面顶部的元信息栏（LegalPage 的 .legal-meta）已经把
 * 「版本号 / 生效日期」标注出来了（A-4）。而 pm 的正文首部也写了
 * `**版本号：v1.0**`、`**生效日期：2026-11-29**` 两行 ——
 * 实测线上页面会出现同一信息重复两遍（浏览器实测 versionWordsInProse = 2）。
 * 这里把正文里**开头连续**的元信息行去掉，让页面只显示一次，
 * 同时正文段落（如「本协议自 2026-11-29 起生效」）原样保留。
 */
export function stripLeadingMetaLines(source: string): string {
  const text = (source ?? "").replace(/\r\n/g, "\n");
  // 判定「整行只承载版本/生效日期」——pm 文档首部和尾部各写了一份同样内容。
  // 注意：正文中的日期引用（如「11.1 本政策当前版本为 v1.0，生效日期为 2026-11-29。」）
  // 不含「版本号：/生效日期：」这种键值形式，因此不会被误删。
  const isMetaOnlyLine = (line: string): boolean => {
    const t = line.trim();
    if (!t || t.startsWith("#")) return false;
    const hasVersionKV = /版本(?:号)?\s*[:：]/.test(t);
    const hasDateKV = /(?:生效日期|生效时间)\s*[:：]/.test(t);
    if (!hasVersionKV && !hasDateKV) return false;
    // 整行必须**只有**这两类键值信息（去掉标记符号后不残留其它句子）
    const residue = t
      .replace(/[*_`]/g, "")
      .replace(/版本(?:号)?\s*[:：]\s*[^\s·,，;；|]+/g, "")
      .replace(/(?:生效日期|生效时间)\s*[:：]\s*[^\s·,，;；|]+/g, "")
      .replace(/[·,，;；|\s]/g, "");
    return residue === "";
  };

  const lines = text.split("\n");
  const kept = lines.filter((line) => !isMetaOnlyLine(line));
  return kept.join("\n").replace(/^\n+/, "");
}

/**
 * 剔除内部章节后再渲染。
 * 以 `## ` 为界切块（保留每块开头的 `## `），丢掉标题命中内部特征的块，
 * 其余内容**原样保留**——不做任何改写、合并或截断。
 */
export function stripInternalSections(source: string): string {
  const text = (source ?? "").replace(/\r\n/g, "\n");
  const chunks = text.split(/(?=^##\s)/m);
  const kept = chunks.filter((chunk) => {
    const heading = chunk.match(/^##\s+(.+)$/m);
    if (!heading) return true; // 前言（H1/版本信息/导语）永不移除
    return !isInternalSection(heading[1]);
  });
  return kept.join("");
}
