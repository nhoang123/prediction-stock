# 📊 Giải Thích Biểu Đồ Nến (Candlestick Chart)

## 🕯️ Nến Nhật Bản (Japanese Candlestick)

Biểu đồ nến là công cụ phân tích kỹ thuật phổ biến nhất trong chứng khoán, được phát minh bởi người Nhật vào thế kỷ 18.

### 📐 Cấu Trúc Một Cây Nến

Mỗi cây nến đại diện cho **1 ngày giao dịch** và gồm:

```
         High (Giá cao nhất)
            |
            |--- Wick (Râu trên/Shadow)
         ╔═════╗
         ║     ║  Body (Thân nến)
         ║     ║
         ╚═════╝
            |--- Wick (Râu dưới/Shadow)  
            |
         Low (Giá thấp nhất)
```

**4 thông tin quan trọng (OHLC):**

1. **Open (Giá mở cửa):** Giá đầu tiên khi phiên giao dịch bắt đầu
2. **High (Giá cao nhất):** Giá cao nhất trong ngày
3. **Low (Giá thấp nhất):** Giá thấp nhất trong ngày
4. **Close (Giá đóng cửa):** Giá cuối cùng khi phiên giao dịch kết thúc

---

## 🟢 NẾN XANH (Bullish Candle) - GIÁ TĂNG

```
         High
            |
         ╔═════╗
         ║ ↑ ↑ ║  Close (trên)
         ║ XAN ║
         ║ H ↑ ║  Open (dưới)
         ╚═════╝
            |
         Low
```

**Đặc điểm:**
- ✅ **Close > Open** (giá đóng cửa cao hơn giá mở cửa)
- ✅ Màu: **XANH LÁ** (#26a69a - màu teal)
- ✅ Ý nghĩa: **GIÁ TĂNG** - Áp lực mua mạnh
- ✅ Tâm lý: Lạc quan, nhà đầu tư mua nhiều

**Ví dụ:**
- Open: 65,000 VND
- Close: 68,000 VND
- → Tăng 3,000 VND (4.6%)
- → Nến xanh dài

---

## 🔴 NẾN ĐỎ (Bearish Candle) - GIÁ GIẢM

```
         High
            |
         ╔═════╗
         ║ ↓ ↓ ║  Open (trên)
         ║ ĐỎ  ║
         ║ ↓ ↓ ║  Close (dưới)
         ╚═════╝
            |
         Low
```

**Đặc điểm:**
- ❌ **Close < Open** (giá đóng cửa thấp hơn giá mở cửa)
- ❌ Màu: **ĐỎ** (#ef5350)
- ❌ Ý nghĩa: **GIÁ GIẢM** - Áp lực bán mạnh
- ❌ Tâm lý: Bi quan, nhà đầu tư bán nhiều

**Ví dụ:**
- Open: 68,000 VND
- Close: 65,000 VND
- → Giảm 3,000 VND (-4.4%)
- → Nến đỏ dài

---

## 📏 Thân Nến và Râu Nến

### **Thân Nến (Body)**

Phần giữa nến, cho biết **khoảng cách giữa Open và Close**

- **Thân dài:** Áp lực mua/bán mạnh, xu hướng rõ ràng
- **Thân ngắn:** Áp lực cân bằng, thị trường do dự
- **Không có thân (Doji):** Open = Close, thị trường phân vân

### **Râu Nến (Wick/Shadow)**

Đường thẳng trên/dưới thân nến

**Râu trên (Upper Shadow):**
- Từ đỉnh thân nến đến High
- Cho biết giá từng lên cao nhưng bị đẩy xuống
- Râu trên dài = áp lực bán mạnh ở vùng cao

**Râu dưới (Lower Shadow):**
- Từ đáy thân nến đến Low
- Cho biết giá từng xuống thấp nhưng được kéo lên
- Râu dưới dài = áp lực mua mạnh ở vùng thấp

---

## 📊 Ý Nghĩa Trong Phân Tích

### 🟢 **Nến Xanh Liên Tiếp**
```
 🟢 🟢 🟢 🟢
  ↑  ↑  ↑  ↑
```
- **Xu hướng tăng (Uptrend)**
- Nhà đầu tư lạc quan
- Nên: **GIỮ** hoặc **MUA THÊM**

### 🔴 **Nến Đỏ Liên Tiếp**
```
 🔴 🔴 🔴 🔴
  ↓  ↓  ↓  ↓
```
- **Xu hướng giảm (Downtrend)**
- Nhà đầu tư bi quan
- Nên: **BÁN** hoặc **CHỐT LỜ**

### 🔄 **Nến Xen Kẽ**
```
 🟢 🔴 🟢 🔴
  ↑  ↓  ↑  ↓
```
- **Sideways/Consolidation**
- Thị trường đi ngang
- Nên: **CHỜ** tín hiệu rõ hơn

---

## 🎯 Ví Dụ Thực Tế (VNM - Vinamilk)

### **Ngày 2025-09-16** 🔴
```
High:  65,006
Open:  64,429  ← Mở cửa
Close: 63,323  ← Đóng cửa (thấp hơn)
Low:   62,575
Volume: 16.8M

→ Nến ĐỎ (giảm 1,106 VND)
→ Áp lực bán mạnh
```

### **Ngày 2025-09-20** 🟢
```
High:  66,540
Close: 65,316  ← Đóng cửa (cao hơn)
Open:  63,890  ← Mở cửa
Low:   63,543
Volume: 15.7M

→ Nến XANH (tăng 1,426 VND)
→ Áp lực mua mạnh
```

---

## 📈 Biểu Đồ Khối Lượng (Volume Chart)

Hiển thị **khối lượng giao dịch** mỗi ngày:

```
🟢🟢🔴🟢🔴
████ ██ ███
```

- **Cột xanh:** Ngày giá tăng (close > open)
- **Cột đỏ:** Ngày giá giảm (close < open)
- **Cột cao:** Khối lượng giao dịch lớn (quan tâm nhiều)
- **Cột thấp:** Khối lượng giao dịch nhỏ (quan tâm ít)

**Phân tích kết hợp:**
- 🟢 Nến xanh + Volume cao = **Xu hướng tăng mạnh** ✅
- 🔴 Nến đỏ + Volume cao = **Xu hướng giảm mạnh** ❌
- 🟢 Nến xanh + Volume thấp = **Tăng yếu** ⚠️
- 🔴 Nến đỏ + Volume thấp = **Giảm yếu** ⚠️

---

## 🔧 Cách Code Xử Lý

### **Backend (Python - app.py)**

```python
# Aggregate data theo ngày để tạo OHLC
query = """
SELECT 
    DATE(date) as trade_date,
    -- Open: Giá đầu tiên trong ngày
    (SELECT open_price FROM stock_clean 
     WHERE symbol = 'VNM' AND DATE(date) = DATE(sc.date) 
     ORDER BY date ASC LIMIT 1) as open_price,
    -- High: Giá cao nhất
    MAX(high_price) as high_price,
    -- Low: Giá thấp nhất
    MIN(low_price) as low_price,
    -- Close: Giá cuối cùng trong ngày
    (SELECT close_price FROM stock_clean 
     WHERE symbol = 'VNM' AND DATE(date) = DATE(sc.date) 
     ORDER BY date DESC LIMIT 1) as close_price,
    -- Volume: Tổng khối lượng
    SUM(volume) as volume
FROM stock_clean sc
WHERE symbol = 'VNM'
GROUP BY DATE(date)
ORDER BY DATE(date) ASC
"""
```

### **Frontend (JavaScript - stock_detail.html)**

```javascript
// Tạo candlestick chart
const candlestickSeries = chart.addCandlestickSeries({
    upColor: '#26a69a',      // Nến xanh
    downColor: '#ef5350',    // Nến đỏ
    borderVisible: false,
    wickUpColor: '#26a69a',
    wickDownColor: '#ef5350',
});

// Format data
const candleData = chartData.map(item => ({
    time: item.date,         // 'YYYY-MM-DD'
    open: item.open,
    high: item.high,
    low: item.low,
    close: item.close
}));

candlestickSeries.setData(candleData);
```

---

## 🎨 Màu Sắc

### **Nến Xanh (Bullish)**
- RGB: `rgb(38, 166, 154)`
- HEX: `#26a69a`
- Teal/Green

### **Nến Đỏ (Bearish)**
- RGB: `rgb(239, 83, 80)`
- HEX: `#ef5350`
- Red

---

## ✅ Kết Luận

### **Nến Xanh 🟢:**
- Close > Open
- Giá tăng
- Tâm lý: Lạc quan
- Hành động: Mua/Giữ

### **Nến Đỏ 🔴:**
- Close < Open
- Giá giảm
- Tâm lý: Bi quan
- Hành động: Bán/Chờ

### **Mỗi Mã CK:**
- Có biểu đồ riêng
- 30 nến (30 ngày gần nhất)
- 1 nến = 1 ngày giao dịch
- OHLC + Volume

---

**📚 Tham Khảo:**
- [Investopedia - Candlestick](https://www.investopedia.com/terms/c/candlestick.asp)
- [TradingView - Candlestick Patterns](https://www.tradingview.com/support/solutions/43000502340-candlestick-patterns/)
- [BabyPips - Candlestick Guide](https://www.babypips.com/learn/forex/japanese-candlesticks)

**🎉 Giờ bạn đã hiểu biểu đồ nến hoạt động như thế nào!**
