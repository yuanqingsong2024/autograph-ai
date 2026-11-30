#!/usr/bin/env python3
"""
检查 GSC OAuth 服务端侧是否就绪（不判定 Google consent screen 状态）。

⚠️ 关于 consent screen 状态（403 access_denied / 「尚未完成 Google 验证流程」）：
   **无法在未登录 Google 的情况下判定。** Google 只在【完成 Google 账号登录之后】
   才返回 consent screen 的 access_denied 错误；未登录时一律重定向到
   accounts.google.com/v3/signin/identifier，此时 HTTP 200、页面标题是
   「Sign in - Google Accounts」—— 这对任何账号都一样。

   ⇒ 因此：本脚本【不】、也无法判定账号是否已在「测试用户」名单里。
   ⇒ 判定方法只有一个：在浏览器里用该 Google 账号走完授权，看是否出现 403。
   ⇒ 或者：直接在 Google Cloud Console 把发布状态改为「生产中」/ 把账号加入测试用户。

用法：
  python3 probe-gsc-server.py
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BACKEND = os.environ.get("GSC_BACKEND", "http://127.0.0.1:8488")  # 容器内直连，避开公网链路抖动
GSC_USER = os.environ.get("GSC_PROBE_USER", "gscui-20261130")
# ⛔ 密码只从环境变量读取，绝不写进仓库（凭据进 Git = 安全事故）。
GSC_PASS = os.environ.get("GSC_PROBE_PASSWORD", "")


def _req(url, payload=None, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    hdrs = dict(headers or {})
    if data:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        return 0, str(e)


def main():
    print("=== 1) 我们侧服务是否就绪 ===")
    if not GSC_PASS:
        print("❌ 未设置 GSC_PROBE_PASSWORD 环境变量，拒绝以空密码尝试登录。")
        print("   用法：GSC_PROBE_PASSWORD='<密码>' python3 scripts/probe-gsc-consent.py")
        return 1
    st, body = _req(f"{BACKEND}/api/v1/auth/login",
                     {"username": GSC_USER, "password": GSC_PASS})
    if st != 200:
        print(f"❌ 登录失败 HTTP={st}: {body[:200]}")
        return 1
    tok = json.loads(body)["access_token"]

    st, body = _req(f"{BACKEND}/api/v1/gsc/connect",
                     headers={"Authorization": f"Bearer {tok}"})
    if st != 200:
        print(f"❌ /gsc/connect HTTP={st}: {body[:300]}")
        return 1
    d = json.loads(body)
    q = urllib.parse.parse_qs(urllib.parse.urlparse(d.get("auth_url", "")).query)
    print("✅ /gsc/connect 200")
    print(f"   client_id : {q.get('client_id', [''])[0]}")
    print(f"   redirect  : {q.get('redirect_uri', [''])[0]}")
    print(f"   scope     : {q.get('scope', [''])[0]}")
    print(f"   PKCE      : {'code_challenge=' + q.get('code_challenge', [''])[0][:16] + '…' if 'code_challenge' in q else '无'}")
    print(f"   state     : {'有' if q.get('state') else '无'}")

    st, body = _req(f"{BACKEND}/api/v1/gsc/config",
                     headers={"Authorization": f"Bearer {tok}"})
    if st == 200:
        c = json.loads(body)
        print(f"✅ /gsc/config  credentials_configured={c.get('credentials_configured')} "
              f"hmac={c.get('state_hmac_configured')} api_base={c.get('api_base_configured')}")
    else:
        print(f"⚠️  /gsc/config HTTP={st}")

    print("\n=== 2) consent screen 状态 ===")
    print("⚠️  本脚本无法判定（见文件头说明）：未登录 Google 时 Google 一律重定向到")
    print("    登录页，consent screen 的 access_denied 只在登录【之后】才出现。")
    print("    ⇒ 请在浏览器里用目标 Google 账号实际走一遍授权，看是否 403。")
    print("    ⇒ 或在 Google Cloud Console 调整发布状态 / 测试用户名单。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
