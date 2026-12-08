# Đặc tả 17 Nghiệp vụ BT01 — Hệ thống Quản lý Quán Bia Hơi

Tài liệu đặc tả 17 nghiệp vụ NV01–NV17 trong hồ sơ tình huống BT01 của nhóm và đối chiếu với mô hình, API và giao diện. Mục 2 làm rõ bốn luồng chế biến, bưng món, lập hóa đơn và xác nhận thu.

## 1. Bảng ánh xạ tổng hợp NV01–NV17

| Mã NV | Tên nghiệp vụ (BT01) | Tác nhân tham gia | Biểu đồ Activity | API / Thành phần Web App |
| :--- | :--- | :--- | :--- | :--- |
| **NV01** | Mở ca & Chuẩn bị phục vụ | Quản lý, Phục vụ, Thu ngân | `diagrams/act_nv01.png` | `POST /api/shifts`, `POST /api/shifts/{id}/check-in`, `PATCH /api/tables/{id}/assign` |
| **NV02** | Tiếp nhận khách & Xếp bàn | Khách hàng, Phục vụ | `diagrams/act_nv02.png` | `POST /api/reservations`, `POST /api/tables/{id}/seat` (`AVAILABLE/RESERVED` → `OCCUPIED`) |
| **NV03** | Xem thực đơn & Tư vấn món | Khách hàng, Phục vụ | `diagrams/act_nv03.png` | `GET /api/menu`, `POST /api/menu/items`, `PATCH /api/menu/items/{id}` |
| **NV04** | Gọi món ban đầu trên đơn đã mở | Khách hàng, Phục vụ, Bếp/Quầy | `diagrams/act_nv04.png` | `POST /api/orders/{id}/items` (Lượt 1, tách trạm `BAR` & `KITCHEN`, tự trừ kho bom bia) |
| **NV05** | **Chế biến tại Bếp & Quầy bia** | Nhân viên Bếp / Quầy bia, Phục vụ | `diagrams/act_nv05.png` | `GET /api/kds/items`, `POST /api/order-items/{id}/prepare`, `POST .../ready` |
| **NV06** | Xử lý hết món / hết nguyên liệu | Bếp/Quầy, Phục vụ, Khách hàng | `diagrams/act_nv06.png` | `POST /api/order-items/{id}/out-of-stock`, `POST .../substitute`, đồng bộ kho tự động |
| **NV07** | **Phục vụ món lên bàn** | Phục vụ, Bếp/Quầy, Khách hàng | `diagrams/act_nv07.png` | `POST /api/order-items/{id}/serve` (`READY` → `SERVED`), Hàng chờ ưu tiên trên POS |
| **NV08** | Chăm sóc bàn trong lúc ăn uống | Khách hàng, Phục vụ | `diagrams/act_nv08.png` | `POST /api/tables/{id}/calls`, `POST /api/table-calls/{id}/resolve` |
| **NV09** | Gọi thêm món / Thêm lượt (bia, đồ ăn) | Khách hàng, Phục vụ, Bếp/Quầy | `diagrams/act_nv09.png` | `POST /api/orders/{id}/items` (tăng `current_round`, mở lại `OPEN` và chuyển hóa đơn sang `STALE` nếu đang chờ thu) |
| **NV10** | Hủy / Đổi món theo trạng thái | Khách hàng, Phục vụ, Quản lý | `diagrams/act_nv10.png` | `PATCH /api/order-items/{id}`, `POST .../cancel` (`ORDERED` tự hủy; `PREPARING+` bắt buộc Quản lý) |
| **NV11** | Xử lý sự cố & Khiếu nại | Khách hàng, Phục vụ, Quản lý | `diagrams/act_nv11.png` | `POST /api/issues`, `POST /api/issues/{id}/resolve` (Quản lý/Chủ quán duyệt bồi hoàn) |
| **NV12** | Điều phối nhiều bàn cùng lúc | Phục vụ | `diagrams/act_nv12.png` | `GET /api/orders` xếp hạng theo `priority_score` (`READY*100 + UNAVAIL*90 + ISSUE*80 + CALL*70 + PAYING*50 + min(Wait*2, 40)`) |
| **NV13** | **Yêu cầu & Kiểm tra thanh toán** | Khách hàng, Phục vụ, Thu ngân | `diagrams/act_nv13.png` | `POST /api/orders/{id}/request-bill` (có ít nhất một dòng `SERVED` và chỉ có dòng `SERVED` hoặc `CANCELLED`) |
| **NV14** | **Thu tiền & Xuất hóa đơn** | Thu ngân, Khách hàng | `diagrams/act_nv14.png` | `POST /api/invoices/{id}/apply-promo`, `POST .../pay` (`CASH`/`VIETQR`/`CARD`), `GET .../pdf` |
| **NV15** | Kết thúc phục vụ bàn | Phục vụ, Thu ngân | `diagrams/act_nv15.png` | `POST /api/tables/{id}/finish-service` (`OCCUPIED/PAYING` → `CLEANING`, `Order` → `CLOSED`) |
| **NV16** | Dọn dẹp & Sẵn sàng bàn mới | Phục vụ | `diagrams/act_nv16.png` | `POST /api/tables/{id}/mark-clean` (`CLEANING` → `AVAILABLE`) |
| **NV17** | Giao ca & Tổng kết cuối ca | Phục vụ, Thu ngân, Quản lý | `diagrams/act_nv17.png` | `GET /api/shifts/handover-preview`, `POST /api/shifts/handover` |

---

## 2. Chi tiết bốn nghiệp vụ trọng tâm

### 2.1. NV05 — Chế biến món tại Bếp & Quầy bia (`act_nv05.png`)
- **Mục tiêu:** Điều phối phiếu order tới đúng trạm chế biến (`BAR` cho bia hơi/đồ uống, `KITCHEN` cho đồ nhậu/bếp nóng), kiểm soát thời gian chờ và báo cho phục vụ ngay khi hoàn thành.
- **Làn bơi (Swimlanes):** Hệ thống POS / KDS | Nhân viên Quầy bia (`BAR`) | Nhân viên Bếp (`KITCHEN`) | Nhân viên Phục vụ.
- **Luồng chính:**
  1. Đơn mới từ `NV04`/`NV09` tự động phân tách theo thuộc tính `MenuItem.station`.
  2. Nhân viên Bếp hoặc Quầy bia xem hàng đợi sắp theo thời gian chờ (`wait_minutes`), kiểm tra khả năng cung ứng nguyên liệu.
  3. Nếu đủ nguyên liệu, bấm **Nhận làm** (`ORDERED` → `PREPARING`).
  4. Khi rót bia xong / nấu chín, bấm **Báo xong** (`PREPARING` → `READY`). Hệ thống đẩy thông báo (`Notification`) tới vai trò `WAITER` và tăng +100 điểm ưu tiên bàn trên màn hình `NV12`.
- **Luồng ngoại lệ:** Nếu phát hiện hết nguyên liệu/bom bia, kích hoạt rẽ nhánh sang **NV06** (`POST /api/order-items/{id}/out-of-stock`).

### 2.2. NV07 — Phục vụ món lên bàn (`act_nv07.png`)
- **Mục tiêu:** Đảm bảo đồ ăn nóng, bia lạnh được bưng ra đúng bàn, đúng lượt và cập nhật trạng thái phục vụ để các màn hình đọc lại định kỳ.
- **Làn bơi:** Nhân viên Phục vụ | Hệ thống POS | Khách hàng.
- **Luồng chính:**
  1. Phục vụ nhận cảnh báo món `READY` tại hàng chờ trả món hoặc bảng ưu tiên `NV12`.
  2. Kiểm tra đối chiếu tên món, số lượng, ghi chú (VD: ít bọt, không hành) và số bàn.
  3. Bưng món ra bàn mời khách và bấm **Đã lên bàn** (`READY` → `SERVED`).
  4. Khách hàng theo dõi tiến độ trực tiếp trên cổng Khách hàng thấy trạng thái `Đã lên bàn`.
- **Luồng ngoại lệ:** Nếu khách báo nhầm món hoặc món có vấn đề chất lượng tại bàn, phục vụ mở phiếu **NV11** (`POST /api/issues`).

### 2.3. NV13 — Yêu cầu & Kiểm tra thanh toán (`act_nv13.png`)
- **Mục tiêu:** Rà soát toàn bộ các lượt gọi món trước khi khóa hóa đơn, ngăn ngừa tính thiếu hoặc tính nhầm các món chưa lên bàn hoặc đã hủy.
- **Làn bơi:** Khách hàng | Nhân viên Phục vụ | Hệ thống POS | Thu ngân.
- **Luồng chính:**
  1. Khách hàng (trên web tự phục vụ) hoặc Phục vụ yêu cầu tính tiền.
  2. Hệ thống kiểm tra ràng buộc toàn vẹn: từ chối nếu còn dòng `ORDERED`, `PREPARING`, `READY` hoặc `UNAVAILABLE`, hoặc không có món đã giao.
  3. Hệ thống tính tổng các món `SERVED`, tự động cộng dồn khoản giảm bồi hoàn sự cố (`IssueReport.discount_compensation`) và mã khuyến mãi (nếu có).
  4. Tạo hoặc cập nhật `Invoice` trạng thái `PENDING`, chuyển `Order.status = BILL_REQUESTED`, `DiningTable.status = PAYING`, gửi thông báo tới vai trò `CASHIER`.

### 2.4. NV14 — Thu tiền & Xuất hóa đơn (`act_nv14.png`)
- **Mục tiêu:** Ghi nhận thanh toán tiền mặt, VietQR mô phỏng hoặc thẻ mô phỏng và xuất biên lai PDF khổ A5 tiếng Việt.
- **Làn bơi:** Thu ngân | Hệ thống POS | Khách hàng.
- **Luồng chính:**
  1. Thu ngân mở hóa đơn `PENDING`, có thể áp thêm mã giảm giá (`POST /api/invoices/{id}/apply-promo`).
  2. Nếu chọn **VietQR**: Hệ thống hiển thị tổng và nội dung chuyển khoản theo hóa đơn. Hình VietQR được dựng từ dữ liệu mô phỏng.
  3. Nếu chọn **Tiền mặt**: Thu ngân nhập số tiền khách đưa, hệ thống kiểm tra `cash_given >= total_amount` và tính chính xác tiền thừa.
  4. Khi thu ngân xác nhận, hệ thống kiểm tra lại số tiền xác nhận bắt buộc `expected_total`, lần chốt, ca hoạt động và giao dịch đã có. Nếu hợp lệ, tạo `Payment`, cập nhật `Invoice.status = PAID`, `Order.status = PAID`, đẩy thông báo cho Phục vụ giải phóng bàn (**NV15**).
  5. Thu ngân hoặc khách tải PDF theo quyền (`GET /api/invoices/{id}/pdf`). API chấp nhận hóa đơn `PENDING` còn hiệu lực hoặc hóa đơn `PAID`.
