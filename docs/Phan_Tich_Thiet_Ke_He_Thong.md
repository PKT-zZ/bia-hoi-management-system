# BÁO CÁO BÀI TẬP LỚN PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG HƯỚNG ĐỐI TƯỢNG (OOAD)
## ĐỀ TÀI: XÂY DỰNG HỆ THỐNG QUẢN LÝ VÀ PHỤC VỤ QUÁN BIA HƠI (BIA HƠI PHỐ CỔ — LẠC VIÊN)

Hồ sơ khảo sát và mô hình bổ sung cho [báo cáo MI3120](../Bao_Cao_MI3120.pdf).

---

## LỜI MỞ ĐẦU

Trong lĩnh vực dịch vụ ăn uống (F&B) nói chung và mô hình **quán bia hơi truyền thống / hiện đại** nói riêng, đặc thù vận hành vào giờ cao điểm diễn ra với cường độ rất lớn: khách gọi món nhiều lượt nối tiếp (thêm bia, thêm đá, thêm món nhậu), tách hai trạm chế biến song song (**Quầy rót bia hơi / Đồ uống** và **Bếp nhậu / Nướng**), xử lý báo hết nguyên liệu tức thời, hủy hoặc đổi món theo tiến độ chế biến, nhiều yêu cầu chăm sóc bàn phát sinh đồng thời và áp lực đối soát hóa đơn, chốt két cuối ca.

Nếu tiếp tục ghi chép bằng giấy than, bảng trắng hoặc trao đổi miệng qua bộ đàm, quán rất dễ gặp tình trạng thất thoát bom bia hơi (tính theo lít/ca), bỏ sót lượt gọi món, bưng nhầm bàn, chậm thu tiền khi khách đông và khó kiểm soát quyền hạn giữa chủ quán, quản lý, thu ngân và nhân viên phục vụ.

Xuất phát từ bài toán nghiệp vụ chuẩn hóa **BT01 (Mô hình hóa nghiệp vụ Quản lý Quán Bia Hơi)** với **17 nghiệp vụ cốt lõi (NV01–NV17)**, nhóm/tác giả thực hiện đề tài **"Phân tích, Thiết kế Hệ thống Hướng Đối Tượng và Xây dựng Ứng dụng Web Phân Quyền Đầy Đủ cho Quản lý Quán Bia Hơi"**. Hồ sơ trình bày các bước phân tích và thiết kế hướng đối tượng cùng bản minh họa Web (FastAPI + SQLAlchemy + SQLite + Vanilla HTML/CSS/JS SPA) với 6 vai trò phân quyền RBAC độc lập.

---

## CHƯƠNG 1. TỔNG QUAN BÀI TOÁN VÀ PHƯƠNG PHÁP LUẬN

### 1.1. Bối cảnh và mục tiêu đề tài
- **Tên hệ thống:** Hệ thống Quản lý & Phục vụ Quán Bia Hơi — **Bia Hơi Phố Cổ (Lạc Viên)**.
- **Mục tiêu nghiệp vụ:** Số hóa khép kín toàn bộ **17 nghiệp vụ BT01 (NV01–NV17)** từ lúc mở ca, tiếp nhận đặt bàn/xếp chỗ, gọi món tại bàn hoặc khách mô phỏng chọn bàn để tự gọi món, điều phối chế biến hai trạm KDS (Quầy bia & Bếp), kiểm soát tồn kho bom bia theo lít, xử lý hết món/hủy món theo phân quyền, chăm sóc bàn, xử lý sự cố, thanh toán Tiền mặt/VietQR, xuất biên lai PDF khổ A5, giải phóng/dọn bàn cho đến chốt két bàn giao ca.
- **Mục tiêu bảo mật & phân quyền (RBAC):** Phân tách chặt chẽ 6 nhóm người dùng độc lập: **Chủ quán (`OWNER`)**, **Quản lý (`MANAGER`)**, **Nhân viên phục vụ (`WAITER`)**, **Nhân viên bếp / quầy bia (`KITCHEN_BAR`)**, **Thu ngân (`CASHIER`)** và **Khách hàng (`CUSTOMER`)**.

### 1.2. Phương pháp tiếp cận OOAD theo 6 bước
Hồ sơ tổ chức công việc phân tích và thiết kế hướng đối tượng thành sáu bước.
1. **Bước 1 — Khảo sát & Mô hình hóa nghiệp vụ:** Phân tích tình huống phục vụ quán bia hơi và mô hình hóa hoạt động NV01–NV17.
2. **Bước 2 — Mô hình hóa Ca sử dụng (Use Case Modeling):** Xây dựng biểu đồ Use Case tổng quát và 6 biểu đồ Use Case phân hệ chi tiết kèm bảng đặc tả kịch bản chuẩn và ngoại lệ.
3. **Bước 3 — Phân tích Tương tác (Sequence Diagrams - BCE):** Thiết kế 9 biểu đồ tuần tự theo kiến trúc **Boundary – Control – Entity (BCE)** cho các ca sử dụng trọng tâm.
4. **Bước 4 — Mô hình hóa Cấu trúc & Trạng thái:** Thiết kế sơ đồ lớp cho các phân hệ và sơ đồ trạng thái của bàn, đơn, món và hóa đơn.
5. **Bước 5 — Thiết kế Kiến trúc, Cơ sở dữ liệu & Giao diện:** Thiết kế lược đồ SQLite 20 bảng quan hệ, API RESTful chuẩn RBAC và giao diện Web SPA đáp ứng đa thiết bị (Desktop POS, Tablet KDS, Mobile QR Khách hàng).
6. **Bước 6 — Cài đặt, Kiểm thử tích hợp & Kiểm chứng giao diện:** Xây dựng mã nguồn hoàn chỉnh, chạy bộ kiểm thử tự động API/RBAC/luồng 17 nghiệp vụ và kiểm thử giao diện trực quan bằng trình duyệt headless.

---

## CHƯƠNG 2. KHẢO SÁT HIỆN TRẠNG VÀ XÁC ĐỊNH YÊU CẦU

### 2.1. Quy trình vận hành trong tình huống BT01
Hồ sơ dùng tình huống quán bia hơi để phân tích quy trình phục vụ. Bản minh họa tổ chức bàn theo ba khu vực và xử lý khách vãng lai, khách đặt trước và khách tự gọi thêm tại bàn. Các tên khu vực và dữ liệu trong ứng dụng là dữ liệu mẫu.

Toàn bộ hoạt động trong ngày xoay quanh **17 nghiệp vụ chuẩn (NV01–NV17)** thuộc 4 giai đoạn:
- **Giai đoạn 1 — Chuẩn bị & Tiếp đón (NV01–NV03):** Mở ca, phân bàn, xếp chỗ hoặc nhận bàn đặt trước, tư vấn thực đơn.
- **Giai đoạn 2 — Gọi món, Chế biến & Phục vụ tại bàn (NV04–NV12):** Tách lượt gọi món xuống 2 trạm (`BAR` & `KITCHEN`), xử lý hết món, bưng món lên bàn, chăm sóc bàn (`Thêm đá`, `Thêm cốc`, `Khăn giấy`, `Thu dọn`), gọi thêm lượt, hủy/đổi món theo trạng thái, xử lý sự cố/bồi hoàn và điều phối ưu tiên nhiều bàn cùng lúc.
- **Giai đoạn 3 — Thanh toán & Kết thúc bàn (NV13–NV16):** Kiểm tra đủ món trước khi chốt hóa đơn, áp mã khuyến mãi/bồi hoàn, ghi nhận tiền mặt hoặc khoản VietQR mô phỏng, xuất PDF hóa đơn, kết thúc phục vụ và xác nhận dọn sạch bàn.
- **Giai đoạn 4 — Kết ca (NV17):** Đối soát tiền mặt thực tế với két lý thuyết bằng tiền đầu ca cộng doanh thu tiền mặt trong ca, ghi nhận bàn đang mở/hóa đơn treo và lập biên bản bàn giao ca sau.

### 2.2. Nhược điểm hệ thống quản lý thủ công (`mindmap_nhuoc_diem.png`)
![Biểu đồ tư duy phân tích nhược điểm hệ thống cũ](../diagrams/mindmap_nhuoc_diem.png)

Mô hình ghi phiếu giấy và trao đổi thủ công trong tình huống BT01 cho thấy năm nhóm rủi ro nghiệp vụ.
1. **Sai sót gọi món & thất thoát đồ uống:** Ghi tay dễ nhầm bàn, quên trừ tồn kho bom bia (lít) và nguyên liệu chế biến, không tự động đồng bộ trạng thái hết món khi hết hàng giữa ca.
2. **Ùn tắc tại Bếp & Quầy bia:** Thiếu cơ chế tách trạm BAR/KITCHEN và đo thời gian chờ, món sẵn sàng không báo kịp cho phục vụ dẫn đến bia hết lạnh hoặc đồ nhậu nguội.
3. **Xung đột hủy món & gian lận:** Phục vụ tự ý gạch món đã nấu xong hoặc thu ngân tự ý sửa hóa đơn mà không có dấu vết kiểm toán (Audit Log) hay phê duyệt của Quản lý.
4. **Chậm thanh toán giờ cao điểm:** Cộng bill bằng tay dễ sai số, thiếu dữ liệu đối chiếu khoản chuyển và không trừ tự động các khoản giảm giá/bồi hoàn sự cố.
5. **Thiếu minh bạch phân quyền:** Không tách biệt số liệu giá vốn/lợi nhuận (chỉ dành cho Chủ quán) khỏi màn hình vận hành hàng ngày của Quản lý hoặc Thu ngân.

### 2.3. Yêu cầu chức năng (Functional Requirements)
1. **Quản lý Tài khoản & Ma trận RBAC 6 vai trò:** Đăng nhập JWT, tự đăng ký khách hàng, Chủ quán tạo/khóa/mở khóa/reset mật khẩu (ép đổi mật khẩu lần đầu), phân quyền API & UI theo đúng 6 vai trò.
2. **Quản lý Khu vực, Sơ đồ Bàn & Đặt bàn trước:** Theo dõi 5 trạng thái bàn (`AVAILABLE`, `RESERVED`, `OCCUPIED`, `PAYING`, `CLEANING`), đặt bàn trực tuyến, hủy đặt, check-in mở bàn, gán phục vụ phụ trách khu vực.
3. **Quản lý Thực đơn, Công thức & Kho Bom Bia Hơi:** Phân danh mục & trạm (`BAR`/`KITCHEN`), tự động trừ tồn kho theo công thức khi gọi món, hoàn kho khi hủy/thay thế, cảnh báo tồn kho thấp và tự động khóa món hết (`is_available = False`).
4. **Điều phối Order, KDS 2 Trạm & Ưu tiên Đa bàn (NV04–NV12):** Hỗ trợ nhiều lượt order, KDS theo dõi thời gian chờ, báo hết món & đổi món thay thế, kiểm soát hủy món theo trạng thái (`ORDERED` tự hủy; `PREPARING/READY/SERVED` cần `OWNER`/`MANAGER`), chăm sóc bàn (`TableCall`), sự cố (`IssueReport`) và chấm điểm ưu tiên `priority_score`.
5. **Thanh toán VietQR / Tiền mặt & Biên lai PDF (NV13–NV15):** Chặn chốt bill nếu còn món dở dang, tự cộng bồi hoàn sự cố & áp mã khuyến mãi, hiển thị VietQR mô phỏng, tính tiền thừa tiền mặt, xuất biên lai PDF khổ A5 hỗ trợ tiếng Việt có dấu.
6. **Quản lý Ca trực, Bàn giao ca & Báo cáo Tài chính (NV01, NV17):** Nhận ca, xem trước đối soát két cuối ca, lưu biên bản bàn giao, báo cáo doanh thu/top món/lợi nhuận gộp (ẩn giá vốn/lợi nhuận đối với Quản lý).

### 2.4. Yêu cầu phi chức năng (Non-Functional Requirements)
- **Bảo mật:** Mật khẩu băm PBKDF2-SHA256 kèm salt ngẫu nhiên; phiên đăng nhập ký HMAC-SHA256 JWT; kiểm tra vai trò tại các API nghiệp vụ và quyền sở hữu cho đơn, phiếu đặt và hóa đơn của khách.
- **Toàn vẹn dữ liệu:** Kích hoạt SQLite `PRAGMA foreign_keys=ON` và `WAL mode`; mọi thao tác nhạy cảm (hủy món, thanh toán, đổi vai trò, điều chỉnh kho) đều ghi bảng `audit_logs`.
- **Hiệu năng & Trải nghiệm:** Giao diện SPA tự làm mới theo chu kỳ khoảng 25 giây khi không nhập liệu hoặc thao tác trong hộp thoại. Giao diện dùng được trên màn hình POS và thiết bị di động.

---

## CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG HƯỚNG ĐỐI TƯỢNG

### 3.1. Mô hình hóa Ca sử dụng (Use Case Diagrams)

#### 3.1.1. Biểu đồ Use Case Tổng quát (`uc_01_tong_quat.png`)
![Biểu đồ Use Case Tổng quát Hệ thống](../diagrams/uc_01_tong_quat.png)

Hệ thống bao gồm **6 tác nhân chính**:
- **Chủ quán (`OWNER`):** Quản trị nhân sự/RBAC, xem báo cáo tài chính/lợi nhuận, nhập xuất kho bom bia & nguyên liệu, xem nhật ký kiểm toán.
- **Quản lý (`MANAGER`):** Phân ca trực, phân công bàn cho phục vụ, quản lý thực đơn/khuyến mãi, phê duyệt hủy món sau chế biến và duyệt bồi hoàn sự cố.
- **Nhân viên phục vụ (`WAITER`):** Nhận ca, nhận bàn/xếp chỗ, gọi món giúp khách, bưng món (`READY` → `SERVED`), xử lý yêu cầu chăm sóc bàn, đóng bàn và dọn bàn.
- **Nhân viên bếp / quầy bia (`KITCHEN_BAR`):** Nhận ticket KDS theo trạm (`BAR`/`KITCHEN`), cập nhật `PREPARING`/`READY`, báo hết món và bật/tắt trạng thái còn món.
- **Thu ngân (`CASHIER`):** Kiểm tra bàn chờ thanh toán, áp dụng voucher, ghi nhận tiền mặt, VietQR hoặc thẻ, in hóa đơn PDF và bàn giao két cuối ca.
- **Khách hàng (`CUSTOMER`):** Xem thực đơn, đặt bàn trước, quét/chọn bàn tự gọi món nhiều lượt, theo dõi tiến độ món, gửi yêu cầu hỗ trợ/khiếu nại và tải biên lai PDF của chính mình.

#### 3.1.2. Các biểu đồ Use Case phân hệ chi tiết
- **Phân hệ A — Tài khoản & Phân quyền RBAC (`uc_02_tai_khoan.png`)**
- **Phân hệ B — Bàn, Đặt bàn & Ca làm việc (`uc_03_ban_ca.png`)**
- **Phân hệ C — Gọi món, Chăm sóc bàn & Sự cố (`uc_04_goi_mon.png`)**
- **Phân hệ D — Điều phối Bếp/Quầy bia & Kho (`uc_05_bep_quay.png`)**
- **Phân hệ E — Thanh toán, Khuyến mãi & PDF (`uc_06_thanh_toan.png`)**
- **Phân hệ F — Báo cáo & Thống kê (`uc_07_bao_cao.png`)**

![Use Case Tài khoản và Phân quyền](../diagrams/uc_02_tai_khoan.png)
![Use Case Bàn và Ca làm việc](../diagrams/uc_03_ban_ca.png)
![Use Case Gọi món POS](../diagrams/uc_04_goi_mon.png)
![Use Case Bếp Quầy và Kho](../diagrams/uc_05_bep_quay.png)
![Use Case Thanh toán và Xuất PDF](../diagrams/uc_06_thanh_toan.png)
![Use Case Báo cáo Thống kê](../diagrams/uc_07_bao_cao.png)

### 3.2. Đặc tả chi tiết các Ca sử dụng trọng tâm

#### 3.2.1. UC01 — Đăng nhập, Phân quyền RBAC & Đổi mật khẩu lần đầu
- **Tác nhân:** Tất cả 6 vai trò.
- **Tiền điều kiện:** Người dùng có tài khoản `is_active = True` hoặc tự đăng ký mới làm `CUSTOMER`.
- **Luồng sự kiện chính:**
  1. Người dùng nhập `username`, `password` hoặc chọn nút demo role.
  2. Hệ thống xác thực PBKDF2-SHA256 hash, kiểm tra `is_active`, sinh JWT HS256 chứa `sub`, `username`, `role`.
  3. Frontend đọc `role` và nạp đúng workspace được phép (`ROLE_ALLOWED_VIEWS`). Nếu `must_change_password = True`, hệ thống mở bắt buộc hộp thoại đổi mật khẩu.
- **Ngoại lệ:** Sai mật khẩu → HTTP `401`; Tài khoản bị Chủ quán khóa → HTTP `403`.

#### 3.2.2. UC04 — Gọi món đa lượt, Tách trạm KDS & Trừ kho tự động (NV04, NV09)
- **Tác nhân:** Nhân viên phục vụ, Khách hàng (tại bàn của mình), Quản lý/Chủ quán.
- **Tiền điều kiện:** Bàn đang `OCCUPIED`/`PAYING`, Order ở trạng thái `OPEN` hoặc `BILL_REQUESTED`.
- **Luồng sự kiện chính:**
  1. Người dùng chọn món trên thực đơn, nhập số lượng và ghi chú.
  2. Dịch vụ kiểm tra món có thể gọi. Nếu đơn đang `BILL_REQUESTED`, hệ thống mở lại thành `OPEN`, đặt bàn về `OCCUPIED` và chuyển hóa đơn chờ thu sang `STALE`.
  3. Gán lượt 1 cho lần gọi đầu rồi tăng số lượt ở lần gửi tiếp theo. Dòng món mới ở trạng thái `ORDERED`, giữ nguyên giá và trạm tại lúc gọi.
  4. `InventoryService` trừ `Ingredient.stock_qty` theo bảng công thức `RecipeItem`, ghi `StockTransaction` và phát cảnh báo kho thấp nếu dưới `min_threshold`.
  5. Đẩy `Notification` sang vai trò `KITCHEN_BAR`.

#### 3.2.3. UC06 — Báo hết món & Đổi món thay thế (NV06)
- **Tác nhân:** Nhân viên Bếp/Quầy bia, Nhân viên phục vụ, Khách hàng.
- **Luồng sự kiện chính:**
  1. Nhân viên Bếp/Quầy bấm **Báo hết (NV06)** trên ticket đang `ORDERED` hoặc `PREPARING`.
  2. Hệ thống chuyển dòng sang `UNAVAILABLE` và hoàn lượng nguyên liệu đã giữ. Bếp/Quầy có thể chọn tạm ngừng bán món. Hệ thống báo khẩn cho vai trò `WAITER` và báo cho khách nếu đơn gắn tài khoản.
  3. Phục vụ hoặc Khách hàng chọn món thay thế khả dụng (`POST /api/order-items/{id}/substitute`): hủy dòng cũ, trừ kho món mới và tạo dòng `ORDERED` mới đẩy xuống KDS.

#### 3.2.4. UC10 — Hủy món theo quy tắc trạng thái & Phê duyệt (NV10)
- **Quy tắc nghiệp vụ:**
  - Nếu `OrderItem.status == "ORDERED"`: `CUSTOMER`, `WAITER`, `MANAGER`, `OWNER` đều được hủy trực tiếp và hệ thống tự động hoàn kho nguyên liệu.
  - Nếu `OrderItem.status` thuộc `{"PREPARING", "READY", "SERVED"}`: hệ thống **từ chối (HTTP 403)** nếu là `WAITER` hoặc `CUSTOMER`; bắt buộc phải có tài khoản `MANAGER` hoặc `OWNER` phê duyệt hủy và ghi nhận vào `AuditLog`.

#### 3.2.5. UC13 & UC14 — Chốt hóa đơn, Thanh toán VietQR/Tiền mặt & Xuất PDF (NV13, NV14)
- **Luồng sự kiện chính:**
  1. Khách hàng hoặc Phục vụ/Thu ngân bấm **Yêu cầu thanh toán (`request-bill`)**. Hệ thống yêu cầu ít nhất một dòng `SERVED` và chỉ chấp nhận các dòng `SERVED` hoặc `CANCELLED`. Tổng tiền lấy các món đã giao, tự động khấu trừ khoản `IssueReport.discount_compensation` đã `RESOLVED`.
  2. Thu ngân kiểm tra hóa đơn `PENDING`, có thể áp thêm mã khuyến mãi (`apply-promo`), chọn phương thức `VIETQR`, `CASH` hoặc `CARD`.
  3. Với `CASH`, hệ thống kiểm tra `cash_given >= total_amount` và tính `change_amount`. Với `VIETQR`, giao diện dựng hình xem trước mô phỏng từ thông tin chuyển khoản và mã hóa đơn. Thanh toán thẻ cũng được ghi nhận mô phỏng.
  4. Khi xác nhận, hệ thống đối chiếu `expected_total`, lần chốt và số tiền của đơn. Thu thành công cập nhật hóa đơn và đơn sang `PAID`, rồi thông báo cho phục vụ kết thúc phiên ở NV15. Người có quyền có thể tải PDF của hóa đơn `PENDING` còn hiệu lực hoặc hóa đơn `PAID`.

---

### 3.3. Biểu đồ Tuần tự (Sequence Diagrams — Boundary, Control, Entity)
Toàn bộ 9 luồng tương tác trọng tâm đều được mô hình hóa theo chuẩn **BCE (Boundary – Control – Entity)**:
1. `seq_01_dang_nhap_phan_quyen.png`: Đăng nhập JWT, RBAC & Kiểm tra đổi mật khẩu lần đầu.
2. `seq_02_dat_ban_don_khach.png`: Đặt bàn trước & Đón khách bố trí bàn (NV02).
3. `seq_03_goi_mon_gui_bep.png`: Gọi món đa lượt (NV04/NV09), Tách trạm Bếp/Quầy (NV05) & Trừ kho bom bia.
4. `seq_04_xu_ly_het_mon.png`: Báo hết món & Đề xuất thay thế (NV06).
5. `seq_05_phuc_vu_cham_soc.png`: Phục vụ món sẵn sàng (NV07) & Chăm sóc bàn (NV08).
6. `seq_06_huy_mon_su_co.png`: Kiểm soát hủy món theo trạng thái (NV10) & Duyệt Quản lý / Sự cố (NV11).
7. `seq_07_thanh_toan_qr_pdf.png`: Chốt bill (NV13), Thu tiền VietQR/Tiền mặt & Xuất PDF (NV14).
8. `seq_08_ban_giao_ca.png`: Nhận ca (NV01) & Bàn giao kết thúc ca (NV17).
9. `seq_09_quan_ly_kho_bao_cao.png`: Nhập kho bom bia & Xem Dashboard Doanh thu Chủ quán.

![Sequence Đăng nhập Phân quyền](../diagrams/seq_01_dang_nhap_phan_quyen.png)
![Sequence Đặt bàn và Đón khách](../diagrams/seq_02_dat_ban_don_khach.png)
![Sequence Gọi món và Trừ kho](../diagrams/seq_03_goi_mon_gui_bep.png)
![Sequence Báo hết món](../diagrams/seq_04_xu_ly_het_mon.png)
![Sequence Phục vụ và Chăm sóc bàn](../diagrams/seq_05_phuc_vu_cham_soc.png)
![Sequence Hủy món và Sự cố](../diagrams/seq_06_huy_mon_su_co.png)
![Sequence Thanh toán VietQR và PDF](../diagrams/seq_07_thanh_toan_qr_pdf.png)
![Sequence Bàn giao ca](../diagrams/seq_08_ban_giao_ca.png)
![Sequence Quản lý Kho và Báo cáo](../diagrams/seq_09_quan_ly_kho_bao_cao.png)

---

### 3.4. Biểu đồ Lớp & Biểu đồ Trạng thái (`class_diagram.png`, `state_ban_order.png`)
![Biểu đồ Lớp Hệ thống Quản lý Quán Bia Hơi](../diagrams/class_diagram.png)
![Biểu đồ Trạng thái Bàn và Món ăn](../diagrams/state_ban_order.png)

Hệ thống cài đặt **20 thực thể ORM** trong `webapp/app/models/`:
- `User`, `AuditLog` (`user.py`)
- `Zone`, `DiningTable`, `Reservation`, `Shift`, `ShiftHandover` (`table_zone.py`)
- `Category`, `MenuItem`, `Ingredient`, `RecipeItem`, `StockTransaction`, `Promotion` (`menu_inventory.py`)
- `Order`, `OrderItem`, `TableCall`, `IssueReport`, `Invoice`, `Payment`, `Notification` (`order_billing.py`)

Các mô-đun dịch vụ `order_service`, `inventory_service`, `billing_service`, `shift_service` và `audit_service` điều phối thay đổi dữ liệu. Sơ đồ lớp lõi tập trung vào đơn món và thanh toán. [Sơ đồ lớp thực đơn và nguyên liệu](../diagrams/class_kho.png) thể hiện `RecipeItem` và biến động kho. [Sơ đồ lớp bàn, ca và vận hành](../diagrams/class_ban_ca.png) tách `Reservation`, `ShiftHandover`, `Notification` và `AuditLog` thành các thực thể riêng. Sơ đồ lớp mô tả trách nhiệm và quan hệ trong thiết kế. ERD vật lý trong hồ sơ bổ sung ghi cột và khóa ngoại.

Bàn có tối đa một đơn hoạt động. Một đơn có thể chưa có hóa đơn. SQLite dùng FK và `UNIQUE(invoices.order_id)` để xác định tối đa một hóa đơn mỗi đơn. Dịch vụ kiểm tra một phiên hoạt động mỗi bàn, một lần xác nhận mỗi hóa đơn và khóa chỉnh sửa sau khi thu. `RecipeItem` giữ một định lượng cho mỗi cặp món–nguyên liệu trong lược đồ khởi tạo mới.

Bốn vòng đời được thể hiện qua [bàn và đơn](../diagrams/state_ban_order.png), [dòng món](../diagrams/state_dong_mon.png) và [hóa đơn](../diagrams/state_hoa_don.png). Khi sửa dữ liệu làm đổi lần chốt, đơn mở lại và hóa đơn chuyển `STALE`. Thu ngân chỉ xác nhận được sau khi chốt lại. Kho hoàn một lần nếu dòng còn `ORDERED` hoặc khi báo hết để giải phóng phần đã giữ. Hủy ngoại lệ sau khi đã bắt đầu chế biến giữ nguyên lượng đã xuất.

### 3.5. Biểu đồ Hoạt động Chi tiết (18 Swimlane Activity Diagrams: NV01–NV17 & Đặt bàn QR)
Hồ sơ gồm 17 biểu đồ hoạt động NV01–NV17 và luồng **đặt bàn trước và mô phỏng phiên tự phục vụ**.

- **Giai đoạn chuẩn bị & đón khách:** `act_nv01.png` (Mở ca), `act_nv02.png` (Nhận bàn), `act_nv03.png` (Xem thực đơn), `act_dat_ban_qr.png` (Đặt bàn & QR tự gọi món).
- **Giai đoạn gọi món & KDS:** `act_nv04.png` (Gọi món ban đầu), `act_nv05.png` (**Chế biến Bếp/Quầy**), `act_nv06.png` (Xử lý hết món), `act_nv07.png` (**Phục vụ lên bàn**).
- **Giai đoạn chăm sóc & điều phối:** `act_nv08.png` (Chăm sóc bàn), `act_nv09.png` (Gọi thêm lượt), `act_nv10.png` (Hủy/đổi món), `act_nv11.png` (Xử lý sự cố), `act_nv12.png` (Điều phối nhiều bàn).
- **Giai đoạn thanh toán & kết ca:** `act_nv13.png` (**Yêu cầu & kiểm tra thanh toán**), `act_nv14.png` (**Thu tiền & xuất hóa đơn**), `act_nv15.png` (Kết thúc bàn), `act_nv16.png` (Dọn sạch bàn), `act_nv17.png` (Bàn giao cuối ca).

Thư mục diagrams/ lưu đủ các biểu đồ hoạt động. Báo cáo PDF trình bày các hình tiêu biểu ở NV04, NV10, NV13 và NV14.

---

## CHƯƠNG 4. THIẾT KẾ KIẾN TRÚC, CƠ SỞ DỮ LIỆU VÀ GIAO DIỆN WEB RBAC

### 4.1. Kiến trúc hệ thống & Cấu trúc thư mục
Ứng dụng Web được thiết kế theo kiến trúc phân lớp rõ ràng trong thư mục `webapp/`:
- `app/core/`: `config.py`, `database.py` (SQLite WAL + `PRAGMA foreign_keys=ON`), `security.py` (PBKDF2, JWT, `ROLE_LABELS`, `ROLE_PERMISSIONS`, `require_roles`).
- `app/models/`: Định nghĩa 20 thực thể ORM dữ liệu chính và các ràng buộc quan hệ.
- `app/schemas/`: Pydantic schemas kiểm tra kiểu dữ liệu đầu vào (`auth.py`, `pos.py`).
- `app/services/`: Mô-đun xử lý đơn, kho, thanh toán, đối soát ca và kiểm toán. Một số quy tắc điều phối còn nằm trong router.
- `app/routers/`: 7 module REST API chuẩn hóa theo phân hệ (`auth.py`, `admin_users.py`, `tables_shifts.py`, `menu_inventory.py`, `orders.py`, `billing.py`, `reports.py`).
- `app/static/`: Giao diện SPA mô-đun hóa (`css/tokens.css`, `css/app.css`, `js/api.js`, `js/utils.js`, `js/state.js`, `js/components/posShared.js` và 7 view riêng biệt cho Đăng nhập + 6 vai trò).

### 4.2. Ma trận Phân quyền RBAC 6 Vai trò

| Vai trò (`role`) | Tên hiển thị | Màn hình mặc định | Quyền nghiệp vụ chính & Giới hạn bảo mật |
| :--- | :--- | :--- | :--- |
| **`OWNER`** | Chủ quán | `ownerView` | Xem doanh thu, giá vốn và lợi nhuận gộp ước tính. Quản lý tài khoản, nhập xuất kho, tra nhật ký và truy cập các màn hình vận hành được cấp quyền. |
| **`MANAGER`** | Quản lý | `managerView` | Phân ca (NV01), gán bàn cho phục vụ, thêm/sửa thực đơn & voucher, duyệt hủy món `PREPARING+` (NV10), duyệt bồi hoàn sự cố (NV11). Quyền cấu hình đơn giá vốn theo món thuộc quản lý thực đơn. Báo cáo giá vốn và lợi nhuận gộp tổng hợp cùng quyền quản trị tài khoản thuộc Chủ quán. |
| **`WAITER`** | Phục vụ | `waiterView` | Nhận ca (NV01), mở/đóng/dọn bàn (NV02/15/16), POS gọi món (NV04/09), bảng ưu tiên (NV12), trả món READY (NV07), xử lý chăm sóc bàn (NV08). **Bị chặn 403 nếu hủy món đang nấu hoặc duyệt giảm tiền.** |
| **`KITCHEN_BAR`** | Bếp / Quầy bia | `kitchenBarView` | KDS 2 trạm BAR/KITCHEN, cập nhật `PREPARING`/`READY` (NV05), báo hết món & tắt mở khả dụng thực đơn (NV06). **Bị chặn 403 khi xem hóa đơn hoặc sửa giá món.** |
| **`CASHIER`** | Thu ngân | `cashierView` | Chốt bill (NV13), áp voucher, thu Tiền mặt (tính tiền thừa) / VietQR / Thẻ (NV14), tải PDF, chốt két bàn giao ca (NV17). **Không xem báo cáo lợi nhuận Chủ quán hay KDS.** |
| **`CUSTOMER`** | Khách hàng | `customerView` | Xem thực đơn, đặt/hủy bàn trước, chọn bàn ngồi/tự gọi món nhiều lượt (NV04/09), theo dõi tiến độ món, gọi hỗ trợ (NV08), báo sự cố (NV11), yêu cầu bill & tải PDF hóa đơn của riêng mình. |

### 4.3. Giao diện người dùng thực tế (UI Screenshots)
Các màn hình thực tế được kiểm chứng trực tiếp bằng trình duyệt Edge trên ứng dụng đang chạy:
- `diagrams/ui_login.png`: Màn hình Đăng nhập & Đăng ký Khách hàng kèm 6 nút đăng nhập demo vai trò.
- `diagrams/ui_owner.png`: Bảng điều khiển Chủ quán (Doanh thu, Giá vốn, Lợi nhuận, Kho & RBAC).
- `diagrams/ui_waiter.png`: Màn hình Phục vụ (Sơ đồ bàn theo khu vực, Hàng chờ trả món NV07 & Xếp hạng ưu tiên NV12).
- `diagrams/ui_kds.png`: Màn hình KDS hai trạm song song Quầy Bia Hơi (BAR) và Bếp Nhậu (KITCHEN).
- `diagrams/ui_cashier.png`: Màn hình Thu ngân xử lý hóa đơn chờ thu, VietQR mô phỏng và xuất PDF.
- `diagrams/ui_customer.png`: Cổng khách hàng minh họa tự phục vụ theo phiên bàn.

---

## CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 5.1. Kết quả đạt được
1. Hồ sơ mô hình hóa các nghiệp vụ NV01–NV17 của tình huống BT01 và trình bày các biểu đồ UML dùng để đối chiếu thiết kế với bản chạy.
2. Ứng dụng dùng FastAPI, SQLAlchemy, SQLite và JavaScript cho sáu vai trò. VietQR và cổng gọi món theo bàn được mô phỏng, còn màn hình cập nhật qua polling HTTP.
3. Chín bài kiểm thử HTTP chạy đạt trên SQLite tạm, gồm phân quyền, quy trình liên vai trò, kiểm tra hóa đơn, đối soát hai ca, phạm vi phiên dùng chung bàn và nhất quán kho.

### 5.2. Hướng phát triển tiếp theo
- Tích hợp **WebSocket / Server-Sent Events (SSE)** thay thế polling định kỳ để KDS và POS cập nhật theo sự kiện thay cho chu kỳ lấy dữ liệu.
- Kết nối **Webhook biến động số dư VietQR (Casso / SePay)** để hóa đơn tự động chuyển `PAID` ngay khi khách chuyển khoản xong mà không cần Thu ngân bấm tay.
- Hỗ trợ **in nhiệt ESC/POS 80mm** trực tiếp cho phiếu Bếp/Quầy và tem dán cốc mang về.

---

## TÀI LIỆU THAM KHẢO
1. Tài liệu đặc tả nghiệp vụ **BT01 — Mô hình hóa nghiệp vụ Quản lý Quán Bia Hơi** (`NV01–NV17`).
2. Giáo trình *Phân tích và Thiết kế Hệ thống Hướng Đối Tượng với UML* (OOAD — Boundary, Control, Entity).
3. Tài liệu tham khảo cấu trúc đồ án mẫu *Dormitory Management System (OOAD)*.
4. Tài liệu chính thức FastAPI, SQLAlchemy 2.0, ReportLab PDF Toolkit và đặc tả UML 2.5.1 của OMG.

---

## PHỤ LỤC: THÔNG TIN CHẠY DEMO HỆ THỐNG

- **Lệnh khởi động Web Server:** `python webapp/run.py` → mở trình duyệt tại `http://127.0.0.1:8000`
- **Tài khoản mẫu (Mật khẩu chung: `123456`):**
  - Chủ quán (`OWNER`): `chuquan`
  - Quản lý (`MANAGER`): `quanly`
  - Phục vụ (`WAITER`): `phucvu1`, `phucvu2`
  - Bếp / Quầy bia (`KITCHEN_BAR`): `bepquay`
  - Thu ngân (`CASHIER`): `thungan`
  - Khách hàng (`CUSTOMER`): `khachhang`, `khachvip`
- **Lệnh kiểm thử tự động toàn bộ hệ thống:** `python webapp/tests/test_system.py`
