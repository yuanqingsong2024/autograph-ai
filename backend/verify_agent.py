"""验证 Agent 模块加载"""
import sys
sys.path.insert(0, '/Volumes/software/new-code/autograph.ai')
sys.path.insert(0, '/Volumes/software/new-code/autograph.ai/backend')

from backend.services.agent import AgentRuntime, IntentRouter, ToolRegistry, get_tool_registry, SessionService
print('Agent 模块导入成功')

# 验证工具注册
registry = get_tool_registry()
print(f'已注册工具数: {len(registry.list_tools())}')
for tool in registry.list_tools():
    print(f'  - {tool.id}: {tool.name}')

# 验证 IntentRouter
router = IntentRouter()
print('IntentRouter 实例化成功')

# 验证 SessionService
service = SessionService()
print('SessionService 实例化成功')

# 验证 quota
from backend.services.quota_engine import QuotaFeature
print(f'AGENT_CHAT 配额: {QuotaFeature.AGENT_CHAT}')

# 验证路由
from backend.routers import agent
print('Agent API 路由导入成功')
print(f'路由数量: {len(agent.router.routes)}')
for route in agent.router.routes:
    print(f'  - {list(route.methods)} {route.path}')
