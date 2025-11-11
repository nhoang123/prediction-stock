"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║          🔑 HƯỚNG DẪN LẤY VÀ CẤU HÌNH GEMINI API KEY                         ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

✅ FILE .ENV ĐÃ ĐƯỢC TẠO TẠI:
   📂 D:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\.env

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 CẦN LÀM GÌ TIẾP THEO?

┌──────────────────────────────────────────────────────────────────────────┐
│ BƯỚC 1: LẤY GEMINI API KEY (5 phút)                                      │
└──────────────────────────────────────────────────────────────────────────┘

1. 🌐 Mở trình duyệt và truy cập:
   
   👉 https://makersuite.google.com/app/apikey
   
   (Hoặc: https://aistudio.google.com/app/apikey)


2. 🔐 Đăng nhập tài khoản Google
   
   → Dùng bất kỳ tài khoản Google nào
   → Nếu chưa có, tạo miễn phí tại: https://accounts.google.com


3. ➕ Tạo API Key mới
   
   a) Click nút: "Create API Key" hoặc "Get API Key"
   
   b) Chọn project:
      • Nếu chưa có: "Create API key in new project" ← Khuyến nghị
      • Nếu có rồi: Chọn project có sẵn
   
   c) API key sẽ được tạo và hiển thị
      Format: AIzaSy... (39 ký tự)
      VD: AIzaSyB1234567890abcdefghijklmnopqrstuv


4. 📋 Copy API Key
   
   → Click biểu tượng Copy (📋) bên cạnh API key
   → Hoặc Select All (Ctrl+A) → Copy (Ctrl+C)
   
   ⚠️ QUAN TRỌNG: Lưu lại key này! Chỉ hiện 1 lần!


┌──────────────────────────────────────────────────────────────────────────┐
│ BƯỚC 2: CẤU HÌNH VÀO PROJECT (2 phút)                                    │
└──────────────────────────────────────────────────────────────────────────┘

1. 📂 Mở file .env
   
   Vị trí: D:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\.env
   
   Cách mở:
   → VSCode: Click vào file .env trong Explorer
   → Notepad: Right-click .env → Open with → Notepad


2. ✏️ Chỉnh sửa dòng GEMINI_API_KEY
   
   Tìm dòng:
   ┌────────────────────────────────────────────────────┐
   │ GEMINI_API_KEY=your_gemini_api_key_here           │
   └────────────────────────────────────────────────────┘
   
   Thay thành:
   ┌────────────────────────────────────────────────────┐
   │ GEMINI_API_KEY=AIzaSyB1234567890abcdefghijk...    │ ← Paste key vừa copy
   └────────────────────────────────────────────────────┘


3. 💾 Save file
   
   → Bấm Ctrl + S
   → Hoặc File → Save
   
   ✅ Đảm bảo file được lưu thành công!


┌──────────────────────────────────────────────────────────────────────────┐
│ BƯỚC 3: TEST API KEY (1 phút)                                            │
└──────────────────────────────────────────────────────────────────────────┘

1. 🧪 Mở Terminal/PowerShell

2. 📍 Chạy lệnh test:
   
   cd "D:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"
   python setup_gemini_api.py


3. 🎯 Kết quả mong đợi:
   
   ✅ Tìm thấy API key: AIzaSy...xxx
   ✅ API Connection: SUCCESS
   ✅ Cấu hình hoàn tất! Sẵn sàng sử dụng Gemini AI


4. ❌ Nếu gặp lỗi:
   
   a) "Chưa cài đặt google-generativeai"
      → Chạy: pip install google-generativeai python-dotenv
   
   b) "API key not found"
      → Kiểm tra lại file .env đã save chưa
      → Đảm bảo không có dấu cách thừa
   
   c) "API Test Failed"
      → Kiểm tra API key có đúng format không (AIzaSy...)
      → Kiểm tra kết nối internet


┌──────────────────────────────────────────────────────────────────────────┐
│ BƯỚC 4: CHẠY WEB APP VỚI GEMINI AI (1 phút)                              │
└──────────────────────────────────────────────────────────────────────────┘

1. 🚀 Start Flask app:
   
   python src/web/app.py


2. 🌐 Mở browser:
   
   http://localhost:5000


3. 🧪 Test prediction:
   
   a) Click vào bất kỳ cổ phiếu nào (VD: VNM, ACB...)
   
   b) Click nút "Dự Đoán Giá"
   
   c) Xem log trong console:
      🤖 Using Gemini AI for VNM prediction
      ✅ Gemini prediction successful for VNM
   
   d) Kết quả prediction sẽ hiển thị với:
      • Analysis chi tiết từ AI
      • Confidence score cao hơn
      • Risk factors cụ thể
      • Predictor type: "Gemini AI"


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 THÔNG TIN BỔ SUNG

🆓 Free Tier Quota:
   ✅ 15 requests/minute
   ✅ 1 million tokens/minute
   ✅ 1,500 requests/day
   
   → Hoàn toàn miễn phí để test và development!


🔄 Auto-fallback:
   • Nếu có API key: Dùng Gemini AI (chính xác ⭐⭐⭐⭐⭐)
   • Nếu không có: Dùng SimplePricePredictor (cơ bản ⭐⭐⭐)
   • Nếu Gemini lỗi: Tự động chuyển sang SimplePricePredictor


📚 Tài liệu:
   • Chi tiết: GEMINI_SETUP.md
   • Gemini API Docs: https://ai.google.dev/docs
   • Pricing: https://ai.google.dev/pricing


🆘 Cần hỗ trợ?
   • Chạy: python setup_gemini_api.py
   • Xem: GEMINI_SETUP.md
   • Check: Console logs khi run app


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 TIPS:

1. Giữ API key bảo mật - KHÔNG share hoặc commit lên Git
2. File .env đã được thêm vào .gitignore
3. Test với 1-2 stocks trước khi dùng hàng loạt
4. Gemini API mất 10-30s/request → bình thường
5. Nếu vượt quota, đợi 1 phút rồi thử lại

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ SẴN SÀNG BẮT ĐẦU!

Hãy làm theo 4 bước trên để tích hợp Gemini AI vào hệ thống dự đoán!

╔══════════════════════════════════════════════════════════════════════════════╗
║                          🚀 CHÚC BẠN THÀNH CÔNG! 🚀                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

print(__doc__)
