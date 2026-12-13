/**
 * N1：追踪总数与追踪器列表同源
 *
 * 缺陷：追踪器页的「共 N 个追踪器」显示 0，而列表里有 1 个（QA复验-追踪器）。
 * 根因：总数直接取后端 `total`，一旦后端漏给 / 给 0（而列表里确有行），
 * 页面上的数字就和用户能看到的列表条数自相矛盾；且 `v-if="total > 0"`
 * 会让计数块整块消失，看起来像「没有追踪器」。
 *
 * 契约：**用户看到的列表才是真值** ⇒ 总数取 `max(接口 total, 本页 trackers.length)`。
 * 这样「总数」永远不小于列表里真实存在的行数，不会出现「有 1 行却说 0 个」。
 */

export function resolveTrackerTotal(res: unknown): number {
  const root = res as { data?: unknown } | null | undefined;
  const data = (root?.data ?? res) as
    | { total?: unknown; trackers?: unknown }
    | unknown[]
    | null
    | undefined;

  if (Array.isArray(data)) return data.length;

  const obj = data as { total?: unknown; trackers?: unknown } | null | undefined;
  const listLength = obj && Array.isArray(obj.trackers) ? obj.trackers.length : 0;
  const declared =
    obj && typeof obj.total === "number" && Number.isFinite(obj.total)
      ? Math.max(0, obj.total)
      : 0;

  // 列表里真实存在的行数优先于接口声明的 total（后者可能漏算）
  return Math.max(declared, listLength);
}
