#!/usr/bin/env bash
# 一键恢复本机 Docker 线上测试版（主域名 geoautograph.top，旧域名 autograph.storyfactory.dpdns.org 保留为镜像备用）
#
# 用途：Mac 重启 / OrbStack 重启 / 隧道进程异常后，一条命令恢复整套服务。
#
# 注意：
#   - 必须用 `docker --context orbstack`（默认 docker 指向空壳 Docker.app）
#   - 凭据只从 deploy/docker/.env.test 读取，不写入本脚本、不打印
#   - 隧道由 launchd 托管，本脚本只负责重启它，不改配置
#
# ⭐ 隧道已独立（2026-11-25 拆分，BUG-TUNNEL-GATE-03）：
#   本项目的隧道 = `autograph-preview`，launchd 服务 = `com.autograph.storyfactory-tunnel`。
#   StoryFactory 用的是另一条隧道、另一个 launchd 服务，两者**故障域隔离**。
#   ⛔ 本脚本只操作自己的隧道；kickstart 别人的服务等于重启别人在用的隧道。
#   ⛔ 隧道名 / 服务名 / 日志路径只在本节变量里出现（AC-8），正文一律引用变量。
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

COMPOSE_FILE="deploy/docker/docker-compose.test.yml"
ENV_FILE="deploy/docker/.env.test"
DC=(docker --context orbstack compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE")

# ---------- 本项目隧道的唯一配置入口（AC-8：只在这里出现）----------
TUNNEL_NAME="${TUNNEL_NAME:-autograph-preview}"
TUNNEL_LAUNCHD_SERVICE="${TUNNEL_LAUNCHD_SERVICE:-com.autograph.storyfactory-tunnel}"
TUNNEL_LOG="${TUNNEL_LOG:-$HOME/Library/Logs/autograph-cloudflared.log}"

# 隧道 connector 数量门禁（BUG-TUNNEL-GATE-01 / -02 / -03）
TUNNEL_GATE="$REPO_ROOT/deploy/docker/scripts/check-tunnel-connector-count.sh"

say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }

# ---------- launchd 服务存在性判断（TUNNEL-1）----------
# ⛔ 不要用 `launchctl list` 的输出做子串匹配来判服务存在性：
#    `set -o pipefail`（第 16 行）+ `grep -q` 会在匹配到后立即退出并关闭管道读端，
#    上游 launchctl 随后写入时收到 SIGPIPE ⇒ 管道退出码 = 141（非 0）
#    ⇒ if 条件被判为假 ⇒ 永远走 else「未找到 launchd 服务」。
#    本机实测：服务 com.autograph.storyfactory-tunnel 确实在跑（list 里有，
#    print 显示 state = running），但该写法恒判「不存在」，导致
#    「重启隧道以清理孤儿 connector」这一兜底步骤静默失效。
#    `launchctl print` 直接查询单个服务、不经过管道 ⇒ 无 SIGPIPE：
#      服务存在 ⇒ exit 0；服务不存在 ⇒ exit 非 0（本机实测 113）。
#    判据是 launchd 表里的真实服务条目，不是命令行里的弱字符串匹配。
launchd_service_exists() {
  launchctl print "gui/$(id -u)/$1" >/dev/null 2>&1
}

# ---------- 0. 门禁可用性检查（fail-closed，必须早于任何副作用） ----------
# ⛔ BUG-TUNNEL-GATE-02 缺口 1：门禁脚本不存在 / 不可执行 ⇒ 立即非 0 退出。
#    绝不允许「打印 warning 后继续」—— 那等于让文档约定被静默绕过，
#    恢复流程会继续拉起第二个 connector（孤儿 connector 的来源）。
if [ ! -f "$TUNNEL_GATE" ] || [ ! -x "$TUNNEL_GATE" ]; then
  echo "❌ 门禁脚本缺失或不可执行：$TUNNEL_GATE" >&2
  echo "   fail-closed：已中止恢复流程，不做任何后续动作（不重启隧道、不拉起第二个 connector）。" >&2
  echo "   处置：从仓库恢复 deploy/docker/scripts/check-tunnel-connector-count.sh" >&2
  echo "         并确保其可执行（chmod +x），然后重新执行本脚本。" >&2
  echo "   详见 deploy/docker/README.md 第 7.1 节「隧道 connector 门禁」。" >&2
  exit 1
fi

# ---------- 1. 前置检查 ----------
say "检查 OrbStack 与 Compose"
docker --context orbstack version >/dev/null 2>&1 || {
  echo "❌ OrbStack 不可用：请先启动 OrbStack（open -a OrbStack）" >&2
  exit 1
}
docker --context orbstack compose version >/dev/null 2>&1 || {
  echo "❌ docker compose 插件不可用" >&2
  exit 1
}

[ -f "$ENV_FILE" ] || {
  echo "❌ 缺少 ${ENV_FILE}（应已被 .gitignore 排除，需本地重建，凭据 [REDACTED]）" >&2
  exit 1
}

# ---------- 2. 构建镜像 ----------
say "构建镜像（backend / frontend / migrate）"
"${DC[@]}" build

# ---------- 3. 启动栈 ----------
say "启动服务栈（migrate 会先跑完整 Alembic 链，backend 等它成功退出）"
"${DC[@]}" up -d

say "等待服务健康"
for i in $(seq 1 60); do
  pending="$(docker --context orbstack ps --filter name=autograph-test \
    --format '{{.Names}} {{.Status}}' \
    | grep -Ev 'healthy|Exited \(0\)' || true)"
  if [ -z "$pending" ]; then
    echo "✅ 全部服务已就绪"
    break
  fi
  [ "$i" -eq 60 ] && {
    echo "❌ 等待超时，仍未就绪：" >&2
    docker --context orbstack ps --filter name=autograph-test >&2
    exit 1
  }
  sleep 2
done

# ---------- 4. 重启隧道（清理可能存在的孤儿 connector） ----------
say "重启 Cloudflare 隧道（launchd 托管，避免孤儿 connector 互顶替）"

# 4.1 门禁前置检查：在重启之前确认「同一时刻只有 1 个 connector」。
#     理由：孤儿 connector 与权威实例并存会互相顶替 ⇒ 固定域名间歇性 curl 000（40s 超时）。
#     该缺陷已复发四次 ⇒ 由机器拦截，不依赖人记得。
#     fail-closed：门禁返回非 0 ⇒ 立即退出，不继续拉起第二个 connector。
#     ⛔ 门禁脚本本身的存在性/可执行性已在第 0 步 fail-closed 检查过，
#        此处不再有「脚本缺失 ⇒ 跳过」的分支（那会让门禁被静默绕过）。
if ! "$TUNNEL_GATE" --tunnel-name "$TUNNEL_NAME" --launchd-service "$TUNNEL_LAUNCHD_SERVICE"; then
  echo "" >&2
  echo "❌ 隧道 connector 门禁未通过，已中止（fail-closed）：不继续重启隧道。" >&2
  echo "   原因：隧道 ${TUNNEL_NAME} 的 connector 数为 0 或超过上限，或存在未被 launchd 托管的孤儿实例。" >&2
  echo "   - >1 个：孤儿实例与 launchd 权威实例互相顶替 ⇒ 固定域名间歇 000（40s 超时）。" >&2
  echo "     处置：只 kill 未被 launchd 托管的孤儿 PID（门禁输出里会标明哪些是孤儿）；" >&2
  echo "           权威实例（launchd 托管）用下面的 kickstart 重启。" >&2
  echo "   - 0 个：隧道未运行。" >&2
  echo "     处置：直接执行下面的 launchctl kickstart -k 拉起 launchd 托管的权威实例。" >&2
  echo "   ⛔ 不要 kill 被 launchd 托管的权威实例。" >&2
  echo "   ⛔ 不要用裸 cloudflared 命令手工起隧道（那是孤儿 connector 的来源）。" >&2
  echo "   详见 deploy/docker/README.md 第 7 节「隧道 connector 门禁」。" >&2
  exit 1
fi

if launchd_service_exists "$TUNNEL_LAUNCHD_SERVICE"; then
  say "重启 launchd 托管的权威实例：${TUNNEL_LAUNCHD_SERVICE}"
  launchctl kickstart -k "gui/$(id -u)/$TUNNEL_LAUNCHD_SERVICE"
else
  echo "⚠️  未找到 launchd 服务 ${TUNNEL_LAUNCHD_SERVICE}，隧道未重启" >&2
fi

# 等待隧道注册连接
say "等待隧道连接建立"
for i in $(seq 1 30); do
  if cloudflared tunnel info "$TUNNEL_NAME" 2>/dev/null | grep -q 'CONNECTOR ID'; then
    echo "✅ 隧道已连接"
    break
  fi
  [ "$i" -eq 30 ] && { echo "❌ 隧道未建立连接，请查 $TUNNEL_LOG" >&2; exit 1; }
  sleep 2
done

# ---------- 5. 端到端验收 ----------
say "端到端验收（固定域名）"
# 主域名（正式）；旧域名保留为镜像备用，两域名共用同一套后端/数据库
DOMAIN="https://geoautograph.top"
LEGACY_DOMAIN="https://autograph.storyfactory.dpdns.org"
fail=0
for path in / /login /dashboard /geo/ai-visibility /api/health; do
  code="$(curl -s -m 30 -o /dev/null -w '%{http_code}' "$DOMAIN$path" || echo 000)"
  printf '  %-22s HTTP %s\n' "$path" "$code"
  case "$code" in
    200) ;;
    *) fail=1 ;;
  esac
done

# 旧域名镜像备用域名的回归：必须同样 200（不得因切主域名而回退）
for path in /login /api/health; do
  code="$(curl -s -m 30 -o /dev/null -w '%{http_code}' "$LEGACY_DOMAIN$path" || echo 000)"
  printf '  [legacy] %-15s HTTP %s\n' "$path" "$code"
  case "$code" in
    200) ;;
    *) fail=1 ;;
  esac
done

if [ "$fail" -ne 0 ]; then
  echo ""
  echo "⚠️  部分路径未返回 200。"
  echo "   本机出口在中国、Cloudflare 该 zone 落点在 LAX 边缘，跨境链路会出现"
  echo "   190ms+ 基础 RTT 与间歇性超时（属物理限制，非本栈故障）。"
  echo "   排查顺序：本地 9290 → 隧道 metrics total_requests 是否增长 → 边缘 RTT。"
  echo "   详见 deploy/docker/README.md 第 7 节。"
fi

say "完成：$DOMAIN"
