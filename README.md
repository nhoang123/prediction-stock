# Stock Data Analysis & Prediction Project

Dự án phân tích và dự đoán dữ liệu chứng khoán Việt Nam sử dụng Gemini AI

## Cấu trúc dự án

```
BTLChuyenDoiSo/
├── src/
│   ├── crawl/          # Module crawl dữ liệu chứng khoán
│   ├── processing/     # Module xử lý và làm sạch dữ liệu
│   ├── prediction/     # Module dự đoán sử dụng Gemini AI
│   ├── database/       # Module quản lý SQLite database
│   └── api/           # REST API sử dụng FastAPI
├── data/              # Thư mục chứa SQLite database
├── tests/             # Unit tests
├── requirements.txt   # Dependencies Python
└── README.md         # Tài liệu dự án
```

## Pipeline xử lý

1. **Crawl dữ liệu** → `data/stock_data.db` (table: stock_raw)
2. **Xử lý dữ liệu** → `data/stock_data.db` (table: stock_clean)
3. **Dự đoán Gemini AI** → `data/stock_data.db` (table: stock_predictions)
4. **REST API** → Endpoint `/predict`
5. **CI/CD GitLab** → Deploy Heroku

## Cài đặt

```bash
pip install -r requirements.txt
```
