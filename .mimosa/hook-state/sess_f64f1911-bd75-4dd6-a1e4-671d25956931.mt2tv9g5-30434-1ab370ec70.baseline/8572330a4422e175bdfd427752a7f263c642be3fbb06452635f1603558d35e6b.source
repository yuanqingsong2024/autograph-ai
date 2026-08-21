"""
Strands Agents SDK - Google Gemini 示例
使用免费的 Gemini API 创建 AI 代理

获取免费 API Key: https://aistudio.google.com/apikey
"""

import os
from pathlib import Path

# 加载 .env 文件
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

from strands import Agent, tool
from strands.models.gemini import GeminiModel


# ============================================
# 自定义工具
# ============================================

@tool
def get_weather(location: str) -> str:
    """获取指定城市的天气信息。
    
    Args:
        location: 城市名称，如 "北京"、"上海"
    """
    weather_data = {
        "北京": "晴天，温度 25°C，湿度 45%",
        "上海": "多云，温度 28°C，湿度 65%",
        "广州": "小雨，温度 30°C，湿度 80%",
        "深圳": "晴天，温度 32°C，湿度 70%",
        "杭州": "阴天，温度 26°C，湿度 60%",
    }
    return weather_data.get(location, f"{location}：天气数据暂不可用")


@tool
def calculate(expression: str) -> str:
    """计算数学表达式。
    
    Args:
        expression: 数学表达式，如 "2 + 3 * 4"
    """
    try:
        # 安全的数学计算
        allowed_chars = set('0123456789+-*/.() ')
        if not all(c in allowed_chars for c in expression):
            return "错误：表达式包含不允许的字符"
        result = eval(expression)
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算错误: {str(e)}"


@tool
def get_current_time() -> str:
    """获取当前时间。"""
    from datetime import datetime
    now = datetime.now()
    return f"当前时间: {now.strftime('%Y年%m月%d日 %H:%M:%S')}"


def main():
    print("=" * 50)
    print("Strands Agents + Google Gemini 演示")
    print("=" * 50)
    
    # 检查 API Key
    api_key = os.environ.get("GOOGLE_API_KEY")
    
    if not api_key:
        print("\n⚠️ 未找到 GOOGLE_API_KEY 环境变量！")
        print("\n请按以下步骤获取免费 API Key:")
        print("1. 访问 https://aistudio.google.com/apikey")
        print("2. 登录 Google 账号")
        print("3. 点击 'Create API Key'")
        print("4. 复制 API Key")
        print("\n然后在 .env 文件中添加:")
        print("GOOGLE_API_KEY=你的API密钥")
        return
    
    print(f"\n✅ 找到 API Key: {api_key[:10]}...")
    
    try:
        # 创建 Gemini 模型
        # 免费模型: gemini-2.5-flash, gemini-2.0-flash, gemini-2.0-flash-lite
        model = GeminiModel(
            client_args={"api_key": api_key},
            model_id="gemini-2.5-flash",  # 最新免费模型
        )
        
        # 创建 Agent
        agent = Agent(
            model=model,
            tools=[get_weather, calculate, get_current_time],
            system_prompt="你是一个有帮助的中文助手。你可以查询天气、进行数学计算、获取当前时间。请用简洁的中文回答。"
        )
        
        print("✅ Agent 创建成功！\n")
        print("-" * 50)
        
        # 测试对话
        test_questions = [
            "现在几点了？",
            "北京和上海的天气怎么样？",
            "帮我计算 (100 + 200) * 3 / 2",
            "你好，介绍一下你自己",
        ]
        
        for question in test_questions:
            print(f"\n🙋 问: {question}")
            response = agent(question)
            print(f"🤖 答: {response}")
            print("-" * 50)
        
        # 测试对话记忆
        print("\n📝 测试对话记忆:")
        agent("我叫小明，我住在杭州")
        response = agent("我叫什么名字？我住在哪里？那里天气怎么样？")
        print(f"🤖 答: {response}")
        
        print("\n" + "=" * 50)
        print("✅ 演示完成！")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n可能的原因:")
        print("1. API Key 无效或已过期")
        print("2. 网络连接问题")
        print("3. 模型名称不正确")
        print("\n可用的免费模型:")
        print("- gemini-2.0-flash (推荐)")
        print("- gemini-1.5-flash")
        print("- gemini-1.5-pro")


if __name__ == "__main__":
    main()
