# 🎯 HƯỚNG DẪN SỬ DỤNG HỆ THỐNG REAL-TIME

## 📚 Mục Lục

1. [Khởi Động Hệ Thống](#1-khởi-động-hệ-thống)
2. [Test Crawler](#2-test-crawler)
3. [Sử Dụng Giao Diện Web](#3-sử-dụng-giao-diện-web)
4. [Monitoring Pipeline](#4-monitoring-pipeline)
5. [Xử Lý Lỗi](#5-xử-lý-lỗi)

---

## 1. Khởi Động Hệ Thống

### Bước 1: Mở Terminal/PowerShell

```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"
```

### Bước 2: Chạy Flask Server

```powershell
python src/web/app.py
```

### Bước 3: Kiểm Tra Log

Bạn sẽ thấy:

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
 * Running on http://127.0.0.1:5000
```

✅ **Server đã sẵn sàng!**

---

## 2. Test Crawler

### Test Nhanh (1 mã cổ phiếu)

Mở terminal mới:

```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"
python test_realtime_crawler.py --test 1
```

**Output mong đợi:**

```
======================================================================
🧪 TEST 1: Crawl Single Symbol (VCB)
======================================================================

✅ SUCCESS! Data received:
----------------------------------------------------------------------
  symbol              : VCB
  current_price       : 102500.0
  open_price          : 101200.0
  high_price          : 103000.0
  low_price           : 101000.0
  volume              : 1234567
  change_percent      : 1.28
  change_value        : 1300.0
  ceiling_price       : 108284.0
  floor_price         : 94116.0
  reference_price     : 101200.0
----------------------------------------------------------------------
```

### Test Đầy Đủ (All Tests)

```powershell
python test_realtime_crawler.py
```

Sẽ chạy 5 tests:
1. ✅ Single Symbol (VCB)
2. ✅ Multiple Symbols (ACB, BID, CTG)
3. ✅ Full Crawl (24 mã VN30) - **Mất ~60 giây**
4. ✅ Database Read
5. ✅ Price Fetch

---

## 3. Sử Dụng Giao Diện Web

### Trang Chủ - Stock List

**URL:** http://localhost:5000

**Tính năng:**
- 📊 Hiển thị 24 mã VN30
- 🔄 Auto-refresh mỗi 30 giây
- 💰 Giá real-time với animation
- 🔍 Search bar để tìm mã
- ⭐ Thêm vào Watchlist

**Cách sử dụng:**

1. **Xem giá real-time:**
   - Giá sẽ tự động cập nhật mỗi 30 giây
   - Giá tăng → màu xanh flash
   - Giá giảm → màu đỏ flash

2. **Tìm kiếm mã:**
   - Gõ vào ô search (ví dụ: "VCB")
   - Danh sách sẽ filter ngay lập tức

3. **Thêm vào Watchlist:**
   - Click nút ⭐ trên mỗi card
   - Cần đăng nhập trước

4. **Xem chi tiết:**
   - Click nút "Xem Chi Tiết"
   - Sẽ chuyển đến trang detail với charts

### Pipeline Dashboard (Admin Only)

**URL:** http://localhost:5000/pipeline

**Yêu cầu:** 
- Phải đăng nhập
- Account phải có `is_admin = True`

**Tính năng:**
- 📈 Metrics:
  - Số lượng records trong `stock_realtime`
  - Số lượng records trong `stock_clean`
  - Thời gian crawl gần nhất
  - Thời gian crawl tiếp theo

- 🔄 Auto-refresh mỗi 30 giây

- ⚡ **Nút "Run Pipeline Now"**:
  - Trigger pipeline thủ công
  - Dùng để test không cần chờ 2 phút
  - Xem log real-time trong console

**Cách sử dụng:**

1. Đăng nhập với account admin
2. Click menu "Pipeline" trên navbar
3. Xem metrics real-time
4. Click "Run Pipeline Now" để test
5. Xem console log để theo dõi tiến trình

---

## 4. Monitoring Pipeline

### Xem Log Real-time

**Terminal 1 (Server):**
```powershell
# Giữ terminal này chạy Flask app
python src/web/app.py
```

**Terminal 2 (Watch Logs):**
```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"

# Xem log file
Get-Content logs/pipeline.log -Wait
```

### Log Format

```
2025-10-23 14:32:00 - [INFO] ==================================================
2025-10-23 14:32:00 - [INFO] 🚀 STARTING DATA PIPELINE
2025-10-23 14:32:00 - [INFO] ==================================================
2025-10-23 14:32:00 - [INFO] 📡 STEP 1: Crawling realtime data...
2025-10-23 14:32:00 - [INFO] ======================================================================
2025-10-23 14:32:00 - [INFO] 🚀 REALTIME CRAWL STARTED: 2025-10-23 14:32:00
2025-10-23 14:32:00 - [INFO] 📊 Symbols to crawl: 24
2025-10-23 14:32:00 - [INFO] ======================================================================
2025-10-23 14:32:01 - [INFO] [1/24] Crawling ACB...
2025-10-23 14:32:02 - [INFO]   ✅ ACB: 25300 (+1.20%)
2025-10-23 14:32:03 - [INFO] [2/24] Crawling BID...
2025-10-23 14:32:04 - [INFO]   ✅ BID: 48500 (-0.50%)
...
2025-10-23 14:32:45 - [INFO] ======================================================================
2025-10-23 14:32:45 - [INFO] ✅ CRAWL COMPLETED in 45.2s
2025-10-23 14:32:45 - [INFO] 📈 Success: 24/24 symbols
2025-10-23 14:32:45 - [INFO] ======================================================================
2025-10-23 14:32:45 - [INFO] ✅ Crawled 24 symbols
2025-10-23 14:32:45 - [INFO] 🔄 STEP 2: Processing data...
2025-10-23 14:32:46 - [INFO] ✅ Processed 24 records
2025-10-23 14:32:46 - [INFO] 📊 STEP 3: Calculating technical indicators...
2025-10-23 14:32:48 - [INFO] ✅ Updated indicators for 24 records
2025-10-23 14:32:48 - [INFO] 🗑️ STEP 4: Cleaning up old data...
2025-10-23 14:32:48 - [INFO] ✅ Cleanup completed
2025-10-23 14:32:48 - [INFO] ==================================================
2025-10-23 14:32:48 - [INFO] ✅ PIPELINE COMPLETED in 48.32s
2025-10-23 14:32:48 - [INFO] ==================================================
```

### Check Database

```powershell
# Mở SQLite browser
sqlite3 data/stock_data.db

# Query trong SQLite
.mode column
.headers on

-- Xem số lượng records
SELECT COUNT(*) FROM stock_realtime;

-- Xem 10 records mới nhất
SELECT symbol, timestamp, current_price, change_percent 
FROM stock_realtime 
ORDER BY timestamp DESC 
LIMIT 10;

-- Xem summary theo symbol
SELECT 
    symbol, 
    COUNT(*) as count,
    MAX(timestamp) as latest
FROM stock_realtime 
GROUP BY symbol;

-- Thoát
.quit
```

---

## 5. Xử Lý Lỗi

### Lỗi: "vnstock3 not available"

**Nguyên nhân:** Chưa cài vnstock3

**Giải pháp:**
```powershell
pip install vnstock3
# Hoặc
pip install vnstock --upgrade
```

### Lỗi: "No data for symbol XXX"

**Nguyên nhân:** 
- API bị rate limit
- Symbol không hợp lệ
- Thị trường đóng cửa

**Giải pháp:**
1. Kiểm tra thời gian (thị trường mở 9h-15h)
2. Tăng delay trong crawler:
   ```python
   # src/crawl/realtime_crawler.py
   time.sleep(0.5)  # Tăng từ 0.3 lên 0.5
   ```
3. Thử crawl manual 1 mã:
   ```powershell
   python test_realtime_crawler.py --test 1
   ```

### Lỗi: Scheduler không chạy

**Triệu chứng:** Không thấy log crawl sau 2 phút

**Giải pháp:**

1. **Check scheduler logs:**
   ```
   INFO:apscheduler.scheduler:Scheduler started
   INFO:apscheduler.scheduler:Running job "realtime_data_pipeline"
   ```

2. **Restart server:**
   ```powershell
   # Press Ctrl+C to stop
   python src/web/app.py
   ```

3. **Manual trigger:**
   - Vào http://localhost:5000/pipeline
   - Click "Run Pipeline Now"

### Lỗi: Database locked

**Triệu chứng:** `sqlite3.OperationalError: database is locked`

**Giải pháp:**

1. **Đóng tất cả connections:**
   ```powershell
   # Tắt server
   Ctrl+C
   
   # Xóa journal file (nếu có)
   del data\stock_data.db-journal
   
   # Khởi động lại
   python src/web/app.py
   ```

2. **Kiểm tra DB browser:**
   - Đóng SQLite browser nếu đang mở
   - Đóng DB Browser for SQLite

### Lỗi: Frontend không update

**Triệu chứng:** Giá không thay đổi trên web

**Giải pháp:**

1. **Check browser console (F12):**
   ```javascript
   ✅ Updated 24 stocks at 14:32:45
   ```

2. **Hard refresh:**
   - Windows: `Ctrl + Shift + R`
   - Mac: `Cmd + Shift + R`

3. **Check API endpoint:**
   ```powershell
   curl http://localhost:5000/api/realtime/all
   ```

4. **Check database:**
   ```powershell
   python test_realtime_crawler.py --test 4
   ```

---

## 🎯 Quick Start Checklist

✅ **Trước khi bắt đầu:**

- [ ] Cài đặt vnstock3: `pip install vnstock3`
- [ ] Tạo folder logs: `mkdir logs`
- [ ] Kiểm tra database: `ls data/stock_data.db`

✅ **Khởi động:**

- [ ] Chạy server: `python src/web/app.py`
- [ ] Đợi scheduler start (xem log)
- [ ] Mở browser: http://localhost:5000
- [ ] Test manual: `python test_realtime_crawler.py --test 1`

✅ **Đang chạy:**

- [ ] Xem log real-time: `Get-Content logs/pipeline.log -Wait`
- [ ] Check frontend update mỗi 30s
- [ ] Monitor pipeline dashboard (nếu là admin)
- [ ] Đợi 2 phút để xem auto-crawl

✅ **Kết thúc:**

- [ ] Stop server: `Ctrl+C`
- [ ] Xem log file: `cat logs/pipeline.log`
- [ ] Backup database: `copy data\stock_data.db data\stock_data_backup.db`

---

## 📞 Support

**Lỗi thường gặp:** Xem section [5. Xử Lý Lỗi](#5-xử-lý-lỗi)

**Documentation:** Đọc `REALTIME_SYSTEM.md`

**Test:** Chạy `python test_realtime_crawler.py`

---

**Happy Trading! 📈🚀**
