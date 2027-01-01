/**
 * LEGAL-PAGE-01 · 用户协议 / 隐私政策落地页 + 注册弹窗链接修复
 * 回归用例（覆盖 A-1…A-9、B-1…B-6、C-2）
 *
 * 设计原则同 loginFeedback.spec.ts：每条断言都要**能证伪**。
 *  - 把 /terms 从路由里删掉 → 路由用例转红
 *  - 把协议页正文截断 → 章节标题断言转红
 *  - 把 openLegalDoc 改回 ElMessage.info → 「零 toast」与「提示数量 === 1」双双转红
 *  - 去掉 @click.stop → 勾选态被打回断言转红
 */
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { relative, resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

/* ---------------------------- 依赖 seam ---------------------------- */
const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
const { loginMock, registerMock } = vi.hoisted(() => ({
  loginMock: vi.fn(),
  registerMock: vi.fn(),
}));

vi.mock("vue-router", async (importOriginal) => {
  // 只替换 useRoute/useRouter，保留 createRouter/createWebHistory 等真实实现：
  // 路由用例要导入**真实**的 @/router/index.ts（否则测的是复制品，不是线上配置）。
  const actual = await importOriginal<typeof import("vue-router")>();
  return {
    ...actual,
    useRoute: () => ({ query: {} }),
    useRouter: () => ({ push: pushMock }),
  };
});

vi.mock("@/stores/user", () => ({
  useUserStore: () => ({ login: loginMock, register: registerMock }),
}));

import Login from "@/views/Login.vue";
import TermsView from "@/views/Legal/TermsView.vue";
import PrivacyView from "@/views/Legal/PrivacyView.vue";
import {
  parseLegalDocMeta,
  renderLegalMarkdown,
  stripInternalSections,
} from "@/views/Legal/legal-content";

/**
 * pm 交付的正文原文 —— **受版本控制的副本**（`src/content/legal/pm-source/`）。
 *
 * 2026-11-30 之前这里指向 `workspace/t_pm_legal_docs/`，而 `workspace/` 下的交付物
 * 从未入库（`git cat-file -e develop:workspace/t_pm_legal_docs/user-agreement.md`
 * ⇒ not a valid object name），于是**任何干净克隆上都读不到文件**，这两条用例必以
 * ENOENT 失败。现改为读 `src/content/legal/pm-source/`，并在文件末尾增加
 * 「基准入库守卫」用例，防止基准再次落回未受控路径。
 *
 * 两份正文的关系：`pm-source/*.md` 是权威源，`src/content/legal/*.md` 是渲染副本，
 * 二者必须逐字节一致（见本文件「内容副本与 pm 交付原文逐字一致」用例）。
 * 说明文档：`src/content/legal/README.md`。
 */
const PM_DIR = resolve(__dirname, "../../content/legal/pm-source");
const readPm = (name: string) => readFileSync(resolve(PM_DIR, name), "utf8");
const readSrc = (name: string) =>
  readFileSync(resolve(__dirname, "../../content/legal", name), "utf8");

/* ---------------------- 「基准是否入库」判定工具 ---------------------- */
/**
 * 仓库根目录（`frontend/src/views/__tests__` 往上四级）。
 * 仓库根 = autograph.ai/frontend/../ ，用于把绝对路径换算成 git 相对路径。
 */
const REPO_ROOT = resolve(__dirname, "../../../..");

/** 本机是否有可用的 git 可执行文件（没有时守卫用例显式 skip，绝不静默变绿） */
const GIT_AVAILABLE = (() => {
  try {
    execFileSync("git", ["--version"], { stdio: "pipe" });
    return true;
  } catch {
    return false;
  }
})();

/**
 * 该路径是否被 git 索引跟踪。
 *
 * 为什么不用 `existsSync` 就够：文件存在但未入库，在干净克隆上依然 ENOENT
 * ——本卡要防的正是这种「本地假绿」。`git ls-files --error-unmatch` 在
 * 未跟踪/不存在时以非 0 退出，这里据此返回 false。
 */
function isGitTracked(absPath: string): boolean {
  try {
    execFileSync(
      "git",
      ["ls-files", "--error-unmatch", "--", relative(REPO_ROOT, absPath)],
      { cwd: REPO_ROOT, stdio: "pipe" },
    );
    return true;
  } catch {
    return false;
  }
}

const flush = async () => {
  for (let i = 0; i < 8; i++) await Promise.resolve();
  await new Promise((r) => setTimeout(r, 0));
};

/* ==================================================================== */
describe("A-1/A-8 · 路由：/terms 与 /privacy 存在且未登录可访问", () => {
  it("路由表里有 /terms 与 /privacy，且 requiresAuth 显式为 false", async () => {
    // 直接读真实路由模块（不是复制一份配置），确保测的就是线上生效的那份
    const { default: router } = await import("@/router/index");

    const terms = router.getRoutes().find((r) => r.path === "/terms");
    const privacy = router.getRoutes().find((r) => r.path === "/privacy");

    expect(terms, "/terms 必须注册在路由表里").toBeTruthy();
    expect(privacy, "/privacy 必须注册在路由表里").toBeTruthy();

    // ⛔ 不能是 true，也不能 absence——守卫判断的是 `!== false`
    expect(terms!.meta.requiresAuth).toBe(false);
    expect(privacy!.meta.requiresAuth).toBe(false);
    expect(terms!.meta.title).toBe("用户协议");
    expect(privacy!.meta.title).toBe("隐私政策");
  });

  it("路由懒加载的组件就是能渲染出正文的协议页（不是空壳）", async () => {
    const { default: router } = await import("@/router/index");
    const terms = router.getRoutes().find((r) => r.path === "/terms")!;
    const privacy = router.getRoutes().find((r) => r.path === "/privacy")!;

    type Loader = () => Promise<{ default?: unknown } | unknown>;
    const loadTerms = terms.components!.default as Loader;
    const loadPrivacy = privacy.components!.default as Loader;
    expect(typeof loadTerms).toBe("function");

    const termsMod = (await loadTerms()) as { default?: unknown };
    const privacyMod = (await loadPrivacy()) as { default?: unknown };
    const TermsComp = (termsMod.default ?? termsMod) as never;
    const PrivacyComp = (privacyMod.default ?? privacyMod) as never;

    // 内容断言：路由真正指到的组件里就该有 pm 交付的章节
    const t = mount(TermsComp);
    expect(t.text()).toContain("AI 生成内容特别条款");
    t.unmount();

    const p = mount(PrivacyComp);
    expect(p.text()).toContain("我们收集哪些信息");
    p.unmount();
  });
});

/* ==================================================================== */
describe("A-3/A-4 · 正文内容：11 章全量渲染、版本号与生效日期在页面标注", () => {
  it("两页都能渲染出 pm 交付的具体章节标题（不是只断言没报错）", () => {
    const terms = mount(TermsView);
    const termsText = terms.text();
    // 逐章抽查：首章、争议最大的 AI 条款、末章
    expect(termsText).toContain("协议的接受与生效方式");
    expect(termsText).toContain("AI 生成内容特别条款");
    expect(termsText).toContain("联系方式与更新日期");
    // 11 个二级章节全都在 DOM 里
    const termsH2 = terms.findAll("h2").map((h) => h.text());
    expect(termsH2.length).toBe(11);
    terms.unmount();

    const privacy = mount(PrivacyView);
    const privacyText = privacy.text();
    expect(privacyText).toContain("我们收集哪些信息");
    expect(privacyText).toContain("第三方服务与数据共享");
    expect(privacyText).toContain("数据保留与删除");
    const privacyH2 = privacy.findAll("h2").map((h) => h.text());
    expect(privacyH2.length).toBe(11);
    privacy.unmount();
  });

  it("正文不是摘要：渲染字符量与 pm 原文同量级（截断/摘要必然大幅缩水）", () => {
    const terms = mount(TermsView);
    const bodyChars = terms.find('[data-testid="legal-prose"]').text().length;
    const sourceChars = stripInternalSections(
      readPm("user-agreement.md"),
    ).length;
    // 去空白后比较：正文可见字符数不得低于原文的 60%
    expect(bodyChars).toBeGreaterThan(sourceChars * 0.6);
    terms.unmount();
  });

  it("A-4：页面上标注版本号与生效日期，取值来自 pm 文档", () => {
    const terms = mount(TermsView);
    expect(terms.find('[data-testid="legal-version"]').text()).toBe("v1.0");
    expect(terms.find('[data-testid="legal-effective"]').text()).toBe(
      "2026-11-29",
    );
    terms.unmount();

    const privacy = mount(PrivacyView);
    expect(privacy.find('[data-testid="legal-version"]').text()).toBe("v1.0");
    expect(privacy.find('[data-testid="legal-effective"]').text()).toBe(
      "2026-11-29",
    );
    privacy.unmount();
  });

  it("版本/生效日期在页面上只标注一次（正文首尾重复行已剔除，正文句子不受影响）", () => {
    for (const View of [TermsView, PrivacyView]) {
      const wrapper = mount(View);
      const prose = wrapper.find('[data-testid="legal-prose"]').text();
      // 正文里不应再有「版本号：v1.0」这种键值行（它由顶部元信息栏统一呈现）
      expect(prose).not.toMatch(/版本(?:号)?\s*[:：]\s*v?\d/);
      expect(prose).not.toContain("生效日期：2026-11-29");
      // 但正文中「更新版本号与生效日期」「自 2026-11-29 起生效」这类句子必须保留
      expect(prose).toContain("版本号与生效日期");
      expect(prose).toContain("2026-11-29");
      // 元信息栏仍然有且各一次
      expect(wrapper.findAll('[data-testid="legal-version"]').length).toBe(1);
      expect(wrapper.findAll('[data-testid="legal-effective"]').length).toBe(1);
      wrapper.unmount();
    }
  });

  it("A-2：页面不出现「正在准备中」，也不出现 SPA 兜底块文案", () => {
    for (const View of [TermsView, PrivacyView]) {
      const wrapper = mount(View);
      const text = wrapper.text();
      // 用户可见文案里不得有「正在准备中」
      expect(text).not.toContain("正在准" + "备中");
      // A-9：禁止复用 index.html 的「应用加载失败」兜底文案
      expect(text).not.toContain("应用加载失败");
      wrapper.unmount();
    }
  });

  it("内部清单（待人工确认项）不得作为章节出现在对外页面上", () => {
    for (const View of [TermsView, PrivacyView]) {
      const wrapper = mount(View);
      // 内部 checklist 是给业务方的上线前待办，不能作为章节渲染给终端用户
      const headings = wrapper.findAll("h2").map((h) => h.text());
      expect(headings.some((t) => t.includes("待人工确认"))).toBe(false);
      expect(headings.some((t) => t.includes("发布前需业务方"))).toBe(false);
      // 内部清单里特有的实现状态描述，绝不能泄露给终端用户
      const text = wrapper.text();
      expect(text).not.toContain("后端未发现");
      expect(text).not.toContain("当前无自助注销接口");
      wrapper.unmount();
    }
  });

  it("内容副本与 pm 交付原文逐字一致（防止前端擅自改写协议）", () => {
    expect(readSrc("user-agreement.md")).toBe(readPm("user-agreement.md"));
    expect(readSrc("privacy-policy.md")).toBe(readPm("privacy-policy.md"));
  });
});

/* ==================================================================== */
/* 基准入库守卫：pm 原文基准必须在受版本控制的路径上                      */
/*                                                                      */
/* 历史问题：基准曾放在 `workspace/t_pm_legal_docs/`（交付物不入库），    */
/* 干净克隆 / CI 上读取必然 ENOENT，导致「逐字一致」断言无从证伪。        */
/* 这一组用例守住「基准存在于源码树内 + 已被 git 索引跟踪」。             */
/* ==================================================================== */
describe("基准入库守卫 · pm-source 必须受版本控制", () => {
  const BASELINES = ["user-agreement.md", "privacy-policy.md"] as const;

  it("基准文件位于 frontend/src 源码树内、存在且非空", () => {
    for (const name of BASELINES) {
      const abs = resolve(PM_DIR, name);
      expect(existsSync(abs), `${abs} 必须存在（基准缺失则用例无法证伪）`).toBe(
        true,
      );
      // 空文件会让「逐字一致」在两边都为空时假绿，必须拦住
      expect(readPm(name).length).toBeGreaterThan(1000);
    }
  });

  it("基准文件已被 git 跟踪（干净克隆上必须能读到）", (ctx) => {
    if (!GIT_AVAILABLE) {
      // 极少数环境（未安装 git 的构建镜像）无法判定，显式 skip 并打印人工检查指令，
      // 绝不静默变绿。人工检查：git ls-files frontend/src/content/legal/pm-source
      console.warn(
        "[legalDocs] 本机无 git，跳过「基准是否入库」检查；" +
          "请人工执行：git ls-files frontend/src/content/legal/pm-source",
      );
      ctx.skip();
      return;
    }

    // 判定工具的自证伪：不存在的路径必须返回 false（否则这个守卫是恒真断言）
    expect(
      isGitTracked(resolve(PM_DIR, "__nonexistent_probe__.md")),
      "isGitTracked 对不存在的路径必须返回 false",
    ).toBe(false);

    for (const name of BASELINES) {
      const abs = resolve(PM_DIR, name);
      expect(
        isGitTracked(abs),
        `${abs} 未被 git 跟踪 → 干净克隆上必然 ENOENT`,
      ).toBe(true);
    }
  });
});

/* ==================================================================== */
describe("A-6/A-7 · 页面导航：返回登录页 + 两页互跳", () => {
  it("/terms 有返回登录页入口与「查看隐私政策」跳转", () => {
    const wrapper = mount(TermsView);
    expect(
      wrapper.find('[data-testid="legal-back-login"]').attributes("href"),
    ).toBe("/login");
    expect(
      wrapper.find('[data-testid="legal-alt-link"]').attributes("href"),
    ).toBe("/privacy");
    // 正文底部也有，长文档滚到底不必回顶
    expect(
      wrapper
        .find('[data-testid="legal-back-login-bottom"]')
        .attributes("href"),
    ).toBe("/login");
    wrapper.unmount();
  });

  it("/privacy 有返回登录页入口与「查看用户协议」跳转", () => {
    const wrapper = mount(PrivacyView);
    expect(
      wrapper.find('[data-testid="legal-back-login"]').attributes("href"),
    ).toBe("/login");
    expect(
      wrapper.find('[data-testid="legal-alt-link"]').attributes("href"),
    ).toBe("/terms");
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("A-5 · 排版：正文宽度受限、不横向溢出、标题层级清晰", () => {
  const PAGE_SOURCE = readFileSync(
    resolve(__dirname, "../Legal/LegalPage.vue"),
    "utf8",
  );

  it("正文最大宽度落在 720–820px 区间", () => {
    const m = PAGE_SOURCE.match(
      /\.legal-article\s*\{[^}]*max-width:\s*(\d+)px/,
    );
    expect(m, ".legal-article 必须有 max-width").toBeTruthy();
    const width = Number(m![1]);
    expect(width).toBeGreaterThanOrEqual(720);
    expect(width).toBeLessThanOrEqual(820);
  });

  it("行高舒适（≥1.6），且移动端有断点", () => {
    const lh = PAGE_SOURCE.match(
      /\.legal-prose\s*\{[^}]*line-height:\s*([\d.]+)/,
    );
    expect(lh).toBeTruthy();
    expect(Number(lh![1])).toBeGreaterThanOrEqual(1.6);
    expect(PAGE_SOURCE).toContain("@media (max-width: 640px)");
  });

  it("长串强制断行 + 表格自身滚动（移动端不横向溢出）", () => {
    expect(PAGE_SOURCE).toContain("overflow-wrap: anywhere");
    expect(PAGE_SOURCE).toMatch(/overflow-x:\s*(hidden|auto)/);
  });

  it("标题层级：正文里 H1 唯一，H2 承载章节", () => {
    const terms = mount(TermsView);
    expect(terms.findAll("h1").length).toBe(1);
    expect(terms.findAll("h2").length).toBe(11);
    terms.unmount();
  });
});

/* ==================================================================== */
describe("A-9 · 注入面：正文渲染走白名单消毒", () => {
  it("markdown 里的 <script> 不会进入产出 HTML", () => {
    const html = renderLegalMarkdown(
      "# 标题\n\n<script>window.__pwned=1</script>\n\n正文段落",
    );
    expect(html).not.toContain("<script");
    expect(html).toContain("正文段落");
  });

  it("版本号解析不会把 Markdown 星号带进页面", () => {
    const meta = parseLegalDocMeta(
      "**版本号：v1.0**\n**生效日期：2026-11-29**",
    );
    expect(meta.version).toBe("v1.0");
    expect(meta.effectiveDate).toBe("2026-11-29");
  });
});

/* ==================================================================== */
/* BUG-LEGAL-01 · 产品名「Autograph.ai」不得被外链到第三方域名            */
/*                                                                      */
/* 缺陷：markdown-it 的 linkify（fuzzyLink）把裸域名 Autograph.ai 补成    */
/* `<a href="http://Autograph.ai">`，线上 /terms 与 /privacy 各 2 处      */
/* （H1 标题 + 首段），点标题即被带离站外。这组用例守两件事：            */
/*  1. 自动识别层面：裸域名保持纯文本，H1 内不存在 <a>；                  */
/*  2. 兜底层面：即便正文显式写成链接，指向 autograph.ai 的锚点也被摊平。 */
/* ==================================================================== */
describe("BUG-LEGAL-01 · 产品名不得被外链到 autograph.ai", () => {
  /** 大小写不敏感的「指向产品域名」判定，口径与 QA 回归脚本一致 */
  const isProductHref = (href: string | undefined) =>
    /autograph\.ai/i.test(href ?? "");
  /** 渲染产出里是否残留指向产品域名的锚点（含大小写变体） */
  const hasProductAnchor = (html: string) =>
    /<a\b[^>]*href\s*=\s*["'][^"']*autograph\.ai/i.test(html);

  it("渲染层：裸域名不再被识别成链接，但文字一个不丢", () => {
    const html = renderLegalMarkdown(
      '# Autograph.ai 用户协议\n\n欢迎使用 Autograph.ai（下称"本平台"）。',
    );
    // 文字仍在（不能靠删文本「修」掉链接）
    expect(html).toContain("Autograph.ai 用户协议");
    expect(html).toContain('欢迎使用 Autograph.ai（下称"本平台"）');
    // 但产出里没有任何指向该域名的 a 标签
    expect(hasProductAnchor(html)).toBe(false);
    expect(html).not.toContain('<a href="http://Autograph.ai"');
    // H1 里尤其不能有链接
    const h1 = html.match(/<h1>([\s\S]*?)<\/h1>/);
    expect(h1, "H1 必须渲染出来").toBeTruthy();
    expect(h1![1]).not.toContain("<a");
  });

  it("兜底：正文显式写成链接时，指向产品域名的锚点被摊平成纯文本", () => {
    const variants = [
      "http://autograph.ai",
      "https://autograph.ai/terms",
      "https://www.AutoGraph.ai/privacy",
      "//autograph.ai/x",
      "autograph.ai/x",
    ];
    for (const href of variants) {
      const html = renderLegalMarkdown(`[Autograph.ai](${href})`);
      expect(hasProductAnchor(html), `${href} 不应渲染成链接`).toBe(false);
      // 文字保留
      expect(html, `${href} 的文字不该丢`).toContain("Autograph.ai");
    }
  });

  it("不误伤：站内相对路径 / 自有域名 / 邮箱的链接能力仍在", () => {
    const html = renderLegalMarkdown(
      "[查看《隐私政策》](/privacy)\n\n详见 https://geoautograph.top/terms ，或联系 support@example.com 。",
    );
    expect(html).toContain('href="/privacy"');
    // 带协议的自有域名仍会被 linkify（关掉的是裸域名模糊识别，不是全部链接）
    expect(html).toContain('href="https://geoautograph.top/terms"');
    expect(html).toContain('href="mailto:support@example.com"');
    expect(hasProductAnchor(html)).toBe(false);
  });

  it("两页线上渲染：autograph.ai 外链 0 处、H1 内无 <a>、产品名仍是纯文本", () => {
    for (const [label, View] of [
      ["用户协议", TermsView],
      ["隐私政策", PrivacyView],
    ] as const) {
      const wrapper = mount(View);
      const badAnchors = wrapper
        .findAll("a")
        .filter((a) => isProductHref(a.attributes("href")));
      expect(badAnchors.length, `${label}页仍有指向 autograph.ai 的链接`).toBe(
        0,
      );

      // H1 内不得有 <a> 子节点（标题不该可点）
      expect(wrapper.findAll("h1 a").length, `${label}页 H1 内含链接`).toBe(0);

      // 产品名必须仍以纯文本形式出现在 H1 里
      const h1 = wrapper.find("h1");
      expect(h1.exists(), `${label}页必须渲染 H1`).toBe(true);
      expect(h1.text(), `${label}页 H1 丢失产品名`).toContain("Autograph.ai");
      expect(h1.element.textContent ?? "").toContain("Autograph.ai");
      wrapper.unmount();
    }
  });
});

/* ==================================================================== */
/* 组件层：注册弹窗里的两个链接（B-1…B-6）                              */
/* ==================================================================== */
function mountLogin() {
  return mount(Login, {
    attachTo: document.body,
    global: {
      stubs: {
        // 与 loginFeedback.spec.ts 同一套桩：jsdom 里真 dialog 的 teleport 会吞内容
        "el-dialog": {
          name: "ElDialog",
          props: { modelValue: Boolean, width: String },
          template:
            "<div class='el-dialog-douce' v-if='modelValue'><slot /></div>",
        },
      },
    },
  });
}

async function openRegisterDialog(wrapper: ReturnType<typeof mountLogin>) {
  await wrapper.find(".auth-foot .link").trigger("click");
  await flush();
}

describe("B-1/B-2/B-3 · 注册弹窗链接：新标签页打开、零 toast", () => {
  beforeEach(() => {
    document.body.innerHTML = "";
    loginMock.mockReset();
    registerMock.mockReset();
  });

  it("两个链接是 <a>，href 指向 /terms 与 /privacy", async () => {
    const wrapper = mountLogin();
    await openRegisterDialog(wrapper);

    const terms = wrapper.find('[data-testid="terms-link"]');
    const privacy = wrapper.find('[data-testid="privacy-link"]');
    expect(terms.element.tagName).toBe("A");
    expect(privacy.element.tagName).toBe("A");
    expect(terms.attributes("href")).toBe("/terms");
    expect(privacy.attributes("href")).toBe("/privacy");

    // B-2：新标签页打开（不把用户从注册弹窗带走）
    for (const a of [terms, privacy]) {
      expect(a.attributes("target")).toBe("_blank");
      expect(a.attributes("rel")).toContain("noopener");
      expect(a.attributes("rel")).toContain("noreferrer");
    }
    wrapper.unmount();
  });

  it("点击协议链接不再产生任何 .el-message（「正在准备中」彻底消失）", async () => {
    const wrapper = mountLogin();
    await openRegisterDialog(wrapper);

    await wrapper.find('[data-testid="terms-link"]').trigger("click");
    await flush();
    await wrapper.find('[data-testid="privacy-link"]').trigger("click");
    await flush();

    // ⛔ 这是本卡的核心验收：勾选/点击协议后顶部零条 toast
    expect(document.querySelectorAll(".el-message").length).toBe(0);
    // 全页面（含 teleport 到 body 的部分）都不得再出现该文案
    expect(document.body.textContent).not.toContain("正在准" + "备中");
    expect(document.body.textContent).not.toContain("如需协助请联系客服");
    wrapper.unmount();
  });

  it("B-4 · 去重：连续触发两次协议提示，DOM 里该提示元素数量 === 1", async () => {
    const wrapper = mountLogin();
    await openRegisterDialog(wrapper);

    const terms = wrapper.find('[data-testid="terms-link"]');
    await terms.trigger("click");
    await flush();
    await terms.trigger("click");
    await flush();

    // 同一提示只出现一次（不是 2），且不是靠 toast 承载
    expect(
      document.querySelectorAll('[data-testid="legal-opened-hint"]').length,
    ).toBe(1);
    expect(document.querySelectorAll(".el-message").length).toBe(0);

    // 再从「用户协议」切到「隐私政策」：仍是 1 条（覆盖而非追加）
    await wrapper.find('[data-testid="privacy-link"]').trigger("click");
    await flush();
    const hints = document.querySelectorAll(
      '[data-testid="legal-opened-hint"]',
    );
    expect(hints.length).toBe(1);
    expect(hints[0].textContent).toContain("隐私政策");
    wrapper.unmount();
  });

  it("点击链接不打回勾选态、不关弹窗、表单内容不丢", async () => {
    const wrapper = mountLogin();
    await openRegisterDialog(wrapper);

    // 填好表单并勾上协议
    const inputs = wrapper.findAll(".el-dialog-douce input");
    await inputs[0].setValue("qa-legal-1");
    await inputs[1].setValue("qa-legal-1@example.com");
    await inputs[2].setValue("abcd1234");
    await inputs[3].setValue("abcd1234");
    const vm = wrapper.vm as unknown as {
      registerForm: { agreeTerms: boolean };
    };
    vm.registerForm.agreeTerms = true;
    await flush();

    await wrapper.find('[data-testid="terms-link"]').trigger("click");
    await flush();

    // 勾选态保留（@click.stop 阻断 label 原生激活）
    expect(vm.registerForm.agreeTerms).toBe(true);
    // 作用域必须限定在协议勾选框：登录表单里还有一个「记住我」.auth-check
    const checkboxInput = wrapper.find(".terms-check input")
      .element as HTMLInputElement;
    expect(checkboxInput.checked).toBe(true);

    // 弹窗仍开着、没有导航离开
    expect(wrapper.find(".el-dialog-douce").exists()).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();

    // 已填内容原样还在
    const after = wrapper.findAll(".el-dialog-douce input");
    expect((after[0].element as HTMLInputElement).value).toBe("qa-legal-1");
    expect((after[1].element as HTMLInputElement).value).toBe(
      "qa-legal-1@example.com",
    );
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("B-5/B-6 · 提交链路：不受协议链接改动影响", () => {
  beforeEach(() => {
    document.body.innerHTML = "";
    registerMock.mockReset();
  });

  it("B-5：注册提交过程中不出现协议提示、不出现 toast", async () => {
    registerMock.mockResolvedValueOnce({ success: true });
    const wrapper = mountLogin();
    await openRegisterDialog(wrapper);

    // 先点一次协议链接（用户读了协议），再提交
    await wrapper.find('[data-testid="terms-link"]').trigger("click");
    await flush();

    const inputs = wrapper.findAll(".el-dialog-douce input");
    await inputs[0].setValue("qa-legal-2");
    await inputs[1].setValue("qa-legal-2@example.com");
    await inputs[2].setValue("abcd1234");
    await inputs[3].setValue("abcd1234");
    const vm = wrapper.vm as unknown as {
      registerForm: { agreeTerms: boolean };
    };
    vm.registerForm.agreeTerms = true;
    await flush();

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();

    expect(registerMock).toHaveBeenCalledTimes(1);
    expect(document.querySelectorAll(".el-message").length).toBe(0);
    expect(document.body.textContent).not.toContain("正在准" + "备中");
    wrapper.unmount();
  });

  it("B-6：termsError 行为不变——未勾选仍报错、勾上后立即消失", async () => {
    const wrapper = mountLogin();
    await openRegisterDialog(wrapper);

    const inputs = wrapper.findAll(".el-dialog-douce input");
    await inputs[0].setValue("qa-legal-3");
    await inputs[1].setValue("qa-legal-3@example.com");
    await inputs[2].setValue("abcd1234");
    await inputs[3].setValue("abcd1234");
    await flush();

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();

    expect(wrapper.find('[data-testid="register-terms-error"]').text()).toBe(
      "请先同意用户协议",
    );
    expect(registerMock).not.toHaveBeenCalled();

    const vm = wrapper.vm as unknown as {
      registerForm: { agreeTerms: boolean };
    };
    vm.registerForm.agreeTerms = true;
    await flush();
    expect(wrapper.find('[data-testid="register-terms-error"]').exists()).toBe(
      false,
    );
    wrapper.unmount();
  });
});
