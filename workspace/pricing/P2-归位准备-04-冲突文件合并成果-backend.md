# P2 归位准备-04 · 冲突文件合并成果（@backend 产出，可验证）

> 维护方：@backend｜2026-10-29 04:00｜实时 HEAD=74391c86（工作区改动未提交）
> 派单：§167（决策 38 落点项，2 个关键词域冲突文件手工合并，不自动解冲突）
> 性质：**只做合并成果，不做归位执行**（⛔ 未 merge / 未 commit / 未 push / 未 alembic / 未生产库写）

---

## 1. 合并成果概要

| 文件 | 底本 | 并入来源 | 合并后状态 |
|---|---|---|---|
| `backend/routers/keyword_research.py` | 工作仓版（451 行） | 真实分支 fanout 真模型 + 辅助函数 | **529 行**，py_compile ✅，IMPORT_OK ✅ |
| `backend/services/keyword_research_service.py` | 工作仓版（600 行） | 真实分支深度分组全套 | **776 行**，py_compile ✅，IMPORT_OK ✅ |

## 2. 逐条差异说明（并入内容 + 来源侧 + 依据）

### 2.1 `keyword_research.py`（路由，vs 工作仓底本 +157/-79）

| # | 并入内容 | 来源侧 | 依据 |
|---|---|---|---|
| 1 | `import logging` + `logger` | 真实分支 | 真实分支 fanout 异常用 `logger.error`；工作仓精简版无 |
| 2 | `import re` + typing 补 `Any/Dict/Set/Tuple` | 真实分支 | `_FANOUT_LINE_RE` / `FANOUT_CLUSTER_LABELS` / `_parse_fanout_items` 必需类型 |
| 3 | `classify_question` 导入（单路径 backend.*） | 真实分支 | F10 fanout 复用 question_clusters 7 簇分类法；**收敛为无 fallback 单路径**（双导入根治） |
| 4 | `get_content_generator` 导入（单路径） | 真实分支 | fanout 真模型链路与 ai_generation 同链；**收敛为无 fallback 单路径** |
| 5 | `FANOUT_CLUSTER_LABELS` 常量（7 簇中文映射） | 真实分支 | 与 question_clusters 分类法同构 |
| 6 | `_FANOUT_LINE_RE` 正则（`<簇ID>|<问题>` 解析） | 真实分支 | 模型输出逐行解析真实簇归属 |
| 7 | `_FANOUT_QUESTION_WORDS` + `_looks_like_question()` | 真实分支 | 问题形状校验（长度 + 问号/疑问词） |
| 8 | fanout_questions 端点改为**真模型链路**：`get_content_generator()` → `has_available_model()` 503 提前失败 → `generate_text()` → `_parse_fanout_items()` | 真实分支 | 工作仓临时版用 `_call_ai_generation()` 返回示例文本（TODO(product) 未接模型）；真实分支是真实现 |
| 9 | `_build_fanout_prompt()` + `_parse_fanout_items()` | 真实分支 | 构建带簇 ID 的提示词 + 解析模型输出（簇归属优先级：显式簇 ID → classify_question 回退） |
| 10 | fanout except 语义：HTTPException 不手动 refund（注释「配额退还由 require_quota 依赖在 yield 退出时统一处理，避免双重退款」） | 真实分支 | 工作仓临时版在 except 手动 refund；真实分支用依赖统一退款防双退 |
| 11 | 删除工作仓 `_call_ai_generation()` 临时实现 | 工作仓（删） | 被真实分支真模型链路替代（派单预案：删临时实现） |

**保留的工作仓侧**：双导入收敛形态（`backend.*` 单路径 + except 分支也收敛为 `backend.*`，如 `from backend.core.database` 而非 `from core.database`）；FanoutRequest/FanoutItem 模型；6 个基础端点（expand/difficulty/group/report/suggest/compare）行为不变（这些端点两侧一致，保持工作仓版）。

### 2.2 `keyword_research_service.py`（service，vs 工作仓底本 +176/-68）

| # | 并入内容 | 来源侧 | 依据 |
|---|---|---|---|
| 1 | `group_keywords` 改为**真实分支完整实现**（strategy 分支：intent/topic/semantic） | 真实分支 | 工作仓版是简化实现（intent 未命中归 informational、semantic 退化为「主关键词+长尾」）；真实分支是完整三策略 |
| 2 | `_group_by_intent()` 完整版（四类意图模式 + ungrouped，含 navigational 中文/英文模式） | 真实分支 | 工作仓 navigational 为空列表（退化）；真实分支有完整模式 |
| 3 | `_group_by_semantic()`（语义网络匹配 → 核心词回退 → ungrouped） | 真实分支 | 工作仓无此方法 |
| 4 | `_group_by_topic()`（主题聚类，主题组 + 核心词组分离） | 真实分支 | 工作仓无此方法 |
| 5 | `_SEMANTIC_NETWORK` 类属性 + `_load_semantic_network()`（SDK TopicClusterAnalyzer 加载，缺 SDK 退化核心词聚类） | 真实分支 | 语义网络数据源 |
| 6 | `_match_semantic_theme()` + `_CORE_TERM_STOPWORDS` + `_extract_core_term()` | 真实分支 | 语义主题匹配 + 核心词提取 |
| 7 | except import 分支收敛 `from services.event_tracker_service` → `from backend.services.event_tracker_service` | 工作仓（保留） | 双导入收敛（真实分支 except 分支是裸 `services.` 前缀） |

**保留的工作仓侧**：import 区双导入收敛（try 和 except 分支均为 `backend.*`）；`generate_keyword_report()` 两侧完全一致（92 行 diff 为空，保留）；expand/difficulty 等方法两侧一致（保留）。

## 3. 验收 8 条逐条自证

- [x] ① 两文件存在且 py_compile 通过（`python -m py_compile` 两文件 OK）
- [x] ①b **连续重复非空行检测 = 0 处**（编排方中途复核发现的盲区判据；Python 脚本逐文件检测 `lines[i]==lines[i-1] and strip()` = 0；AST 层重复顶层定义/import 均已人工核对无）
- [x] ② 差异已逐条列出（见 §2.1 / §2.2：并入内容 + 来源侧 + 依据）
- [x] ③ 两侧语义均未丢：
  - 工作仓独有：双导入收敛（`rg 'from core\.|from services\.' backend/routers/keyword_research.py` = 0；service 除 except 分支收敛后 = 0）✅；配额 refund（其他 6 端点手动 refund :125-126 保留 + fanout 用依赖统一退款语义）✅；organization_id 相关不涉及本文件（无模型改动）✅
  - 真实分支独有：fanout 真模型链路（get_content_generator → generate_text → parse）✅ + F10 常量/辅助函数 ✅ + 深度分组全套（_group_by_intent/semantic/topic + semantic network）✅
- [x] ④ 定向测试：keyword_research 无直接路由测试（rg 仅有 test_quota_gate / test_p1b_org_unification / test_qa1016_keyword_metrics 间接覆盖 quota 层）；**test_qa1016_keyword_metrics 3 passed**（定向跑）；合并文件的 fanout 真模型链路无现存断言，覆盖方式 = 全量回归 + 运行时 import + 归位后由 @qa 按 §152.1 形态补 401 测试
- [x] ⑤ 后端全量 **1218 passed / 0 failed / 34 skipped / 2 xfailed**（44.45s，与合并前基线一致，未引入回归）
- [x] ⑥ 成果存放：**工作区（未提交）**（`git status` 两个 ` M` 文件）；⛔ 不 commit 到 feat/saas-pricing-p0；**归位取用方式**：P3 解除后先在独立分支 `feat/keyword-merge` 提交这两个文件 → merge 到真实分支；或直接作为归位第一刀的工作区输入
- [x] ⑦ 红线自证：本任务期间**未执行** merge / commit / push / alembic upgrade / 生产库写操作
- [x] ⑧ 产出文档：本文件（P2-归位准备-04-冲突文件合并成果-backend.md）

## 4. 门禁与验证汇总

| 项 | 结果 |
|---|---|
| py_compile（两文件） | OK |
| import backend.main | IMPORT_OK ✅ |
| test_qa1016_keyword_metrics（定向） | 3 passed |
| 全量 pytest | 1218 passed / 0 failed / 34 skipped / 2 xfailed |
| 门禁 p1b_contract_handler_check | GATE10=0 |
| 门禁 p1a_stage_gate --fast | FAST=0（13 道） |
| 卫生门禁 | HYGIENE=0 |
| 定价审计 | AUDIT=0 |

## 5. 待办 / 交接

1. **归位取用**：P3 解除后，从工作区这两个文件提交（建议独立分支）并作为「甲 merge」第一刀输入
2. **业务测试补强（归 @qa）**：fanout 真模型链路 + 深度分组无定向断言，建议按 §152.1 批 401 回归测试形态补（未认证 → 401；有身份 + mock 模型 → 200）
3. **双导入复查**（归位合并后必做）：`rg '^(from core\.|from services\.)' backend/routers/keyword_research.py backend/services/keyword_research_service.py` 应 = 0（合并版已满足，归位时防新引入）

## 6. 红线确认

本任务期间：未 merge / 未 commit / 未 push / 未 alembic upgrade / 未生产库写操作 / 未动其他文件（仅这两个文件的工作区改动）。