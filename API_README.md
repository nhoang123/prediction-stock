# Vietnamese Stock Analysis API

## 📖 Tổng quan

REST API cho hệ thống phân tích và dự đoán chứng khoán Việt Nam. API cung cấp các endpoints để:

- 🕷️ **Crawl dữ liệu** từ VietStock và CafeF
- ⚙️ **Xử lý dữ liệu** với 25+ chỉ báo kỹ thuật
- 🔮 **Dự đoán giá** bằng Gemini AI
- 📊 **Quản lý dữ liệu** với SQLite database

## 🚀 Khởi chạy nhanh

### 1. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 2. Cấu hình môi trường

```bash
# Copy file cấu hình mẫu
cp .env.example .env

# Chỉnh sửa .env file
# Đặc biệt quan trọng: GEMINI_API_KEY
```

### 3. Chạy API server

```bash
# Development mode
python run_api.py

# Production mode
python run_api.py --env production --workers 4

# Custom host/port
python run_api.py --host 0.0.0.0 --port 8080 --reload
```

### 4. Test API

```bash
# Chạy demo script
python demo_api.py

# Hoặc truy cập Swagger UI
# http://localhost:8000/docs
```

## 📚 API Documentation

### Authentication

API hỗ trợ 2 loại authentication:

#### 1. API Key Authentication
```bash
curl -H "Authorization: Bearer demo_key_123" http://localhost:8000/crawl
```

#### 2. JWT Token Authentication
```bash
# Login để lấy token
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'

# Sử dụng token
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" http://localhost:8000/auth/profile
```

### Main Endpoints

#### 🏥 Health Check
```bash
GET /health
```
Response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "version": "1.0.0",
  "uptime": "00:05:30"
}
```

#### 🕷️ Crawl Data
```bash
POST /crawl
Authorization: Bearer {api_key}
```
Request:
```json
{
  "symbols": ["VNM", "VCB", "VIC"],
  "start_date": "2024-01-01",
  "end_date": "2024-01-31"
}
```

#### ⚙️ Process Data
```bash
POST /process
Authorization: Bearer {api_key}
```
Request:
```json
{
  "symbols": ["VNM"],
  "indicators": ["sma_5", "sma_10", "rsi_14", "macd"]
}
```

#### 🔮 Predict Prices
```bash
POST /predict
Authorization: Bearer {api_key}
```
Request:
```json
{
  "symbols": ["VNM"],
  "days": 5
}
```

#### 🔄 Full Pipeline
```bash
POST /pipeline
Authorization: Bearer {api_key}
```
Request:
```json
{
  "symbols": ["VNM"],
  "start_date": "2024-01-01", 
  "end_date": "2024-01-31",
  "indicators": ["sma_5", "rsi_14"],
  "prediction_days": 5
}
```

#### 📊 Data Retrieval
```bash
# Danh sách symbols
GET /data/symbols

# Dữ liệu raw của một symbol
GET /data/stocks/{symbol}

# Dữ liệu đã xử lý
GET /data/processed/{symbol}

# Dự đoán
GET /data/predictions/{symbol}
```

#### 📋 Background Tasks
```bash
# Kiểm tra trạng thái task
GET /tasks/{task_id}

# Danh sách tasks
GET /tasks

# Hủy task
DELETE /tasks/{task_id}
```

#### 📈 Metrics & Monitoring
```bash
# System metrics
GET /metrics

# API statistics
GET /stats
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Runtime environment | `development` |
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8000` |
| `DEBUG` | Debug mode | `true` |
| `GEMINI_API_KEY` | Gemini AI API key | Required |
| `DATABASE_URL` | Database connection | SQLite |
| `JWT_SECRET_KEY` | JWT signing key | Change in production! |
| `RATE_LIMIT_CALLS` | Rate limit per hour | `100` |
| `CACHE_TTL` | Cache time to live | `300` seconds |

### Middleware Stack

1. **ErrorHandlerMiddleware** - Global error handling
2. **MetricsMiddleware** - Request metrics collection
3. **RequestLoggingMiddleware** - Request/response logging
4. **CacheMiddleware** - Response caching
5. **RateLimitMiddleware** - Rate limiting
6. **CORSMiddleware** - Cross-origin requests

## 🔐 Security Features

- **Rate Limiting**: 100 requests/hour per IP
- **Authentication**: API Key + JWT tokens
- **CORS Protection**: Configurable origins
- **Input Validation**: Pydantic models
- **Error Handling**: No sensitive data exposure
- **Security Headers**: XSS, CSRF protection

## 📊 Monitoring & Metrics

### Available Metrics
- Total requests/errors
- Average response time
- Error rate percentage
- Endpoint statistics
- Uptime tracking

### Health Checks
- Database connectivity
- External API availability
- System resource usage

## 🧪 Testing

```bash
# Chạy test suite
pytest tests/test_api.py -v

# Test coverage
pytest --cov=src.api tests/test_api.py

# Integration tests
pytest tests/test_api.py::TestIntegration -v
```

## 🚀 Deployment

### Development
```bash
python run_api.py --env development --reload
```

### Production
```bash
python run_api.py --env production --workers 4 --host 0.0.0.0
```

### Docker (Coming Soon)
```bash
docker build -t vietnamese-stock-api .
docker run -p 8000:8000 vietnamese-stock-api
```

## 📝 API Response Format

### Success Response
```json
{
  "status": "success",
  "message": "Operation completed successfully",
  "data": { ... },
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Error Response
```json
{
  "status": "error", 
  "message": "Error description",
  "error_code": "VALIDATION_ERROR",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Background Task Response
```json
{
  "status": "accepted",
  "task_id": "task_1234567890_1",
  "message": "Task started in background",
  "check_status_url": "/tasks/task_1234567890_1"
}
```

## 🔍 Troubleshooting

### Common Issues

1. **GEMINI_API_KEY not set**
   ```
   ⚠️ GEMINI_API_KEY not set - prediction features will be disabled
   ```
   Solution: Set GEMINI_API_KEY in .env file

2. **Database connection error**
   ```
   ❌ Database connection failed
   ```
   Solution: Check DATABASE_URL and file permissions

3. **Rate limit exceeded**
   ```
   429 Too Many Requests
   ```
   Solution: Wait or increase RATE_LIMIT_CALLS

4. **Authentication failed**
   ```
   401 Unauthorized
   ```
   Solution: Check API key or JWT token

### Debug Mode

```bash
# Enable debug mode
export DEBUG=true
python run_api.py
```

### Logs

```bash
# Check logs
tail -f logs/api.log

# Log levels: DEBUG, INFO, WARNING, ERROR
export LOG_LEVEL=DEBUG
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new features
4. Run test suite
5. Submit pull request

## 📄 License

MIT License - see LICENSE file for details.

---

**🚀 Happy coding with Vietnamese Stock Analysis API!**