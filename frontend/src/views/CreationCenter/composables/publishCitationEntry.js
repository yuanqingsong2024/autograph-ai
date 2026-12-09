/**
 * publishCitationEntry - 发布记录「去观察引用」入口的单一判定源
 *
 * 为什么需要它（根因）：
 * 创作中心发布记录列表此前把「帖子 ID」当成 URL 展示/拼链接（P1-9 交接卡），
 * 会误导用户以为能看到已发布内容。本模块统一「什么算真实已发布 URL」的判定，
 * 并给出「没有真实 URL 时按平台解释原因」的文案，杜绝假链接。
 *
 * 契约（对齐 P1-9-BE）：
 * - record.has_publish_url：后端统一判定的布尔（平台白名单 + URL 非空 + http(s) 前缀）。
 *   当前白名单仅 weibo（微博返回内容详情页）；头条/小红书返回的是创作中心管理页地址，
 *   微信无 URL，故它们的 has_publish_url 均为 false。
 * - record.publish_url：真实内容 URL（可能为 null）。
 * ⛔ 绝不把 platform_post_id 拼成链接、绝不编造链接。
 *
 * 容错降级：后端未落地（列表暂无 has_publish_url）时，has_publish_url !== true
 * ⇒ 不显示入口，只显示原因 ⇒ 天然不会出现假入口，BE 落地后自动生效。
 *
 * @module publishCitationEntry
 */

/** 无真实 URL 时的原因文案（按平台分，文案要能解释「为什么没有」） */
export const PUBLISH_URL_REASON = {
  /** 微信 / 其它无 URL 平台 */
  NO_LINK: "该平台未返回已发布链接",
  /** 头条 / 小红书：返回的是管理页地址，不是内容详情页 */
  ADMIN_PAGE_ONLY: "该平台当前只返回创作中心管理页地址，非内容地址",
  /** 微博但帖子 ID 有、URL 空 */
  POST_ID_ONLY: "未获取到已发布链接（仅有帖子 ID）",
};

/**
 * 返回的是「创作中心管理页地址」而非内容地址的平台。
 * 依据 backend/services/publishers/{toutiao_playwright,xiaohongshu_playwright}.py：
 * 它们的 url 是平台侧工作台地址（/profile_v4/graphic/articles、/creator/notes）。
 */
const ADMIN_PAGE_ONLY_PLATFORMS = new Set(["toutiao", "xiaohongshu"]);

/**
 * 归一化 record 的平台名：
 * - 原始接口项：platform 为单数字符串（/publishing/list 返回）；
 * - transform 后的列表项：平台在 platforms 数组（[{name, success}]）里，无单值字段。
 * 两种形态都要能取到平台名，才能按平台给原因文案。
 * @param {any} record
 * @returns {string}
 */
function pickPlatform(record) {
  const direct = record?.platform;
  if (typeof direct === "string") return direct;
  if (direct && typeof direct === "object" && typeof direct.name === "string") {
    return direct.name;
  }
  const list = record?.platforms;
  if (Array.isArray(list) && list.length > 0) {
    const first = list[0];
    if (typeof first === "string") return first;
    if (first && typeof first === "object" && typeof first.name === "string") {
      return first.name;
    }
  }
  return "";
}

/**
 * 判定一条发布记录是否显示「去观察引用」入口，并给出原因文案。
 *
 * ⚠️ 变异测试落点：显示条件是 `has_publish_url === true && publish_url 非空`。
 * 若把条件弱化成「publish_url 非空即显示」，头条/小红书（管理页 URL 非空但
 * has_publish_url=false）会被错误放行 ⇒ 单测必须变红（见 PublishingHistoryList 测试）。
 *
 * @param {any} record 发布记录（原始透传字段）
 * @returns {{showEntry: boolean, url: string, title: string, reason: string}}
 *   showEntry=true 时 url/title 用于跳转预填；showEntry=false 时 reason 非空。
 */
export function resolveCitationEntry(record) {
  const title = typeof record?.title === "string" ? record.title : "";
  const platform = pickPlatform(record);
  const hasFlag = record?.has_publish_url === true;
  const url = typeof record?.publish_url === "string" ? record.publish_url : "";

  // 唯一显示条件：后端布尔为真 且 URL 确实非空（双保险，防布尔/字段不同步）
  const showEntry = hasFlag && url.length > 0;
  if (showEntry) {
    return { showEntry: true, url, title, reason: "" };
  }

  // 没有真实 URL：按平台给出可解释的原因（绝不显示假链接）
  let reason = PUBLISH_URL_REASON.NO_LINK;
  if (platform && ADMIN_PAGE_ONLY_PLATFORMS.has(platform)) {
    reason = PUBLISH_URL_REASON.ADMIN_PAGE_ONLY;
  } else if (platform === "weibo" && record?.platform_post_id) {
    reason = PUBLISH_URL_REASON.POST_ID_ONLY;
  }
  return { showEntry: false, url: "", title, reason };
}
