# ✅ Sửa Lỗi Hiển Thị Giá Trong Dashboard

## 📋 Tổng Quan
Đã sửa lỗi giá hiển thị sai trong **Dashboard Thị Trường** - giá chỉ hiển thị `31`, `90` thay vì `31,000`, `90,000` VNĐ.

## 🐛 Vấn Đề
- **Top 5 Tăng Mạnh**: Giá hiển thị `31` thay vì `31,000 VNĐ`
- **Top 5 Giảm Mạnh**: Giá hiển thị `52` thay vì `52,000 VNĐ`
- **Giá Trung Bình**: Không khớp với giá thực tế trên thị trường
- **Nguyên nhân**: vnstock3 API trả về giá theo đơn vị NGHÌN ĐỒNG, cần nhân 1000 để hiển thị chính xác

## 🔧 Các File Đã Sửa

### 1. Backend - `src/web/app.py`

#### Route `/dashboard` (line ~770-827)
```python
# ✅ SỬA: Nhân giá với 1000 trước khi render template
top_gainers = pd.read_sql(top_query, engine).to_dict('records')
top_losers = pd.read_sql(bottom_query, engine).to_dict('records')

# Multiply prices by 1000 for correct display (vnstock3 returns prices in thousands)
for gainer in top_gainers:
    gainer['close_price'] = gainer['close_price'] * 1000
for loser in top_losers:
    loser['close_price'] = loser['close_price'] * 1000

return render_template('dashboard.html',
                     total_stocks=int(stats['total_stocks']),
                     avg_return=f"{stats['avg_return']:+.2f}%",
                     total_volume=f"{stats['total_volume']:,.0f}",
                     avg_price=f"{stats['avg_price'] * 1000:,.0f}",  # ✅ SỬA
                     top_gainers=top_gainers,
                     top_losers=top_losers)
```

#### API Endpoint `/api/dashboard/stats` (line ~584-670)
```python
# ✅ SỬA: Nhân giá với 1000 trong API response
gainers_list = gainers.to_dict('records')
losers_list = losers.to_dict('records')

for gainer in gainers_list:
    gainer['close_price'] = gainer['close_price'] * 1000
for loser in losers_list:
    loser['close_price'] = loser['close_price'] * 1000

return jsonify({
    'success': True,
    'stats': {
        'total_stocks': int(stats['total_stocks']),
        'avg_return': f"{stats['avg_return']:.2f}%",
        'total_volume': f"{int(stats['total_volume']):,}",
        'avg_price': f"{int(stats['avg_price'] * 1000):,}"  # ✅ SỬA
    },
    'top_gainers': gainers_list,
    'top_losers': losers_list,
    'timestamp': datetime.now().isoformat()
})
```

#### Route `/watchlist` (line ~1100-1153)
```python
# ✅ SỬA: Nhân giá với 1000 cho watchlist
for item in watchlist_items:
    price_data = df_prices[df_prices['symbol'] == item['symbol']]
    if not price_data.empty:
        item['current_price'] = float(price_data.iloc[0]['current_price']) * 1000
        item['ma_20'] = float(price_data.iloc[0]['ma_20']) * 1000 if pd.notna(...) else None
```

#### API Endpoint `/api/watchlist/prices` (line ~670-720)
```python
# ✅ SỬA: Nhân giá với 1000 cho API watchlist
prices_list = df.to_dict('records')
for price in prices_list:
    if 'current_price' in price and price['current_price'] is not None:
        price['current_price'] = price['current_price'] * 1000
```

### 2. Frontend - `src/web/templates/dashboard.html`

#### JavaScript Function `updateTopList()` (line ~276-326)
```javascript
// ✅ SỬA: Không nhân 1000 nữa vì backend đã xử lý rồi
if (!hasChanges && stocks.length === currentSymbols.length) {
    stocks.forEach((stock, index) => {
        const row = tbody.children[index];
        if (row) {
            const priceCell = row.children[1];
            
            // Update price (already multiplied by 1000 in backend)
            const newPrice = stock.close_price.toLocaleString('vi-VN');
            // ❌ TRƯỚC ĐÂY: (stock.close_price * 1000).toLocaleString('vi-VN')
            
            if (priceCell && priceCell.textContent !== newPrice) {
                priceCell.textContent = newPrice;
                priceCell.classList.add('update-flash');
            }
        }
    });
}

// Rebuild entire table if symbols changed
tbody.innerHTML = '';
stocks.forEach(stock => {
    row.innerHTML = `
        <td>
            <a href="/stock/${stock.symbol}">${stock.symbol}</a>
        </td>
        <td class="text-end">${stock.close_price.toLocaleString('vi-VN')}</td>
        <!-- ❌ TRƯỚC ĐÂY: ${(stock.close_price * 1000).toLocaleString('vi-VN')} -->
    `;
});
```

## 📊 Luồng Dữ Liệu Đã Sửa

```
┌─────────────────────────────────────────────────────────────────┐
│                    LUỒNG DỮ LIỆU DASHBOARD                      │
└─────────────────────────────────────────────────────────────────┘

1️⃣ CRAWL DATA (src/crawl/stock_crawler.py)
   ├─ vnstock3 API: Giá = 25 (đơn vị: NGHÌN ĐỒNG)
   └─ Lưu vào DB: 25

2️⃣ DATABASE (stock_data.db)
   ├─ stock_clean.close_price = 25
   └─ stock_realtime.current_price = 25

3️⃣ BACKEND PROCESSING (src/web/app.py)
   ├─ Route /dashboard: 
   │  ├─ Đọc từ DB: close_price = 25
   │  └─ ✅ Nhân 1000: close_price = 25,000
   │
   └─ API /api/dashboard/stats:
      ├─ Đọc từ DB: close_price = 25
      └─ ✅ Nhân 1000: close_price = 25,000

4️⃣ FRONTEND DISPLAY (templates/dashboard.html)
   ├─ Initial Render: Hiển thị 25,000 VNĐ
   │  (Backend đã nhân 1000)
   │
   └─ Real-time Update (JavaScript):
      ├─ Fetch API: Nhận close_price = 25,000
      └─ ✅ KHÔNG nhân 1000 nữa
         (Backend đã xử lý rồi)
```

## 🧪 Kiểm Tra

### Test Backend
```python
# Chạy ứng dụng
python src/web/app.py

# Test API
curl http://localhost:5000/api/dashboard/stats
# Expected: "close_price": 25000 (hoặc tương tự)
```

### Test Frontend
1. Mở browser: `http://localhost:5000/dashboard`
2. Kiểm tra **Top 5 Tăng Mạnh**:
   - ✅ VRE: `31,000` VNĐ (không phải `31`)
   - ✅ VHM: `90,000` VNĐ (không phải `90`)
   - ✅ VNM: `59,000` VNĐ (không phải `59`)

3. Kiểm tra **Top 5 Giảm Mạnh**:
   - ✅ VPI: `52,000` VNĐ (không phải `52`)
   - ✅ VIC: `175,000` VNĐ (không phải `175`)

4. Đợi 2 phút để Dashboard tự động cập nhật
5. Kiểm tra giá vẫn hiển thị đúng sau khi update

### Test Watchlist
1. Vào `/watchlist`
2. Kiểm tra giá hiển thị đúng định dạng (x,xxx VNĐ)

## 📝 Tóm Tắt Thay Đổi

| File | Thay đổi | Lý do |
|------|----------|-------|
| `src/web/app.py` (route /dashboard) | Nhân giá ×1000 trong loop top_gainers/top_losers | Backend format trước khi render |
| `src/web/app.py` (route /dashboard) | Nhân avg_price ×1000 | Giá trung bình đúng |
| `src/web/app.py` (API /api/dashboard/stats) | Nhân giá ×1000 trong loop API response | Real-time update đúng |
| `src/web/app.py` (route /watchlist) | Nhân current_price và ma_20 ×1000 | Watchlist đúng giá |
| `src/web/app.py` (API /api/watchlist/prices) | Nhân current_price ×1000 | Watchlist real-time đúng |
| `templates/dashboard.html` (updateTopList) | Bỏ nhân ×1000 trong JavaScript | Tránh nhân 2 lần |

## ✅ Kết Quả

- ✅ Dashboard hiển thị giá chính xác: `25,467 VNĐ` thay vì `25`
- ✅ Real-time update (mỗi 2 phút) vẫn đúng
- ✅ Top 5 Tăng/Giảm Mạnh đúng giá
- ✅ Giá Trung Bình đúng
- ✅ Watchlist đúng giá
- ✅ Không ảnh hưởng dữ liệu trong database

## 🎯 Nguyên Tắc Quan Trọng

> **Database lưu giá theo đơn vị NGHÌN ĐỒNG (từ vnstock3 API)**
> 
> **Hiển thị phải nhân 1000 để người dùng thấy giá đúng**
> 
> **Nhân ở Backend = Không cần nhân ở Frontend (tránh nhân 2 lần)**

## 📅 Ngày Sửa
11/11/2025
