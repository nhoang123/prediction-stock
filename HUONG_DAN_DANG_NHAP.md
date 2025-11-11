# 🔐 HƯỚNG DẪN HỆ THỐNG ĐĂNG NHẬP

## 🎯 Tổng Quan

Hệ thống đã được nâng cấp với tính năng **đăng nhập và đăng ký người dùng**. Tất cả thông tin cổ phiếu đều được **bảo mật** và chỉ có thể xem khi đã đăng nhập.

---

## 🚀 Hướng Dẫn Sử Dụng

### 1️⃣ Khởi Động Web App

```bash
cd "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo"
python src/web/app.py
```

### 2️⃣ Truy Cập Website

Mở trình duyệt và truy cập: **http://localhost:5000**

Bạn sẽ được tự động chuyển đến trang đăng nhập.

---

## 👤 TÀI KHOẢN ADMIN MẶC ĐỊNH

Để test ngay, sử dụng tài khoản admin:

- **Username**: `admin`
- **Password**: `admin123`

⚠️ **LƯU Ý**: Nên đổi mật khẩu sau lần đăng nhập đầu tiên!

---

## 📝 ĐĂNG KÝ TÀI KHOẢN MỚI

### Các Bước:

1. Truy cập trang chủ → Click **"Đăng Ký"**
2. Điền thông tin:
   - **Tên đăng nhập**: 3-80 ký tự (bắt buộc)
   - **Họ và tên**: Tùy chọn
   - **Email**: Định dạng email hợp lệ (bắt buộc)
   - **Mật khẩu**: Tối thiểu 6 ký tự (bắt buộc)
   - **Xác nhận mật khẩu**: Phải khớp với mật khẩu trên
3. Click **"ĐĂNG KÝ"**
4. Chuyển đến trang đăng nhập với thông báo thành công

### Kiểm Tra Độ Mạnh Mật Khẩu:

Hệ thống tự động đánh giá:
- 🔴 **Yếu**: Dưới 6 ký tự hoặc quá đơn giản
- 🟡 **Trung bình**: 6-9 ký tự với chữ và số
- 🟢 **Mạnh**: 10+ ký tự với chữ hoa, thường, số, ký tự đặc biệt

---

## 🔑 ĐĂNG NHẬP

### Các Bước:

1. Nhập **Tên đăng nhập** hoặc **Email**
2. Nhập **Mật khẩu**
3. (Tùy chọn) Tick **"Ghi nhớ đăng nhập"** để không phải đăng nhập lại
4. Click **"ĐĂNG NHẬP"**

### Thông Báo Lỗi Thường Gặp:

- ❌ **"Tên đăng nhập hoặc mật khẩu không đúng"**: Kiểm tra lại thông tin
- ❌ **"Tài khoản của bạn đã bị vô hiệu hóa"**: Liên hệ admin
- ❌ **"Vui lòng nhập đầy đủ thông tin"**: Điền cả username và password

---

## 🛡️ CÁC TRANG ĐƯỢC BẢO MẬT

Sau khi đăng nhập, bạn có thể truy cập:

| Trang | Mô Tả | URL |
|-------|-------|-----|
| 🏠 **Trang Chủ** | Danh sách 24 mã cổ phiếu | `/` |
| 📊 **Chi Tiết Cổ Phiếu** | Biểu đồ nến, volume, dự đoán | `/stock/<symbol>` |
| 📈 **Dashboard** | Tổng quan thị trường | `/dashboard` |
| 🔮 **Dự Đoán** | Danh sách dự đoán AI | `/predictions` |

### Truy Cập Không Đăng Nhập:

- ℹ️ **Giới Thiệu**: `/about` (công khai)
- 🔑 **Đăng Nhập**: `/login`
- 📝 **Đăng Ký**: `/register`

---

## 👤 MENU NGƯỜI DÙNG

Khi đã đăng nhập, góc phải trên navbar sẽ hiển thị:

```
👤 [Tên đăng nhập] ▼
├── 👤 Thông tin tài khoản
└── 🚪 Đăng xuất
```

### Đăng Xuất:

1. Click vào **tên đăng nhập** ở góc phải
2. Chọn **"Đăng xuất"**
3. Hệ thống sẽ xóa session và chuyển về trang đăng nhập

---

## 🗄️ CƠ SỞ DỮ LIỆU

### Vị Trí Database:

```
data/
├── stock_data.db     # Dữ liệu cổ phiếu (cũ)
└── users.db          # Dữ liệu người dùng (MỚI)
```

### Cấu Trúc Bảng `users`:

| Cột | Kiểu | Mô Tả |
|-----|------|-------|
| `id` | INTEGER | Primary key |
| `username` | STRING(80) | Tên đăng nhập (unique) |
| `email` | STRING(120) | Email (unique) |
| `password_hash` | STRING(255) | Mật khẩu đã hash (bcrypt) |
| `full_name` | STRING(120) | Họ tên (tùy chọn) |
| `created_at` | DATETIME | Ngày tạo tài khoản |
| `last_login` | DATETIME | Lần đăng nhập cuối |
| `is_active` | BOOLEAN | Trạng thái kích hoạt |
| `is_admin` | BOOLEAN | Quyền admin |

---

## 🔐 BẢO MẬT

### Các Biện Pháp:

1. ✅ **Hash mật khẩu**: Sử dụng bcrypt (không lưu plain text)
2. ✅ **Session management**: Flask-Login quản lý phiên đăng nhập
3. ✅ **CSRF protection**: Flask tích hợp CSRF token
4. ✅ **Route protection**: Decorator `@login_required` cho các trang quan trọng
5. ✅ **Input validation**: Kiểm tra độ dài, định dạng email, xác nhận mật khẩu

### Khuyến Nghị:

- 🔑 Đổi mật khẩu admin mặc định (`admin123`)
- 🔒 Sử dụng mật khẩu mạnh (10+ ký tự, có chữ hoa, số, ký tự đặc biệt)
- 🚫 Không chia sẻ thông tin đăng nhập
- 🔄 Đổi mật khẩu định kỳ

---

## 🎨 TÍNH NĂNG GIAO DIỆN

### Trang Đăng Nhập:

- 🎨 Gradient màu tím (purple-blue)
- 🔄 Animation slide-up khi load
- ✅ Validation form realtime
- 💬 Thông báo lỗi/thành công rõ ràng
- 📱 Responsive trên mobile

### Trang Đăng Ký:

- 🎨 Gradient màu hồng (pink-red)
- 📊 Thanh đánh giá độ mạnh mật khẩu (real-time)
- ✅ Kiểm tra khớp mật khẩu
- 📧 Validate định dạng email
- 🔄 Auto-focus vào trường đầu tiên

### Flash Messages:

| Loại | Màu | Icon |
|------|-----|------|
| ✅ Success | Xanh lá | ✓ |
| ❌ Error | Đỏ | ⚠ |
| ℹ️ Info | Xanh dương | ℹ |
| ⚠️ Warning | Vàng | ! |

---

## 🛠️ KHI GẶP LỖI

### Lỗi: "User database not found"

```bash
# Chạy lại script khởi tạo
python src/auth/models.py
```

### Lỗi: "Cannot import User model"

```bash
# Cài đặt lại dependencies
pip install Flask-Login bcrypt
```

### Quên Mật Khẩu Admin:

```bash
# Reset database và tạo lại admin
rm data/users.db
python src/auth/models.py
```

---

## 📊 WORKFLOW HOÀN CHỈNH

```
┌─────────────┐
│ Truy cập    │
│ Website     │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌──────────────┐
│ Chưa đăng   │ YES  │ Trang        │
│ nhập?       │─────▶│ Đăng Nhập    │
└──────┬──────┘      └───────┬──────┘
       │ NO                  │
       │              ┌──────┴──────┐
       │              │ Đăng ký     │
       │              │ (tùy chọn)  │
       │              └──────┬──────┘
       │                     │
       ▼                     ▼
┌─────────────────────────────────┐
│ Xác thực → Session → Cookie     │
└────────────┬────────────────────┘
             │
             ▼
┌────────────────────────────────┐
│ Truy cập các trang bảo mật:    │
│ • Trang chủ (24 mã CP)         │
│ • Chi tiết CP (biểu đồ)        │
│ • Dashboard (thống kê)         │
│ • Dự đoán (Gemini AI)          │
└────────────┬───────────────────┘
             │
             ▼
┌────────────────────────────────┐
│ Đăng xuất → Xóa session        │
└────────────────────────────────┘
```

---

## 🎯 TÍNH NĂNG TIẾP THEO (Đề xuất)

- [ ] 🔄 Chức năng "Quên mật khẩu" (reset qua email)
- [ ] 👤 Trang cá nhân (chỉnh sửa thông tin, đổi mật khẩu)
- [ ] ⭐ Danh sách cổ phiếu yêu thích
- [ ] 📧 Thông báo email khi có dự đoán mới
- [ ] 📊 Lịch sử xem cổ phiếu
- [ ] 🎨 Dark mode toggle
- [ ] 🌐 Đa ngôn ngữ (Tiếng Việt / English)

---

## 📞 HỖ TRỢ

Nếu gặp vấn đề, vui lòng:

1. Kiểm tra console log: `F12` → Console tab
2. Xem terminal output khi chạy app
3. Kiểm tra file log (nếu có)
4. Liên hệ admin qua email trong database

---

**✨ Chúc bạn sử dụng hệ thống thành công! ✨**
