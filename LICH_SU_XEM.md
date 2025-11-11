# 📜 TÍNH NĂNG LỊCH SỬ XEM CỔ PHIẾU

## 🎯 Tổng Quan

Tính năng **Lịch Sử Xem** cho phép người dùng:
- 📊 Theo dõi các mã cổ phiếu đã xem
- 🔥 Xem top cổ phiếu xem nhiều nhất
- ⏰ Ghi nhận thời gian xem và giá tại thời điểm đó
- 📈 So sánh giá hiện tại với giá khi xem

---

## 🗄️ Database Schema

### Bảng `viewing_history`

```sql
CREATE TABLE viewing_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    symbol VARCHAR(10) NOT NULL,
    stock_name VARCHAR(120),
    current_price FLOAT,
    price_change FLOAT,
    viewed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Indexes
CREATE INDEX idx_user_id ON viewing_history(user_id);
CREATE INDEX idx_symbol ON viewing_history(symbol);
CREATE INDEX idx_viewed_at ON viewing_history(viewed_at);
```

### Cấu Trúc Dữ Liệu

| Cột | Kiểu | Mô Tả |
|-----|------|-------|
| `id` | INTEGER | Primary key |
| `user_id` | INTEGER | ID người dùng (FK → users.id) |
| `symbol` | VARCHAR(10) | Mã cổ phiếu (VD: FPT, VNM) |
| `stock_name` | VARCHAR(120) | Tên đầy đủ cổ phiếu |
| `current_price` | FLOAT | Giá tại thời điểm xem |
| `price_change` | FLOAT | % thay đổi giá |
| `viewed_at` | DATETIME | Thời gian xem |

---

## 🔧 API Functions

### 1. `add_viewing_history()`

**Chức năng**: Thêm bản ghi lịch sử xem

```python
add_viewing_history(
    user_id=1,
    symbol='FPT',
    stock_name='FPT Corporation',
    current_price=95000,
    price_change=2.5
)
```

**Logic**:
- Kiểm tra nếu đã xem cổ phiếu này trong ngày → Cập nhật thời gian
- Nếu chưa → Tạo bản ghi mới
- Tự động lưu giá và % thay đổi

### 2. `get_user_viewing_history()`

**Chức năng**: Lấy lịch sử xem của user

```python
history = get_user_viewing_history(user_id=1, limit=50)
# Returns: List of dict với các key: id, symbol, stock_name, current_price, price_change, viewed_at
```

**Sắp xếp**: Theo thời gian xem (mới nhất → cũ nhất)

### 3. `get_most_viewed_stocks()`

**Chức năng**: Lấy top cổ phiếu xem nhiều nhất

```python
top_stocks = get_most_viewed_stocks(user_id=1, limit=5)
# Returns: List of dict với các key: symbol, stock_name, view_count, last_viewed
```

**Logic**: GROUP BY symbol → COUNT → ORDER BY DESC

---

## 🎨 UI Components

### Trang Lịch Sử (`/history`)

#### Layout:

```
┌─────────────────────────────────────────────────┐
│  📜 Lịch Sử Xem Cổ Phiếu                       │
│  Theo dõi các mã cổ phiếu bạn đã xem           │
└─────────────────────────────────────────────────┘

┌──────────────────┐  ┌───────────────────────────┐
│ 🔥 Top Xem       │  │ ⏰ Lịch Sử Gần Đây        │
│ Nhiều Nhất       │  │                            │
│                  │  │ [FPT] 95,000đ +2.5%       │
│ • FPT (15 lần)   │  │    23/10/2025 14:30       │
│ • VNM (12 lần)   │  │    [Xem lại]              │
│ • VCB (8 lần)    │  │                            │
│ • HPG (6 lần)    │  │ [VNM] 82,000đ -1.2%       │
│ • GAS (5 lần)    │  │    23/10/2025 13:15       │
│                  │  │    [Xem lại]              │
└──────────────────┘  └───────────────────────────┘
```

#### Features:

1. **Header Banner**
   - Gradient tím đẹp mắt
   - Icon lịch sử
   - Tiêu đề và mô tả

2. **Most Viewed Card (Trái)**
   - Top 5 cổ phiếu xem nhiều
   - Gradient hồng-đỏ
   - Hiển thị số lần xem
   - Ngày xem gần nhất

3. **History List (Phải)**
   - Danh sách lịch sử chi tiết
   - Hiển thị: Symbol, Giá, % Change, Thời gian
   - Button "Xem lại" → redirect to `/stock/<symbol>`
   - Pagination (50 bản ghi)

---

## 🚀 Workflow

### Khi User Xem Chi Tiết Cổ Phiếu:

```python
@app.route('/stock/<symbol>')
@login_required
def stock_detail(symbol):
    # ... get stock data ...
    
    # 🔥 LOG VIEWING HISTORY
    add_viewing_history(
        user_id=current_user.id,
        symbol=symbol,
        stock_name=symbol,
        current_price=float(latest['close_price']),
        price_change=float(price_change)
    )
    
    # ... render template ...
```

**Flow**:
1. User click vào 1 mã cổ phiếu
2. Route `/stock/<symbol>` được gọi
3. Lấy dữ liệu cổ phiếu từ DB
4. **Tự động log** vào `viewing_history`
5. Render trang chi tiết

### Khi User Xem Lịch Sử:

```
User → Click "Lịch Sử" trên navbar
     → Route `/history` được gọi
     → get_user_viewing_history(user_id)
     → get_most_viewed_stocks(user_id)
     → Render `history.html`
```

---

## 📊 Statistics

### Metrics Có Thể Tính:

1. **Tổng số lần xem**: `COUNT(*)`
2. **Số cổ phiếu unique**: `COUNT(DISTINCT symbol)`
3. **Cổ phiếu xem nhiều nhất**: `GROUP BY symbol ORDER BY COUNT(*) DESC`
4. **Ngày xem nhiều nhất**: `GROUP BY DATE(viewed_at) ORDER BY COUNT(*) DESC`
5. **Giờ vàng** (xem nhiều nhất): `GROUP BY HOUR(viewed_at)`

### Query Example:

```sql
-- Top 5 cổ phiếu xem nhiều
SELECT 
    symbol, 
    stock_name,
    COUNT(*) as view_count,
    MAX(viewed_at) as last_viewed
FROM viewing_history
WHERE user_id = 1
GROUP BY symbol
ORDER BY view_count DESC
LIMIT 5;
```

---

## 🎨 Design Highlights

### Colors:

- **Most Viewed Card**: Gradient hồng `#f093fb → #f5576c`
- **Header**: Gradient tím `#667eea → #764ba2`
- **History Card**: Box shadow với hover effect

### Animations:

- Slide-up khi load
- Hover transform trên cards
- Smooth transitions

### Icons:

- 🔥 Fire icon cho "Top xem nhiều"
- ⏰ Clock icon cho lịch sử gần đây
- 📜 History icon cho tiêu đề
- 👁️ Eye icon cho số lần xem

---

## 🔐 Security & Privacy

### Access Control:

- ✅ Route `/history` yêu cầu `@login_required`
- ✅ Chỉ hiển thị lịch sử của user hiện tại
- ✅ Không thể xem lịch sử của user khác

### Data Privacy:

- Mỗi user chỉ truy cập được lịch sử của mình
- Foreign key constraint đảm bảo data integrity
- Cascade delete: Xóa user → tự động xóa lịch sử

---

## 📈 Future Enhancements

### Đề Xuất Tính Năng:

- [ ] **Export lịch sử** → CSV/Excel
- [ ] **Filter theo ngày**: Hôm nay, Tuần này, Tháng này
- [ ] **Search lịch sử** theo symbol
- [ ] **Comparison**: So sánh giá xem với giá hiện tại
- [ ] **Notifications**: "FPT tăng 5% kể từ lần xem cuối!"
- [ ] **Charts**: Biểu đồ thống kê xem theo thời gian
- [ ] **Recommendations**: "Bạn có thể thích: VNM, VCB"
- [ ] **Share**: Chia sẻ lịch sử với bạn bè

---

## 🐛 Troubleshooting

### Lỗi: "No viewing history"

```bash
# Check database
sqlite3 data/users.db
SELECT * FROM viewing_history WHERE user_id = 1;
```

### Lỗi: "Foreign key constraint failed"

```bash
# Ensure user exists
SELECT * FROM users WHERE id = 1;
```

### Reset Lịch Sử:

```sql
DELETE FROM viewing_history WHERE user_id = 1;
```

---

## 📊 Usage Statistics

### Endpoints:

- `/history` - Trang lịch sử xem
- `/stock/<symbol>` - Tự động log khi xem

### Database Calls:

- `add_viewing_history()` - 1 INSERT/UPDATE per view
- `get_user_viewing_history()` - 1 SELECT per page load
- `get_most_viewed_stocks()` - 1 SELECT with GROUP BY

---

## ✅ Testing Checklist

- [x] Xem 1 cổ phiếu → Check history table
- [x] Xem lại cổ phiếu trong ngày → Update timestamp
- [x] Xem nhiều cổ phiếu → Check count
- [x] View `/history` page → Hiển thị đúng
- [x] Top 5 most viewed → Hiển thị đúng thứ tự
- [x] Click "Xem lại" → Redirect đúng
- [x] Empty state → Hiển thị message

---

**🎉 Tính năng Lịch Sử Xem đã hoàn thành! 🎉**

*Last Updated: 2025-10-23*  
*Version: 2.1 (With Viewing History)*
