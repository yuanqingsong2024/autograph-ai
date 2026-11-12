# broken-vendor · 故意损坏的 scorer fixture（不是可运行的 vendor 副本）

本目录是 **CORE-EEAT 接入期的负向测试夹具**，用于证明「scorer 不可用时绝不伪造分数」。

- **不是** `backend/vendor/aaron-marketing-skills-v20.2.0/` 的替代品，也不是它的备份。
- 内容是**人为破坏**的：例如 `scripts/rubric-score.py` 被替换为 `print('not json')` + `sys.exit(1)`，
  `LICENSE` 被替换为单字节 `x`，`references/framework-catalog.json` 被替换为最小空壳。
- 用途：让 `rubric-score.py` 以非零退出码失败，从而验证运行时路径抛
  `CoreEeaTRuntimeUnavailable`、输出 `score_state=NOT_SCORED`、**响应中不出现任何分数字段**、
  且**不扣配额**。
- 正式 vendor 副本在 `backend/vendor/aaron-marketing-skills-v20.2.0/`，其 9 个上游文件
  与上游 `aaron-he-zhu/aaron-marketing-skills` tag `v20.2.0` 原件逐一 sha256 比对 9/9 MATCH
  （tarball sha256 `d58a12de58827161337f32ab0760cc9d6e3c033c0a72a709f4a8a2d5e43c36cf`）。
- 证据：`workspace/t_deb3b0ac/evidence/sha256-upstream-compare.txt`、
  `workspace/t_deb3b0ac/evidence/mutation-log.txt`（M5 变异）。

**勿将本目录用于任何运行时路径。**

> 注：本目录的 `LICENSE`（内容为单字节 `x`）因文件名命中仓库 `.gitignore` 规则而**未入库**；
> 这不影响本 fixture 的用途（负向测试只需要 `scripts/rubric-score.py` 等可执行体损坏）。
> 真 vendor 的 Apache-2.0 LICENSE 全文在 `backend/vendor/aaron-marketing-skills-v20.2.0/LICENSE`，已入库。
