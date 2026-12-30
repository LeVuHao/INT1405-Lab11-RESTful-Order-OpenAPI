# RESTful Order Management Service & OpenAPI 3.0 Contract Simulator

## (A) Thông tin Trường, Môn học & Sinh viên

| Thông tin | Chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2 — Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | `INT1405` — Các Hệ thống Phân tán (Distributed Systems) |
| **Nhóm bài tập** | Nhóm 2 — Bài giữa kỳ (Midterm Exam Labs) |
| **Chương / Bài giảng** | Lecture 11 — Web Services and SOA Architecture (Slides 38–39) |
| **Sinh viên thực hiện** | **Lê Vũ Hảo** |
| **Mã sinh viên** | `N23DCCN154` |
| **Email trường** | `n23dccn154@student.ptithcm.edu.vn` |
| **Giảng viên hướng dẫn** | TS. Lê Hà Thanh (`lehathanh@ptithcm.edu.vn`) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Mô tả bài tập theo yêu cầu môn học
Xây dựng Web Service quản lý đơn hàng theo kiến trúc **RESTful chuẩn Richardson Maturity Model Level 2+ & Level 3 (HATEOAS)** cùng đặc tả hợp đồng **OpenAPI 3.0.3**:
- Ánh xạ đầy đủ tài nguyên `/api/v1/orders` với các phương thức `GET`, `POST`, `PUT`, `DELETE` và mã trạng thái HTTP chuẩn (`200`, `201`, `400`, `401`, `404`, `409 Conflict`).
- Tích hợp siêu liên kết điều hướng trạng thái **HATEOAS `_links`** (`self`, `collection`, `pay`, `cancel`, `ship`, `delete`) hợp lệ theo vòng đời đơn hàng.
- Bộ lọc xác thực **JWT Bearer Token** (`HTTPBearer`) và xuất file hợp đồng chuẩn **OpenAPI 3.0.3** (`openapi.yaml`).

**Tiêu chí đánh giá (Rubric):**
- RESTful Resource Design & HTTP Verb Semantics (35%)
- HATEOAS Hypermedia Links & State Transitions (25%)
- JWT Authentication Filter & Error Handling (25%)
- OpenAPI 3.0 Contract Specification & Documentation (15%)

### 2. Cấu trúc thư mục dự án
- `app/main.py`, `app/config.py`, `app/models.py`, `app/database.py`, `app/auth.py`: Ứng dụng FastAPI, middleware trace log, xác thực JWT, mô hình Pydantic & CSDL bộ nhớ an toàn luồng.
- `app/routers/auth_router.py`, `orders_router.py`: Endpoints `/api/v1/auth/*` và `/api/v1/orders/*` kèm HATEOAS `_links`.
- `main.py`, `export_openapi.py`, `openapi.yaml`: Trình khởi chạy Uvicorn và hợp đồng OpenAPI 3.0.3 YAML.
- `test_demo.py`: Bộ kiểm thử ASGI TestClient / Live HTTP.
- `output/run_output.txt`: Kết quả chạy kiểm thử.
- `screenshots/demo_output.png`: Ảnh chụp màn hình kết quả chạy.
- `docs/Bao_Cao_Lab11_Web_Services_RESTful_API.docx`: Báo cáo kiến trúc RESTful và OpenAPI.

### 3. Môi trường & Hướng dẫn cài đặt
- **Công nghệ sử dụng:** Python 3.8+, `fastapi`, `uvicorn`, `pydantic`, `pyjwt`, `pyyaml`, `httpx`.
- **Cài đặt phụ thuộc:**
```bash
pip install -r requirements.txt
```

### 4. Cách thực thi (chạy) chương trình
```bash
# 1. Chạy bộ kiểm thử tự động qua FastAPI ASGI TestClient (tái hiện Slide 39)
python test_demo.py

# 2. Khởi chạy API Server (Swagger UI tại http://127.0.0.1:8000/docs)
python main.py

# 3. Xuất lại đặc tả OpenAPI 3.0.3 YAML
python export_openapi.py
```

### 5. Ảnh chụp màn hình kết quả chạy chương trình
![Kết quả chạy chương trình Lab 11](screenshots/demo_output.png)

### 6. Báo cáo thiết kế, Phân tích kỹ thuật & Kết quả kiểm thử
#### 6.1. Thiết kế tài nguyên RESTful, HATEOAS & Xác thực JWT
- **Tài nguyên & HTTP Semantics:** `/api/v1/auth/login`, `/api/v1/auth/me`, `/api/v1/orders`, `/api/v1/orders/{id}` và các hành động chuyển trạng thái `/pay`, `/cancel`, `/ship`. Áp dụng `RLock` cho kho lưu trữ bộ nhớ, trả `Location` header khi `201 Created`, `400 Bad Request` cho dữ liệu/chuyển trạng thái không hợp lệ và `409 Conflict` khi cố xóa hoặc sửa đơn đã `PAID`/`SHIPPED`.
- **HATEOAS `_links`:** Tự động nhúng danh sách thao tác hợp lệ theo trạng thái hiện tại (`CREATED -> pay, cancel, update, delete`; `PAID -> ship, cancel`; `CANCELLED -> delete`).
- **OpenAPI 3.0.3 chuẩn thực (`openapi.yaml`):** Hàm `custom_openapi()` chuẩn hóa các trường `nullable: true` và `exclusiveMinimum: true` tương thích hoàn toàn đặc tả OpenAPI `3.0.3` cùng cấu hình `BearerAuth`.

#### 6.2. Bảng kiểm chứng HTTP Trace (`test_demo.py` qua `FastAPI TestClient`)
| Endpoint & Method | Trường hợp kiểm tra | Mã phản hồi |
| :--- | :--- | :---: |
| `GET /api/v1/orders/102` | Thiếu Bearer JWT Token | `401 Unauthorized` |
| `POST /api/v1/auth/login` | Đăng nhập hợp lệ cấp JWT Token | `200 OK` |
| `GET /api/v1/orders/102` | Lấy đơn `CREATED` + `_links` (`pay`, `cancel`...) | `200 OK` |
| `POST /api/v1/orders/102/pay` | Thanh toán chuyển sang `PAID` | `200 OK` |
| `DELETE /api/v1/orders/102` | Chặn xóa đơn hàng đã thanh toán | `409 Conflict` |
| `POST/PUT/DELETE` & `404/400` | Tạo đơn (`201`), sửa (`200`), xóa (`200`), không thấy (`404`), chuyển sai (`400`) | `PASS 100%` |

- Log đầy đủ của lần chạy kiểm thử gần nhất: [`output/run_output.txt`](output/run_output.txt)
- Báo cáo chi tiết định dạng Word đính kèm: [`docs/Bao_Cao_Lab11_Web_Services_RESTful_API.docx`](docs/Bao_Cao_Lab11_Web_Services_RESTful_API.docx)
