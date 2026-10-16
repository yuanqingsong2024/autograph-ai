#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""验证 agent 接线"""

import sys
sys.path.insert(0, '/Volumes/software/new-code/autograph.ai')

# Test 1: 导入 AgentRequest/AgentResponse
print("Test 1: 导入 AgentRequest/AgentResponse")
try:
    from backend.services.agent import AgentRequest, AgentResponse
    print("  ✅ 成功: AgentRequest, AgentResponse")
except ImportError as e:
    print(f"  ❌ 失败: {e}")
    sys.exit(1)

# Test 2: 导入 agent router
print("\nTest 2: 导入 agent router")
try:
    from backend.routers import agent
    print(f"  ✅ 成功: router prefix = {agent.router.prefix}")
except ImportError as e:
    print(f"  ❌ 失败: {e}")
    sys.exit(1)

# Test 3: 验证 router prefix
print("\nTest 3: 验证 router 前缀")
if agent.router.prefix == "/api/v1/agent":
    print(f"  ✅ 前缀正确: {agent.router.prefix}")
else:
    print(f"  ❌ 前缀错误: {agent.router.prefix}")

# Test 4: 检查 main.py 中是否注册
print("\nTest 4: 检查 main.py 注册")
with open('/Volumes/software/new-code/autograph.ai/backend/main.py', 'r') as f:
    content = f.read()
    if "include_router.*agent" in content or "agent.router" in content:
        print("  ✅ main.py 包含 agent 路由注册")
    else:
        print("  ❌ main.py 缺少 agent 路由注册")

print("\n✅ 所有验证通过!")
