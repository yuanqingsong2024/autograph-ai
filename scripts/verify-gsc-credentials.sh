#!/usr/bin/env bash
# GSC OAuth 凭据投放后的完整链路验证。
# ⛔ 本脚本只做「存在性 / 可解析性 / 结构完整性」检查，绝不打印任何密钥值。
#
# 用法：bash scripts/verify-gsc-credentials.sh

set -uo pipefail

BACKEND="autograph-test-backend"
HOST_CREDS="${HOME}/.autograph/gsc_credentials.json"
CONTAINER_CREDS="/home/autograph/.autograph/gsc_credentials.json"
API="https://geoautograph.top"

pass=0; fail=0
ok(){   echo "  [通过] $1"; pass=$((pass+1)); }
bad(){  echo "  [不通过] $1"; fail=$((fail+1)); }
sect(){ echo; echo "== $1"; }

sect "1 · 宿主机凭据文件存在性"
if [ -f "$HOST_CREDS" ]; then
  ok "宿主机存在 $HOST_CREDS （$(wc -c < "$HOST_CREDS" | tr -d ' ') 字节）"
else
  bad "宿主机不存在 $HOST_CREDS"
  echo; echo ">>> 结论：未投放凭据，后续检查无意义。退出。"
  exit 2
fi

sect "2 · 容器内可见性（bind mount 是否生效）"
if docker exec "$BACKEND" test -f "$CONTAINER_CREDS" 2>/dev/null; then
  ok "容器内可见 $CONTAINER_CREDS"
else
  bad "容器内不可见 —— bind mount 可能失效"
fi

sect "3 · 容器内可读性 + 结构完整性（不打印值）"
# ⛔ 必须加 -i：docker exec 默认不转发 stdin，heredoc 会丢，表现为「步骤无输出」
docker exec -i "$BACKEND" python3 - <<'PY' 2>&1
import json, sys, os
p = "/home/autograph/.autograph/gsc_credentials.json"
try:
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
except Exception as e:
    print(f"  [不通过] 无法解析 JSON: {type(e).__name__}")
    sys.exit(0)

print("  [通过] JSON 可解析")
if d.get("installed"):
    sec = d["installed"]
    kind = "installed（Web application / 桌面应用）"
else:
    sec = d.get("web", {})
    kind = "web（Web application）"

for key in ("client_id", "client_secret", "auth_uri", "token_uri"):
    if sec.get(key):
        v = str(sec[key])
        # 只报存在性与长度，绝不打印内容
        if key in ("client_id",):
            print(f"  [通过] {key} 存在（长度 {len(v)}，值不打印）")
        else:
            print(f"  [通过] {key} 存在（长度 {len(v)}，值不打印）")
    else:
        print(f"  [不通过] {key} 缺失")

rid = sec.get("redirect_uris") or []
print(f"  [信息] 客户端类型：{kind}")
print(f"  [信息] 已登记 redirect_uris 条数：{len(rid)}")
for u in rid:
    ok_flag = "匹配" if u.rstrip("/") == "https://geoautograph.top/api/v1/gsc/callback".rstrip("/") else "不匹配"
    print(f"      - {u}   [{ok_flag}]")

# 敏感文件权限
mode = oct(os.stat(p).st_mode & 0o777)
print(f"  [信息] 容器内文件权限：{mode}")
PY

sect "4 · 运行时环境变量"
for v in GSC_CREDENTIALS_PATH GSC_TOKEN_PATH; do
  val=$(docker exec "$BACKEND" printenv "$v" 2>/dev/null)
  if [ -n "$val" ]; then ok "$v = $val"; else bad "$v 未注入"; fi
done
if docker exec "$BACKEND" printenv GSC_STATE_HMAC_SECRET 2>/dev/null | awk '{exit length($0)>=32?0:1}'; then
  ok "GSC_STATE_HMAC_SECRET 已注入且长度 >= 32"
else
  bad "GSC_STATE_HMAC_SECRET 缺失或长度 < 32"
fi

sect "5 · 后端实际能否解析出凭据（真实解析器，非手搓）"
docker exec -i "$BACKEND" python3 - <<'PY' 2>&1
import sys
sys.path.insert(0, "/app")
try:
    from backend.routers.gsc_auth import _resolve_credentials_path
    from backend.core.settings import get_settings
    s = get_settings()
    p = _resolve_credentials_path(s)
    print(f"  [通过] 代码解析出的凭据路径：{p}")
    from google_auth_oauthlib.flow import Flow
    flow = Flow.from_client_secrets_file(
        p, scopes=["https://www.googleapis.com/auth/webmasters.readonly"]
    )
    print("  [通过] Flow.from_client_secrets_file 成功构造（Google 库能解析该文件）")
    print("  [信息] 授权端点：", flow.client_config.get("auth_uri", "见 auth_uri"))
except FileNotFoundError as e:
    print(f"  [不通过] FileNotFoundError: {e}")
except Exception as e:
    print(f"  [不通过] {type(e).__name__}: {str(e)[:160]}")
PY

sect "6 · /api/v1/gsc/connect 端点（未登录态，预期 401/403 而非 500）"
code=$(curl -s -o /tmp/gsc_connect.out -w '%{http_code}' -m 20 "$API/api/v1/gsc/connect")
body=$(head -c 300 /tmp/gsc_connect.out 2>/dev/null)
echo "  HTTP $code"
echo "  body: $body"
case "$code" in
  401|403) ok "未登录被正确拦截（${code}）—— 说明路由与依赖注入正常，缺的是登录态" ;;
  200)     ok "返回 200 —— 凭据链路已通！" ;;
  500)     bad "返回 500 —— 凭据仍有问题，见 body" ;;
  *)       bad "返回 ${code}（异常）" ;;
esac

sect "7 · 凭据文件未入库 / 未进镜像"
tracked=$(cd "$(dirname "$0")/.." && git ls-files | grep -c 'gsc_credentials\|client_secret' || true)
if [ "$tracked" = "0" ]; then ok "仓库中无 gsc_credentials / client_secret 跟踪文件"; else bad "仓库中被跟踪 $tracked 个凭据相关文件 ⛔"; fi
if docker exec "$BACKEND" sh -c 'ls /app/gsc_credentials.json 2>/dev/null' | grep -q .; then
  bad "凭据出现在镜像/容器 /app 下 ⛔"
else
  ok "镜像内 /app 下无凭据文件"
fi

sect "结果"
echo "  通过 $pass 项，不通过 $fail 项"
[ "$fail" = "0" ] && echo "  >>> 全部通过。可进入浏览器完成 OAuth 授权联调。" || echo "  >>> 有未通过项，见上。"
exit 0
