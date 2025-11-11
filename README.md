# 📈 Vietnamese Stock Prediction System 🇻🇳

<div align="center">

![Version](https://img.shields.io/badge/version-2.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![Flask](https://img.shields.io/badge/flask-3.0.0-red.svg)
![License](https://img.shields.io/badge/license-MIT-yellow.svg)

**Hệ thống dự đoán giá cổ phiếu Việt Nam với AI và Machine Learning**

</div>

---

## 🎯 Giới Thiệu

Dự án phân tích và dự đoán dữ liệu chứng khoán Việt Nam sử dụng Gemini AI

### ✨ Tính Năng Chính

- 📊 **24 mã cổ phiếu** phổ biến nhất VN-Index
- 🤖 **Gemini AI** từ Google cho dự đoán chính xác
- 📈 **Biểu đồ nến** (candlestick) với TradingView
- 🔐 **Hệ thống đăng nhập** bảo mật với Flask-Login
- ⏰ **Auto-crawl** dữ liệu mỗi 6 giờ
- 🎨 **Giao diện đẹp** với Bootstrap 5

## 📂 Cấu trúc dự án

```
BTLChuyenDoiSo/
├── data/                          # Databases
│   ├── stock_data.db             # Stock prices & predictions
│   └── users.db                  # User accounts (NEW)
├── src/
│   ├── auth/                     # Authentication module (NEW)
│   │   └── models.py             # User model với Flask-Login
│   ├── crawl/                    # Module crawl dữ liệu chứng khoán
│   │   └── stock_crawler.py
│   ├── processing/               # Module xử lý và làm sạch dữ liệu
│   │   └── data_processor.py
│   ├── prediction/               # Module dự đoán sử dụng Gemini AI
│   │   └── gemini_predictor.py
│   ├── database/                 # Module quản lý SQLite database
│   └── web/                      # Flask Web Application (NEW)
│       ├── app.py                # Main Flask app
│       ├── static/
│       │   └── css/
│       │       └── style.css
│       └── templates/
│           ├── base.html         # Base template
│           ├── login.html        # Login page (NEW)
│           ├── register.html     # Register page (NEW)
│           ├── index.html        # Stock list
│           ├── stock_detail.html # Candlestick charts
│           ├── dashboard.html    # Market overview
│           ├── predictions.html  # AI predictions
│           └── about.html        # About page
├── .env                          # Gemini API key
├── requirements.txt              # Dependencies Python
├── HUONG_DAN_DANG_NHAP.md       # Login guide (NEW)
├── TINH_NANG_HOAN_THANH.md      # Feature summary (NEW)
└── README.md                     # Tài liệu dự án
```

## 🔄 Pipeline xử lý

1. **Crawl dữ liệu** → `data/stock_data.db` (table: `stock_raw`)
2. **Xử lý dữ liệu** → `data/stock_data.db` (table: `stock_clean`)
3. **Dự đoán Gemini AI** → `data/stock_data.db` (table: `stock_predictions`)
4. **User Authentication** → `data/users.db` (table: `users`) **✨ NEW**
5. **Flask Web App** → http://localhost:5000
6. **Auto-crawl** → Mỗi 6 giờ tự động

---

## 🛠️ Công Nghệ

### Backend
- **Flask 3.0.0** - Web framework
- **Flask-Login 0.6.3** - Authentication ✨ NEW
- **Flask-APScheduler** - Task scheduling
- **SQLAlchemy 2.0.25** - ORM
- **bcrypt 5.0.0** - Password hashing ✨ NEW
- **Google Generative AI** - Gemini AI
- **vnstock3** - Vietnamese stock data

### Frontend
- **Bootstrap 5.3.0** - UI framework
- **Font Awesome 6.4.0** - Icons
- **TradingView Lightweight Charts 4.1.3** - Candlestick charts
- **jQuery 3.6.0** - JavaScript library

---

## 📥 Cài đặt

### 1. Clone Repository

```bash
git clone <repository-url>
cd BTLChuyenDoiSo
```

### 2. Cài Đặt Dependencies

```bash
pip install -r requirements.txt
```

**Requirements:**
```txt
Flask==3.0.0
Flask-Login==0.6.3
Flask-APScheduler==1.13.1
bcrypt==5.0.0
pandas==2.1.4
sqlalchemy==2.0.25
vnstock3==3.2.1
google-generativeai==0.3.2
python-dotenv==1.0.0
```

### 3. Cấu Hình Gemini API Key

Tạo file `.env`:
```bash
GEMINI_API_KEY=your_api_key_here
```

Lấy API key tại: https://ai.google.dev/

### 4. Khởi Tạo Database

```bash
python src/auth/models.py
```

Tạo tài khoản admin mặc định:
- **Username**: `admin`
- **Password**: `admin123` (⚠️ nên đổi sau)

---

## 🚀 Sử Dụng

### Khởi Động Server

```bash
python src/web/app.py
```

### Truy Cập Web

Mở trình duyệt:
- **Local**: http://localhost:5000
- **Network**: http://192.168.168.210:5000

### Đăng Nhập

1. Truy cập trang chủ → Tự động redirect tới `/login`
2. Nhập:
   - Username: `admin`
   - Password: `admin123`
3. Hoặc click **"Đăng Ký"** để tạo tài khoản mới

---

## 📚 Tài Liệu

### Guides ✨ NEW
- 📖 [Hướng Dẫn Đăng Nhập](HUONG_DAN_DANG_NHAP.md) - Chi tiết về authentication
- 📖 [Tính Năng Hoàn Thành](TINH_NANG_HOAN_THANH.md) - Tổng kết features
- 📖 [Hướng Dẫn Gemini API](GEMINI_SETUP.md) - Setup Gemini AI

---

## ✨ Tính Năng Mới (v2.0)

### 🔐 Authentication System
- ✅ Đăng ký tài khoản với validation
- ✅ Đăng nhập với "Remember me"
- ✅ Password hashing (bcrypt)
- ✅ Session management (Flask-Login)
- ✅ Protected routes với `@login_required`

### 🎨 UI/UX Improvements
- ✅ Gradient backgrounds đẹp mắt
- ✅ Smooth animations
- ✅ Password strength meter
- ✅ Real-time form validation
- ✅ User dropdown menu
- ✅ Flash messages cho feedback

---

## 📊 Supported Stocks

### 24 Mã Cổ Phiếu VN-Index:

| Ngân Hàng | Công Nghệ | Năng Lượng | Bất Động Sản | Tiêu Dùng |
|-----------|-----------|------------|--------------|-----------|
| ACB | FPT | GAS | VHM | VNM |
| BID | | POW | VIC | SAB |
| CTG | | PLX | KDH | MSN |
| HDB | | | VRE | MWG |
| STB | | | VPI | |
| TCB | | | | |
| TPB | | | | |
| VCB | | | | |

---

## 🐛 Troubleshooting

### Database Not Found
```bash
python src/auth/models.py  # Recreate users.db
```

### Import Error
```bash
pip install -r requirements.txt --upgrade
```

### Gemini API Error
```bash
python setup_gemini_api.py  # Test API key
```

---

## 📈 Roadmap

### Version 2.1 (Coming Soon)
- [ ] Profile page (chỉnh sửa thông tin cá nhân)
- [ ] Change password (đổi mật khẩu)
- [ ] Forgot password (quên mật khẩu)
- [ ] Email verification

### Version 3.0 (Future)
- [ ] Favorite stocks (cổ phiếu yêu thích)
- [ ] Price alerts (cảnh báo giá)
- [ ] Export to CSV/Excel
- [ ] Dark mode
- [ ] Mobile app

---

## 📄 License

This project is licensed under the MIT License.

---

<div align="center">

**⭐ Star this repo if you find it helpful! ⭐**

Made with ❤️ in Vietnam 🇻🇳

</div>
