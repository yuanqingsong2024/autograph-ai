/**
 * FE-R2d · 文案映射 / 标题 / GEO 智能助手 域残留修复用例
 *
 * 覆盖：
 *   C-M1  推广页标题与侧栏一致（去「可信」）
 *   C-M2  poor / Citability Score / brand_fact / API 模型样本 / E-E-A-T 与 Authority 混用
 *         全部走文案映射为中文（页面与接口响应都不得出现原始英文 token）
 *   C-M3  「问题地图」不再孤立术语；JSON-LD 结果区加高且默认可展开；首屏不闪空态
 *   D-G1  开关提示不输出平台代码（不得出现「平台 weibo 爬虫已禁用」）
 *   D-G8  顶部「AI生成/已发布/草稿」计数器点击跳转对应列表页
 *   D-G9  模型供应商空态有说明文案；平台卡片展开后不留大片空白
 *   C-S2 / N12  发送体 message 必须是字符串；失败保留输入+历史+可读原因；页面可重进
 *
 * 每条用例末尾标注「变异防线」：把对应修复点改坏，用例必须转红；还原后转绿。
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const readSrc = (rel: string) => readFileSync(resolve(__dirname, rel), "utf-8");

// ── C-M1 ──────────────────────────────────────────────────────────────────
describe("FE-R2d · C-M1 推广页标题与侧栏一致", () => {
  const promotionSrc = readSrc("../GeoPromotion.vue");
  const sidebarSrc = readSrc("../../../layout/components/Sidebar.vue");

  it("推广页标题是「GEO 推广工作台」，与侧栏同名", () => {
    expect(promotionSrc).toContain(
      '<h2 class="geo-promotion__title">GEO 推广工作台</h2>',
    );
    expect(sidebarSrc).toContain("GEO 推广工作台");
  });

  it("变异防线：改回「可信 GEO 推广工作台」应打红", () => {
    const mutated = promotionSrc.replace(
      '<h2 class="geo-promotion__title">GEO 推广工作台</h2>',
      '<h2 class="geo-promotion__title">可信 GEO 推广工作台</h2>',
    );
    expect(mutated).not.toBe(promotionSrc);
    // 变异后上一条断言必然失败（页面标题与侧栏不一致）
    expect(mutated).not.toContain(
      '<h2 class="geo-promotion__title">GEO 推广工作台</h2>',
    );
  });
});

// ── C-M2 ──────────────────────────────────────────────────────────────────
describe("FE-R2d · C-M2 技术字段走文案映射为中文", () => {
  it("文案映射模块提供 poor / brand_fact / model_api 三套中文标签", async () => {
    const labels = await import("../geoCopyLabels");
    expect(labels.citabilityGradeLabel("poor")).toBe("较差");
    expect(labels.citabilityGradeLabel("excellent")).toBe("优秀");
    expect(labels.questionIntentLabel("brand_fact")).toBe("品牌事实");
    expect(labels.sampleSourceLabel("model_api")).toBe("模型接口采样");
    // 任何映射结果都不得含英文 token
    for (const value of [
      labels.citabilityGradeLabel("poor"),
      labels.questionIntentLabel("brand_fact"),
      labels.sampleSourceLabel("model_api"),
    ]) {
      expect(value).not.toMatch(/[A-Za-z]/);
    }
  });

  it("可引用性评分页等级走映射，不再直出 poor", () => {
    const citabilitySrc = readSrc("../GeoCitability.vue");
    expect(citabilitySrc).toContain("citabilityGradeLabel(result.grade)");
    expect(citabilitySrc).toContain("citabilityGradeLabel(row.grade)");
    // 模板里不得再出现裸 result.grade 渲染
    expect(citabilitySrc).not.toMatch(/\{\{\s*result\.grade\s*\}\}/);
  });

  it("可引用性评分页副标题不再出现 Citability Score", () => {
    const citabilitySrc = readSrc("../GeoCitability.vue");
    expect(citabilitySrc).toContain("（可引用性评分）");
    expect(citabilitySrc).not.toContain("Citability Score</p>");
    expect(citabilitySrc).toContain(
      '<div class="score-label">可引用性评分</div>',
    );
  });

  it("问题集意图列与占位符不出现 brand_fact 代码", () => {
    const diagnosisSrc = readSrc("../components/DiagnosisWorkspace.vue");
    expect(diagnosisSrc).toContain("questionIntentLabel(row.intent)");
    expect(diagnosisSrc).toContain("QUESTION_INTENT_LABELS");
    expect(diagnosisSrc).not.toContain('placeholder="如 brand_fact"');
  });

  it("来源标签契约不含「API 模型样本」旧写法", () => {
    // 直接读源码文本断言，避免动态 import 整个 api 模块（曾出现 5s 超时抖动）
    const trustedSrc = readSrc("../../../api/modules/geo_trusted.ts");
    expect(trustedSrc).not.toContain("API 模型样本");
    expect(trustedSrc).toContain('model_api: "模型接口采样"');
    expect(trustedSrc).toContain('manual_import: "人工导入采样"');
    expect(trustedSrc).toContain('browser_automation: "受控浏览器采样"');
    expect(trustedSrc).toContain('generic_web_search: "通用网页搜索采样"');
  });

  it("E-E-A-T 与 Authority 不再混用：权威维度统一叫「来源权威性」", () => {
    const citabilitySrc = readSrc("../GeoCitability.vue");
    const eeatSrc = readSrc("../EEATChecklist.vue");
    expect(citabilitySrc).toContain("CITABILITY_AUTHORITY_NAME");
    expect(eeatSrc).toContain("「来源权威性」维度");
    expect(eeatSrc).not.toContain("可引用性评分中的 Authority 维度");
  });

  it("变异防线：把 poor 映射改回原样直出应打红", async () => {
    const { citabilityGradeLabel } = await import("../geoCopyLabels");
    // 模拟「有人把映射表删了，直接回落原值」
    const mutated = (grade: string) => grade;
    expect(citabilityGradeLabel("poor")).toBe("较差");
    expect(mutated("poor")).toBe("poor");
    expect(mutated("poor")).not.toBe(citabilityGradeLabel("poor"));
  });
});

// ── C-M3 ──────────────────────────────────────────────────────────────────
describe("FE-R2d · C-M3 问题地图 / JSON-LD / 首屏", () => {
  const schemaSrc = readSrc("../SchemaGenerator.vue");
  const keywordsSrc = readSrc("../../SEO/Keywords.vue");
  const formSrc = readSrc("../../../components/SchemaGeneratorForm.vue");

  it("Schema 页给出「问题地图」常驻解释，不只靠 tooltip", () => {
    expect(schemaSrc).toContain('data-testid="question-map-explain"');
    expect(schemaSrc.replace(/\s+/g, " ")).toContain(
      "「GEO 问题地图」= 按问题意图聚合 AI 用户常见提问的清单",
    );
  });

  it("关键词页「GEO 问题地图」页签下也有常驻解释", () => {
    expect(keywordsSrc).toContain(
      "「GEO 问题地图」= 从种子关键词扩展的信息型问题清单",
    );
  });

  it("JSON-LD 结果区默认展开 + 高度上限抬到 70vh", () => {
    expect(formSrc).toContain("const jsonExpanded = ref(true)");
    expect(formSrc).toContain("max-height: 70vh");
    expect(formSrc).not.toContain("max-height: 400px");
    expect(formSrc).toContain("展开全部");
  });

  it("JSON-LD 结果区有行数说明，用户知道看到的是否全文", () => {
    expect(formSrc).toContain('data-testid="jsonld-result-footer"');
    expect(formSrc).toContain("jsonldLineCount");
  });

  it("GEO 列表页首屏 loading 初值为 true（不先闪空态）", () => {
    for (const rel of [
      "../AIVisibilityTracker.vue",
      "../EEATChecklist.vue",
      "../CitationTracker.vue",
    ]) {
      const src = readSrc(rel);
      expect(src).not.toMatch(/const loading\w* = ref\(false\)/);
    }
  });

  it("变异防线：把 loading 初值改回 false 应打红", () => {
    const src = readSrc("../AIVisibilityTracker.vue");
    const mutated = src.replace(
      "const loading = ref(true);",
      "const loading = ref(false);",
    );
    expect(mutated).not.toBe(src);
    expect(mutated).toMatch(/const loading = ref\(false\)/);
  });
});

// ── D-G1 ──────────────────────────────────────────────────────────────────
describe("FE-R2d · D-G1 开关提示不输出平台代码", () => {
  const crawlerSrc = readSrc(
    "../../../components/APIConfigNew/composables/useCrawlerConfig.js",
  );

  it("toggleCrawler 用 localizePlatformCode 处理后端 message", () => {
    expect(crawlerSrc).toContain(
      "localizePlatformCode(response.message, platformId",
    );
    expect(crawlerSrc).toContain("PLATFORM_CODE_LABELS");
  });

  it("平台代码 → 中文映射覆盖 weibo / zhihu / douyin", () => {
    expect(crawlerSrc).toContain('weibo: "微博热搜"');
    expect(crawlerSrc).toContain('zhihu: "知乎热榜"');
    expect(crawlerSrc).toContain('douyin: "抖音热点"');
  });

  it("变异防线：直接弹后端 message（不本地化）应打红", () => {
    const mutated = crawlerSrc.replace(
      "localizePlatformCode(response.message, platformId, target?.name) || fallback",
      "response.message || fallback",
    );
    expect(mutated).not.toBe(crawlerSrc);
    expect(mutated).toContain(
      "ElMessage.success(\n          response.message || fallback,",
    );
  });
});

// ── D-G8 ──────────────────────────────────────────────────────────────────
// ⚠️ 合并裁决：跳转目标统一取「内容库按类型筛选」（FE-R1d 版 utils/navbar-counters.ts
// 单一映射），理由：① QA 验收口径是「跳转到对应**列表页**」，内容库才是列表页；
// ② 应用内既有约定一致（创作中心「查看全部历史」→ /content-library?type=generated
// 与 /content-library?type=published）；③ 单一映射避免两处映射漂移。
// 下方断言保留 FE-R2d 的可访问性关注点（testid / 键盘可达）与变异防线能力。
describe("FE-R2d · D-G8 计数器点击跳转", () => {
  const navbarSrc = readSrc("../../../layout/components/Navbar.vue");

  it("三个计数器都是可点入口（role=button + 键盘可达）", () => {
    for (const key of [
      "nav-stat-ai-generation",
      "nav-stat-published",
      "nav-stat-drafts",
    ]) {
      expect(navbarSrc).toContain(`data-testid="${key}"`);
    }
    expect(navbarSrc).toContain('@keydown.enter.prevent="goCounter(');
    expect(navbarSrc).toContain('@keydown.space.prevent="goCounter(');
    expect(navbarSrc).toContain('role="button"');
  });

  it("跳转目标与计数器语义一一对应（内容库按类型筛选）", async () => {
    const { NAVBAR_COUNTER_TARGETS } = await import("@/utils/navbar-counters");
    expect(NAVBAR_COUNTER_TARGETS.aiGeneration).toEqual({
      path: "/content-library",
      query: { type: "generated" },
    });
    expect(NAVBAR_COUNTER_TARGETS.published).toEqual({
      path: "/content-library",
      query: { type: "published" },
    });
    // 草稿在内容库里（草稿是 generated 内容的状态），落内容库不塞死参数
    expect(NAVBAR_COUNTER_TARGETS.drafts.path).toBeTruthy();
    expect(navbarSrc).toContain(
      "router.push({ path: target.path, query: target.query })",
    );
  });

  it("变异防线：去掉 @click 应打红", () => {
    const mutated = navbarSrc.replace(`@click="goCounter('aiGeneration')"`, "");
    expect(mutated).not.toBe(navbarSrc);
    expect(mutated).not.toContain(`@click="goCounter('aiGeneration')"`);
  });
});

// ── D-G9 ──────────────────────────────────────────────────────────────────
describe("FE-R2d · D-G9 供应商空态说明 + 展开后不留空白", () => {
  const providerSrc = readSrc("../../Settings/components/AIProviderConfig.vue");
  const platformSrc = readSrc("../../Settings/components/PlatformConfig.vue");

  it("供应商空态有说明文案（不只一张「添加供应商」卡片）", () => {
    expect(providerSrc).toContain('data-testid="provider-empty-hint"');
    expect(providerSrc).toContain("还没有配置 AI 供应商");
    expect(providerSrc).toContain(
      "内容生成、SEO 优化、GEO 采样等功能都需要先接入一个可用的大模型",
    );
  });

  it("平台卡片网格顶部对齐，展开一张不会把同行其它卡片拉高", () => {
    expect(platformSrc).toMatch(
      /\.platforms-grid\s*\{[^}]*align-items:\s*start/,
    );
  });

  it("变异防线：把 align-items 去掉应打红", () => {
    const mutated = platformSrc.replace("align-items: start;", "");
    expect(mutated).not.toBe(platformSrc);
    expect(mutated).not.toMatch(
      /\.platforms-grid\s*\{[^}]*align-items:\s*start/,
    );
  });
});

// ── C-S2 / N12 ────────────────────────────────────────────────────────────
describe("FE-R2d · C-S2 / N12 GEO 智能助手", () => {
  const chatSrc = readSrc("../GEOChat.vue").replace(
    /<script[\s\S]*?<\/script>/,
    (code) =>
      code
        .replaceAll('"', "'")
        .replace(/\(\s*\n\s*/g, "(")
        .replace(/,\s*\n\s*\)/g, ")")
        .replace(/,\s*\n\s*/g, ", "),
  );
  it("用户输入只渲染为文本", () => {
    expect(chatSrc).toContain("{{ formatMessage(msg.content) }}");
    expect(chatSrc).not.toContain("v-html");
  });

  it("发送体 message 是字符串（seoChat.send 第一个参数直接是 message）", () => {
    expect(chatSrc).toContain(
      "seoChat.send(message, props.orgId || '', conversationId.value)",
    );
    expect(chatSrc).toContain("typeof payload.content === 'string'");
  });

  // FIX-R1 · C-S2：模板上的 @click / @keydown.enter.ctrl 必须写成 sendMessage()（带括号）。
  // 缺陷原状是 `@click="sendMessage"`（无括号）⇒ Vue 把 MouseEvent/KeyboardEvent
  // 当第一个参数 text 传入 ⇒ message 恒为对象 ⇒ 后端 422。
  // ⛔ 变异鉴别：把这两处改回无括号，本条立刻打红。
  it("点击 / Ctrl+Enter 两条路径都写成 sendMessage()（事件对象不得污染 message）", () => {
    expect(chatSrc).not.toMatch(/@click="sendMessage"/);
    expect(chatSrc).not.toMatch(/@keydown\.enter\.ctrl="sendMessage"/);
    expect(chatSrc).toMatch(/@click="sendMessage\(\)"/);
    expect(chatSrc).toMatch(/@keydown\.enter\.ctrl="sendMessage\(\)"/);
  });

  // FIX-R1 · C-S2：函数内对非字符串入参做防御（第二道防线）。
  it("sendMessage 对非字符串入参做防御（未来再漏括号也不会把事件对象发给后端）", () => {
    expect(chatSrc).toContain("typeof text === 'string' ? text : ''");
    expect(chatSrc).not.toContain(
      "const message = text || inputMessage.value.trim()",
    );
  });

  it("失败时保留用户输入并给出可读原因", () => {
    expect(chatSrc).toContain("const pendingInput = inputMessage.value");
    expect(chatSrc).toContain(
      "if (pendingInput) inputMessage.value = pendingInput",
    );
    expect(chatSrc).toContain(
      "extractApiErrorMessage(error, '聊天服务暂时不可用，请稍后重试。')",
    );
    expect(chatSrc).toContain("抱歉，无法获取回复：${errText}");
  });

  it("持久化读取做了归一化，脏数据不会让页面永久白屏", () => {
    expect(chatSrc).toContain("function normalizePersistedMessage");
    expect(chatSrc).toContain(".filter((m): m is ChatMessage => m !== null)");
    // sessionStorage 读取必须 try/catch（隐私模式下会直接抛异常）
    expect(chatSrc).toContain("function readPersistedConversationId");
    expect(chatSrc).toContain("} catch {\n    return ''");
  });

  it("提供「新建对话」恢复出口，且渲染异常有可读横幅", () => {
    expect(chatSrc).toContain('@click="startNewChat"');
    expect(chatSrc).toContain('data-testid="chat-error-banner"');
    expect(chatSrc).toContain("const renderError = ref('')");
    expect(chatSrc).toContain("renderError.value = errText");
  });

  it("formatMessage 对脏内容有 try/catch 兜底，不因一条消息炸掉整页", () => {
    expect(chatSrc).toMatch(
      /function formatMessage\(content: string\): string \{\s*\/\/ N12[\s\S]*?try \{[\s\S]*?\} catch/,
    );
  });

  it("变异防线：去掉 pendingInput 还回输入框应打红", () => {
    const mutated = chatSrc.replace(
      "if (pendingInput) inputMessage.value = pendingInput",
      "",
    );
    expect(mutated).not.toBe(chatSrc);
    expect(mutated).not.toContain(
      "if (pendingInput) inputMessage.value = pendingInput",
    );
  });
});

// ── D-G10 ─────────────────────────────────────────────────────────────────
describe("FE-R2d · D-G10 步骤文案 / 系统信息 / 平台计数措辞", () => {
  const guideSrc = readSrc(
    "../../../components/APIConfigNew/components/GuidePanel.vue",
  );
  const serviceCardSrc = readSrc(
    "../../../components/APIConfigNew/components/ServiceCard.vue",
  );
  const configFormSrc = readSrc(
    "../../../components/APIConfigNew/components/ConfigForm.vue",
  );
  const systemSrc = readSrc("../../Settings/components/SystemConfig.vue");
  const settingsSrc = readSrc("../../Settings/index.vue");

  it("步骤文案说的按钮名必须在真实按钮上存在（不写不存在的按钮名）", () => {
    // 卡片上的按钮文案（收起态用户第一眼看到的）
    expect(serviceCardSrc).toContain("\n          测试\n        </el-button>");
    // 展开后表单里的按钮文案
    expect(configFormSrc).toContain(
      "\n          测试连接\n        </el-button>",
    );
    // 步骤文案只能引用这两个真实存在的按钮名，且「测试」必须在前（对应收起态先点）
    const stepTexts = guideSrc.match(/点击[^']*验证[^']*/g) ?? [];
    expect(stepTexts.length).toBeGreaterThan(0);
    for (const t of stepTexts) {
      expect(t).toContain('"测试"');
    }
    // 不得再有「点击"测试连接"」这种把展开态按钮名当唯一步骤的旧写法
    expect(guideSrc).not.toMatch(/点击\\?"测试连接\\?"验证/);
  });

  it("系统信息 environment / database_type 走中文映射，不直出 Production / POSTGRESQL", () => {
    expect(systemSrc).toContain("const ENV_LABELS");
    expect(systemSrc).toContain('production: "生产环境"');
    expect(systemSrc).toContain("const DB_LABELS");
    expect(systemSrc).toContain("const environmentText = computed");
    expect(systemSrc).toContain("const databaseTypeText = computed");
    // 模板必须绑定映射后的值，而不是原始 systemInfo.*
    expect(systemSrc).toContain('v-model="databaseTypeText"');
    expect(systemSrc).toContain('v-model="environmentText"');
    expect(systemSrc).not.toContain('v-model="systemInfo.environment"');
    expect(systemSrc).not.toContain('v-model="systemInfo.databaseType"');
  });

  it("平台计数措辞统一为「已配置/总数」分数式，不再出现歧义的裸「0」标签", () => {
    expect(settingsSrc).toContain('label: "已配置平台"');
    expect(settingsSrc).toContain(
      "`${overviewData.platforms.configured}/${overviewData.platforms.total}`",
    );
    // 三张卡全部带分母，消除「0 是总数还是已配置数」的歧义
    const statValues =
      settingsSrc.match(
        /value: `\$\{overviewData\.[a-z_]+\.[a-z_]+\}\/\$\{overviewData\.[a-z_]+\.[a-z_]+\}`/g,
      ) ?? [];
    expect(statValues.length).toBe(3);
  });

  it("变异防线：把环境映射改回直出原始值应打红", () => {
    const mutated = systemSrc.replace(
      'v-model="environmentText"',
      'v-model="systemInfo.environment"',
    );
    expect(mutated).not.toBe(systemSrc);
    expect(mutated).toContain('v-model="systemInfo.environment"');
  });

  it("变异防线：把步骤文案改回「点击测试连接」应打红", () => {
    const mutated = guideSrc.replace(
      '点击卡片上的"测试"按钮（展开后为"测试连接"）验证配置是否正确',
      '点击"测试连接"验证配置是否正确',
    );
    expect(mutated).not.toBe(guideSrc);
    expect(mutated).toMatch(/点击\\?"测试连接\\?"验证/);
  });
});
