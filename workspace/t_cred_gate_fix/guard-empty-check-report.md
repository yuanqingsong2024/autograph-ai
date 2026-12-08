# 后端交接 - 凭据门禁 guard-credential-leak.sh「无本地凭据文件环境空转误判」修复

- 任务：`t_ac5fb5ee` ｜ 分支：`wt/t_cred_gate_fix` ｜ 提交：见「改动清单」
- 基线：`1cb6968f`
- 交付状态：**代码完成、本地验证通过；⛔ 本卡未部署线上**（合并/构建/部署由编排方统一执行）

---

## 改动摘要

`scripts/guard-credential-leak.sh` 第 1b 节「真实凭据值按值比对」的**空转自检**存在语义混淆：
把两种「零值」混为一谈——

- **(a) 磁盘上没有任何已知凭据文件**（干净 worktree / 凭据文件按设计被 gitignore、磁盘不存在）→ 循环 `[ -f ]` 全 `continue` → `value_checked=0` → 原逻辑判红「空转假绿灯」，逼任何人用 `--no-verify` 提交。
- **(b) 存在凭据文件但过滤规则把敏感值全吃掉** → 同样 `value_checked=0` → 这是真·假绿灯，必须判红。

本次修复：新增 `secret_files_present` 计数器（统计**实际存在**的凭据文件数，非模式探测），在空转自检处三分支区分两种零值。**只是纠正空转语义，未降低任何检测强度。**

### 具体改动（第 1b 节）

1. 循环开头新增 `secret_files_present=$((secret_files_present + 1))`（仅当 `[ -f "$secret" ]` 命中时累加）。
2. `ok "已跟踪内容中未出现真实凭据值"` 改为**仅在 `value_checked > 0` 时打印**——零值环境下不再谎报一句没有依据的「通过」。
3. 空转自检改三分支：
   - `value_checked > 0` → `ok "本节实际比对了 N 个敏感值（非空转）"`（原行为不变）
   - `value_checked == 0 且 secret_files_present == 0` → `ok "环境无凭据文件，本节无值可比对（合法空转）"`（**新增放行分支**）
   - `value_checked == 0 且 secret_files_present > 0` → `bad "存在 N 个凭据文件，但未比对任何敏感值（过滤规则吃掉了全部值）⇒ 空转假绿灯"`（**真·过滤吃空仍判红**）

### ⛔ 与历史 glob 假绿灯的区别（未走回头路）

2026-12-08 曾因占位符过滤写含 glob `***`（shell 中 `*` 匹配任意字符）导致所有值被 `continue` 吃掉。本次**未触碰任何过滤 `case` 分支**，没有引入任何 glob 形式的过滤。`secret_files_present` 统计的是「文件是否存在」，与「值是否被过滤」是两个正交维度；本次只是把「环境确实无文件」与「有文件但过滤吃空」分开，**按值比对逻辑、占位符过滤逻辑、命中判红逻辑一行未减**。

---

## 涉及路径

- `scripts/guard-credential-leak.sh`（第 1b 节，约 189–251 行）
- `scripts/guard_credential_empty_check.py`（新增自测，沿用 `scripts/*_mutation_check.py` standalone 惯例）

---

## API / 行为变化

无对外 API 变化。仅 pre-commit 凭据门禁第 1b 节的**判红语义**细化：

| 场景 | 改动前 | 改动后 |
|---|---|---|
| 干净环境（无凭据文件）提交 | 判红 → 必须 `--no-verify` | **放行**（打印「合法空转」） |
| 有凭据文件但过滤吃空 | 判红（正确） | **仍判红**（不变） |
| 有凭据文件且可正常比对 | 放行 + 报计数 | **放行 + 报计数**（不变） |

---

## 如何验证

### 已实测（非引用口径）

- [x] **区分两种零值**：`python3 scripts/guard_credential_empty_check.py` → **3 场景全 PASS**（exit=0）
  - A 环境无凭据文件 ⇒ 1b 节报「合法空转」放行、整体 exit=0、且不谎报「未出现真实凭据值」
  - B（变异）有凭据文件但敏感值全被占位符过滤吃掉 ⇒ 1b 节判「空转假绿灯」+ 有 `[不通过]`、整体 exit=1
  - C 有凭据文件且可正常比对 ⇒ 报「比对了 2 个敏感值」（计数>0）、整体 exit=0
- [x] **干净 detached worktree 提交**：临时 detached worktree（不含 gitignore 的凭据文件）里 `git commit` → 钩子 **通过 29 项 / 不通过 0 项**，提交成功，**无需 `--no-verify`**（修复前此处判红）。探针文件已清理，未污染分支。
- [x] **主仓判据强度不降级**：把修复后脚本放到主仓（含全部 5 个凭据文件）运行 → **通过 33 项 / 不通过 0 项**，仍报「本节实际比对了 10 个敏感值（非空转）」+「已跟踪内容中未出现真实凭据值」——与修复前主仓基线**逐项一致**（33/0、10 值）。验证用临时脚本副本已删除。
- [x] **本 worktree**（无凭据文件）直接跑脚本 → 通过 30/0，1b 节报「合法空转」，exit=0。

### 复现命令

```bash
# 自测（隔离临时仓库，绝不碰真实凭据）
python3 scripts/guard_credential_empty_check.py

# 本环境（无凭据文件）直接跑门禁
bash scripts/guard-credential-leak.sh

# 主仓（有凭据文件）跑门禁 —— 应 33/0 且比对 10 值
cd /Volumes/software/new-code/autograph.ai && bash scripts/guard-credential-leak.sh
```

---

## 安全自检

- ✅ **脚本绝不打印任何凭据值**：本次改动只读「文件是否存在」与「参与比对的计数」，输出仅含路径/类别/计数/键名，**未引入任何值回显**（`git grep` 命中行仍仅打印行内容片段用于定位，与改动前一致）。
- ✅ 自测全部在**隔离临时仓库**执行，构造的「敏感值」均为自造占位串（如 `selftest-not-a-real-secret-...`、`YOUR_SELFTEST_PLACEHOLDER_VALUE`），**非任何真实凭据**，且测后 `shutil.rmtree` 清理。
- ✅ 未把任何凭据文件加入 git；未触碰 `deploy/docker/.env.*` 真实文件。

---

## 风险 / 未做项

- **风险**：低。改动仅影响 `value_checked == 0` 这一条分支；主仓（`value_checked=10>0`）行为逐项不变（已实测 33/0）。
- **未做项**：
  - 未部署线上（按红线，由编排方统一执行）。
  - 未改前端、未改密码存储/支付逻辑、未动其他门禁节。
  - 自测放在 `scripts/guard_credential_empty_check.py`（沿用仓库 `scripts/*_mutation_check.py` standalone 惯例，非 pytest 收集），未新建测试体系。

---

## 提交说明要点（已写入 commit）

「本次只是纠正空转语义（区分『环境无凭据文件=合法空转』与『有文件但过滤吃空=仍判红』），未降低检测强度」。
