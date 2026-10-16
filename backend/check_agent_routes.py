"""检查 Agent 路由注册情况"""
import json
import urllib.request

with urllib.request.urlopen("http://localhost:8488/openapi.json") as f:
    data = json.load(f)

paths = [p for p in data.get("paths", {}).keys() if "agent" in p]
print("Agent 路由:", paths)
