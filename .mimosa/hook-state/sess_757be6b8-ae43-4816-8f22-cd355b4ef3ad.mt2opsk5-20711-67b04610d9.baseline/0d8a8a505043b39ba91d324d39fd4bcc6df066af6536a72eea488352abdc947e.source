"""
Strands Agents SDK 示例
演示如何创建一个简单的 AI 代理
"""

import os
from pathlib import Path

# 加载 .env 文件
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

from strands import Agent, tool

# 自定义工具示例
@tool
def get_weather(location: str) -> str:
    """获取指定城市的天气信息。
    
    Args:
        location: 城市名称，如 "北京"、"上海"
    """
    # 这是一个模拟的天气数据
    weather_data = {
        "北京": "晴天，温度 25°C，湿度 45%",
        "上海": "多云，温度 28°C，湿度 65%",
        "广州": "小雨，温度 30°C，湿度 80%",
        "深圳": "晴天，温度 32°C，湿度 70%",
    }
    return weather_data.get(location, f"{location}：天气数据暂不可用")


@tool
def calculate(expression: str) -> str:
    """计算数学表达式。
    
    Args:
        expression: 数学表达式，如 "2 + 3 * 4"
    """
    try:
        result = eval(expression)
        return f"计算结果: {expression} = {result}"
    except Exception as e:
        return f"计算错误: {str(e)}"


def main():
    """主函数 - 演示 Strands Agent 的基本用法"""
    
    print("=" * 50)
    print("Strands Agents SDK 演示")
    print("=" * 50)
    
    # 方式1：使用默认 Bedrock 模型（需要 AWS 凭证）
    # agent = Agent(
    #     tools=[get_weather, calculate],
    #     system_prompt="你是一个有帮助的助手，可以查询天气和进行计算。"
    # )
    
    # 方式2：使用 OpenAI 兼容接口（如 DeepSeek）
    # 需要安装: pip install 'strands-agents[openai]'
    try:
        from strands.models.openai import OpenAIModel
        import os
        
        # 使用 DeepSeek API（OpenAI 兼容）
        model = OpenAIModel(
            client_args={
                "api_key": os.environ.get("OPENAI_API_KEY", "your_api_key"),
                "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com")
            },
            model_id=os.environ.get("OPENAI_MODEL", "deepseek-chat"),
        )
        
        agent = Agent(
            model=model,
            tools=[get_weather, calculate],
            system_prompt="你是一个有帮助的中文助手，可以查询天气和进行计算。请用中文回答。"
        )
        
        print("\n✅ 使用 DeepSeek API 创建代理成功！")
        print("\n--- 测试对话 ---\n")
        
        # 测试1：天气查询
        response = agent("北京今天天气怎么样？")
        print(f"问: 北京今天天气怎么样？")
        print(f"答: {response}\n")
        
        # 测试2：数学计算
        response = agent("帮我计算 123 * 456 + 789")
        print(f"问: 帮我计算 123 * 456 + 789")
        print(f"答: {response}\n")
        
        # 测试3：对话记忆
        agent("我叫小明")
        response = agent("你还记得我叫什么名字吗？")
        print(f"问: 你还记得我叫什么名字吗？")
        print(f"答: {response}\n")
        
    except ImportError:
        print("\n⚠️ 需要安装 OpenAI 扩展:")
        print("   pip install 'strands-agents[openai]'")
        print("\n或者配置 AWS Bedrock 凭证使用默认模型。")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n请检查:")
        print("1. API 密钥是否正确配置")
        print("2. 网络连接是否正常")


if __name__ == "__main__":
    main()
