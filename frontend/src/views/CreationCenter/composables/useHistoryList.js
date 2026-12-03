/**
 * useHistoryList - 创作中心「最近生成 / 最近发布」列表的单一数据源
 *
 * 为什么需要它（根因）：
 * AIGenerationTab 与 PublishingTab 原本各自维护 historyItems/historyCount，
 * 并在初始化时把计数硬编码为 12 / 8、在请求失败时塞入 mock 假数据。
 * 顶部「已生成」统计则来自另一条独立请求（useConfigIntegration.loadRealStats）。
 * 两条链路无关联 ⇒ 新账号出现「列表 共 12 条」与顶部「已生成 0」矛盾、
 * 且加载/报错时渲染假数据，表现为「文案一闪而过 / 大面积空白」。
 *
 * 本 composable 作为唯一数据源：
 * - 不硬编码计数，total 取自接口返回的 total；
 * - 请求失败不伪造数据，保持空列表 + loadError 标记（由组件渲染空状态文案）；
 * - 用请求序号 + 卸载标记防止竞态（组件卸载/快速切换时旧响应覆盖新状态）。
 *
 * @module useHistoryList
 */

import { ref, computed } from "vue";

/**
 * @param {Object} options
 * @param {(params: {page: number, size: number}) => Promise<any>} options.fetchList 列表接口
 * @param {number} [options.pageSize] 每页条数，默认 10
 * @param {(item: any) => any} [options.transform] 接口项 → 展示项
 * @param {(raw: any) => {items: any[], total: number}} [options.normalize] 兼容不同响应包裹
 */
export function useHistoryList({
  fetchList,
  pageSize = 10,
  transform,
  normalize,
}) {
  const items = ref([]);
  const total = ref(0);
  // loading 初始即 true：首次渲染帧（onMounted 调 load() 之前）也必须是加载态，
  // 否则新账号会先闪一帧空态文案「暂无生成记录」再跳骨架/列表 —— 即 R4 的短暂空白期。
  const loading = ref(true);
  const loaded = ref(false);
  const loadError = ref(false);

  // 竞态防护：每次发起请求自增，只有最新请求的响应才允许写入状态
  let requestSeq = 0;
  let disposed = false;

  const defaultNormalize = (raw) => {
    const list =
      raw?.items ||
      raw?.data?.items ||
      (Array.isArray(raw?.data) ? raw.data : raw?.data) ||
      [];
    const responseTotal = raw?.total ?? raw?.data?.total;
    return {
      items: Array.isArray(list) ? list : [],
      // 列表计数必须与顶部统计同源：优先接口 total，无 total 时回退到本次条数
      total:
        typeof responseTotal === "number"
          ? responseTotal
          : Array.isArray(list)
            ? list.length
            : 0,
    };
  };

  const normalizeFn = normalize || defaultNormalize;

  /**
   * 加载列表。已加载且非强制时跳过（懒加载）。
   * @param {{force?: boolean}} [opts]
   */
  const load = async ({ force = false } = {}) => {
    if (disposed) return;
    if (loaded.value && !force) return;

    const seq = ++requestSeq;
    loading.value = true;
    try {
      const response = await fetchList({ page: 1, size: pageSize });
      // 旧请求返回或组件已卸载：丢弃，避免覆盖新状态
      if (seq !== requestSeq || disposed) return;

      const { items: rawItems, total: rawTotal } = normalizeFn(response);
      items.value = transform ? rawItems.map(transform) : rawItems;
      total.value = rawTotal;
      loadError.value = false;
      loaded.value = true;
    } catch (error) {
      // 失败不伪造数据：保持空列表，交由组件渲染空状态文案
      if (seq !== requestSeq || disposed) return;
      items.value = [];
      total.value = 0;
      loadError.value = true;
      loaded.value = true;
      // 保留 error 由调用方决定是否提示（静默空状态优于假数据）
      void error;
    } finally {
      if (seq === requestSeq && !disposed) loading.value = false;
    }
  };

  /** 本地新增一条记录（生成/发布成功后即时反馈），计数与列表同步 +1 */
  const prependItem = (item) => {
    items.value.unshift(item);
    total.value += 1;
  };

  /** 组件卸载时调用，阻止后续响应写入 */
  const dispose = () => {
    disposed = true;
  };

  /** 刷新（强制重新拉取） */
  const refresh = () => load({ force: true });

  return {
    items,
    total,
    loading,
    loaded,
    loadError,
    load,
    refresh,
    prependItem,
    dispose,
  };
}

/**
 * 列表展示用：最多显示 maxDisplay 条
 */
export function useDisplayedItems(items, maxDisplay) {
  return computed(() => (items.value || []).slice(0, maxDisplay));
}
