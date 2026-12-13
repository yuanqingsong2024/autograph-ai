/**
 * 平台图标映射（A-M2）—— 全站唯一来源
 *
 * 背景：发布步骤与数据采集页原先各自内联一份 emoji 映射（💬🔥📕📰…），
 * 同一个平台在不同页面长得不一样，且 emoji 在不同系统字体下渲染尺寸/色彩不可控。
 * 这里收敛成一份「平台 value → Element Plus 矢量图标组件」的映射：
 *   - 统一线宽与基线（都是 1em 见方的 SVG，随 font-size 缩放）
 *   - 随主题色继承 currentColor，亮/暗模式自动适配
 *   - 未知平台回落到 Platform，避免渲染成空白
 *
 * ⛔ 新增平台只改这里，不要在页面里再内联一份映射（会造成样式再次不统一）。
 */
import {
  ChatDotRound,
  Reading,
  Search,
  Cellphone,
  Compass,
  Promotion,
  Monitor,
  TrendCharts,
  DataLine,
  ChatLineSquare,
  Document,
  Notebook,
  VideoCamera,
  Film,
  VideoPlay,
  Platform,
} from "@element-plus/icons-vue";

/** 平台 value → 矢量图标组件 */
export const PLATFORM_ICON: Record<string, unknown> = {
  // 社交/内容平台
  weibo: ChatDotRound,
  wechat: ChatLineSquare,
  xiaohongshu: Notebook,
  toutiao: Document,
  douyin: VideoCamera,
  bilibili: Film,
  kuaishou: VideoPlay,
  // 内容/问答平台
  zhihu: Reading,
  baidu: Search,
  "36kr": Cellphone,
  huxiu: Compass,
  sspai: Promotion,
  ithome: Monitor,
  wallstreetcn: TrendCharts,
  cls: DataLine,
};

/** 兜底图标：未知平台不渲染空白（⚠️ 必须真实存在，Platform 在 icons-vue 里已登记） */
export const PLATFORM_ICON_FALLBACK = Platform;

/** 取平台图标组件；未知平台回落到兜底图标 */
export function platformIconOf(platform: string | undefined | null) {
  if (!platform) return PLATFORM_ICON_FALLBACK;
  return PLATFORM_ICON[platform] || PLATFORM_ICON_FALLBACK;
}
