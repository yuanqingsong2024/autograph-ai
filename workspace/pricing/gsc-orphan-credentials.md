# GSC 幽灵凭据登记（.gsc_token_1.json）

> 登记人：@backend｜登记时刻：2026-10-29 08:5x CST｜HEAD：16de0357
> 依据：PM 决策 46 裁 3 = **登记不删**（删除需 Daniel 授权）｜编排方 §232 item 2
> ⛔ 本登记仅为追踪；不执行删除操作（一次性运维动作需授权）

---

## 一、来源

- 读-G 缺陷时期（假依赖 `get_current_user_id` 恒返 1）：匿名攻击者走
  `/api/v1/gsc/connect` + `/api/v1/gsc/callback` 可把 OAuth 凭据写入
  `.gsc_token_1.json`（全员共用 user_id=1 的凭据文件）
- 该攻击链已修复（8688fa7d：/connect 强制鉴权 + /callback 身份来自 state），
  修复后**不再产生新的** `.gsc_token_1.json`

## 二、实况（2026-10-29 08:5x 核验）

```
工作区/全仓 find . -name '.gsc_token_*.json' → 空（无幽灵凭据残留）
```

- ⭐ 当前工作仓与真实运行仓均**未发现** `.gsc_token_1.json` 残留
- 若部署环境有历史残留（假依赖时期匿名写盘产生），登记于此供运维清理

## 三、处置状态

- [x] 已登记（本文档）
- [ ] 清理（待 Daniel 授权的一次性运维动作；PM 决策 46 裁 3 登记不删）

## 四、关联

- 读-G 修复：8688fa7d（§230）
- 防御层：/connect 强制鉴权（匿名 401）+ /callback 无效 state 400（无 state 无从落盘）
- 相关决策：46（幽灵凭据登记不删）/ 50（callback 身份来自 state）