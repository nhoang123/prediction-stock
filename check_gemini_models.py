"""Check available Gemini models"""
import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("❌ No API key found")
    exit(1)

print(f"✅ API Key: {api_key[:10]}...{api_key[-4:]}")
print("\n📋 Checking available models...")

try:
    genai.configure(api_key=api_key)
    
    print("\nAvailable models:")
    for model in genai.list_models():
        if 'generateContent' in model.supported_generation_methods:
            print(f"  ✅ {model.name}")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\nĐây có thể là do:")
    print("1. API key mới tạo, cần đợi vài phút để active")
    print("2. API key không hợp lệ")
    print("3. Region/firewall blocking")
