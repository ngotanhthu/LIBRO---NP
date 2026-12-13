# SMART LIBRARY - ĐỒ ÁN CƠ SỞ 4
### HỆ THỐNG QUẢN LÝ THƯ VIỆN THÔNG MINH (DESKTOP CLIENT - MULTI-THREADED SOCKET SERVER - AI - MYSQL)

---

## 1. TỔNG QUAN KIẾN TRÚC & CÔNG NGHỆ

Hệ thống được thiết kế theo đúng yêu cầu đề tài **Đồ Án Cơ Sở 4**:
- **Mô hình**: Desktop Client – Multi-threaded Socket Server viết hoàn toàn bằng **Python**.
- **Client (Ứng dụng Desktop)**:
  - **PySide6 (Qt6)**: Giao diện người dùng đồ họa hiện đại, phẳng, dạng thẻ card trực quan, responsive.
  - **PyMuPDF (fitz)**: Tích hợp trực tiếp trình đọc tài liệu PDF điện tử ngay trên ứng dụng với đầy đủ công cụ chuyển trang, zoom phóng to thu nhỏ, vừa chiều rộng, và tự động ghi nhận hành vi đọc sách cho AI.
  - **Socket / Luồng ngầm**: Giao tiếp mạng phi phong bế (non-blocking) qua TCP Socket.
- **Giao thức Mạng (Tầng Transport TCP/IP)**:
  - Thiết kế chống lỗi **Dính gói (Packet Sticking)** và **Cắt gói (Packet Fragmentation)** trên đường truyền mạng bằng chuẩn công nghiệp:
    `[4-byte Big-Endian Length Header] + [Payload JSON / Base64]`
- **Server (Xử lý Nghiệp vụ & Đa luồng)**:
  - Python Socket Server đa luồng (`threading.Thread` cho từng Client kết nối).
  - Quản lý Cơ sở dữ liệu MySQL qua **Connection Pool** (`mysql.connector.pooling.MySQLConnectionPool`).
  - Hỗ trợ chế độ **Dual-Mode** (kết nối trực tiếp MySQL Server; tự động kích hoạt SQLite Engine dự phòng khi chưa bật MySQL để app không bao giờ bị crash).
  - Kiểm soát tranh chấp đồng thời (**Concurrency Control**) bằng MySQL Transaction và khóa dòng `SELECT ... FOR UPDATE` (Đảm bảo số lượng tồn kho sách không bao giờ bị âm khi nhiều client bấm đặt mượn cùng lúc).
- **Lõi Trí Tuệ Nhân Tạo (AI Engine)**:
  - **Tìm kiếm ngữ nghĩa (Semantic Search)**: Sử dụng mô hình Vector Embedding NLP (`all-MiniLM-L6-v2` / `SentenceTransformer` và bộ vectorizer dự phòng) + **Cosine Similarity**. Người dùng có thể tìm sách bằng mô tả tự nhiên không chứa tiêu đề (VD: *"sách rèn luyện tư duy logic phản biện"*, *"hệ thống phân tán và xử lý đồng thời"*).
  - **Hệ thống đề xuất sách cá nhân hóa (Hybrid Recommendation)**: Kết hợp Content-Based Filtering (tương đồng nội dung ngữ nghĩa), Collaborative Filtering (hành vi độc giả qua lịch sử tương tác có trọng số: Xem chi tiết +1đ, Đọc PDF +3đ, Đặt sách +4đ, Đánh giá sao 1-5đ), và Popularity Fallback (xử lý người dùng mới Cold-Start).

---

## 2. CẤU TRÚC THƯ MỤC DỰ ÁN

```plaintext
SmartLibrary_DoAn4/
├── common/
│   ├── __init__.py
│   └── protocol.py             # Hàm send_packet() và recv_packet() đóng gói header 4 bytes
├── server/
│   ├── main_server.py          # Khởi chạy TCP Socket Server đa luồng (Port 9000)
│   ├── db_manager.py           # Quản lý MySQL Connection Pool & Transaction FOR UPDATE
│   ├── ai_engine.py            # Xử lý Semantic Vector Search & Hybrid Recommendation
│   ├── request_handler.py      # Điều hướng các action JSON từ Client
│   ├── init_ai_index.py        # Script chạy 1 lần để tạo Vector cho toàn bộ sách trong DB
│   └── storage/
│       ├── covers/             # Lưu trữ ảnh bìa sách (.jpg, .png)
│       └── pdfs/               # Lưu trữ file nội dung sách điện tử (.pdf)
├── client/
│   ├── main_client.py          # Khởi chạy ứng dụng Desktop PySide6
│   ├── network_client.py       # Kết nối Socket TCP, truyền nhận gói tin bất đồng bộ
│   └── ui/
│       ├── styles.py           # Stylesheet giao diện hiện đại (Modern Card UI)
│       ├── login_window.py     # Màn hình kết nối IP:Port, Đăng nhập & Đăng ký
│       ├── home_widget.py      # Trang chủ, Tìm kiếm AI / Từ khóa, Gợi ý cá nhân hóa
│       ├── detail_dialog.py    # Chi tiết sách, Đánh giá sao, Đặt mượn, Sách tương tự
│       ├── pdf_reader.py       # Trình đọc sách PDF nhúng trực tiếp bằng PyMuPDF
│       └── admin_widget.py     # Bàn làm việc Thủ thư: Thêm sách, Tải ảnh/PDF, Duyệt phiếu
├── database/
│   ├── libro_database.sql      # CSDL MySQL gốc (sách, người dùng, phiếu mượn thực tế)
│   └── import_libro_db.py      # Script đồng bộ dữ liệu vào SQLite/MySQL
├── run_server.bat              # File chạy nhanh Server (Click đúp)
├── run_client.bat              # File chạy nhanh Client (Click đúp)
├── run_init_ai.bat             # File chạy nhanh đồng bộ Vector AI
├── test_system.py              # Kịch bản kiểm thử tự động toàn diện hệ thống
└── README.md                   # Hướng dẫn chi tiết
```

---

## 3. TÀI KHOẢN TRẢI NGHIỆM HỆ THỐNG

Giao diện đăng nhập đã tích hợp sẵn **2 nút đăng nhập nhanh (Quick Demo)**:
1. **Độc giả 1**: `sinhvien1` / mật khẩu: `123456` (Nguyễn Văn An - Khoa CNTT)
2. **Độc giả 2**: `sinhvien2` / mật khẩu: `123456` (Trần Thị Mai - Khoa KT&QL)
3. **Thủ thư**: `admin` / mật khẩu: `admin123` (Thủ thư Quản trị - Có toàn quyền thêm sách, duyệt phiếu, quản lý kho)

*(Bạn cũng có thể tự tạo tài khoản mới ngay trên tab "Đăng Ký Độc Giả" của màn hình Login).*

---

## 4. HƯỚNG DẪN KHỞI CHẠY HỆ THỐNG

### Cách 1: Khởi chạy bằng file Batch (.bat) cực nhanh
1. Khởi động Server: Click đúp vào file `run_server.bat`
2. Khởi động Client: Click đúp vào file `run_client.bat` (có thể mở nhiều cửa sổ cùng lúc để thử nghiệm đa client)
3. Đồng bộ lại Vector AI khi cần: Click đúp vào file `run_init_ai.bat`

### Cách 2: Khởi chạy bằng dòng lệnh Terminal
```bash
# 1. Khởi chạy Server
python server/main_server.py --port 9000

# 2. Khởi chạy Client
python client/main_client.py
```

---

## 5. KỊCH BẢN DEMO ẤN TƯỢNG KHI BẢO VỆ ĐỒ ÁN

### 🎯 Demo 1: Tìm kiếm Ngữ nghĩa AI (Semantic Search)
1. Trên giao diện Trang chủ Client, chuyển chế độ tìm kiếm sang **"✨ Tìm kiếm Ngữ nghĩa AI (Semantic Search)"**.
2. Gõ câu tìm kiếm tự nhiên: *"sách rèn luyện tư duy logic phản biện"* (hoặc *"lập trình mạng phân tán"*).
3. **Quan sát**: Mặc dù người dùng không gõ chính xác tên sách, Server vẫn chuyển đổi câu hỏi thành vector embedding, tính toán Cosine Similarity và hiển thị chính xác cuốn sách phù hợp kèm điểm khớp phần trăm (VD: *Khớp AI: 87.5%*).

### 🎯 Demo 2: Đề xuất Cá nhân hóa Thông minh (Hybrid Recommendation)
1. Đăng nhập bằng tài khoản `sinhvien1`.
2. Mở một cuốn sách thuộc thể loại "Trí tuệ nhân tạo" hoặc "Lập trình & CNTT", bấm **"📖 Đọc Bản Số (PDF)"** hoặc chấm **5 sao**.
3. Bấm nút **"🔄 Làm mới"** trên Trang chủ.
4. **Quan sát**: Toàn bộ hàng **"✨ Gợi ý dành riêng cho bạn"** lập tức tự động cập nhật, ưu tiên đề xuất các cuốn sách Công nghệ & AI tương đồng với sở thích của người dùng.

### 🎯 Demo 3: Trình Đọc Sách PDF Nhúng Trực Tiếp (PyMuPDF)
1. Bấm vào chi tiết bất kỳ cuốn sách nào $\rightarrow$ Bấm **"📖 Đọc Bản Số (PDF)"**.
2. Trình đọc PDF mở ra ngay bên trong ứng dụng:
   - Thử bấm **Trang sau**, **Trang trước**, hoặc nhập số trang để nhảy trang.
   - Thử các nút phóng to **🔍+**, thu nhỏ **🔍-**, hoặc **Vừa chiều rộng**.
   - Server truyền tải dữ liệu PDF qua gói tin Socket an toàn.

### 🎯 Demo 4: Xử lý Tranh chấp Đặt Sách Đồng thời (Concurrency Control)
1. Mở 2 cửa sổ `run_client.bat`:
   - Cửa sổ 1 đăng nhập `sinhvien1`.
   - Cửa sổ 2 đăng nhập `sinhvien2`.
2. Dùng tài khoản `admin` chỉnh số lượng tồn kho của một cuốn sách về **1**.
3. Cùng mở cuốn sách đó trên cả 2 máy và bấm **"📥 Đặt Mượn Sách Giấy"** gần như cùng lúc:
   - Client đầu tiên gửi đến sẽ nhận thông báo: **"Đặt mượn thành công! Hạn mượn 7 ngày"**.
   - Client thứ hai gửi đến sẽ nhận thông báo: **"Rất tiếc! Cuốn sách hiện đã hết trong kho"**.
   - **Xác nhận**: Tồn kho sách giảm về đúng 0, hoàn toàn không bị âm kho nhờ cơ chế Transaction & Row-locking `FOR UPDATE` trên Server!
