"""
营销内容模板资产

确定性数据资产（无 LLM 依赖），供营销生成器与质检器等模块消费。
方法论文档迁移自 coreyhaines31/marketingskills（MIT）：
- copywriting / copy-frameworks（标题公式、清晰>聪明的转化原则）
- ad-creative 的 hook-system（Hook 三组件、8 种开头招式）
- marketing-psychology（说服力标签）
"""

# 标题公式（12 个，copy-frameworks 中文本地化）
HEADLINE_FORMULAS: list[dict[str, str]] = [
    {"id": "outcome_no_pain", "name": "达成结果而不必痛苦",
     "formula": "{result} 而不必 {pain}", "example": "深入分析用户行为，而不必淹没在数字里"},
    {"id": "outcome_by", "name": "通过方式达成结果",
     "formula": "通过 {how} 达成 {result}", "example": "通过查看访问者身份，获得更多线索"},
    {"id": "turn_into", "name": "把输入变成输出",
     "formula": "把 {input} 变成 {output}", "example": "把你的辛苦获客变成回头客"},
    {"id": "outcome_timeframe", "name": "在时限内达成结果",
     "formula": "在 {timeframe} 内达成 {result}", "example": "10 天拿回你的款"},
    {"id": "never_again", "name": "再也不用糟糕事",
     "formula": "再也不用 {bad_thing}", "example": "再也不用手动追款"},
    {"id": "question_pain", "name": "直击痛点的提问",
     "formula": "{pain_question}", "example": "还在为手动追款发愁？"},
    {"id": "stop_start", "name": "停止痛苦开始愉悦",
     "formula": "停止 {pain}，开始 {pleasure}", "example": "停止追发票。开始按时收款。"},
    {"id": "audience_feature", "name": "为受众打造的品类",
     "formula": "为 {audience} 打造的 {category}", "example": "为 Shopify 电商打造的深度数据分析"},
    {"id": "no_expertise", "name": "无需技能也能达成结果",
     "formula": "无需 {skill} 也能 {result}", "example": "不用懂 SEO 也能排到首页"},
    {"id": "differentiator", "name": "差异化定位",
     "formula": "唯一能 {differentiator} 的 {category}", "example": "会自己更新的 CRM"},
    {"id": "proof_number", "name": "数字证明",
     "formula": "{number} 个 {people} 正用它 {result}", "example": "50000 营销人用它发出更好的邮件"},
    {"id": "what_if", "name": "如果愿望成真",
     "formula": "如果你能 {desired_outcome} 会怎样？", "example": "如果你能把成交周期缩短 30% 会怎样？"},
]

# Hook 开头招式（8 种，hook-system 中文本地化）
HOOK_MOVES: list[dict[str, str]] = [
    {"id": "curiosity", "name": "好奇心缺口",
     "shape": "扣住关键名词：\"没人告诉你真正导致 {problem} 的原因\"",
     "caution": "文内必须兑现，否则是标题党，毒化转化率"},
    {"id": "bold_claim", "name": "大胆断言",
     "shape": "具体可证伪：\"这一个习惯替换掉了我全部的 {situation} 流程\"",
     "caution": "正文必须给出依据，否则失去信任"},
    {"id": "confession", "name": "第一人称忏悔",
     "shape": "\"我过去一直在用错误的方式 {action}\"",
     "caution": "无生活化细节则显假"},
    {"id": "contrast", "name": "前后对比",
     "shape": "第一拍呈现两个状态：\"换了 {solution} 之后，{pain} 再没出现过\"",
     "caution": "转变必须真实，不夸大"},
    {"id": "relatability", "name": "共鸣场景",
     "shape": "镜像超具体情境：\"下午 3 点，你正在喝第 4 杯咖啡赶稿\"",
     "caution": "具体性是全部机理，泛泛的共鸣无效"},
    {"id": "question", "name": "提问",
     "shape": "照抄买家输入的原句：\"{customer_question}\"",
     "caution": "用顾客原话，不要营销腔改写"},
    {"id": "countdown", "name": "承诺回报",
     "shape": "承诺文末回报的推进结构：\"读到最后，你会得到 {reward}\"",
     "caution": "回报必须真实存在，否则留存崩盘"},
    {"id": "proof_first", "name": "证据优先",
     "shape": "以结果/数据开场：\"{metric_or_result}\"",
     "caution": "证据本身要会说话，禁止编造数据"},
]

# 三拍叙事结构（Human Action Model）
NARRATIVES: dict[str, dict[str, str]] = {
    "human-action": {
        "name": "转化叙事（现状不适 → 更好愿景 → 行动路径）",
        "beat_1": "第一拍·现状不适：用顾客原话命名他们正在经历的痛点，让读者产生「就是说你本人」的识别",
        "beat_2": "第二拍·更好愿景：描述不适消失后的具体状态，让读者看到目的地",
        "beat_3": "第三拍·行动路径：明确「这一步」如何弥合差距——产品是桥，CTA 是过桥方式",
    },
}

# 说服力标签（M4，营销心理学，含伦理护栏描述）
PSYCHOLOGY_TAGS: dict[str, dict[str, str]] = {
    "social_proof": {"name": "社会认同", "desc": "突出证据点、客户数量、证言；仅用档案 proof_points 实据"},
    "loss_aversion": {"name": "损失厌恶", "desc": "强调不做的代价；基于档案 pain_points 合理推导并注明推断"},
    "anchoring": {"name": "锚定", "desc": "先给高参照再给本品价值；需用户提供真实信息"},
    "scarcity": {"name": "稀缺（伦理约束）", "desc": "仅限真实限时信息；禁止虚构倒计时"},
    "specificity": {"name": "具体性", "desc": "使用数字、时间、场景细节；无实据时要求用户补充，不编造"},
    "story": {"name": "故事弧", "desc": "以脱敏真实案例组织正文"},
    "authority": {"name": "权威背书", "desc": "引用档案里的资质与来源，无则不用"},
    "reciprocity": {"name": "互惠", "desc": "前置免费价值（清单/指南），再引 CTA"},
}

# 生成规则（写入 prompt 的固定约束，防止 LLM 编造）
GENERATION_RULES = [
    "动机与顾客语言必须来自给定的顾客原话，禁止用营销腔改写或编造引用",
    "同一招式/公式下的变体必须真实不同（换细分人群或动机角度），禁止同一句话措辞微调",
    "大胆断言/证据类不允许编造数据，无证据时标注 [需补充证据]",
    "好奇心缺口类必须在正文给出兑现点",
    "稀缺类仅限真实限时信息，禁止虚构倒计时",
]