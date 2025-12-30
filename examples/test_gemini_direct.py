"""
直接测试 Google Gemini API（不通过 Strands）
用于诊断网络连接问题
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

api_key = os.environ.get("GOOGLE_API_KEY")
print(f"API Key: {api_key[:15]}...")

# 设置代理（如果需要）
# os.environ['HTTP_PROXY'] = 'http://127.0.0.1:7890'
# os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:7890'

try:
    from google import genai
    
    print("正在初始化 Gemini 客户端...")
    client = genai.Client(api_key=api_key)
    
    print("发送测试请求...")
    response = client.models.generate_content(
        model="gemini-2.5-flash",  # 最新版本
        contents="你好，请用一句话介绍自己"
    )
    
    print(f"\n✅ 成功！回复: {response.text}")
    
except Exception as e:
    print(f"\n❌ 错误: {type(e).__name__}")
    print(f"详情: {e}")
    print("\n可能的解决方案:")
    print("1. 检查网络连接")
    print("2. 如果在中国大陆，需要设置代理:")
    print("   在代码中添加:")
    print("   os.environ['HTTP_PROXY'] = 'http://127.0.0.1:7890'")
    print("   os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:7890'")
    print("3. 或者使用 VPN")
