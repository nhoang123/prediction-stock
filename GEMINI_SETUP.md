# 🤖 Gemini AI Integration Guide

## 📋 Tổng Quan

Hệ thống hỗ trợ 2 phương pháp dự đoán:

1. **Gemini AI** (Recommended) - Dự đoán chính xác bằng AI
2. **SimplePricePredictor** (Fallback) - Technical analysis cơ bản

## 🔑 Cách Lấy Gemini API Key

### Bước 1: Truy cập Google AI Studio

Mở trình duyệt và vào:
```
https://makersuite.google.com/app/apikey
```

Hoặc:
```
https://aistudio.google.com/app/apikey
```

### Bước 2: Đăng nhập

- Đăng nhập bằng tài khoản Google
- Nếu chưa có, tạo tài khoản Google miễn phí

### Bước 3: Tạo API Key

1. Click nút **"Create API Key"** hoặc **"Get API Key"**
2. Chọn project:
   - **Mới:** "Create API key in new project"
   - **Có sẵn:** Chọn project muốn dùng
3. API key sẽ hiển thị (format: `AIzaSy...`)
4. **⚠️ QUAN TRỌNG:** Copy và lưu lại ngay!

### Bước 4: Cấu hình vào Project

#### Option 1: File .env (Recommended)

1. Copy template:
```bash
cp .env.template .env
```

2. Mở file `.env` và thay thế:
```env
GEMINI_API_KEY=AIzaSy...your-actual-key-here...
```

3. Save file

#### Option 2: Environment Variable (Windows)

PowerShell:
```powershell
$env:GEMINI_API_KEY="AIzaSy...your-key..."
```

CMD:
```cmd
set GEMINI_API_KEY=AIzaSy...your-key...
```

## 📊 Free Tier Quota

Gemini API có **FREE TIER** đủ để test:

| Metric | Limit |
|--------|-------|
| Requests per minute | 15 RPM |
| Tokens per minute | 1M TPM |
| Requests per day | 1,500 RPD |

✅ **Miễn phí 100%** cho development!

## 🧪 Test API Key

### 1. Cài đặt package

```bash
pip install google-generativeai python-dotenv
```

### 2. Chạy setup script

```bash
python setup_gemini_api.py
```

Output mong đợi:
```
✅ Tìm thấy API key: AIzaSy...xxx
✅ API Connection: SUCCESS
```

### 3. Test prediction

```bash
python test_gemini_prediction.py
```

Sẽ dự đoán 3 cổ phiếu và hiển thị kết quả.

## 🚀 Sử Dụng Trong Web App

### Tự động detect

Web app sẽ **tự động** chọn predictor:

```python
# Nếu có GEMINI_API_KEY
→ Dùng GeminiStockPredictor (AI-powered)

# Nếu không có
→ Dùng SimplePricePredictor (rule-based)
```

### Kiểm tra trong log

Khi chạy web app, xem console:

```
🤖 Using Gemini AI for VNM prediction
✅ Gemini prediction successful for VNM
```

Hoặc:

```
📊 Using SimplePricePredictor for VNM (no Gemini API key)
```

## 📱 Test Trên Web

1. Start Flask app:
```bash
python src/web/app.py
```

2. Mở browser: `http://localhost:5000`

3. Click vào bất kỳ cổ phiếu nào (VD: VNM)

4. Click nút **"Dự Đoán Giá"**

5. Xem kết quả prediction:
   - Nếu có Gemini: Analysis chi tiết, confidence cao
   - Nếu không: Simple technical analysis

## ⚠️ Troubleshooting

### Lỗi: "API key not found"

**Giải pháp:**
1. Kiểm tra file `.env` có tồn tại không
2. Đảm bảo key đúng format: `AIzaSy...`
3. Restart Flask app sau khi thêm key

### Lỗi: "API quota exceeded"

**Nguyên nhân:** Vượt quá 15 requests/minute

**Giải pháp:**
1. Đợi 1 phút
2. Giảm số lượng predictions
3. Implement caching

### Lỗi: "Import error: google.generativeai"

**Giải pháp:**
```bash
pip install google-generativeai
```

### Prediction chậm

**Nguyên nhân:** Gemini API mất 10-30 giây/request

**Giải pháp:**
1. Implement async processing
2. Cache predictions
3. Show loading indicator

## 📊 So Sánh Predictors

| Feature | Gemini AI | SimplePricePredictor |
|---------|-----------|---------------------|
| Độ chính xác | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Tốc độ | ~10-30s | <1s |
| Chi phí | Free (quota) | Free |
| Analysis | Chi tiết | Cơ bản |
| Confidence | 0.6-0.9 | 0.3-0.9 |
| Cần API key | ✅ | ❌ |

## 🎯 Khuyến Nghị

**Development:**
- Dùng SimplePricePredictor (nhanh, không cần setup)

**Production:**
- Dùng Gemini AI (chính xác hơn)
- Setup caching để tiết kiệm quota
- Monitor usage qua Google Cloud Console

## 📚 Tài Liệu

- [Gemini API Docs](https://ai.google.dev/docs)
- [Pricing](https://ai.google.dev/pricing)
- [Quotas](https://ai.google.dev/docs/quotas)
- [Best Practices](https://ai.google.dev/docs/best_practices)

## 🆘 Hỗ Trợ

Nếu gặp vấn đề:
1. Check logs trong console
2. Verify API key còn hoạt động
3. Test với `test_gemini_prediction.py`
4. Check Google Cloud Console cho quota usage
