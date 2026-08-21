"""
简单测试 Gemini API 连接
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

api_key = os.environ.get("GOOGLE_API_KEY")
print(f"API Key: {api_key[:15]}...")

try:
    from strands import Agent
    from strands.models.gemini import GeminiModel
    
    print("正在创建 Gemini 模型...")
    model = GeminiModel(
        client_args={"api_key": api_key},
        model_id="gemini-2.0-flash",
    )
    
    print("正在创建 Agent...")
    agent = Agent(
        model=model,
        system_prompt="你是一个简洁的助手，用中文回答。"
    )
    
    print("发送测试消息...")
    response = agent("你好，请用一句话介绍自己")
    print(f"\n回复: {response}")
    
except Exception as e:
    print(f"错误: {type(e).__name__}: {e}")
