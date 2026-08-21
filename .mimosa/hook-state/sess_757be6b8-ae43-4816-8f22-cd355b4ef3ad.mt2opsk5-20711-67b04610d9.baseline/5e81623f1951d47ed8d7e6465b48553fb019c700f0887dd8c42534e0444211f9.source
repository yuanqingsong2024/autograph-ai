/**
 * 系统预设模板数据
 *
 * 提供 6 个常用的内容创作模板，帮助用户快速开始创作
 *
 * @module config/systemTemplates
 */

/**
 * 系统预设模板列表
 * @type {Array<Template>}
 */
export const SYSTEM_TEMPLATES = [
  {
    id: "sys-article-professional",
    name: "专业文章模板",
    description: "适用于行业分析、深度报道、专业解读等内容创作",
    type: "system",
    contentType: "article",
    style: "professional",
    platform: "wechat",
    category: "文章",
    tags: ["专业", "深度", "分析", "行业"],
    usageCount: 1250,
    rating: 4.8,
    thumbnail: null,
    scenarios: ["行业报告", "市场分析", "技术解读", "趋势预测"],
    templateContent: `请根据以下要求生成一篇专业文章：

【主题】{{topic}}
【目标读者】{{audience}}
【核心观点】{{keyPoints}}

文章结构要求：
1. 引言：简要介绍背景，引出主题
2. 正文：分3-5个小节展开论述，每节有明确的小标题
3. 数据支撑：引用相关数据或案例
4. 结论：总结核心观点，给出建议或展望

写作风格：专业、客观、有深度，适当使用行业术语`,
    variables: [
      {
        name: "topic",
        label: "文章主题",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "audience",
        label: "目标读者",
        type: "text",
        required: false,
        defaultValue: "行业从业者",
      },
      {
        name: "keyPoints",
        label: "核心观点",
        type: "text",
        required: false,
        defaultValue: "",
      },
    ],
    exampleContent: `# 2024年人工智能行业发展趋势分析

## 引言

随着大语言模型技术的突破性进展，人工智能行业正在经历前所未有的变革...

## 一、技术发展现状

当前，AI技术主要呈现以下特点：
- 多模态能力显著提升
- 推理能力持续增强
- 应用场景不断拓展

## 二、市场规模与增长

根据最新数据显示，全球AI市场规模预计将在2025年达到...

## 三、未来发展趋势

展望未来，我们认为AI行业将呈现以下发展趋势...

## 结语

面对AI技术的快速发展，企业需要积极拥抱变化...`,
    createdAt: "2024-01-01T00:00:00Z",
    updatedAt: "2024-01-01T00:00:00Z",
  },
  {
    id: "sys-social-casual",
    name: "社交媒体轻松文案",
    description: "适用于微博、小红书等社交平台的轻松互动内容",
    type: "system",
    contentType: "social",
    style: "casual",
    platform: "weibo",
    category: "社交媒体",
    tags: ["轻松", "互动", "日常", "分享"],
    usageCount: 2100,
    rating: 4.7,
    thumbnail: null,
    scenarios: ["日常分享", "产品种草", "生活记录", "互动话题"],
    templateContent: `请生成一条社交媒体文案：

【内容主题】{{theme}}
【情感基调】{{tone}}
【目标平台】{{platform}}

要求：
1. 开头要有吸引力，可以用emoji或疑问句
2. 内容简洁有趣，控制在200字以内
3. 适当使用表情符号增加亲和力
4. 结尾可以引导互动（提问、投票等）
5. 添加3-5个相关话题标签`,
    variables: [
      {
        name: "theme",
        label: "内容主题",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "tone",
        label: "情感基调",
        type: "select",
        required: false,
        defaultValue: "轻松愉快",
        options: ["轻松愉快", "温馨感人", "幽默搞笑", "励志正能量"],
      },
      {
        name: "platform",
        label: "目标平台",
        type: "select",
        required: false,
        defaultValue: "微博",
        options: ["微博", "小红书", "抖音", "微信朋友圈"],
      },
    ],
    exampleContent: `🌟 今天发现了一个超棒的咖啡店！

藏在小巷子里的宝藏店铺，装修是我最爱的复古风～
☕ 拿铁超级顺滑，拉花也太好看了吧！
📍 就在xx路xx号，周末约起来呀~

你们平时喜欢去什么样的咖啡店呢？评论区告诉我！

#咖啡探店 #周末好去处 #生活小确幸 #打卡`,
    createdAt: "2024-01-01T00:00:00Z",
    updatedAt: "2024-01-01T00:00:00Z",
  },
  {
    id: "sys-marketing-creative",
    name: "创意营销文案",
    description: "适用于产品推广、活动宣传、品牌营销等场景",
    type: "system",
    contentType: "marketing",
    style: "creative",
    platform: "xiaohongshu",
    category: "营销",
    tags: ["创意", "营销", "推广", "转化"],
    usageCount: 1800,
    rating: 4.6,
    thumbnail: null,
    scenarios: ["产品推广", "活动宣传", "品牌故事", "促销活动"],
    templateContent: `请生成一篇创意营销文案：

【产品/活动】{{product}}
【核心卖点】{{sellingPoints}}
【目标人群】{{targetAudience}}
【营销目标】{{goal}}

文案结构：
1. 吸睛标题：制造好奇或痛点共鸣
2. 场景描述：让用户产生代入感
3. 产品介绍：突出核心卖点和差异化
4. 用户证言：增加可信度（可选）
5. 行动号召：明确的CTA引导

风格要求：创意新颖、情感共鸣、突出价值`,
    variables: [
      {
        name: "product",
        label: "产品/活动名称",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "sellingPoints",
        label: "核心卖点",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "targetAudience",
        label: "目标人群",
        type: "text",
        required: false,
        defaultValue: "年轻消费者",
      },
      {
        name: "goal",
        label: "营销目标",
        type: "select",
        required: false,
        defaultValue: "提升转化",
        options: ["提升转化", "品牌曝光", "用户互动", "引流获客"],
      },
    ],
    exampleContent: `【限时特惠】还在为熬夜后的暗沉肌肤烦恼？

🌙 加班到深夜，第二天镜子里的自己憔悴不堪...
这种感觉，是不是太熟悉了？

✨ XX精华液，专为都市夜猫子研发
- 3秒渗透，即刻提亮
- 熬夜修护，一夜焕肤
- 0添加配方，敏感肌也能用

💬 用户真实反馈：
"用了一周，同事都问我是不是去做了医美！"

🎁 限时福利：
前100名下单，买一送一！
点击链接，立即抢购 👇`,
    createdAt: "2024-01-01T00:00:00Z",
    updatedAt: "2024-01-01T00:00:00Z",
  },
  {
    id: "sys-video-script",
    name: "短视频脚本模板",
    description: "适用于抖音、快手等短视频平台的脚本创作",
    type: "system",
    contentType: "video",
    style: "creative",
    platform: "douyin",
    category: "视频",
    tags: ["短视频", "脚本", "创意", "抖音"],
    usageCount: 1650,
    rating: 4.5,
    thumbnail: null,
    scenarios: ["产品展示", "教程分享", "剧情演绎", "知识科普"],
    templateContent: `请生成一个短视频脚本：

【视频主题】{{topic}}
【视频时长】{{duration}}
【视频类型】{{videoType}}
【核心信息】{{coreMessage}}

脚本格式要求：
1. 开场（0-3秒）：吸引注意力的画面和文案
2. 痛点/悬念（3-8秒）：引发共鸣或好奇
3. 主体内容（8-50秒）：核心信息展示
4. 结尾（最后5秒）：行动号召或金句收尾

每个部分需要包含：
- 时间标记
- 画面描述
- 旁白/字幕
- 背景音乐建议（可选）`,
    variables: [
      {
        name: "topic",
        label: "视频主题",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "duration",
        label: "视频时长",
        type: "select",
        required: false,
        defaultValue: "30秒",
        options: ["15秒", "30秒", "60秒", "3分钟"],
      },
      {
        name: "videoType",
        label: "视频类型",
        type: "select",
        required: false,
        defaultValue: "产品展示",
        options: ["产品展示", "教程分享", "剧情演绎", "知识科普", "Vlog"],
      },
      {
        name: "coreMessage",
        label: "核心信息",
        type: "text",
        required: false,
        defaultValue: "",
      },
    ],
    exampleContent: `【短视频脚本】30秒产品展示

🎬 开场（0-3秒）
画面：产品特写，缓慢旋转
字幕：你还在为XXX烦恼吗？
BGM：轻快节奏，音量渐入

🎬 痛点（3-8秒）
画面：用户使用传统方式的困扰场景
字幕：传统方式太麻烦了...
旁白：每次都要花费大量时间...

🎬 解决方案（8-25秒）
画面：产品功能演示
字幕：
- 一键操作，3秒搞定
- 智能识别，精准高效
- 随时随地，轻松使用
旁白：现在有了XX，一切变得简单...

🎬 结尾（25-30秒）
画面：产品logo + 二维码
字幕：点击下方链接，立即体验！
BGM：音量渐弱，结束音效`,
    createdAt: "2024-01-01T00:00:00Z",
    updatedAt: "2024-01-01T00:00:00Z",
  },
  {
    id: "sys-news-formal",
    name: "新闻稿模板",
    description: "适用于企业新闻、产品发布、活动报道等正式场合",
    type: "system",
    contentType: "news",
    style: "formal",
    platform: "toutiao",
    category: "新闻",
    tags: ["新闻", "正式", "发布", "企业"],
    usageCount: 980,
    rating: 4.4,
    thumbnail: null,
    scenarios: ["企业新闻", "产品发布", "活动报道", "行业动态"],
    templateContent: `请生成一篇新闻稿：

【新闻主题】{{headline}}
【发布主体】{{organization}}
【核心事件】{{event}}
【发布时间】{{releaseDate}}

新闻稿结构（倒金字塔结构）：
1. 标题：简洁有力，突出核心信息
2. 导语：5W1H（何时、何地、何人、何事、为何、如何）
3. 主体：按重要性递减展开细节
4. 背景：相关背景信息补充
5. 结尾：联系方式或未来展望

写作要求：
- 客观中立，避免主观评价
- 语言正式，用词准确
- 数据具体，来源可靠
- 段落清晰，逻辑严谨`,
    variables: [
      {
        name: "headline",
        label: "新闻标题",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "organization",
        label: "发布主体",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "event",
        label: "核心事件",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "releaseDate",
        label: "发布时间",
        type: "text",
        required: false,
        defaultValue: "即日",
      },
    ],
    exampleContent: `XX科技发布新一代AI产品，引领行业智能化升级

【北京，2024年1月15日】XX科技今日正式发布其新一代人工智能产品"智能助手3.0"，该产品在自然语言处理、多模态理解等方面实现重大突破，标志着公司在AI领域的技术实力再上新台阶。

据悉，智能助手3.0采用了公司自主研发的大语言模型技术，相比上一代产品，响应速度提升50%，准确率提高30%。产品已获得多项国家专利，并通过了相关安全认证。

XX科技CEO张某表示："此次发布的新产品是我们团队两年研发的成果，将为用户带来更智能、更便捷的使用体验。"

关于XX科技：
XX科技成立于2015年，是国内领先的人工智能技术公司，专注于...

媒体联系：
联系人：李某
电话：xxx-xxxx-xxxx
邮箱：pr@xx.com`,
    createdAt: "2024-01-01T00:00:00Z",
    updatedAt: "2024-01-01T00:00:00Z",
  },
  {
    id: "sys-blog-humorous",
    name: "幽默博客模板",
    description: "适用于个人博客、生活分享、轻松阅读等内容",
    type: "system",
    contentType: "blog",
    style: "humorous",
    platform: "zhihu",
    category: "博客",
    tags: ["幽默", "生活", "分享", "轻松"],
    usageCount: 1120,
    rating: 4.6,
    thumbnail: null,
    scenarios: ["生活感悟", "经验分享", "吐槽日常", "趣味科普"],
    templateContent: `请生成一篇幽默风格的博客文章：

【文章主题】{{topic}}
【写作角度】{{angle}}
【目标读者】{{readers}}

写作要求：
1. 开头要有趣，可以用段子、比喻或反转
2. 行文轻松幽默，适当自嘲或吐槽
3. 在幽默中传递有价值的信息或观点
4. 可以使用网络流行语，但不要过度
5. 结尾可以是金句、反转或温馨收尾

风格参考：
- 像和朋友聊天一样自然
- 有梗但不尬
- 有态度但不偏激`,
    variables: [
      {
        name: "topic",
        label: "文章主题",
        type: "text",
        required: true,
        defaultValue: "",
      },
      {
        name: "angle",
        label: "写作角度",
        type: "text",
        required: false,
        defaultValue: "个人经历",
      },
      {
        name: "readers",
        label: "目标读者",
        type: "text",
        required: false,
        defaultValue: "年轻网友",
      },
    ],
    exampleContent: `# 当代打工人的早起修炼手册（血泪版）

你有没有这样的经历：

闹钟响了，你伸手一按，心想"再睡5分钟"。
然后一睁眼，发现已经过去了45分钟。
此时的你：😱

作为一个与早起斗争了二十多年的资深选手，我今天就来分享一下我的"早起失败大全"，希望大家引以为戒（不是）。

## 第一阶段：自我欺骗期

"我设了3个闹钟，肯定能起来！"
结果：全部被我在半梦半醒中关掉，而且完全不记得。

## 第二阶段：物理对抗期

把手机放到房间另一头，逼自己起床关闹钟。
结果：我学会了闭着眼睛走路，关完继续睡。

## 第三阶段：终极觉醒

直到有一天，我发现了一个绝招——
把闹钟铃声设成老板的语音消息。

效果：秒醒，还自带肾上腺素飙升。

---

所以说，早起的秘诀不是意志力，是恐惧啊朋友们！

（本文纯属虚构，如有雷同，说明你也是打工人）`,
    createdAt: "2024-01-01T00:00:00Z",
    updatedAt: "2024-01-01T00:00:00Z",
  },
];

/**
 * 模板分类列表
 */
export const TEMPLATE_CATEGORIES = [
  { id: "all", name: "全部", icon: "Grid" },
  { id: "文章", name: "文章", icon: "Document" },
  { id: "社交媒体", name: "社交媒体", icon: "ChatDotRound" },
  { id: "营销", name: "营销", icon: "Promotion" },
  { id: "视频", name: "视频", icon: "VideoCamera" },
  { id: "新闻", name: "新闻", icon: "Newspaper" },
  { id: "博客", name: "博客", icon: "Edit" },
];

/**
 * 获取系统模板数量
 * @returns {number}
 */
export const getSystemTemplateCount = () => SYSTEM_TEMPLATES.length;

/**
 * 根据 ID 获取系统模板
 * @param {string} id
 * @returns {Template|undefined}
 */
export const getSystemTemplateById = (id: string) => {
  return SYSTEM_TEMPLATES.find((t) => t.id === id);
};

/**
 * 获取热门系统模板（按使用次数排序）
 * @param {number} limit
 * @returns {Array<Template>}
 */
export const getPopularSystemTemplates = (limit = 3) => {
  return [...SYSTEM_TEMPLATES]
    .sort((a, b) => b.usageCount - a.usageCount)
    .slice(0, limit);
};

/**
 * 根据分类获取系统模板
 * @param {string} category
 * @returns {Array<Template>}
 */
export const getSystemTemplatesByCategory = (category: string) => {
  if (!category || category === "all") {
    return SYSTEM_TEMPLATES;
  }
  return SYSTEM_TEMPLATES.filter((t) => t.category === category);
};

export default SYSTEM_TEMPLATES;
