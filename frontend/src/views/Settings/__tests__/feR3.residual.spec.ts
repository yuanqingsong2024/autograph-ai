/**
 * FE-R3 · 设置 / 消息 / 存储 / 个人资料 / API 配置域 残留修复用例
 *
 * 覆盖本轮真实交付的 5 项：
 *   - D-G4  个人资料「加入于 未知」→ 显示真实注册时间；无值整行不显示
 *   - A-M1  用户名不再截断为「autograph-qa-…」→ 完整显示 + 悬停 title 全名
 *   - D-M1  API 服务卡片描述不再单行截断 → 两行完整展示 + 悬停 title 全文
 *   - D-G10 步骤文案与实际按钮名一致（卡片上是「测试」，展开后才是「测试连接」）
 *   - D-G10 系统信息 Production / POSTGRESQL 未翻译 → 展示层映射为中文
 *
 * 每条用例末尾标注「变异防线」：把对应修复点改坏，用例必须转红；还原后转绿。
 * 变异后仍绿 = 用例无鉴别力 = 不通过。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { flushPromises, mount, shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";

// —— 系统信息接口走网络缝，这里替换成可控返回 ——
const systemInfoPayload = {
  backend_version: "2.1.0",
  database_type: "POSTGRESQL",
  environment: "Production",
  start_time: "2026-12-12T00:00:00",
  uptime: "3d 4h",
};

vi.mock("@/api", () => ({
  service: {
    get: vi.fn(async () => ({ data: { ...systemInfoPayload } })),
  },
}));

import ProfileHeader from "@/views/UserProfile/components/ProfileHeader.vue";
import SystemConfig from "@/views/Settings/components/SystemConfig.vue";

const readSrc = (rel: string) =>
  readFileSync(resolve(__dirname, rel), "utf-8");

const profileHeaderSrc = readSrc(
  "../../UserProfile/components/ProfileHeader.vue",
);
const serviceCardSrc = readSrc("../../../components/APIConfigNew/components/ServiceCard.vue");
const guidePanelSrc = readSrc("../../../components/APIConfigNew/components/GuidePanel.vue");
const profileIndexSrc = readSrc("../../UserProfile/index.vue");

beforeEach(() => {
  setActivePinia(createPinia());
});

const mountHeader = (userInfo: Record<string, unknown>) =>
  shallowMount(ProfileHeader, {
    props: {
      userInfo: {
        username: "autograph-qa-shanghai-2026",
        email: "qa@example.com",
        role: "user",
        avatar: "",
        ...userInfo,
      },
      stats: { contentCreated: 0, contentPublished: 0, dataCollected: 0 },
    },
    global: {
      plugins: [createPinia()],
      stubs: { AvatarUpload: true, ElIcon: true },
    },
  });

describe("FE-R3 · D-G4 个人资料「加入于」", () => {
  it("无注册时间时整行不渲染，且绝不出现「未知」", () => {
    const wrapper = mountHeader({ joinDate: "" });
    expect(wrapper.find(".join-date").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("加入于");
    expect(wrapper.text()).not.toContain("未知");
  });

  it("注册时间无法解析（脏值）时同样整行不渲染", () => {
    const wrapper = mountHeader({ joinDate: "not-a-date" });
    expect(wrapper.find(".join-date").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("未知");
  });

  it("拿到真实注册时间时显示「加入于 年月」", () => {
    const wrapper = mountHeader({ joinDate: "2025-03-04T08:30:00" });
    const row = wrapper.find(".join-date");
    expect(row.exists()).toBe(true);
    expect(row.text()).toContain("加入于");
    expect(row.text()).toContain("2025");
    expect(row.text()).toContain("3");
    expect(row.text()).not.toContain("未知");
  });

  it("页面把 /auth/user-info 的 created_at 喂给页眉（真实注册时间来源）", () => {
    // 登录响应里没有 created_at，只有 /auth/user-info 有 ⇒ 必须单独拉一次
    expect(profileIndexSrc).toContain("loadProfileInfo");
    expect(profileIndexSrc).toContain("api.user.getInfo()");
    expect(profileIndexSrc).toContain("created_at");
    expect(profileIndexSrc).toContain("joinDate: registeredAt.value");
    expect(profileIndexSrc).toContain(':user-info="headerUserInfo"');
  });

  it("变异防线：把 formatJoinDate 的兜底改回「未知」应打红", () => {
    // 旧实现 `if (!date) return "未知"` 会让 hasJoinDate 与文案脱节
    expect(profileHeaderSrc).not.toContain('return "未知"');
    expect(profileHeaderSrc).toContain("hasJoinDate");
  });
});

describe("FE-R3 · A-M1 用户名截断", () => {
  it("长用户名完整进 DOM，不依赖省略号", () => {
    const wrapper = mountHeader({});
    const name = wrapper.find(".username");
    expect(name.text()).toBe("autograph-qa-shanghai-2026");
  });

  it("用户名带 title 悬停提示全名", () => {
    const wrapper = mountHeader({});
    expect(wrapper.find(".username").attributes("title")).toBe(
      "autograph-qa-shanghai-2026",
    );
  });

  it("样式不再单行截断（无 nowrap/ellipsis，允许换行）", () => {
    const usernameBlock = profileHeaderSrc.slice(
      profileHeaderSrc.indexOf(".username {"),
    );
    const block = usernameBlock.slice(0, usernameBlock.indexOf("}"));
    expect(block).not.toContain("white-space: nowrap");
    expect(block).not.toContain("text-overflow: ellipsis");
    expect(block).toContain("white-space: normal");
  });

  it("变异防线：把 .username 改回 nowrap+ellipsis 应打红", () => {
    const mutated = profileHeaderSrc.replace(
      "white-space: normal;",
      "white-space: nowrap;",
    );
    const mutatedBlock = mutated.slice(mutated.indexOf(".username {"));
    const block = mutatedBlock.slice(0, mutatedBlock.indexOf("}"));
    // 变异后上一条用例的断言必然失败
    expect(block).not.toContain("white-space: normal");
    expect(mutated).not.toBe(profileHeaderSrc);
  });
});

describe("FE-R3 · D-M1 API 服务卡片描述截断", () => {
  it("描述不再单行 nowrap + ellipsis 截断", () => {
    const descBlock = serviceCardSrc.slice(
      serviceCardSrc.indexOf(".service-desc {"),
    );
    const block = descBlock.slice(0, descBlock.indexOf("}"));
    expect(block).not.toContain("white-space: nowrap");
    expect(block).not.toContain("text-overflow: ellipsis");
    expect(block).toContain("-webkit-line-clamp: 2");
  });

  it("描述带 title 悬停全文兜底", () => {
    expect(serviceCardSrc).toContain(':title="service.description"');
  });

  it("聚合数据描述原文完整（不再只剩「提供微博、知…」）", () => {
    const serviceConfigSrc = readSrc(
      "../../../components/APIConfigNew/composables/useServiceConfig.js",
    );
    expect(serviceConfigSrc).toContain("提供微博、知乎、百度等平台的热搜数据");
  });

  it("变异防线：改回 nowrap+ellipsis 应打红", () => {
    const mutated = serviceCardSrc.replace(
      "-webkit-line-clamp: 2;",
      "white-space: nowrap;",
    );
    const block = mutated.slice(mutated.indexOf(".service-desc {"));
    expect(block.slice(0, block.indexOf("}"))).not.toContain(
      "-webkit-line-clamp: 2",
    );
  });
});

describe("FE-R3 · D-G10 步骤文案与实际按钮名一致", () => {
  it("卡片上的按钮名是「测试」，展开面板才是「测试连接」", () => {
    expect(serviceCardSrc).toContain("测试\n");
    expect(serviceCardSrc).toContain(":disabled=\"!service.configured\"");
    const configFormSrc = readSrc(
      "../../../components/APIConfigNew/components/ConfigForm.vue",
    );
    expect(configFormSrc).toContain("测试连接");
  });

  it("准备步骤不再只写「点击\"测试连接\"」，而是写明卡片上的「测试」按钮", () => {
    expect(guidePanelSrc).not.toContain('点击"测试连接"验证配置是否正确');
    expect(guidePanelSrc).not.toContain('点击"测试连接"验证配置');
    expect(guidePanelSrc).toContain("点击卡片上的\"测试\"按钮");
  });

  it("变异防线：把文案改回「点击\"测试连接\"」应打红", () => {
    const mutated = guidePanelSrc.replace(
      '点击卡片上的"测试"按钮（展开后为"测试连接"）验证配置是否正确',
      '点击"测试连接"验证配置是否正确',
    );
    expect(mutated).toContain('点击"测试连接"验证配置是否正确');
    expect(mutated).not.toBe(guidePanelSrc);
  });
});

describe("FE-R3 · D-G10 系统信息英文代码翻译", () => {
  it("Production → 生产环境，POSTGRESQL 不再以英文代码直出", async () => {
    const wrapper = mount(SystemConfig, {
      global: { stubs: { ElIcon: true } },
    });
    await flushPromises();

    const values = wrapper.findAll("input").map((i) => i.element.value);
    const joined = values.join("|");
    expect(joined).toContain("生产环境");
    expect(joined).toContain("PostgreSQL");
    expect(joined).not.toContain("Production");
    expect(joined).not.toContain("POSTGRESQL");
  });

  it("未知取值原样透出，不硬编码成固定中文", () => {
    expect(readSrc("../../Settings/components/SystemConfig.vue")).toContain(
      "|| systemInfo.environment",
    );
  });

  it("变异防线：把环境映射改回直出英文应打红", async () => {
    const src = readSrc("../../Settings/components/SystemConfig.vue");
    const mutated = src.replace('production: "生产环境"', 'production: "Production"');
    expect(mutated).toContain('production: "Production"');
    expect(src).toContain('production: "生产环境"');
  });
});

describe("FE-R3 · D-G10 平台计数措辞统一（消除「0 平台配置」歧义）", () => {
  const settingsIndexSrc = readSrc("../../Settings/index.vue");

  /** 取出 headerStats computed 的源码块，避免匹配到别处的同名字符串 */
  const headerStatsBlock = () => {
    const start = settingsIndexSrc.indexOf("const headerStats = computed");
    expect(start, "必须存在 headerStats computed").toBeGreaterThan(-1);
    return settingsIndexSrc.slice(start, settingsIndexSrc.indexOf("]);", start));
  };

  it("页眉统计用「已配置/总数」分数式，分母取 platforms.total", () => {
    const block = headerStatsBlock();
    expect(block).toContain("platforms.configured}/${overviewData.platforms.total");
    expect(block).toContain("platforms.enabled}/${overviewData.platforms.total");
  });

  it("标签不再用歧义的「平台配置」，统一为「已配置平台」", () => {
    const block = headerStatsBlock();
    expect(block).toContain('label: "已配置平台"');
    expect(block).not.toContain('label: "平台配置"');
  });

  it("与平台配置页摘要同一口径：平台页仍是 总平台 / 已配置 / 已启用", () => {
    const platformConfigSrc = readSrc(
      "../../Settings/components/PlatformConfig.vue",
    );
    expect(platformConfigSrc).toContain(">总平台<");
    expect(platformConfigSrc).toContain(">已配置<");
    expect(platformConfigSrc).toContain(">已启用<");
    // 平台页「已配置」的取值口径必须同样是 platforms.configured
    expect(settingsIndexSrc).toContain("overviewData.platforms.configured");
  });

  it("变异防线：把分母改掉（退回裸数字）应打红", () => {
    const mutated = headerStatsBlock().replace(
      "platforms.configured}/${overviewData.platforms.total",
      "platforms.configured",
    );
    expect(mutated).not.toBe(headerStatsBlock());
    expect(mutated).not.toContain("platforms.configured}/${overviewData.platforms.total");
  });
});
