# 🚀 Hệ Thống Real-time Stock Data Pipeline

## 📋 Tổng Quan

Hệ thống tự động cào, xử lý và hiển thị dữ liệu chứng khoán real-time với chu kỳ **2 phút/lần**.

## 🔄 Luồng Hoạt Động

```
┌─────────────────────────────────────────────────────────────┐
│                    MỖI 2 PHÚT TỰ ĐỘNG                       │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
    ┌───────────────────────────────────────────────┐
    │  1. CRAWL từ API (vnstock3)                   │
    │     - VCI/TCBS API                            │
    │     - Lấy giá real-time 24 mã VN30            │
    │     - Open, Close, High, Low, Volume          │
    └───────────────┬───────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────────────────┐
    │  2. LƯU VÀO DATABASE                          │
    │     - Table: stock_realtime                   │
    │     - Timestamp, Price, Change%               │
    └───────────────┬───────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────────────────┐
    │  3. XỬ LÝ DỮ LIỆU                             │
    │     - Tính MA20, MA50                         │
    │     - Update stock_clean table                │
    │     - Tính chỉ số kỹ thuật                    │
    └───────────────┬───────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────────────────┐
    │  4. HIỂN THỊ REAL-TIME                        │
    │     - API: /api/realtime/all                  │
    │     - Frontend auto-refresh 30s               │
    │     - Animation khi giá thay đổi              │
    └───────────────────────────────────────────────┘
```

## ⚙️ Cấu Hình Hệ Thống

### 📁 Files Chính

1. **src/crawl/realtime_crawler.py**
   - Class: `RealtimeStockCrawler`
   - Crawl 24 mã VN30 từ vnstock3 API
   - Save vào `stock_realtime` table

2. **src/pipeline/data_pipeline.py**
   - Class: `DataPipeline`
   - Orchestrate: Crawl → Process → Update
   - Tính toán chỉ số kỹ thuật

3. **src/web/app.py**
   - APScheduler: Tự động chạy mỗi 2 phút
   - API endpoints: `/api/realtime/*`
   - Routes: `/pipeline` (admin only)

4. **src/web/templates/index.html**
   - JavaScript auto-refresh 30s
   - Update giá real-time
   - Animation flash khi thay đổi

### ⏰ Scheduler Jobs

```python
# Job 1: Real-time Pipeline (Mỗi 2 phút)
@scheduler.task('interval', minutes=2)
def realtime_data_pipeline():
    pipeline = DataPipeline()
    pipeline.run_pipeline()

# Job 2: Daily Full Crawl (Mỗi 24 giờ)
@scheduler.task('interval', hours=24)
def daily_full_crawl():
    crawl_and_save(symbols=None, days=7)
```

## 🚀 Cách Sử Dụng

### 1. Khởi Động Server

```bash
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"
python src/web/app.py
```

**Output mong đợi:**
```
✅ User database initialized
INFO:apscheduler.scheduler:Added job "realtime_data_pipeline" to job store "default"
INFO:apscheduler.scheduler:Added job "daily_full_crawl" to job store "default"
INFO:apscheduler.scheduler:Scheduler started
============================================================
🚀 Vietnamese Stock Prediction System
============================================================
📊 Web Server: http://localhost:5000
⚡ Real-time Crawl: Every 2 minutes
📅 Daily Full Crawl: Every 24 hours
============================================================
```

### 2. Truy Cập Giao Diện

**Trang chủ (Homepage):**
```
http://localhost:5000
```
- Hiển thị danh sách 24 mã VN30
- Auto-refresh mỗi 30 giây
- Giá thay đổi real-time

**Pipeline Dashboard (Admin Only):**
```
http://localhost:5000/pipeline
```
- Xem trạng thái pipeline
- Số lượng records
- Lần crawl cuối
- Nút "Run Pipeline Now" (thử nghiệm manual)

### 3. API Endpoints

**Lấy dữ liệu 1 mã:**
```bash
curl http://localhost:5000/api/realtime/VCB
```

Response:
```json
{
  "success": true,
  "data": {
    "symbol": "VCB",
    "current_price": 102500,
    "change_percent": 1.23,
    "volume": 1234567,
    "timestamp": "2025-10-23T14:30:00"
  }
}
```

**Lấy tất cả mã:**
```bash
curl http://localhost:5000/api/realtime/all
```

**Kiểm tra trạng thái pipeline:**
```bash
curl http://localhost:5000/api/pipeline/status
```

**Trigger pipeline manual (Admin only):**
```bash
curl -X POST http://localhost:5000/api/pipeline/trigger
```

## 📊 Database Schema

### Table: `stock_realtime`

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| symbol | VARCHAR(10) | Mã CK (VCB, HPG...) |
| timestamp | DATETIME | Thời gian crawl |
| current_price | FLOAT | Giá hiện tại |
| open_price | FLOAT | Giá mở cửa |
| high_price | FLOAT | Giá cao nhất |
| low_price | FLOAT | Giá thấp nhất |
| volume | INTEGER | Khối lượng |
| change_percent | FLOAT | % thay đổi |
| change_value | FLOAT | Giá trị thay đổi |
| ceiling_price | FLOAT | Giá trần (+7%) |
| floor_price | FLOAT | Giá sàn (-7%) |
| reference_price | FLOAT | Giá tham chiếu |

### Table: `stock_clean`

Dữ liệu đã xử lý, có thêm:
- `ma_20`: Moving Average 20 ngày
- `ma_50`: Moving Average 50 ngày
- `daily_return`: Lợi nhuận hàng ngày

## 🔍 Monitoring & Logs

### Log Files

```
logs/
  └── pipeline.log    # Log chi tiết pipeline
```

**Xem log real-time:**
```bash
Get-Content logs/pipeline.log -Wait
```

### Log Format

```
2025-10-23 14:32:00 - [INFO] ==================================================
2025-10-23 14:32:00 - [INFO] 🚀 REALTIME CRAWL STARTED: 2025-10-23 14:32:00
2025-10-23 14:32:00 - [INFO] 📊 Symbols to crawl: 24
2025-10-23 14:32:00 - [INFO] ==================================================
2025-10-23 14:32:01 - [INFO] [1/24] Crawling ACB...
2025-10-23 14:32:02 - [INFO]   ✅ ACB: 25300 (+1.20%)
2025-10-23 14:32:03 - [INFO] [2/24] Crawling BID...
2025-10-23 14:32:04 - [INFO]   ✅ BID: 48500 (-0.50%)
...
2025-10-23 14:32:45 - [INFO] ==================================================
2025-10-23 14:32:45 - [INFO] ✅ CRAWL COMPLETED in 45.2s
2025-10-23 14:32:45 - [INFO] 📈 Success: 24/24 symbols
2025-10-23 14:32:45 - [INFO] ==================================================
```

## 🎯 24 Mã Cổ Phiếu (VN30)

```python
symbols = [
    'ACB', 'BID', 'CTG', 'FPT', 'GAS', 'HDB', 'HPG',
    'KDH', 'MSN', 'MWG', 'PLX', 'POW', 'SAB', 'SSI',
    'STB', 'TCB', 'TPB', 'VCB', 'VHM', 'VIC', 'VJC',
    'VNM', 'VPI', 'VRE'
]
```

## ⚡ Performance

- **Crawl Time**: ~40-50 giây (24 mã)
- **Delay giữa requests**: 0.3 giây (tránh rate limit)
- **Auto-refresh Frontend**: 30 giây
- **Pipeline Interval**: 2 phút
- **Data Retention**: 7 ngày (realtime table)

## 🛠️ Troubleshooting

### Lỗi: "vnstock3 not available"

```bash
pip install vnstock3
# Hoặc upgrade lên vnstock
pip install vnstock --upgrade
```

### Lỗi: "No data for symbol XXX"

- Kiểm tra mã cổ phiếu có đúng không
- API có thể bị rate limit → Tăng delay
- Thử crawl manual:

```python
from src.crawl.realtime_crawler import run_realtime_crawl
run_realtime_crawl()
```

### Scheduler không chạy

1. Kiểm tra logs:
   ```bash
   Get-Content logs/pipeline.log -Wait
   ```

2. Trigger manual:
   - Vào http://localhost:5000/pipeline (admin)
   - Click "Run Pipeline Now"

3. Restart server:
   ```bash
   Ctrl+C
   python src/web/app.py
   ```

### Database bị lock

```bash
# Xóa file lock (nếu có)
del data\stock_data.db-journal
```

## 📈 Features

✅ **Tự động crawl** mỗi 2 phút từ API vnstock3  
✅ **Real-time display** với auto-refresh 30s  
✅ **Animation** khi giá thay đổi (xanh/đỏ)  
✅ **Technical indicators** (MA20, MA50)  
✅ **Admin dashboard** để monitoring  
✅ **Manual trigger** để testing  
✅ **Comprehensive logging** chi tiết  
✅ **Error handling** robust  

## 🎓 Kiến Thức Kỹ Thuật

### Technologies Used

- **Backend**: Flask + APScheduler
- **Database**: SQLite (stock_data.db)
- **Data Source**: vnstock3 API (VCI/TCBS)
- **Frontend**: JavaScript + Bootstrap
- **Scheduling**: APScheduler (interval triggers)
- **Data Processing**: Pandas

### Architecture Pattern

```
┌──────────────┐
│   Scheduler  │ ← APScheduler (2 min)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Pipeline   │ ← Orchestrator
└──────┬───────┘
       │
       ├─→ [Crawler] → API vnstock3
       ├─→ [Database] → SQLite
       ├─→ [Processor] → Pandas
       └─→ [API] → JSON Response
              │
              ▼
       ┌──────────────┐
       │   Frontend   │ ← Auto-refresh
       └──────────────┘
```

## 📝 Notes

- **Rate Limiting**: Có delay 0.3s giữa các requests
- **Data Storage**: Realtime data giữ 7 ngày, sau đó tự động cleanup
- **Admin Access**: Chỉ admin mới xem được Pipeline dashboard
- **Error Recovery**: Nếu 1 mã fail, các mã khác vẫn tiếp tục crawl

---

**Tác giả**: BTL Chuyển Đổi Số 2025  
**Version**: 1.0  
**Last Updated**: 2025-10-23
