"""列出可用的 Gemini 模型"""
import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

api_key = os.environ.get("GOOGLE_API_KEY")

from google import genai
client = genai.Client(api_key=api_key)

print("可用的 Gemini 模型：\n")
for model in client.models.list():
    if "generateContent" in str(model.supported_actions):
        print(f"- {model.name}")
