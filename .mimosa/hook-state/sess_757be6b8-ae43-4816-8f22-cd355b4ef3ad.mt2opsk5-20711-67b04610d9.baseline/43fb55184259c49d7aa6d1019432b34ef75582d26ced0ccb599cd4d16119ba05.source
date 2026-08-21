"""
Strands Agents SDK 本地演示（无需 API）
展示 Strands SDK 的核心概念和工具定义方式
"""

from strands import tool

# ============================================
# 自定义工具示例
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


@tool
def search_content(keyword: str, platform: str = "all") -> str:
    """搜索内容（模拟）。
    
    Args:
        keyword: 搜索关键词
        platform: 平台名称，可选 "weibo", "zhihu", "all"
    """
    mock_results = {
        "weibo": f"微博搜索 '{keyword}' 找到 1,234 条结果",
        "zhihu": f"知乎搜索 '{keyword}' 找到 567 条结果",
        "all": f"全平台搜索 '{keyword}' 找到 1,801 条结果",
    }
    return mock_results.get(platform, mock_results["all"])


def main():
    print("=" * 50)
    print("Strands Agents SDK 工具演示")
    print("=" * 50)
    
    # 直接测试工具函数
    print("\n📍 测试天气工具:")
    print(f"   {get_weather('北京')}")
    print(f"   {get_weather('上海')}")
    
    print("\n🔢 测试计算工具:")
    print(f"   {calculate('123 * 456 + 789')}")
    print(f"   {calculate('(100 + 200) / 3')}")
    
    print("\n🔍 测试搜索工具:")
    print(f"   {search_content('AI技术', 'weibo')}")
    print(f"   {search_content('Python教程', 'zhihu')}")
    
    print("\n" + "=" * 50)
    print("工具定义成功！")
    print("=" * 50)
    
    # 显示如何创建完整的 Agent
    print("""
📝 创建完整 Agent 的代码示例:

```python
from strands import Agent
from strands.models.openai import OpenAIModel

# 配置模型（使用 DeepSeek/OpenAI 等）
model = OpenAIModel(
    client_args={
        "api_key": "your_api_key",
        "base_url": "https://api.deepseek.com"  # 或其他兼容接口
    },
    model_id="deepseek-chat",
)

# 创建 Agent
agent = Agent(
    model=model,
    tools=[get_weather, calculate, search_content],
    system_prompt="你是一个智能助手，可以查询天气、计算和搜索。"
)

# 与 Agent 对话
response = agent("北京天气怎么样？")
print(response)
```

🔑 支持的模型提供商:
- Amazon Bedrock (默认)
- Anthropic Claude
- OpenAI GPT
- Google Gemini  
- Meta Llama
- DeepSeek (通过 OpenAI 兼容接口)
""")


if __name__ == "__main__":
    main()
