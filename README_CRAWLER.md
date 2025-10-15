# 📈 Vietnamese Stock Data Crawler

Hệ thống crawl và lưu trữ dữ liệu chứng khoán Việt Nam vào SQLite database.

## ✨ Tính năng

- ✅ Crawl dữ liệu 24 mã chứng khoán phổ biến VN
- ✅ Tự động lưu vào SQLite database
- ✅ Hỗ trợ fallback với mock data khi API lỗi
- ✅ Logging chi tiết quá trình crawl
- ✅ Modular design dễ mở rộng

## 📦 Cài đặt

```bash
pip install requests beautifulsoup4 pandas sqlalchemy vnstock3
```

## 🚀 Cách sử dụng

### 1. Crawl và Lưu Database (Tự động)

```python
from src.crawl.stock_crawler import crawl_and_save

# Crawl toàn bộ 24 mã chứng khoán và TỰ ĐỘNG LƯU vào database
df = crawl_and_save(symbols=None, days=7, save_to_db=True)

# Hoặc crawl một số mã cụ thể
df = crawl_and_save(symbols=['VCB', 'VIC', 'VHM'], days=30, save_to_db=True)
```

### 2. Chỉ Crawl (không lưu database)

```python
from src.crawl.stock_crawler import crawl_to_dataframe

# Crawl nhưng KHÔNG lưu database
df = crawl_to_dataframe(symbols=['VCB', 'VIC'], days=7)
print(df)
```

### 3. Test trực tiếp

```bash
# Chạy file crawler (sẽ tự động crawl và lưu vào database)
python src/crawl/stock_crawler.py

# Verify dữ liệu trong database
python verify_database.py
```

## 📊 Database Schema

### Bảng: `stock_raw`

| Column       | Type     | Description              |
|--------------|----------|--------------------------|
| id           | INTEGER  | Primary key              |
| symbol       | VARCHAR  | Mã chứng khoán           |
| date         | DATETIME | Ngày giao dịch           |
| open_price   | FLOAT    | Giá mở cửa              |
| high_price   | FLOAT    | Giá cao nhất            |
| low_price    | FLOAT    | Giá thấp nhất           |
| close_price  | FLOAT    | Giá đóng cửa            |
| volume       | INTEGER  | Khối lượng giao dịch    |
| created_at   | DATETIME | Thời gian tạo record    |

## 📝 24 Mã Chứng Khoán Phổ Biến

```
VCB, VIC, VHM, BID, CTG, TCB, VNM, HPG, MSN, VRE, 
GAS, PLX, SAB, POW, VJC, MWG, FPT, SSI, VPI, KDH, 
TPB, STB, HDB, ACB
```

## 🔧 Cấu trúc thư mục

```
BTLChuyenDoiSo/
├── src/
│   ├── crawl/
│   │   └── stock_crawler.py    # Crawler chính
│   └── database/
│       ├── models.py            # SQLAlchemy models
│       └── operations.py        # Database operations
├── data/
│   └── stock_data.db           # SQLite database
└── verify_database.py          # Script kiểm tra database
```

## 📖 API Functions

### `crawl_and_save()`
Crawl và tự động lưu vào database.

**Parameters:**
- `symbols` (List[str], optional): Danh sách mã chứng khoán. None = auto get 24 mã phổ biến
- `days` (int): Số ngày crawl (default: 30)
- `save_to_db` (bool): True để lưu vào database (default: True)

**Returns:** pandas DataFrame

### `crawl_to_dataframe()`
Chỉ crawl, không lưu database.

**Parameters:**
- `symbols` (List[str], optional): Danh sách mã chứng khoán
- `days` (int): Số ngày crawl (default: 30)

**Returns:** pandas DataFrame

### `save_to_database()`
Lưu DataFrame vào database.

**Parameters:**
- `df` (DataFrame): Dữ liệu cần lưu
- `table_name` (str): Tên bảng (default: 'stock_raw')

**Returns:** int (số records đã lưu)

## ⚠️ Lưu ý

1. **Mock Data**: Do các API VietStock và CafeF đều trả về lỗi 403/404, hiện tại hệ thống sử dụng mock data để test.

2. **Duplicate Records**: Mỗi lần chạy sẽ INSERT thêm records mới. Nếu muốn tránh duplicate, cần:
   - Thêm UNIQUE constraint trong database
   - Hoặc dùng `if_exists='replace'` thay vì `'append'`

3. **Real Data**: Để crawl dữ liệu thực, cần:
   - API key từ VietStock/CafeF
   - Hoặc sử dụng vnstock library với authentication

## 📈 Ví dụ Output

```
🚀 Starting stock data crawling test...
📊 Crawling ALL 24 popular Vietnamese stocks...

INFO: 📊 Crawling 24 stocks: VCB, VIC, VHM, ...
INFO: ✅ Generated 7 mock records for VCB
...
INFO: 💾 Saved 168 records to database table 'stock_raw'

📊 Full Summary:
   - Total records: 168
   - Unique stocks: 24
   - Date range: 2025-10-09 to 2025-10-15
```

## 🎯 Next Steps

1. **Thêm chức năng clean data** → Lưu vào bảng `stock_clean`
2. **Implement prediction model** → Lưu vào bảng `stock_predictions`
3. **Tích hợp real API** với authentication
4. **Scheduler** để crawl tự động theo lịch

## 📧 Support

Nếu có lỗi, kiểm tra:
1. Database file tồn tại: `data/stock_data.db`
2. Thư viện đã cài đầy đủ
3. Log messages để debug

---

**Created with ❤️ for Vietnamese Stock Market**
