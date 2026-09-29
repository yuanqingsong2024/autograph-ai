/**
 * usePostGenerateSignals - 发布前检查清单信号检测
 *
 * 纯前端启发式检测，基于正文文本/HTML 判定清单项通过状态
 * 可在 vitest jsdom 环境下测试
 *
 * @see §4.4 设计文档
 */

export type SignalStatus = 'pass' | 'fail' | 'manual' | 'na';

export interface DetectionResult {
  [itemId: string]: SignalStatus;
}

// 可配置常量
const MIN_PUBLISH_LENGTH = 1500; // 经验值，非平台规则

/**
 * 检测信号列表定义
 */
export const CHECKLIST_ITEMS = [
  { id: 'title-h1', name: '标题与正文 H1 一致', kind: 'auto' },
  { id: 'answer-block', name: '开头有直接回答段', kind: 'auto' },
  { id: 'stats-data', name: '含数据/统计', kind: 'auto' },
  { id: 'sources', name: '标注来源', kind: 'auto' },
  { id: 'faq-section', name: '含 FAQ 段落', kind: 'auto' },
  { id: 'schema', name: '发布页添加 JSON-LD', kind: 'manual' },
  { id: 'author-date', name: '作者与日期', kind: 'manual' },
  { id: 'images-alt', name: '图片有 Alt', kind: 'auto' },
  { id: 'internal-links', name: '内链', kind: 'manual' },
  { id: 'word-count', name: '长度充足', kind: 'auto' },
] as const;

/**
 * 解析 HTML 或纯文本，返回纯文本内容
 */
function extractText(htmlOrText: string): string {
  if (!htmlOrText) return '';
  // 如果包含 HTML 标签，使用 DOMParser 解析
  if (/<[a-z][\s\S]*>/i.test(htmlOrText)) {
    try {
      const parser = new DOMParser();
      const doc = parser.parseFromString(htmlOrText, 'text/html');
      return doc.body.textContent || '';
    } catch {
      // DOMParser 不可用，降级为简单去标签
      return htmlOrText.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
    }
  }
  return htmlOrText;
}

/**
 * 获取正文文本，去除标题部分（取首个 H1/p 之后的内容）
 */
function extractBodyText(content: string): string {
  const text = extractText(content);

  // 移除标题（第一个 # 或 <h1> 到下一个段落标记之前的内容）
  // 简化处理：去除开头到第一个真正段落的标记
  const titlePatterns = [
    /^#\s+.+$/m,                    // Markdown h1
    /^<h1[^>]*>.+<\/h1>/i,          // HTML h1
    /^<h2[^>]*>.+<\/h2>/i,           // HTML h2 (有时标题用 h2)
  ];

  let bodyText = text;
  for (const pattern of titlePatterns) {
    const match = text.match(pattern);
    if (match) {
      bodyText = text.substring(text.indexOf(match[0]) + match[0].length);
      break;
    }
  }

  return bodyText.trim();
}

/**
 * 检测标题与 H1 一致性
 */
function detectTitleH1(content: string, title?: string): SignalStatus {
  if (!title) return 'manual';

  const text = extractText(content);

  // 查找 Markdown h1
  const mdH1 = text.match(/^#\s+(.+)$/m);
  if (mdH1) {
    // 去掉可能的 # 和多余空白后比较
    const h1Text = mdH1[1].trim();
    return normalizeForCompare(h1Text) === normalizeForCompare(title) ? 'pass' : 'fail';
  }

  // 查找 HTML h1
  const htmlH1 = text.match(/<h1[^>]*>([^<]+)<\/h1>/i);
  if (htmlH1) {
    const h1Text = htmlH1[1].trim();
    return normalizeForCompare(h1Text) === normalizeForCompare(title) ? 'pass' : 'fail';
  }

  // 没有 H1
  return 'manual';
}

/**
 * 规范化文本用于比较（去空格、标点、小写）
 */
function normalizeForCompare(text: string): string {
  return text.replace(/\s+/g, ' ').replace(/[^\w一-鿿]/g, '').toLowerCase();
}

/**
 * 检测 Answer Block
 * 首段（去标题）长度 40-300 字且含关键词之一 → pass
 */
function detectAnswerBlock(content: string): SignalStatus {
  const bodyText = extractBodyText(content);
  if (!bodyText) return 'fail';

  // 取第一段（第一个换行或 <p>）
  const firstPara = bodyText.split(/\n|<p[^>]*>/i)[0].replace(/<[^>]*>/g, '').trim();

  if (firstPara.length < 40) return 'fail';
  if (firstPara.length > 300) return 'fail';

  // 关键词检测
  const answerKeywords = ['是', '指', '意味着', '可以', '是指定', '是一种', '是一', '称为', '叫做', '即'];
  const hasKeyword = answerKeywords.some(kw => firstPara.includes(kw));

  return hasKeyword ? 'pass' : 'fail';
}

/**
 * 检测数据/统计
 * 正则匹配数字+单位组合 ≥ 1 → pass
 */
function detectStatsData(content: string): SignalStatus {
  const text = extractText(content);

  // 数字 + 单位组合
  const statsPattern = /\d+(\.\d+)?\s*(%|％|万|亿|倍|元|美元|人民币|千克|公斤|米|厘米|人|次|篇|个|家|%)/g;
  const matches = text.match(statsPattern);

  return matches && matches.length >= 1 ? 'pass' : 'fail';
}

/**
 * 检测来源标注
 * 含 http(s):// 或「来源：/据…报道/数据来自」→ pass
 */
function detectSources(content: string): SignalStatus {
  const text = extractText(content);

  // URL 链接
  if (/https?:\/\//.test(text)) return 'pass';

  // 中文来源表达
  const sourcePatterns = [
    /来源[：:]/,
    /据[^\s]{0,10}报道/,
    /数据来自/,
    /参考[^\s]{0,10}/,
    /引用自/,
  ];

  return sourcePatterns.some(p => p.test(text)) ? 'pass' : 'fail';
}

/**
 * 检测 FAQ 段落
 * 标题含「常见问题/FAQ/Q&A」或 ≥2 个以 ？/? 结尾的小标题 → pass
 */
function detectFaqSection(content: string): SignalStatus {
  const text = extractText(content);

  // FAQ 标记
  if (/常见问题|FAQ|Q&A|问题解答/.test(text)) return 'pass';

  // 计算以问号结尾的标题数量
  const questionHeadings = text.match(/(?:^|\n)(#{1,4}\s*[^#\n]+[？?])/gm);
  const count = questionHeadings ? questionHeadings.length : 0;

  return count >= 2 ? 'pass' : 'fail';
}

/**
 * 检测图片 Alt 属性
 * 无 <img → na；全部含非空 alt → pass
 */
function detectImagesAlt(content: string): SignalStatus {
  // 查找所有 img 标签
  const imgTags = content.match(/<img[^>]*>/gi) || [];

  if (imgTags.length === 0) return 'na';

  // 检查每张图片是否有 alt 且非空
  const allHaveAlt = imgTags.every(img => {
    const altMatch = img.match(/alt=["']([^"']+)["']/i);
    return altMatch && altMatch[1].trim().length > 0;
  });

  return allHaveAlt ? 'pass' : 'fail';
}

/**
 * 检测内容长度
 */
function detectWordCount(content: string): SignalStatus {
  const text = extractText(content);
  const charCount = text.replace(/\s/g, '').length;

  return charCount >= MIN_PUBLISH_LENGTH ? 'pass' : 'fail';
}

/**
 * 主检测函数
 *
 * @param content 正文（HTML 或纯文本）
 * @param title 标题（可选，用于 H1 对比）
 * @returns 每项 ID → 状态
 */
export function detectSignals(content: string, title?: string): DetectionResult {
  if (!content) {
    // 空内容，全部 fail
    const result: DetectionResult = {};
    for (const item of CHECKLIST_ITEMS) {
      if (item.kind === 'manual') {
        result[item.id] = 'manual';
      } else {
        result[item.id] = 'fail';
      }
    }
    return result;
  }

  const result: DetectionResult = {};

  // 自动检测项
  result['title-h1'] = detectTitleH1(content, title);
  result['answer-block'] = detectAnswerBlock(content);
  result['stats-data'] = detectStatsData(content);
  result['sources'] = detectSources(content);
  result['faq-section'] = detectFaqSection(content);
  result['images-alt'] = detectImagesAlt(content);
  result['word-count'] = detectWordCount(content);

  // 手动确认项
  result['schema'] = 'manual';
  result['author-date'] = 'manual';
  result['internal-links'] = 'manual';

  return result;
}

/**
 * 获取检测项元数据
 */
export function getChecklistItemMeta(id: string): typeof CHECKLIST_ITEMS[number] | undefined {
  return CHECKLIST_ITEMS.find(item => item.id === id);
}

/**
 * 获取可配置的最小字数阈值
 */
export function getMinPublishLength(): number {
  return MIN_PUBLISH_LENGTH;
}
