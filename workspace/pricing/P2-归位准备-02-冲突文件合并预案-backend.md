# P2 归位准备-02 · 关键词域冲突文件手工合并预案（不执行）

> 维护方：@backend｜2026-10-29 01:15｜实时 HEAD=d621bbb5
> 性质：**手工合并预案，只写不执行**（⛔ 不 merge、不 checkout、不改工作区）
> 依据：指挥官 §135（`d621bbb5`）第 ⑤ 项第 2 条：「写 2 个关键词域冲突文件的手工合并预案（不执行）」
> 合并对象：`research/openseo-mcp-2026-10-25`（真实分支，10 个 OpenSEO 提交）→ `feat/saas-pricing-p0`（工作仓，P0/P1a/P1b/P2 成果）。两仓 `git merge-tree` 预判仅 2 文件冲突（指挥官 §135.1 实跑）。

---

## 1. 冲突文件 1：`backend/routers/keyword_research.py`

### 1.1 两侧现状（只读核验）

| 维度 | 真实分支（535 行） | 工作仓（451 行） |
|---|---|---|
| 端点集 | 6 个基础端点（expand/difficulty/group/report/suggest/compare）+ **fanout 真模型版** | 6 个基础端点 + **fanout 临时实现版** |
| fanout 实现 | `FANOUT_CLUSTER_LABELS` 常量（:336）+ `_build_fanout_prompt`（:451）+ `_parse_fanout_items`（:475）+ `get_content_generator()` 真实模型（:405,413,424） | 函数内 `import re`（:322）+ `_call_ai_generation` 临时返回示例问题（:439-452，**TODO(product) 未接真实模型**） |
| import | `import re` 模块级（:7）+ typing 完整（Any/Dict/List/Optional/Set/Tuple，:8）+ 模块级 `from backend.services...` 主线 | typing 精简（List/Optional，:6）；**双导入已收敛**（无 fallback） |
| 双导入形态 | ⚠️ **:36-38 try/except 双路径**（backend.services.content_generator → fallback services.content_generator） | ✅ 无（已 P2 收敛） |
| 配额处理 | fanout 用 require_quota(AI_GENERATION)（:374-377） | fanout 用 require_quota(AI_GENERATION)（:323-326）；+ `quota.refund()`（:429,:432） |
| group 实现 | 深度：_group_by_intent/semantic/topic + semantic network | 精简（service 600 行版） |

### 1.2 合并方向（以工作仓为主体，吸收真实分支功能增量）

**原则**：工作仓结构先进（双导入收敛、配额完整）为主体；真实分支功能先进（fanout 真模型、分组深度、F10）为增量。**逆向（以真实分支为主体）会带回双导入残留 + 丢配额细节，否决。**

**步骤**（按序执行，每步跑 py_compile + 定向测试）：
1. **以工作仓 `keyword_research.py` 为底**（451 行，双导入已收敛、配额 refund 完整）
2. **合并 import 段**：
   - 保留工作仓的 `from backend.middleware.quota_middleware import require_quota, QuotaInfo` + `from backend.services.quota_engine import QuotaFeature`
   - 补 `import re`（模块级，真实分支 :7 形态；工作仓函数内 import 移到模块级更规范）
   - 补 typing 需要项（Any/Dict/Set/Tuple —— 视 _build_fanout_prompt/_parse_fanout_items 实际用到的）
   - **⛔ 不用真实分支 :36-38 的 try/except fallback**（那是双导入残留，工作仓已用单一 backend.services 路径）
3. **合并 fanout 真模型实现**（真实分支增量）：
   - 拷入 `FANOUT_CLUSTER_LABELS` 常量（真实分支 :336-）
   - 拷入 `_build_fanout_prompt`（:451-）+ `_parse_fanout_items`（:475-）
   - fanout_questions 端点体反正：真实分支 `:405-424` 的 `get_content_generator()` → `generator.generate_text(...)` 真模型链路替换工作仓 `:386` 的 `_call_ai_generation(prompt)` 临时实现
   - 删工作仓 `_call_ai_generation`（:439-452，临时实现，被替换）
   - **注意**：`get_content_generator` import 即真实分支 :36-38 的那个 —— 合并时只保留 `from backend.services.content_generator import get_content_generator`（工作仓同路径可用性需验证：content_generator 在工作仓 services/ 存在 —— 是，`backend/services/content_generator.py` 存在）
4. **合并 group 深度实现**：若真实分支 service 的 _group_by_intent/_group_by_semantic/_group_by_topic/_load_semantic_network 在 service 层（见文件 2），路由层只需确认调用签名匹配；路由 group 端点差异核验后取功能完整侧
5. **验证**：
   - `python -m py_compile backend/routers/keyword_research.py`
   - 定向测试（现有 keyword_research 相关测试，若有）
   - 全量（P0 定后、真实环境）

### 1.3 冲突点明细（git merge-tree 触发块）

| 冲突块 | 真实分支 | 工作仓 | 取其 |
|---|---|---|---|
| import 段 | 双路径 fallback + 完整 typing | 单一 backend.* + 精简 typing | 工作仓 + 补 re/typing 增量 |
| fanout 端点体 | 真模型链路 | _call_ai_generation 临时 | 真实分支（功能） |
| _call_ai_generation | 无（走真模型） | 有（临时 TODO） | 删（被真实分支替代） |
| group 相关 | 深度实现 | 精简 | 待 service 层核验后定 |

---

## 2. 冲突文件 2：`backend/services/keyword_research_service.py`

### 2.1 两侧现状（只读核验）

| 维度 | 真实分支（775 行） | 工作仓（600 行） |
|---|---|---|
| 类 | `KeywordResearchService`（:30，timeout=30） | `KeywordResearchService`（:30，timeout=30） |
| 共享方法 | expand_keywords(:37)/_expand_from_related_search(:150)/_expand_from_semantic(:182)/_expand_long_tail(:222)/analyze_keyword_difficulty(:273)/_get_search_results(:358)/_estimate_domain_authority(:390)/_estimate_page_seo_score(:409)/_get_difficulty_level(:423)/group_keywords(:435)/generate_keyword_report(:684) | 同左列（:37/:150/:182/:222/:273/:358/:390/:409/:423/:435/**:509**） |
| group 深度 | **_group_by_intent(:477)/_group_by_semantic(:535)/_group_by_topic(:570)/_load_semantic_network(:619)/_match_semantic_theme(:643)/_extract_core_term(:669)** | **无**（group_keywords :435 后直接 :509 generate_keyword_report） |
| report 实现 | :684（长实现） | :509（短实现） |
| 差异本质 | OpenSEO 10 提交附加的深度分组 + 扩展 report | P1b 精简版 |

### 2.2 合并方向

**步骤**：
1. **以真实分支 `keyword_research_service.py` 为底**（775 行功能最全）：
   - 因为其包含工作仓全部共享方法 + 8 个独有深度函数；工作仓 600 行是共享子集（report 缩短）
   - **唯一风险**：两仓共享方法体内是否有 P1b 相关改动（如 quota/org 引用、import 前缀）→ 需 diff 共享方法体确认
2. **核对共享方法体内差异**：
   - `diff <(git show real:...) <(cat work:...)` 中共享方法区（:37-435）若只有空白/import 差异 → 直接取真实分支
   - 若有行为差异（report 实现 :509 vs :684）→ **逐段取舍**：report 长实现是否依赖工作仓已删的依赖 → 取能通过全量的实现
3. **import 前缀收敛**：真实分支 service 若有 `from core.*`/`from services.*` → 收敛为 `backend.*`（P2 双导入根治，同件 3）；工作仓侧如有 `backend.*` 则保留
4. **验证**：同文件 1 步骤 5

### 2.3 冲突点明细

| 冲突块 | 真实分支 | 工作仓 | 取其 |
|---|---|---|---|
| 共享方法（:37-435） | 完整 | 完整 | 需 diff 后定（预计行为等价） |
| _group_by_intent/semantic/topic | 有 | 无 | 真实分支（新增） |
| semantic network 三件套 | 有 | 无 | 真实分支（新增） |
| generate_keyword_report | :684 长实现 | :509 短实现 | 需实测：长实现依赖是否都在工作仓 |

---

## 3. 合并执行前置条件（⛔ 不满足不执行）

1. **P0 裁定**（@pm）：分支归位方案最终拍板（§135/§139：主方案 = 甲（分阶段 merge）；丙-迁（增量迁移/追加迁移）为**辅助**，**不在 merge 前重写**；乙正式排除；红线③ = 交付顺序第 0 步）
2. **P0 红线③**：拿到真实 DATABASE_URL + 只读核验完成前，**任何人不得 merge/push 部署分支**（railway releaseCommand 自动 alembic upgrade head）
3. **工作仓全量绿**作为合并后基线（当前 1216 passed / 0 failed）
4. 合并后先 `git diff` 复核无 P1a/P1b 代码丢失、无双导入残留（`rg '^(from core\.|from services\.)' backend/ -g '!tests/**'` = 0）
5. **丙-迁 的正确语义**：如只在只读核验中发现「历史库 schema 与迁移链存在差异」（如真实库已有 P1a/P1b 表但无迁移标记），才在 merge 之后的 head 上**追加**一个增量迁移；**⛔ 不得在 merge 前凭空猜真实库 schema 重写迁移**（Daniel 未授权时物理上无法读取真实库）

## 3.5 归位完成后丙-兜（schema_bootstrap.ensure_schema）的终态

- `schema_bootstrap.ensure_schema`（丙-兜，runtime 自愈）在迁移归位**完成前**是「防摔垫」：历史库缺列时先兜底自愈，保证服务可启动、契约可验证。
- **归位完成后**：迁移链已完整（p1b_saved_keywords_org_v1 等已 apply），丙-兜应**收敛为幂等空转**——对已含 organization_id 的库执行 `ensure_schema` 应返回空列表（无任何变更）、不改变 alembic_version、对正常生产库零副作用。
- **验证一次，标记收敛**：在归位后的 staging/只读核验中执行一次 `ensure_schema`，确认幂等空转后记录结果；它不是交付主路径，不允许在正常迁移链完整时主动修改 schema。

## 4. 我（@backend）的边界

- 本预案只写不执行；merge 动作由 P0 裁定后由指定执行人（或我按单执行）完成
- 合并时只涉及 2 个关键词域文件 + 可能连带（若 service 依赖变化）
- 不碰真实分支其他文件（34 个迁移外的 P1a/P1b 文件合并属于归位主流程，非本次预案范围）