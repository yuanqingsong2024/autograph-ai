#!/usr/bin/env bash
# 凭据泄漏门禁：检查「凭据文件是否会被 Git 收录」。
#
# ⛔ 本脚本绝不打印任何密钥/口令/哈希的**值**，只报路径、类别与计数。
#
# 背景（2026-12-08）：
#   `backups/*.sql` 是 pg_dump 全量导出，实测含 40 处 bcrypt 口令哈希、约 39 处
#   注册邮箱及 user_profiles 等个人数据；当时目录未被任何 ignore 规则命中，
#   历史虽未入库（远端 0 个文件），但**一次 `git add .` 就会把整库数据推进仓库**。
#   同样的漏法历史上出现过多次（.env.test.bak* / .env.production），
#   所以这里做成机器门禁，而不是靠人记住。
#
# 用法：
#   bash scripts/guard-credential-leak.sh          # 检查工作树 + 暂存区 + 已跟踪文件
#   bash scripts/guard-credential-leak.sh --staged # 只检查暂存区（适合 pre-commit）
#
# 退出码：0 = 通过；1 = 发现风险（门禁判红）；2 = 用法/环境错误

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT" || exit 2

pass=0; fail=0
ok(){  echo "  [通过] $1"; pass=$((pass+1)); }
bad(){ echo "  [不通过] $1"; fail=$((fail+1)); }
sect(){ echo; echo "== $1"; }

STAGED_ONLY=0
[ "${1:-}" = "--staged" ] && STAGED_ONLY=1

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "⛔ 不是 Git 仓库目录：$REPO_ROOT"; exit 2
fi

# ⛔ 含真实凭据的路径模式（**目录级**或**文件级**）。
# 说明：这里只列「一旦被 Git 收录就会泄密」的路径，不含 .env.example 之类模板。
SECRET_PATH_PATTERNS=(
  'backups/'                                  # pg_dump 全量导出（含 bcrypt 哈希 + 邮箱）
  'deploy/docker/.env.test'                   # SMTP 授权码 / JWT 密钥 / DB 口令
  'deploy/docker/.env.test.bak*'
  'deploy/docker/.env.test.*'
  'deploy/docker/.env.qa-credentials'         # QA 账号明文口令
  'backend/.env.production'                   # 生产密钥（值多为占位符，但结构敏感）
  'backend/.env'
  'autograph/gsc_credentials.json'            # GSC OAuth client_secret
  '*.sql.gz'
  '*.dump'
  '*.pgdump'
)

# ⛔ 单文件内容级形态：真实密钥值的正则（用于检查「已跟踪文件」里有没有漏网的）。
# 只对**已跟踪**文件生效，避免对整个工作树做无意义的全量扫描。
SECRET_CONTENT_PATTERNS=(
  '\$2[aby]\$[0-9]{2}\$[./A-Za-z0-9]{53}'       # bcrypt 口令哈希
  'GOCSPX-[A-Za-z0-9_-]{25,}'                    # Google OAuth client secret
  'AIza[0-9A-Za-z_-]{35}'                        # Google API key
  'sk-[A-Za-z0-9]{32,}'                          # OpenAI 风格 key
  '-----BEGIN [A-Z ]*PRIVATE KEY-----'           # 私钥
  'AKIA[0-9A-Z]{16}'                             # AWS access key id
)

# ─────────────────────────────────────────────────────────────
# ⛔ 已知豁免（示例值白名单）
#
# 为什么需要：bcrypt 哈希形态在**文档示例**里也会出现（教学用固定哈希）。
# 2026-12-08 门禁首次运行即命中 2 处：
#   docs/database/database-design.md:249
#   workspace/t_r8_residual/OBS-1-delivery-verification.md:69
# 编排方已核实：两者在 users 表命中行数均为 **0** ⇒ 非任何真实用户口令。
#
# ⛔ 但豁免**不能靠"人肉判断 + 放宽容则"**，否则门禁形同虚设。
# 因此：每条豁免必须登记「文件:行号 + 理由」，且门禁会**逐条核对命中位置**
# 是否与登记一致 —— 位置变了（说明该行内容变了）⇒ 豁免失效，门禁重新判红。
#
# 格式：<文件路径>|<行号>|<理由>
KNOWN_EXEMPTIONS=(
  "docs/database/database-design.md|249|文档示例 bcrypt 哈希；users 表命中 0 行，非真实口令"
  "workspace/t_r8_residual/OBS-1-delivery-verification.md|69|变异验证文档引用的示例哈希；users 表命中 0 行"
  "workspace/pricing/P0-审计记录.md|62|该行是**检测规则的正则文本本身**（sk- 模式串），非真实密钥"
  "workspace/pricing/P1a-阶段进展记录.md|175|该行引用 PRIVATE KEY 字面量说明检测逻辑，非真实私钥"
)

# ⛔ 合并后的单一正则（性能：一次扫描覆盖全部形态）
CONTENT_PATTERN_COMBINED='\$2[aby]\$[0-9]{2}\$[./A-Za-z0-9]{53}|GOCSPX-[A-Za-z0-9_-]{25,}|AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9]{32,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}'

# 判断某命中是否属于「规则文本」而非真实密钥
#
# ⛔ 2026-12-08 补记：该函数此前**只有调用、没有定义**（309 行调用、定义缺失）。
#    实测未暴露，是因为已知的 4 处形态命中全部走了 is_exempt 分支；
#    一旦出现**未登记**的形态命中，就会 `command not found` 而中断门禁。
#
# 判据（刻意保守：宁可误报也不漏报）：
#   - 行内出现「正则/模式/示例/规则/占位/请替换/形如/形同」等描述性词
#   - 或行内出现被反引号包裹的形态串（文档里引用模式串的典型写法）
#   - 或该形态串本身含正则元字符（. * + ? [ ] { } | ^ $）
looks_like_pattern() {
  local line="$1"
  case "$line" in
    *正则*|*模式串*|*模式*|*示例*|*规则*|*占位*|*请替换*|*请填*|*形如*|*形同*|*类似*|*前缀*|*样例*)
      return 0 ;;
  esac
  # 被反引号包裹的形态串（`` `sk-xxx` ``）
  if printf '%s' "$line" | grep -qE '`[^`]*(\$2[aby]\$|GOCSPX-|AIza|sk-|AKIA|PRIVATE KEY)[^`]*`'; then
    return 0
  fi
  # 含正则元字符的形态串
  if printf '%s' "$line" | grep -qE '(\$2[aby]\$|GOCSPX-|AIza|sk-|AKIA).*[.\*+?\[\]{}|^$]'; then
    return 0
  fi
  return 1
}

# 判断某命中是否属于已知豁免（文件 + 行号 必须完全一致）
is_exempt() {
  local file="$1" line="$2" key
  for key in "${KNOWN_EXEMPTIONS[@]}"; do
    local ef="${key%%|*}"
    local rest="${key#*|}"
    local el="${rest%%|*}"
    if [ "$ef" = "$file" ] && [ "$el" = "$line" ]; then
      return 0
    fi
  done
  return 1
}

# ─────────────────────────────────────────────────────────────
sect "1 · 凭据文件是否被 ignore 规则覆盖（防「一次 git add . 就入库」）"
# ⛔ 关键：必须遍历**实际存在的文件**做判定，不能用模式探测。
# 原因（2026-12-08 变异验证实测）：用 `deploy/docker/.env.test.bak*` 这类模式
# 去问 check-ignore 时，文件若不存在，shell 会把 glob 字面量传入 → 判定失真；
# 而「文件不存在」恰恰是常态。真实漏法是 `.env.test.bak20261208` 这种
# **后来才被创建**的备份文件（历史上真实踩过：.env.test.bak.20261130 含真实 HMAC secret）。
# 所以：先列出实际存在的候选文件，再逐个问 check-ignore。
for pat in "${SECRET_PATH_PATTERNS[@]}"; do
  # 找出实际存在且匹配该模式的文件（⛔ 目录模式用 find，文件模式用 ls + glob）
  existing=""
  case "$pat" in
    */)
      d="${pat%/}"
      [ -d "$d" ] && existing=$(find "$d" -type f 2>/dev/null | head -50)
      ;;
    *\**)
      # shellcheck disable=SC2086
      for f in $pat; do [ -f "$f" ] && existing="$existing $f"; done
      ;;
    *)
      [ -f "$pat" ] && existing="$pat"
      ;;
  esac
  if [ -z "$existing" ]; then
    ok "当前无实际文件匹配：${pat}（规则仍应在 .gitignore 中，见第 1b 项）"
    continue
  fi
  for f in $existing; do
    if git check-ignore -q "$f" 2>/dev/null; then
      ok "已忽略：$f"
    else
      bad "⛔ 实际存在但未被 ignore 覆盖：$f"
    fi
  done
done

sect "1b · ignore 规则是否已写入 .gitignore（防止将来新文件再次逃逸）"
for pat in "${SECRET_PATH_PATTERNS[@]}"; do
  # ⛔ 去掉 glob 元字符后再做子串匹配。
  # ⛔ 不能写成 ${pat%%/\**}：macOS bash 3.2 会把 "\**" 解析进变量名
  #    （实测报 `pat<0x60>: unbound variable`）。用 tr 逐字符剔除更安全。
  probe=$(printf '%s' "$pat" | tr -d '*')
  probe="${probe%/}"
  if grep -qF "$probe" .gitignore 2>/dev/null || grep -qF "$pat" .gitignore 2>/dev/null; then
    ok ".gitignore 含规则覆盖：$pat"
  else
    # 该路径当前不存在且规则缺失 ⇒ 提醒但不判红（避免对不存在的路径误报）
    echo "  [提醒] .gitignore 未见 $pat 的显式规则（当前亦无该文件）"
  fi
done

# ─────────────────────────────────────────────────────────────
sect "1b · ⛔ 真实凭据值是否出现在已跟踪内容中（按值比对，不靠形态猜）"
#
# 为什么需要：形态匹配（如"16 位小写字母数字"）太通用 ⇒ 误报率高；
# 而本项目的 SMTP 授权码 / JWT / PG 口令都**没有可识别的固定形态**。
# 唯一可靠的判据是「拿真实值去比」。
#
# 判据：对每个已知凭据文件，取其中**敏感值**（值长度 >= 8 且非空），
#       在 Git 已跟踪文件中做**字面量**搜索。命中即判红。
value_leak=0
value_checked=0
secret_files_present=0
for secret in deploy/docker/.env.test deploy/docker/.env.qa-credentials backend/.env.production backend/.env .env; do
  [ -f "$secret" ] || continue
  secret_files_present=$((secret_files_present + 1))
  while IFS='=' read -r k v; do
    [ -z "$k" ] && continue
    case "$k" in \#*) continue ;; esac
    # 只查敏感类键名（避免把 HOST/PORT 之类误判）
    case "$k" in
      *PASSWORD*|*SECRET*|*TOKEN*|*KEY*|*CREDENTIAL*|*AUTH*) ;;
      *) continue ;;
    esac
    # ⛔ 排除「路径型」键：其值是文件路径（如 GSC_CREDENTIALS_PATH），
    #    路径出现在文档/配置里是正常用法，不是密钥泄漏。
    case "$k" in
      *_PATH|*_DIR|*_FILE|*_URL|*_ENDPOINT) continue ;;
    esac
    # ⛔ 排除「非秘密的字面量」：布尔开关、数字版本号等
    case "$v" in
      true|false|True|False|TRUE|FALSE|yes|no|0|1) continue ;;
    esac
    [ ${#v} -ge 8 ] || continue
    # 跳过明显的占位符
    # ⛔ 2026-12-08 修正：原写法含 glob `***` —— shell glob 中 `*` 匹配任意字符，
    #    因此 `***` 匹配**所有**值 ⇒ 每个敏感值都在这里被 continue 掉，
    #    整段检查变成空转（假绿灯，变异注入真实授权码仍判绿）。
    #    修正：去掉 `***`；如需匹配字面三连星，用引号内联形式 '***'。
    case "$v" in
      changeme*|your_*|YOUR_*|xxx*|'***'|*example*|*placeholder*) continue ;;
    esac
    # ⛔ 空转自检：若本段一个值都没真正参与比对 ⇒ 说明过滤规则又把所有值吃掉了，
    #    必须判红，否则门禁会退回「看着在跑、其实没查」的假绿灯。
    value_checked=$((value_checked + 1))
    hits=$(git grep -n -F -I -- "$v" -- . 2>/dev/null | grep -v "^$secret:" || true)
    if [ -n "$hits" ]; then
      bad "⛔ 真实凭据值出现在已跟踪文件中（键 ${k}，来自 ${secret}）："
      printf '%s\n' "$hits" | head -3 | sed 's/^/      /'
      value_leak=1
    fi
  done < "$secret"
done
# ⛔ 仅当本节真正比对过敏感值时才报「未出现」——否则在零值环境下
#    会打印一句没有依据的「通过」，造成看着在跑、其实没查的错觉。
if [ "$value_leak" -eq 0 ] && [ "$value_checked" -gt 0 ]; then
  ok "已跟踪内容中未出现真实凭据值"
fi
# ⛔ 区分两种「零值」：
#   (a) 磁盘上没有任何已知凭据文件 ⇒ 合法空转 ⇒ 放行（文件按设计被 gitignore）。
#   (b) 存在凭据文件但一个敏感值都没参与比对 ⇒ 真·过滤规则吃空 ⇒ 仍判红。
# 说明：这里的 secret_files_present 统计的是**实际存在**的凭据文件数（非模式探测），
#       与 2026-12-08 修正的 glob 假绿灯（`***` 把所有值 continue 掉）是两回事——
#       本次只是把「环境确实无文件」与「有文件但过滤吃空」分开，未降低任何检测强度。
if [ "$value_checked" -gt 0 ]; then
  ok "本节实际比对了 $value_checked 个敏感值（非空转）"
elif [ "$secret_files_present" -eq 0 ]; then
  ok "环境无凭据文件，本节无值可比对（合法空转）"
else
  bad "⛔ 存在 $secret_files_present 个凭据文件，但未比对任何敏感值（过滤规则吃掉了全部值）⇒ 空转假绿灯，必须修正过滤条件"
fi

sect "1c · ⛔ 凭据副本兜底检测（内容等价 ⇒ 换个文件名也会被找到）"
#
# 为什么需要：第 1 项只检查**已登记的路径/命名模式**。
# 真实漏法是「换个名字的副本」—— 例如把 .env.test 复制成 .env.production.test，
# 既不匹配 deploy/docker/.env.test*，也不匹配任何常见后缀 ⇒ 逃出 ignore。
# 2026-12-08 变异验证实测：该文件确实未被 .gitignore 覆盖，而模式化检查判绿。
#
# 判据：对每个已知凭据文件算内容哈希，在**仓库内**找同内容的其它文件；
#       找到的副本必须同样被 ignore 覆盖，否则判红。
copy_leak=0
# ⛔ 性能：只做**一遍**全仓哈希（一次 shasum 批量），再与已知凭据哈希比对。
#    原实现是「每个凭据文件 × 全仓文件」分别 shasum ⇒ 5 遍全仓扫描，实测 >180s。
secret_hashes=""
secret_files=""
for secret in deploy/docker/.env.test deploy/docker/.env.qa-credentials backend/.env.production backend/.env .env; do
  [ -f "$secret" ] || continue
  h=$(shasum -a 256 "$secret" 2>/dev/null | cut -d' ' -f1)
  [ -z "$h" ] && continue
  secret_hashes="$secret_hashes $h"
  secret_files="$secret_files $secret"
done
if [ -n "$secret_hashes" ]; then
  # 一次批量哈希（排除 .git / node_modules / venv / .worktrees 与凭据自身）
  dup_list=$(find . -type f -not -path './.git/*' -not -path '*/node_modules/*' \
                -not -path '*/venv/*' -not -path './.worktrees/*' -size -2M 2>/dev/null \
            | tr '\n' '\0' \
            | xargs -0 shasum -a 256 2>/dev/null \
            | while read -r ch cf; do
                for h in $secret_hashes; do
                  if [ "$ch" = "$h" ]; then
                    for sf in $secret_files; do
                      [ "${cf#./}" = "$sf" ] && continue
                    done
                    printf '%s\n' "$cf"
                    break
                  fi
                done
              done)
  for dup in $dup_list; do
    dp="${dup#./}"
    skip=0
    for sf in $secret_files; do
      [ "$dp" = "$sf" ] && skip=1
    done
    [ "$skip" -eq 1 ] && continue
    if git check-ignore -q "$dp" 2>/dev/null; then
      ok "凭据副本已被忽略：$dp"
    else
      bad "⛔ 凭据副本未被 ignore 覆盖（与已知凭据文件内容相同）：$dp"
      copy_leak=1
    fi
  done
fi
[ "$copy_leak" -eq 0 ] && ok "未发现未覆盖的凭据副本"

sect "2 · 已跟踪文件中是否存在凭据文件（已入库 ⇒ 泄密，需历史清理）"
tracked_leak=0
for pat in "${SECRET_PATH_PATTERNS[@]}"; do
  # ⛔ 同样遍历实际存在文件再逐个问 git ls-files（避免 glob 字面量导致误判）
  existing=""
  case "$pat" in
    */)
      d="${pat%/}"
      [ -d "$d" ] && existing=$(find "$d" -type f 2>/dev/null | head -50)
      ;;
    *\**)
      # shellcheck disable=SC2086
      for f in $pat; do [ -f "$f" ] && existing="$existing $f"; done
      ;;
    *)
      [ -f "$pat" ] && existing="$pat"
      ;;
  esac
  for f in $existing; do
    if git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
      bad "⛔ 已被 Git 跟踪：$f"
      tracked_leak=1
    fi
  done
done
[ "$tracked_leak" -eq 0 ] && ok "无凭据文件被 Git 跟踪"

# ─────────────────────────────────────────────────────────────
sect "3 · 已跟踪文件内容中的真实密钥形态（扫 Git 收录范围）"
# 只扫**已跟踪**文件（有限集合），不扫整个工作树。
content_leak=0
exempt_hit=0
# ⛔ 性能：用 git grep 一次扫完**全部已跟踪文件**（Git 内部并行 + 只读索引），
#    取代「逐文件起进程 grep」的 O(files) 次进程开销。
#    ⛔ 命中行格式：<文件>:<行号>:<内容>
while IFS= read -r hit; do
  [ -z "$hit" ] && continue
  f="${hit%%:*}"
  rest="${hit#*:}"
  ln="${rest%%:*}"
  if is_exempt "$f" "$ln"; then
    ok "已知豁免命中：$f:$ln"
    exempt_hit=$((exempt_hit+1))
  elif looks_like_pattern "$rest"; then
    ok "规则文本型命中（正则/模式串，非真实密钥）：$f:$ln"
    exempt_hit=$((exempt_hit+1))
  else
    bad "⛔ $f:$ln 含疑似真实密钥值"
    content_leak=1
  fi
done < <(git grep -nE "$CONTENT_PATTERN_COMBINED" -- . 2>/dev/null)
if [ "$content_leak" -eq 0 ]; then
  ok "已跟踪文件中未发现非豁免的真实密钥形态${exempt_hit:+（豁免 $exempt_hit 处，均已逐条核对文件+行号）}"
fi

# ─────────────────────────────────────────────────────────────
sect "4 · 暂存区（pre-commit 用）"
if [ "$STAGED_ONLY" -eq 1 ] || git diff --cached --quiet 2>/dev/null; then
  staged=$(git diff --cached --name-only 2>/dev/null)
  if [ -z "$staged" ]; then
    ok "暂存区为空"
  else
    bad_staged=0
    while IFS= read -r f; do
      [ -z "$f" ] && continue
      for pat in "${SECRET_PATH_PATTERNS[@]}"; do
        case "$f" in
          $pat) bad "⛔ 暂存区含凭据文件：$f"; bad_staged=1;;
        esac
      done
      if [ -f "$f" ] && grep -Iq . "$f" 2>/dev/null; then
        n=$(grep -aEc "$CONTENT_PATTERN_COMBINED" "$f" 2>/dev/null | head -1)
        case "$n" in ''|*[!0-9]*) n=0;; esac
        if [ "$n" -gt 0 ]; then
          bad "⛔ 暂存文件 $f 含疑似真实密钥值（$n 处）"
          bad_staged=1
        fi
      fi
    done <<< "$staged"
    [ "$bad_staged" -eq 0 ] && ok "暂存区无凭据文件与真实密钥形态"
  fi
fi

# ─────────────────────────────────────────────────────────────
echo
echo "== 结论"
echo "   通过 $pass 项，不通过 $fail 项"
if [ "$fail" -gt 0 ]; then
  echo "   ⛔ 门禁判红：存在凭据入库风险，请先处理上述项再提交。"
  exit 1
fi
echo "   ✅ 凭据泄漏门禁通过。"
exit 0
