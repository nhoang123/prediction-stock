# 🚀 QUICK START - Real-time Stock System

## ⚡ Khởi Động Nhanh (3 Bước)

### 1️⃣ Chạy Server

```powershell
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"
python src/web/app.py
```

**Đợi thấy:**
```
INFO:apscheduler.scheduler:Scheduler started
📊 Web Server: http://localhost:5000
⚡ Real-time Crawl: Every 2 minutes
```

### 2️⃣ Mở Browser

```
http://localhost:5000
```

### 3️⃣ Xem Log (Terminal mới)

```powershell
Get-Content logs/pipeline.log -Wait
```

---

## 🎯 Hệ Thống Đã Làm Gì?

✅ **Tự động crawl** từ API vnstock3 mỗi 2 phút  
✅ **Lưu vào database** (stock_realtime, stock_clean)  
✅ **Xử lý dữ liệu** (tính MA20, MA50, RSI...)  
✅ **Hiển thị real-time** trên web (auto-refresh 30s)  
✅ **Animation** khi giá thay đổi (xanh/đỏ)  

**Mọi thứ đều TỰ ĐỘNG!** 🎉

---

## 📊 Timeline Hoạt Động

```
00:00 - Server khởi động
00:00 - Scheduler started
02:00 - 🚀 Crawl lần 1 từ API (24 mã VN30)
02:01 - ✅ Hoàn thành, lưu vào DB
04:00 - 🚀 Crawl lần 2
04:01 - ✅ Hoàn thành
06:00 - 🚀 Crawl lần 3
...
```

**Frontend auto-refresh mỗi 30 giây!**

---

## 🧪 Test Nhanh

```powershell
# Test crawler với 1 mã
python test_realtime_crawler.py --test 1

# Test tất cả
python test_realtime_crawler.py
```

---

## 📱 Web Pages

- **Homepage:** http://localhost:5000 (24 mã VN30)
- **Pipeline:** http://localhost:5000/pipeline (admin only)
- **Watchlist:** http://localhost:5000/watchlist
- **Alerts:** http://localhost:5000/alerts

---

## 🔧 API Endpoints

```bash
# Lấy tất cả mã
curl http://localhost:5000/api/realtime/all

# Lấy 1 mã
curl http://localhost:5000/api/realtime/VCB

# Status pipeline
curl http://localhost:5000/api/pipeline/status

# Trigger manual (admin)
curl -X POST http://localhost:5000/api/pipeline/trigger
```

---

## 📖 Đọc Thêm

- **REALTIME_SYSTEM.md** - Tài liệu kỹ thuật đầy đủ
- **HUONG_DAN.md** - Hướng dẫn chi tiết từng bước
- **README_COMPLETE.md** - Tổng quan toàn bộ hệ thống

---

## 🐛 Troubleshooting Nhanh

**Scheduler không chạy?**
→ Check log: `INFO:apscheduler.scheduler:Scheduler started`  
→ Manual trigger: Vào `/pipeline` → "Run Pipeline Now"

**Frontend không update?**
→ F12 Console → Check lỗi  
→ Hard refresh: `Ctrl+Shift+R`

**Crawler fail?**
→ Test: `python test_realtime_crawler.py --test 1`  
→ Update: `pip install vnstock --upgrade`

---

## ✅ Success Indicators

Khi hệ thống chạy tốt, bạn sẽ thấy:

1. **Terminal:** Log crawl mỗi 2 phút
   ```
   🚀 REALTIME CRAWL STARTED
   ✅ ACB: 25300 (+1.20%)
   ✅ CRAWL COMPLETED in 45s
   ```

2. **Browser:** Giá tự động thay đổi mỗi 30s

3. **Database:** Records tăng dần
   ```sql
   SELECT COUNT(*) FROM stock_realtime;
   -- Kết quả tăng mỗi 2 phút
   ```

---

**Chúc bạn thành công! 📈🚀**

*Hệ thống hoàn toàn tự động - chỉ cần khởi động và để nó chạy!*
