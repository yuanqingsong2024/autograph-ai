# 法务正文目录说明（权威源与渲染副本的防漂移关系）

本目录下存在两份**内容必须逐字一致**的 Markdown，分工如下：

| 路径 | 角色 | 谁可以改 |
| --- | --- | --- |
| `pm-source/user-agreement.md` | 权威源：PM 交付原文的受版本控制副本，逐字节保留、不改一字 | 仅在 PM 交付新版时整体替换 |
| `pm-source/privacy-policy.md` | 同上（隐私政策） | 同上 |
| `user-agreement.md` | 前端实际渲染用副本（`?raw` 引入，见 `src/views/Legal/TermsView.vue`） | 必须与 `pm-source/` 先对齐 |
| `privacy-policy.md` | 同上（见 `src/views/Legal/PrivacyView.vue`） | 同上 |

## 为什么保留两份

- 渲染副本必须位于 `src/` 下，才能被 Vite 的 `?raw` 打进前端产物；
- 权威源必须是一份「前端不许动」的对照物，否则「前端擅自改写协议正文」这件事没有任何东西
  能发现。两份文件由 `src/views/__tests__/legalDocs.spec.ts` 的「内容副本与 pm 交付原文
  逐字一致」用例守护：改任意一边一个字，该用例立即转红。

## 为什么不再放在 `workspace/` 下

`workspace/` 是各卡片的临时产出区，交付物不入库
（`git cat-file -e develop:workspace/t_pm_legal_docs/user-agreement.md`
⇒ `Not a valid object name`）。基准一旦放在那里，任何干净克隆 / CI 上读它都是 ENOENT，
断言无法证伪任何东西。`legalDocs.spec.ts` 的「基准入库守卫」用例会持续守住这一点：
基准文件必须存在于 `frontend/src/` 源码树内，且被 `git ls-files` 跟踪。

## 未入库的 PM 交付物

PM 交付里的 `事实核查记录.md` 是内部核查台账（记录事实核查过程与来源），前端没有渲染用途，
因此不放入本目录；这**不影响**任何断言——`legalDocs.spec.ts` 只用两份对外正文做比对。
