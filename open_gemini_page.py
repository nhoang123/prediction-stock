"""
Script tự động mở trang lấy Gemini API Key
"""
import webbrowser
import time

print("=" * 70)
print("🔑 MỞ TRANG LẤY GEMINI API KEY")
print("=" * 70)

print("\n🌐 Đang mở trình duyệt...")
time.sleep(1)

# Mở trang Gemini API Key
url = "https://makersuite.google.com/app/apikey"
webbrowser.open(url)

print(f"✅ Đã mở: {url}")

print("\n" + "=" * 70)
print("📋 HƯỚNG DẪN NHANH")
print("=" * 70)

instructions = """
1. 🔐 Đăng nhập Google (nếu chưa đăng nhập)

2. ➕ Click "Create API Key" hoặc "Get API Key"

3. 📝 Chọn "Create API key in new project"

4. 📋 Copy API key (bắt đầu: AIzaSy...)

5. ✏️ Mở file .env và paste vào dòng:
   GEMINI_API_KEY=your_gemini_api_key_here
   
   Thay "your_gemini_api_key_here" bằng key vừa copy

6. 💾 Save file .env (Ctrl+S)

7. 🧪 Test: python setup_gemini_api.py
"""

print(instructions)

print("=" * 70)
print("⏳ Sau khi copy API key, quay lại terminal và:")
print("   1. Mở file .env")
print("   2. Paste API key")
print("   3. Save file")
print("   4. Chạy: python setup_gemini_api.py")
print("=" * 70)
