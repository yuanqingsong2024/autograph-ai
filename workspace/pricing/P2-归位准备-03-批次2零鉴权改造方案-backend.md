# P2 归位准备-03 · 批次 2（零鉴权清收）改造方案（先写方案，不落代码）

> 维护方：@backend｜2026-10-29 01:20｜实时 HEAD=d621bbb5
> 性质：**方案文档，只写不落代码**（⛔ 等 P0 归位裁定后再施工）
> 依据：指挥官 §135 第 ⑤ 项第 3 条「批次 2 零鉴权批 1 的改造方案（先写方案不落代码，等 P0 定了再动）」+ §133（批次 2 降 P1 暂缓）+ P0.5-路由层改造清单.md（批次 1/2/3 盘点）

---

## 1. 现状核对（实跑，2026-10-29 01:20）

| 指挥官点名的批次 2 项 | 实测状态 | 证据 |
|---|---|---|
| ① 5 个零鉴权文件加鉴权 | ✅ **已完成**（`1884b438`「零鉴权批 1 —— 5 文件 33 条路由加 get_current_user」） | 5 文件（content_rewriting/crawler_monitoring/sort_order/workspace/storage）已不在零鉴权文件列表；`grep -c Depends(get_current_user)` 全 >0 |
| ⑥ 仓级统一导入前缀 | ✅ **已完成**（双导入根治 f26fc2fd/f2923095/d5a32636） | `rg '^(from core\.\|import core\.)' backend/ -g '!tests/**'` = **0**；services.* 90 处亦收敛 |

**⇒ 批次 2 实际剩余 = 40 条零鉴权（19 文件，排除 3 白名单）**，即 P0.5 清单的「批次 2 + 批次 3」。

## 2. 剩余 40 条分组（实跑 scan_zero_auth_routes.py）

### 2.1 批次 2（高风险：监控/配置/趋势，19 条）

| 文件 | 零鉴权 | 风险 | 修法 |
|---|---|---|---|
| `monitoring.py` | 6/6 | 🟠 监控数据信息泄露 | 逐条加 `Depends(get_current_user)`；核验有无内部采集端点需白名单申报 |
| `seo_api_config.py` | 5/5 | 🔴 配置篡改 | 全加鉴权（配置类端点） |
| `trending.py` | 5/5 | 🟠 数据篡改 | 全加鉴权 |
| `templates.py` | 2/6 | 🟠 模板读写 | 仅未加 2 条加鉴权 |

### 2.2 批次 3（单条类，21 条）

| 文件 | 零鉴权 | 风险 | 修法 |
|---|---|---|---|
| `ai_generation.py` | 2 | 核验是否健康检查/公开端点 | 2 条逐一核验（若公开端点 → 白名单申报） |
| `ai_models.py` / `api_config.py` / `api_keys.py` | 1 各 | 🔴 api_keys 密钥高危 | 加鉴权 |
| `batch_operations.py` / `batch_publish.py` / `content_optimization.py` / `geo_publish.py` / `geo_sampling.py` / `geo_workflow.py` / `statistics.py` / `workflows.py` | 1 各 | 数据操作/发布 | 加鉴权 |
| `geo.py` | 1 | 核验是否公开 GEO 端点 | 核验后定 |
| `usage_and_cost.py` | 1 | 🔴 计费数据高危 | 加鉴权（该文件同时挂收银台 except 项，一并处理） |
| `versions.py` | 1 | 版本读 | 视公开性定 |

## 3. 施工原则（落代码时遵守）

1. **统一写法**：P0.5 清单 §1.2 建议 `APIRouter(dependencies=[Depends(get_current_user)])` 文件级（防新路由漏加）；若文件内有公开/白名单端点 → 该端点单独 `dependencies=[]` 或函数级豁免并申报
2. **涉及删除/更新的路由必带 ownership 校验**（model.user_id/org_id，跨组织 → 403）——按指挥官硬约束
3. **不适用 get_current_user 的内部端点** → 显式白名单申报（进基线文件 + 理由），⛔ 不得静默豁免
4. **⛔ 不碰**：`scripts/scan_zero_auth_routes.py`（指挥官门禁，只读）、`backend/tests/**`（@qa）、白名单 3 文件（auth/share_link/billing 的公开端点）
5. **逐批提交 + 每批跑** `pytest backend/tests/ -q` + `scan_zero_auth_routes.py --baseline` 验证降数

## 3.5 关于丙-兜（schema_bootstrap.ensure_schema）—— 归位完成后的终态

> ⚠️ 澄清：本批次方案**不包含**「丙-兜」的进一步开发（已暂停，代码 `cfb5e20d` 保留不删）。此处只明确其在归位完成后的终态，避免与「丙-迁」（增量迁移）混淆：

- **丙-兜** = `schema_bootstrap.ensure_schema`，一段**运行时自愈代码**（历史库缺 organization_id 时兜底补列），不是迁移方案。
- **丙-迁** = 增量迁移方案（归位后才可能追加，见归位准备-02 §3 前置条件 5），两者不是一回事。
- **归位完成前**：丙-兜是「防摔垫」——保证历史库即使缺列也能启动服务、运行契约验证。
- **归位完成后**（迁移链 p1b_saved_keywords_org_v1 等已 apply）：丙-兜应**收敛为幂等空转**——对已含 organization_id 的库执行 `ensure_schema` 返回空列表（零变更）、不改变 alembic_version、对生产库零副作用。**验证一次、标记收敛**，它不是交付主路径。

## 4. 验收判据

- [ ] `python scripts/scan_zero_auth_routes.py` → 零鉴权 40 → 接近 0（除白名单）
- [ ] 全量 `pytest backend/tests/ -q` → 0 failed（可能需 @qa 同步测试断言，如有 401 变化）
- [ ] 无静默豁免：每个豁免端点有白名单记录 + 理由

## 5. 施工时机

⏳ **等 P0 裁定后**（§135）：① @pm 拍板分支归位方案 ② Daniel 提供生产 DATABASE_URL + 只读核验完成（红线③）→ 之后再落代码。期间本方案冻结，不执行。

## 6. 我的边界

- 本方案只写不落代码；不 merge、不 push、不连生产库、不跑 alembic upgrade
- 批次 2/3 施工时若引起测试红（@qa 断言假设过时）→ 报指挥官派 @qa，不改测试