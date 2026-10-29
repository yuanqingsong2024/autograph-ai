# P2 低优先批次登记 —— admin/users 业务 500（决策 51 裁 2）

> 登记人：@backend｜登记时刻：2026-10-29 08:5x CST｜HEAD（登记时）：405bf151
> 依据：@pm 决策 51（提交 `42d9a432`）裁 2 —— admin/users 业务 500 归属 = 既存缺陷 ⇒ P2 低优先批次（防混批掩盖进度）
> ⛔ 本件仅登记，不修（P2 低优先，不归读侧当前批次）

---

## 一、缺陷事实（实跑证据）

```
GET /api/v1/content-optimization/admin/users （以真实 admin JWT 访问，守卫已放行）
响应：HTTP 500
BODY：{"status":"error","error_code":"INTERNAL_ERROR",
       "message":"获取用户配额列表失败: 'str' object has no attribute 'isoformat'",
       "timestamp":"..."}
```

- ⭐ 已确认**不是鉴权缺陷**：匿名 401（守卫正确拦截）；admin 真实 token 进入业务函数体后才 500（读-E 修法正确，a7bba215 核销通过）
- root cause：业务序列化层——`admin_list_users` 查用户配额列表时，某日期字段在 dev 库是 str，代码期望 datetime（调 `.isoformat()`）⇒ AttributeError
- 与守卫无关；与零鉴权无关；单独登记

## 二、与回归用例的关系（决策 51 待办 ②，已完成）

- 此 500 之前导致「4e529050 打真实端点」时 admin 用例 500 ⇒ 已改用**最小端点** `/_test_admin_guard`（只挂 `Depends(require_admin)`）⇒ 不再打真实端点 ⇒ 回归用例恒绿且聚焦守卫解析
- 4e529050 已由编排方独立核销（缺陷形态 a7bba215^ 下 3 FAILED / 修复形态 3 passed）✅

## 三、修复建议（将来 P2 批次执行时参考）

- 定位：`backend/routers/content_optimization.py` `admin_list_users` 内配额列表序列化
- 方向：日期字段统一 datetime 类型（DB 层强类型）或在序列化前 `str()` 兜底
- 归属：P2 低优先批次（不等零鉴权收口；不影响红线）

## 四、登记状态

- [x] 已登记（本文档）
- [ ] 已修（待 P2 批次）
- [ ] 已核销