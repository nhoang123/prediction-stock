# AUTO PIPELINE - Tự động hóa hoàn chỉnh: Crawl → Process → Predict

## ✅ HOÀN THÀNH

### 📋 Tổng Quan
Hệ thống AUTO PIPELINE đã được xây dựng thành công với khả năng tự động hóa toàn bộ quy trình:
1. **Crawl**: Thu thập dữ liệu realtime từ API mỗi 2 phút
2. **Process**: Xử lý và tổng hợp dữ liệu thành candles OHLC theo ngày
3. **Predict**: Tự động dự đoán giá khi đủ dữ liệu 1 ngày

### 🎯 Kết Quả Test
```
================================================================================
[OK] AUTO PIPELINE TEST PASSED
================================================================================
Total elapsed: 145.67s
Predictions: 24/24 symbols predicted successfully
```

### 📊 Các Bước Thực Hiện

#### STEP 1: CRAWL (17.4s)
- Crawl realtime data từ API vnstock3
- Hỗ trợ fallback: TCBS → VCI → SSI → Database
- Timestamp được làm tròn đến phút để tránh duplicate
- Lưu vào table `stock_realtime`

#### STEP 2: PROCESS (< 1s)
- Aggregate dữ liệu realtime thành candles theo ngày
- Tính toán OHLC (Open, High, Low, Close)
- Tổng hợp volume và daily return
- Insert/Update vào table `stock_clean`

#### STEP 3: INDICATORS (< 1s)
- Tính toán chỉ số kỹ thuật:
  - MA5, MA20, MA50 (Moving Averages)
  - RSI (Relative Strength Index)
- Update vào bản ghi mới nhất trong `stock_clean`

#### STEP 4: PREDICT (120s)
- Kiểm tra symbols có đủ dữ liệu 1 ngày
- Sử dụng Gemini AI để dự đoán giá
- Fallback sang simple model nếu Gemini không khả dụng
- Lưu kết quả vào table `predictions`
- Không dự đoán lại trong cùng ngày

#### STEP 5: CLEANUP (< 1s)
- Xóa dữ liệu realtime cũ hơn 4 ngày
- Giữ database nhỏ gọn và hiệu quả

### 🚀 Tính Năng Nổi Bật

#### 1. Tự Động Hoàn Toàn
- Scheduler chạy mỗi 2 phút tự động
- Không cần can thiệp thủ công
- Tự động xử lý lỗi và retry

#### 2. Thông Minh
- Chỉ dự đoán khi đủ dữ liệu (>= 1 ngày)
- Không dự đoán lại trong cùng ngày
- Tự động làm sạch dữ liệu cũ

#### 3. Linh Hoạt
- Hỗ trợ Gemini AI prediction
- Fallback sang simple model nếu cần
- Multi-source crawling với fallback

#### 4. Hiệu Quả
- Process đồng thời 24 symbols
- Aggregate thông minh để tạo daily candles
- Cleanup tự động để tối ưu database

### 📁 Files Được Tạo

#### 1. `src/pipeline/auto_pipeline.py`
File chính quản lý toàn bộ quy trình tự động:
- Class `AutoPipeline`: Orchestrator chính
- `run_full_pipeline()`: Chạy toàn bộ 5 bước
- `_crawl_realtime_data()`: Thu thập dữ liệu
- `_process_and_aggregate()`: Xử lý và aggregate
- `_update_technical_indicators()`: Tính chỉ số kỹ thuật
- `_check_and_predict()`: Kiểm tra và dự đoán
- `_predict_symbol()`: Dự đoán cho 1 symbol
- `_simple_predict()`: Fallback prediction model
- `_cleanup_old_data()`: Dọn dẹp dữ liệu cũ
- `get_pipeline_status()`: Trạng thái pipeline

#### 2. `setup_predictions_table.py`
Script tạo bảng `predictions` trong database:
```sql
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    prediction_date TEXT NOT NULL,
    current_price REAL NOT NULL,
    predicted_price REAL NOT NULL,
    confidence_score REAL,
    analysis TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(symbol, prediction_date)
)
```

#### 3. `test_auto_pipeline.py`
Script test toàn bộ pipeline:
- Kiểm tra status trước/sau
- Chạy full pipeline
- Hiển thị kết quả chi tiết
- Validate predictions

### 🔄 Tích Hợp với Flask App

#### Scheduler Task (mỗi 2 phút)
```python
@scheduler.task('interval', id='realtime_pipeline', minutes=2)
def realtime_data_pipeline():
    """
    Chạy AUTO PIPELINE mỗi 2 phút
    Tự động dự đoán khi đủ dữ liệu
    """
    from src.pipeline.auto_pipeline import AutoPipeline
    pipeline = AutoPipeline()
    results = pipeline.run_full_pipeline()
```

#### API Endpoints
- `GET /api/pipeline/status`: Kiểm tra trạng thái pipeline
- `POST /api/pipeline/trigger`: Trigger manual (admin only)

### 📊 Database Schema

#### Table: `predictions`
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| symbol | TEXT | Mã cổ phiếu |
| prediction_date | TEXT | Ngày dự đoán |
| current_price | REAL | Giá hiện tại |
| predicted_price | REAL | Giá dự đoán |
| confidence_score | REAL | Độ tin cậy (0-1) |
| analysis | TEXT | Phân tích từ Gemini AI |
| created_at | TEXT | Thời gian tạo |

UNIQUE constraint: (symbol, prediction_date)

### 🎯 Kết Quả Prediction (Mẫu)

```
1. [UP] VIC
   Current:   215,000 VND
   Predicted: 217,000 VND
   Change:    +0.93%
   Confidence: 65%

2. [UP] VJC
   Current:   184,000 VND
   Predicted: 186,000 VND
   Change:    +0.82%
   Confidence: 65%

3. [UP] VCB
   Current:   59,800 VND
   Predicted: 60,500 VND
   Change:    +1.17%
   Confidence: 65%
```

### 🔧 Cấu Hình

#### Thời gian lưu dữ liệu
- Realtime data: **4 ngày** (tự động cleanup)
- Clean data: **Vô thời hạn** (cho charts)
- Predictions: **Vô thời hạn** (lịch sử dự đoán)

#### Tần suất
- Realtime crawl: **2 phút/lần**
- Full daily crawl: **24 giờ/lần**
- Prediction: **1 lần/ngày/symbol** (khi đủ dữ liệu)

#### Điều kiện dự đoán
- Tối thiểu: **1 ngày** dữ liệu hoàn chỉnh
- Không dự đoán lại trong cùng ngày
- Tự động skip nếu đã có prediction hôm nay

### 🎓 Cách Sử Dụng

#### 1. Test Pipeline Thủ Công
```bash
python test_auto_pipeline.py
```

#### 2. Chạy với Flask Server
```bash
python src/web/app.py
```
Pipeline sẽ tự động chạy mỗi 2 phút.

#### 3. Trigger Manual (Admin Only)
```bash
curl -X POST http://localhost:5000/api/pipeline/trigger \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 4. Kiểm Tra Status
```bash
curl http://localhost:5000/api/pipeline/status
```

### 📈 Quy Trình Hoạt Động

```
┌─────────────────────────────────────────────────────────────┐
│                    AUTO PIPELINE                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  Every 2 minutes │
                    └─────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
   ┌────────┐          ┌──────────┐          ┌──────────┐
   │ CRAWL  │          │ PROCESS  │          │ PREDICT  │
   │  API   │   ──→    │ Aggregate│   ──→    │ Gemini AI│
   │        │          │  OHLC    │          │          │
   └────────┘          └──────────┘          └──────────┘
        │                     │                     │
        ▼                     ▼                     ▼
  stock_realtime        stock_clean           predictions
  (4 days)              (unlimited)           (unlimited)
```

### ✨ Điểm Mạnh

1. **Tự Động Hoàn Toàn**: Không cần can thiệp thủ công
2. **Thông Minh**: Chỉ predict khi đủ điều kiện
3. **Hiệu Quả**: Xử lý song song, cleanup tự động
4. **Chính Xác**: Sử dụng Gemini AI cho prediction
5. **An Toàn**: Fallback mechanism ở mọi bước
6. **Linh Hoạt**: Dễ dàng customize và mở rộng

### 🎉 Kết Luận

Hệ thống AUTO PIPELINE đã được xây dựng hoàn chỉnh với khả năng:
- ✅ Crawl dữ liệu realtime mỗi 2 phút
- ✅ Xử lý và aggregate thành daily candles
- ✅ Tính toán technical indicators (MA, RSI)
- ✅ Tự động dự đoán giá khi đủ 1 ngày dữ liệu
- ✅ Cleanup dữ liệu cũ tự động
- ✅ Tích hợp hoàn chỉnh với Flask app
- ✅ Test thành công với 24/24 symbols

**Hệ thống đã sẵn sàng cho production!** 🚀
