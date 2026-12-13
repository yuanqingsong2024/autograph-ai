/**
 * D-G8：顶栏计数器的跳转目标（唯一映射）
 *
 * 缺陷：点顶栏「AI生成」计数器除弹 Tooltip 外无任何反应 —— 计数器看起来像可点的入口，
 * 实际是个死块。契约：三个计数器都可点击，并跳转到**对应的列表页**（内容库按类型筛选）。
 */

export type NavbarCounterKey = "aiGeneration" | "published" | "drafts";

export interface NavbarCounterTarget {
  path: string;
  query?: Record<string, string>;
}

/**
 * 与内容库 ContentFilters 的类型值同源：
 * 全部=all / 采集数据=collected / 生成内容=generated / 已发布=published
 */
export const NAVBAR_COUNTER_TARGETS: Record<NavbarCounterKey, NavbarCounterTarget> = {
  aiGeneration: { path: "/content-library", query: { type: "generated" } },
  published: { path: "/content-library", query: { type: "published" } },
  drafts: { path: "/content-library", query: { type: "generated" } },
};

/** 取跳转目标；未知 key 回落到内容库全量列表（不留死链） */
export function resolveCounterTarget(key: NavbarCounterKey): NavbarCounterTarget {
  return NAVBAR_COUNTER_TARGETS[key] ?? { path: "/content-library" };
}

/**
 * 计数器无障碍名（读屏/悬停都能确认「点了会去哪」）
 *
 * count 为可选：传入时把数字也念出来（读屏用户不看视觉数字），
 * 不传则只给「标签 + 点了会去哪」，两种调用都要能说清去向。
 */
export function counterAriaLabel(
  key: NavbarCounterKey,
  label: string,
  count?: number,
): string {
  const target = resolveCounterTarget(key);
  const filterText =
    target.query?.type === "generated"
      ? "生成内容"
      : target.query?.type === "published"
        ? "已发布内容"
        : "全部内容";
  const countText =
    typeof count === "number" && Number.isFinite(count)
      ? `${count}，`
      : "";
  return `${label} ${countText}点击查看${filterText}`.replace(/\s+/g, " ");
}
