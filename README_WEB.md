# 🌐 Hướng Dẫn Cài Đặt và Chạy Web App

## 📋 Yêu Cầu Hệ Thống

- Python 3.11+
- Đã cài đặt và chạy thành công các module: crawler, processor, predictor
- Database SQLite đã có dữ liệu (stock_raw, stock_clean, stock_predictions)

## 🔧 Cài Đặt Dependencies

### Bước 1: Cài đặt Flask và các thư viện cần thiết

```powershell
pip install flask flask-apscheduler
```

Hoặc nếu đã có file requirements.txt, chạy:

```powershell
pip install -r requirements.txt
```

### Bước 2: Kiểm tra cấu trúc thư mục

Đảm bảo cấu trúc như sau:

```
BTLChuyenDoiSo/
├── src/
│   ├── web/
│   │   ├── app.py                 # Flask application
│   │   ├── templates/             # HTML templates
│   │   │   ├── base.html
│   │   │   ├── index.html
│   │   │   ├── stock_detail.html
│   │   │   ├── dashboard.html
│   │   │   ├── predictions.html
│   │   │   ├── about.html
│   │   │   └── error.html
│   │   └── static/                # Static files
│   │       ├── css/
│   │       │   └── style.css
│   │       └── js/                # (có thể thêm sau)
│   ├── crawler/                   # Module crawl dữ liệu
│   ├── processor/                 # Module xử lý
│   └── predictor/                 # Module dự đoán
├── data/
│   └── stock_data.db             # SQLite database
└── README_WEB.md                 # File này
```

## 🚀 Chạy Ứng Dụng

### Phương Pháp 1: Chạy trực tiếp với Python

```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\web"
python app.py
```

### Phương Pháp 2: Chạy với Flask CLI

```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\web"
$env:FLASK_APP="app.py"
$env:FLASK_ENV="development"
flask run
```

### Phương Pháp 3: Chạy trên cổng tùy chỉnh

```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\web"
python app.py --port 8080
```

## 🌐 Truy Cập Ứng Dụng

Sau khi chạy thành công, mở trình duyệt và truy cập:

- **Trang chủ:** http://localhost:5000
- **Dashboard:** http://localhost:5000/dashboard
- **Dự đoán:** http://localhost:5000/predictions
- **Giới thiệu:** http://localhost:5000/about

## ⚙️ Cấu Hình

### Thay đổi cổng mặc định

Sửa trong `app.py` dòng cuối cùng:

```python
app.run(debug=True, host='0.0.0.0', port=5000)  # Đổi 5000 thành cổng khác
```

### Thay đổi tần suất auto-crawl

Sửa trong `app.py` phần scheduler:

```python
@scheduler.task('interval', id='auto_crawl', hours=6)  # Đổi hours=6 thành giá trị khác
```

Ví dụ:
- `minutes=30` - Chạy mỗi 30 phút
- `hours=12` - Chạy mỗi 12 tiếng
- `days=1` - Chạy mỗi ngày

### Thay đổi đường dẫn database

Sửa trong `app.py` phần cấu hình:

```python
DATABASE_PATH = r'd:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\data\stock_data.db'
```

## 🧪 Kiểm Tra Chức Năng

### 1. Kiểm tra API endpoints

**Lấy dữ liệu biểu đồ:**
```powershell
Invoke-WebRequest -Uri "http://localhost:5000/api/chart-data/VNM" -Method GET
```

**Dự đoán giá:**
```powershell
Invoke-WebRequest -Uri "http://localhost:5000/api/predict/VNM" -Method POST
```

### 2. Kiểm tra auto-crawl

Xem log trong terminal để theo dõi quá trình tự động crawl:

```
[2025-01-XX 12:00:00] INFO: Starting automatic data crawl...
[2025-01-XX 12:01:23] INFO: Crawled 24 stocks successfully
[2025-01-XX 12:02:45] INFO: Processed 168 records
[2025-01-XX 12:03:12] INFO: Generated 24 predictions
```

### 3. Kiểm tra database connection

```powershell
python -c "import sqlite3; conn = sqlite3.connect(r'd:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\data\stock_data.db'); print('✓ Database connected'); print(f'Tables: {conn.execute(\"SELECT name FROM sqlite_master WHERE type=\"\"table\"\"\").fetchall()}'); conn.close()"
```

## 🐛 Xử Lý Lỗi Thường Gặp

### Lỗi: "ModuleNotFoundError: No module named 'flask'"

**Giải pháp:**
```powershell
pip install flask flask-apscheduler
```

### Lỗi: "OperationalError: unable to open database file"

**Giải pháp:**
- Kiểm tra đường dẫn database trong `app.py`
- Đảm bảo file `stock_data.db` tồn tại
- Kiểm tra quyền truy cập thư mục

### Lỗi: "Address already in use"

**Giải pháp:**
```powershell
# Tìm process đang dùng cổng 5000
netstat -ano | findstr :5000

# Kill process (thay 1234 bằng PID thực tế)
taskkill /PID 1234 /F

# Hoặc chạy trên cổng khác
python app.py --port 8080
```

### Lỗi: Template không tìm thấy

**Giải pháp:**
- Kiểm tra cấu trúc thư mục `templates/`
- Đảm bảo tất cả file HTML đã được tạo
- Chạy từ đúng thư mục `src/web/`

### Lỗi: Static files (CSS) không load

**Giải pháp:**
- Kiểm tra thư mục `static/css/style.css` tồn tại
- Xóa cache trình duyệt (Ctrl + Shift + Delete)
- Mở DevTools (F12) xem Console có lỗi gì không

## 📊 Dữ Liệu Demo

Nếu database trống, chạy các module theo thứ tự:

```powershell
# 1. Crawl dữ liệu
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\crawler"
python main.py

# 2. Xử lý dữ liệu
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\processor"
python main.py

# 3. Dự đoán
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\predictor"
python main.py

# 4. Chạy web app
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\web"
python app.py
```

## 🔥 Tính Năng Chính

### ✅ Đã Hoàn Thành

1. **Auto-Crawl (6 tiếng/lần)**
   - Tự động thu thập dữ liệu
   - Xử lý và dự đoán tự động
   - Scheduler hoạt động ngầm

2. **Trang Chủ - Danh Sách Cổ Phiếu**
   - Hiển thị tất cả mã CK
   - Giá hiện tại, khối lượng
   - Tỷ lệ thay đổi
   - Tìm kiếm nhanh

3. **Chi Tiết Cổ Phiếu**
   - Biểu đồ nến (TradingView)
   - Biểu đồ khối lượng
   - Chỉ báo kỹ thuật (RSI, MA5, MA20)
   - Nút dự đoán giá

4. **Dashboard**
   - Tổng quan thị trường
   - Top 5 tăng/giảm mạnh
   - Thống kê tổng hợp

5. **Trang Dự Đoán**
   - Danh sách dự đoán
   - Độ tin cậy
   - Khuyến nghị (MUA/BÁN/GIỮ)
   - Lọc và sắp xếp

6. **Responsive Design**
   - Tương thích mọi thiết bị
   - UI đẹp mắt, hiện đại
   - Hiệu ứng mượt mà

## 🎨 Tùy Chỉnh Giao Diện

### Thay đổi màu sắc chủ đạo

Sửa trong `static/css/style.css`:

```css
:root {
    --primary-color: #007bff;    /* Màu chính */
    --success-color: #28a745;    /* Màu tăng */
    --danger-color: #dc3545;     /* Màu giảm */
    --warning-color: #ffc107;    /* Màu cảnh báo */
}
```

### Thay đổi gradient

Tìm và sửa các gradient trong CSS:

```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

## 💡 Gợi Ý Tính Năng Mở Rộng

### 1. **Watchlist (Danh Sách Theo Dõi)**

**Chức năng:**
- Người dùng thêm mã CK yêu thích vào watchlist
- Hiển thị riêng các CK đang theo dõi
- Thông báo khi có thay đổi lớn

**Cách thực hiện:**
- Thêm bảng `watchlist` trong database
- API thêm/xóa CK khỏi watchlist
- LocalStorage để lưu trên browser

### 2. **Price Alerts (Cảnh Báo Giá)**

**Chức năng:**
- Đặt ngưỡng giá cảnh báo
- Email/notification khi giá đạt ngưỡng
- Lịch sử các alert đã kích hoạt

**Cách thực hiện:**
- Bảng `price_alerts` trong DB
- Background job kiểm tra giá
- Integration với SMTP hoặc Telegram Bot

### 3. **So Sánh Cổ Phiếu**

**Chức năng:**
- Chọn 2-4 CK để so sánh
- Biểu đồ chồng lên nhau
- So sánh chỉ số kỹ thuật

**Cách thực hiện:**
- Route mới `/compare`
- Multi-series chart
- Normalize data để so sánh

### 4. **Portfolio Tracker (Theo Dõi Danh Mục)**

**Chức năng:**
- Nhập số lượng CK đã mua
- Tính P&L (Profit & Loss)
- Biểu đồ phân bổ tài sản

**Cách thực hiện:**
- Bảng `portfolio` với fields: symbol, quantity, buy_price, buy_date
- Tính toán P&L realtime
- Pie chart cho phân bổ

### 5. **News Feed (Tin Tức)**

**Chức năng:**
- Crawl tin tức về CK
- Hiển thị trên trang detail
- Sentiment analysis (tích cực/tiêu cực)

**Cách thực hiện:**
- Crawl từ cafef.vn, ndh.vn
- Bảng `news` trong DB
- NLP với VADER hoặc PhoBERT

### 6. **Export Reports (Xuất Báo Cáo)**

**Chức năng:**
- Export dữ liệu ra PDF/Excel
- Báo cáo định kỳ (tuần/tháng)
- Charts trong báo cáo

**Cách thực hiện:**
- Thư viện: reportlab (PDF), openpyxl (Excel)
- Route `/export/<format>/<symbol>`
- Generate on-demand

### 7. **Technical Screener (Lọc Kỹ Thuật)**

**Chức năng:**
- Lọc CK theo điều kiện kỹ thuật
- Ví dụ: RSI < 30 (oversold)
- Saved searches

**Cách thực hiện:**
- Form với các điều kiện
- Query động dựa trên filters
- API `/screener` với params

### 8. **Real-time Updates (Cập Nhật Thời Gian Thực)**

**Chức năng:**
- WebSocket để push data realtime
- Giá cập nhật không cần refresh
- Live notification

**Cách thực hiện:**
- Flask-SocketIO
- JavaScript WebSocket client
- Event-driven architecture

## 📱 Deploy Production

### Deploy lên Heroku (Free tier)

```powershell
# Cài Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Tạo app
heroku create btl-stock-app

# Push code
git init
git add .
git commit -m "Initial commit"
git push heroku main

# Mở app
heroku open
```

### Deploy lên PythonAnywhere (Free tier)

1. Đăng ký tài khoản: https://www.pythonanywhere.com
2. Upload code lên Files
3. Tạo Web App với Flask
4. Configure WSGI file
5. Reload web app

### Deploy lên VPS (Digital Ocean, AWS, etc.)

```bash
# Cài Nginx + Gunicorn
sudo apt update
sudo apt install nginx python3-pip
pip3 install gunicorn

# Chạy với Gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app

# Configure Nginx reverse proxy
sudo nano /etc/nginx/sites-available/stock-app
```

## 📚 Tài Liệu Tham Khảo

- **Flask:** https://flask.palletsprojects.com/
- **Bootstrap 5:** https://getbootstrap.com/docs/5.3/
- **TradingView Charts:** https://www.tradingview.com/lightweight-charts/
- **Flask-APScheduler:** https://github.com/viniciuschiele/flask-apscheduler

## 🆘 Hỗ Trợ

Nếu gặp vấn đề:

1. Kiểm tra logs trong terminal
2. Mở DevTools (F12) xem Console
3. Kiểm tra database có dữ liệu không
4. Đọc phần "Xử Lý Lỗi Thường Gặp"

## 📝 Ghi Chú

- Đây là môi trường development, không dùng cho production
- Database SQLite có giới hạn về concurrent writes
- Nên backup database định kỳ
- Auto-crawl có thể tốn tài nguyên, điều chỉnh tần suất nếu cần

---

**Chúc bạn thành công! 🎉**
