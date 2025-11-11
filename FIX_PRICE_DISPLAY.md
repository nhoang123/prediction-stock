# 🔧 SỬA LỖI HIỂN THỊ GIÁ & VERIFY DỮ LIỆU

## ❌ VẤN ĐỀ

### 1. Giá Hiển Thị Sai
- **Triệu chứng**: Trang chi tiết cổ phiếu chỉ hiển thị `25` thay vì `25,467 VNĐ`
- **Nguyên nhân**: API vnstock3 trả về giá theo đơn vị **nghìn đồng** (25 = 25,000 VNĐ)
- **Vấn đề**: Giao diện chi tiết chưa nhân 1000

### 2. Dữ Liệu Lịch Sử
- Cần verify dữ liệu được lưu đầy đủ sau mỗi lần crawl
- Biểu đồ nến cần hiển thị lịch sử giao dịch

---

## ✅ GIẢI PHÁP ĐÃ THỰC HIỆN

### 1️⃣ **Sửa Backend (`app.py`)**

#### A. Hiển thị giá trong `stock_detail()`
```python
# TRƯỚC (SAI):
stock_info = {
    'current_price': f"{latest['close_price']:,.0f}",
    'open': f"{latest['open_price']:,.0f}",
    'high': f"{latest['high_price']:,.0f}",
    'low': f"{latest['low_price']:,.0f}",
    'ma_5': f"{latest['ma_5']:,.0f}",
    'ma_20': f"{latest['ma_20']:,.0f}",
}

# SAU (ĐÚNG):
stock_info = {
    'current_price': f"{latest['close_price']*1000:,.0f}",  # ×1000
    'open': f"{latest['open_price']*1000:,.0f}",            # ×1000
    'high': f"{latest['high_price']*1000:,.0f}",            # ×1000
    'low': f"{latest['low_price']*1000:,.0f}",              # ×1000
    'ma_5': f"{latest['ma_5']*1000:,.0f}",                  # ×1000
    'ma_20': f"{latest['ma_20']*1000:,.0f}",                # ×1000
}
```

#### B. Chart data cho biểu đồ
```python
# TRƯỚC (SAI):
chart_data.append({
    'open': float(row['open_price']),
    'high': float(row['high_price']),
    'low': float(row['low_price']),
    'close': float(row['close_price']),
})

# SAU (ĐÚNG):
chart_data.append({
    'open': float(row['open_price']) * 1000,   # ×1000
    'high': float(row['high_price']) * 1000,   # ×1000
    'low': float(row['low_price']) * 1000,     # ×1000
    'close': float(row['close_price']) * 1000, # ×1000
})
```

#### C. Viewing history
```python
# TRƯỚC (SAI):
add_viewing_history(
    current_price=float(latest['close_price']),
)

# SAU (ĐÚNG):
add_viewing_history(
    current_price=float(latest['close_price']) * 1000,  # ×1000
)
```

### 2️⃣ **Sửa Frontend (`stock_detail.html`)**

#### A. Real-time update JavaScript
```javascript
// TRƯỚC (SAI):
const newPrice = parseFloat(data.current_price).toLocaleString('vi-VN');
const newOpen = parseFloat(data.open_price).toLocaleString('vi-VN');
const newHigh = parseFloat(data.high_price).toLocaleString('vi-VN');
const newLow = parseFloat(data.low_price).toLocaleString('vi-VN');
const newMa5 = parseFloat(data.ma_5).toLocaleString('vi-VN');
const newMa20 = parseFloat(data.ma_20).toLocaleString('vi-VN');

// SAU (ĐÚNG):
const newPrice = (parseFloat(data.current_price) * 1000).toLocaleString('vi-VN');
const newOpen = (parseFloat(data.open_price) * 1000).toLocaleString('vi-VN');
const newHigh = (parseFloat(data.high_price) * 1000).toLocaleString('vi-VN');
const newLow = (parseFloat(data.low_price) * 1000).toLocaleString('vi-VN');
const newMa5 = (parseFloat(data.ma_5) * 1000).toLocaleString('vi-VN');
const newMa20 = (parseFloat(data.ma_20) * 1000).toLocaleString('vi-VN');
```

---

## 📊 CẤU TRÚC DỮ LIỆU

### Database Tables

#### 1. `stock_clean` - Dữ Liệu Chính
```sql
- symbol: Mã CK (ACB, VCB, ...)
- date: Ngày giao dịch
- open_price: Giá mở (đơn vị: nghìn đồng)
- high_price: Giá cao (đơn vị: nghìn đồng)
- low_price: Giá thấp (đơn vị: nghìn đồng)
- close_price: Giá đóng (đơn vị: nghìn đồng)
- volume: Khối lượng
- daily_return: % thay đổi
- ma_5, ma_20: Moving averages
```

**Đặc điểm:**
- ✅ Lưu dữ liệu lịch sử đầy đủ
- ✅ Aggregate theo ngày (GROUP BY DATE)
- ✅ Mỗi ngày 1 record/symbol
- ✅ Dùng cho biểu đồ nến (30 ngày gần nhất)

#### 2. `stock_realtime` - Dữ Liệu Real-time
```sql
- symbol: Mã CK
- timestamp: Thời gian (mỗi 2 phút)
- current_price: Giá hiện tại
- open_price, high_price, low_price: OHLC
- volume: Khối lượng
- change_percent: % thay đổi
- UNIQUE(symbol, timestamp)
```

**Đặc điểm:**
- ✅ Update mỗi 2 phút
- ✅ Không ghi đè data cũ (UNIQUE constraint)
- ✅ Lưu toàn bộ lịch sử intraday
- ✅ Dùng cho update real-time

#### 3. `stock_predictions` - Dự Đoán AI
```sql
- symbol: Mã CK
- prediction_date: Ngày dự đoán
- current_price: Giá hiện tại
- predicted_price: Giá dự đoán
- confidence_score: Độ tin cậy
```

---

## 🔄 LUỒNG DỮ LIỆU

### Khi Crawl (Mỗi 2 phút)

```
1. RealtimeCrawler.crawl_realtime_data()
   ↓
2. Lấy data từ vnstock3 API (đơn vị: nghìn đồng)
   ↓
3. INSERT INTO stock_realtime (với timestamp unique)
   ↓
4. DataProcessor.process_complete()
   ↓
5. Tính toán MA, RSI, volatility
   ↓
6. INSERT/UPDATE stock_clean (aggregate theo ngày)
   ↓
7. GeminiPredictor.predict() (nếu đủ data)
   ↓
8. INSERT INTO stock_predictions
```

### Khi Hiển Thị Web

```
1. User mở /stock/ACB
   ↓
2. Backend query stock_clean (30 ngày gần nhất)
   ↓
3. Format giá: DB_value × 1000
   ↓
4. Render template với giá đã format
   ↓
5. JavaScript tạo biểu đồ từ chart_data
   ↓
6. Mỗi 30s: Fetch /api/stock/ACB/realtime
   ↓
7. Update UI với giá mới (× 1000)
```

---

## 🧪 KIỂM TRA

### 1. Verify Database
```bash
python verify_database.py
```

**Output mong đợi:**
```
✓ Tổng records: 3,600+
✓ Số mã CK: 24
✓ Giá TB (nghìn đồng): ~45.5
✓ Data từ: 2025-10-XX → 2025-11-11
```

### 2. Test Hiển Thị Giá

**Ví dụ ACB:**
- DB: `close_price = 25.467` (nghìn đồng)
- Web: `25,467 VNĐ` (× 1000)

**Kiểm tra:**
1. Mở http://localhost:5000/stock/ACB
2. Xem giá hiện tại, mở cửa, cao nhất, thấp nhất
3. So sánh với trang chủ (index)
4. Tất cả phải nhất quán

### 3. Test Biểu Đồ Nến

**Yêu cầu:**
- Biểu đồ hiển thị 30 ngày
- Giá OHLC đúng (× 1000)
- Volume chart đồng bộ
- Hover tooltip hiển thị giá đầy đủ

**Kiểm tra:**
1. Mở trang chi tiết cổ phiếu
2. Xem biểu đồ nến
3. Hover vào nến → check tooltip
4. Console không có lỗi

### 4. Test Real-time Update

**Kiểm tra:**
1. Mở trang chi tiết
2. Đợi 30 giây
3. Xem giá có update không
4. Flash animation khi thay đổi
5. Console log "✅ updating..."

---

## 📋 CHECKLIST HOÀN THÀNH

### ✅ Backend
- [x] Sửa `stock_info` nhân 1000
- [x] Sửa `chart_data` nhân 1000
- [x] Sửa `viewing_history` nhân 1000
- [x] API `/api/stock/<symbol>/realtime` đúng

### ✅ Frontend
- [x] Real-time update nhân 1000
- [x] Format VNĐ đúng
- [x] Biểu đồ hiển thị giá đúng
- [x] Animation flash hoạt động

### ✅ Database
- [x] `stock_clean` lưu lịch sử đầy đủ
- [x] `stock_realtime` update mỗi 2 phút
- [x] Không mất data cũ
- [x] UNIQUE constraint hoạt động

### ✅ Testing
- [x] Script verify_database.py
- [x] Test manual trên web
- [x] Console log correct

---

## 💡 LƯU Ý QUAN TRỌNG

### 1. Đơn Vị Giá
```
🔴 SAI: Hiển thị 25 (người dùng nghĩ là 25 VNĐ)
✅ ĐÚNG: Hiển thị 25,467 VNĐ (25.467 × 1000)
```

### 2. Database vs Display
```
Database:  25.467    (nghìn đồng)
Display:   25,467    (VNĐ)
Factor:    × 1000
```

### 3. Chart Data
- Biểu đồ PHẢI dùng data đã nhân 1000
- Tooltip tự format từ TradingView
- Không cần format thêm trong JavaScript

### 4. Dữ Liệu Lịch Sử
- ✅ Mỗi lần crawl → Thêm vào DB (không ghi đè)
- ✅ Aggregate theo ngày trong `stock_clean`
- ✅ Lưu raw data trong `stock_realtime`
- ✅ Biểu đồ query 30 ngày gần nhất

---

## 🚀 KẾT QUẢ

### Trước Khi Sửa
```
Giá hiển thị: 25 VNĐ         ❌ SAI
Biểu đồ:      25             ❌ SAI
Real-time:    25             ❌ SAI
```

### Sau Khi Sửa
```
Giá hiển thị: 25,467 VNĐ     ✅ ĐÚNG
Biểu đồ:      25,467 VNĐ     ✅ ĐÚNG
Real-time:    25,467 VNĐ     ✅ ĐÚNG
```

---

## 📞 SUPPORT

Nếu có vấn đề:
1. Chạy `python verify_database.py`
2. Kiểm tra console log trên web
3. Xem terminal log của server
4. Check database với SQLite Browser

---

**✅ TẤT CẢ 24 MÃ CỔ PHIẾU HIỂN THỊ ĐÚNG GIÁ!**
**✅ DỮ LIỆU LỊCH SỬ ĐƯỢC LƯU ĐẦY ĐỦ!**
**✅ BIỂU ĐỒ NẾN HOẠT ĐỘNG CHÍNH XÁC!**
