# Bổ sung báo cáo học thuật

**Học phần MI3120 – Phân tích và Thiết kế Hệ thống**  
**Đề tài BT01 – Hệ thống Quản lý và Phục vụ Quán Bia Hơi Phố Cổ (Lạc Viên)**

Tài liệu bổ sung cho [báo cáo chính](Phan_Tich_Thiet_Ke_He_Thong.md) và [đặc tả 17 nghiệp vụ](Dac_Ta_17_Nghiep_Vu_BT01.md). Các mã UC-04, UC-10 và UC-14 dưới đây lần lượt neo vào nghiệp vụ NV04, NV10 và NV14, với các bước liên quan từ NV05, NV06, NV09, NV11 và NV13. Tên lớp tiếng Việt trên sơ đồ là lớp phân tích. Bảng đối chiếu chỉ ra nơi trách nhiệm đó được hiện thực trong mã nguồn.

## 1. Mô hình phân tích Robustness

Trong pha Elaboration của RUP, mô hình Boundary–Control–Entity (BCE) chuyển các bước trong đặc tả ca sử dụng thành trách nhiệm đối tượng trước khi xây dựng biểu đồ tuần tự. **Actor** gửi yêu cầu qua **Boundary**. **Boundary** chuyển yêu cầu đến **Control**. **Control** điều phối các **Control** khác hoặc đọc, ghi **Entity**. Kết quả trở về qua Boundary ban đầu. Mũi tên thể hiện đường tương tác phục vụ phân tích trách nhiệm.

### 1.1. UC-04 Gọi món đa lượt, phân trạm KDS và trừ kho

**Actor chính** gồm Phục vụ và Khách hàng. Phục vụ nhập giỏ tại POS. Khách hàng dùng màn hình tự gọi món tại bàn. Bếp/Quầy tiếp nhận kết quả qua màn hình KDS của NV05.

| Nhóm | Lớp phân tích | Trách nhiệm và đối chiếu |
| --- | --- | --- |
| Boundary | `GD_POSGoiMon` | Chọn món, số lượng và ghi chú cho đơn đang hoạt động. POS dùng `posShared.js` trong màn hình Phục vụ. |
| Boundary | `GD_QRKhachHang` | Màn hình tự gọi món gắn với bàn trong `customerView.js`. Bản demo dùng nút mô phỏng quét QR. |
| Control | `DieuKhienGoiMon` | Kiểm tra quyền tại `add_order_items()`, tổ chức lượt và tạo chi tiết tại `add_items_to_order()`. |
| Control | `DieuKhienKDS` | Phân tuyến theo `station` trong `add_items_to_order()`. `list_kds_items()` truy vấn dòng món theo trạm và trạng thái. |
| Control | `DieuKhienKho` | `deduct_stock_for_menu_item()` áp định mức, cập nhật tồn và tạo bút toán xuất bán. |
| Entity | `Ban_Entity`, `DonHang_Entity` | `DiningTable` lưu trạng thái bàn. `Order` định danh phiên phục vụ và giữ số lượt hiện hành. |
| Entity | `ChiTietDonHang_Entity`, `ThucDon_Entity` | `OrderItem` giữ số lượng, tên, đơn giá, trạm và lượt tại thời điểm gọi. `MenuItem` cung cấp dữ liệu danh mục hiện hành. |
| Entity | `NguyenLieu_Entity`, `CongThucMon_Entity`, `GiaoDichKho_Entity` | `Ingredient` giữ tồn hiện hành, `RecipeItem` giữ định mức mỗi đơn vị món và `StockTransaction` ghi biến động. |
| Entity | `ThongBao_Entity`, `NhatKyKiemToan_Entity` | `Notification` chuyển thông tin nghiệp vụ cho các vai trò. `AuditLog` truy vết lần gửi. |

**Tiền điều kiện.** Actor có phiên hợp lệ, chọn đơn đã được mở qua NV02, gửi ít nhất một dòng món và số lượng dương. Quy trình phục vụ bắt đầu ở bàn `OCCUPIED`, hoặc `PAYING` nếu bàn đã xin tính tiền. API thêm món kiểm tra trực tiếp `Order.status` thuộc `OPEN` hoặc `BILL_REQUESTED`. API chỉ cho khách thao tác trên đơn có `customer_id` trùng tài khoản đăng nhập. Đơn khách vãng lai do nhân viên phục vụ quản lý.

1. Control kiểm tra từng món còn khả dụng. Lần gửi đầu là lượt 1. Mỗi lần gửi tiếp theo tăng `current_round` một đơn vị, rồi dùng cùng `round_no` cho toàn bộ dòng trong lần gửi. Đơn `BILL_REQUESTED` được mở lại thành `OPEN` và bàn về `OCCUPIED`. Hóa đơn `PENDING` cũ chuyển `STALE`. Dịch vụ yêu cầu lập lại và kiểm tra lần chốt trước khi thu.
2. Với mỗi dòng, lượng trừ bằng định mức của nguyên liệu nhân số lượng món, làm tròn ba chữ số thập phân. Ví dụ lý thuyết với định mức 2 lít cho một ca và số lượng 2 sẽ trừ 4 lít. Món ca Hà Nội trong dữ liệu mẫu dùng định mức 1,5 lít, nên 2 ca mẫu trừ 3 lít. Thiếu nguyên liệu trả HTTP 400 trước khi chốt giao dịch. Sau khi trừ, nếu tồn thấp hơn lượng làm thêm một đơn vị món, dịch vụ tắt bán món đó và báo Phục vụ. Nếu còn đủ làm món nhưng đã chạm ngưỡng tồn thấp, dịch vụ cảnh báo Chủ quán và Quản lý.
3. Mỗi dòng được ghi với trạng thái `ORDERED` và trạm `BAR` hoặc `KITCHEN`. KDS đọc chính các dòng này và phân nhóm theo trạm. Thông báo gồm nhóm món của từng trạm có món mới và thông báo cho Phục vụ khi khách tự gọi. Thao tác ghi `ORDER_ADD_ITEMS`.

**Hậu điều kiện.** Lượt gọi, chi tiết món, biến động kho, thông báo và nhật ký cùng được chốt một lần cho yêu cầu thành công. Nếu một dòng thất bại trước lúc commit, đóng session sẽ bỏ giao dịch chưa chốt. Ticket KDS là cách trình bày các dòng món theo trạm, lượt và bàn.

```mermaid
flowchart LR
    W["Actor Phuc vu"] --> BP["Boundary GD_POSGoiMon"]
    G["Actor Khach hang"] --> BQ["Boundary GD_QRKhachHang"]
    BP --> O["Control DieuKhienGoiMon"]
    BQ --> O
    O --> B["Entity Ban_Entity"]
    O --> D["Entity DonHang_Entity"]
    O --> L["Entity ChiTietDonHang_Entity"]
    O --> M["Entity ThucDon_Entity"]
    O --> K["Control DieuKhienKho"]
    K --> R["Entity CongThucMon_Entity"]
    K --> I["Entity NguyenLieu_Entity"]
    K --> S["Entity GiaoDichKho_Entity"]
    K --> M
    K --> N["Entity ThongBao_Entity"]
    O --> T["Control DieuKhienKDS"]
    T --> L
    T --> N
    O --> A["Entity NhatKyKiemToan_Entity"]
```

[API Orders và KDS](../webapp/app/routers/orders.py) · [Dịch vụ đơn hàng](../webapp/app/services/order_service.py) · [Dịch vụ kho](../webapp/app/services/inventory_service.py) · [Định mức dữ liệu mẫu](../webapp/app/seed.py)

### 1.2. UC-10 Hủy hoặc đổi món theo trạng thái và quyền

**Actor chính** gồm Phục vụ và Quản lý. Chủ quán có quyền hủy ngoại lệ tương đương. Khách hàng có thể gọi các thao tác được phép trên đơn đủ điều kiện truy cập. Việc Quản lý duyệt thể hiện bằng chính thao tác hủy của tài khoản có quyền, lý do và bản ghi kiểm toán.

| Nhóm | Lớp phân tích | Trách nhiệm và đối chiếu |
| --- | --- | --- |
| Boundary | `GD_DanhSachMonBan` | Hiển thị món và trạng thái, nhận lý do hủy hoặc lựa chọn thay thế trong POS. |
| Boundary | `GD_DuyetHuyMon` | Đại diện bước xác nhận của Quản lý trên danh sách món. Thao tác dùng cùng API hủy với POS. Nút «Duyệt hủy» xác nhận hủy ngoại lệ. Lượng đã xuất được giữ nguyên. |
| Control | `DieuKhienHuyMon` | `cancel_item_with_rules()` xét trạng thái, đổi sang `CANCELLED` và lưu lý do. Nhánh đổi món chạy qua `substitute_unavailable_item()`. |
| Control | `KiemTraPhanQuyenRBAC` | `require_roles()` kiểm tra vai trò tại endpoint. Kiểm tra phạm vi khách hàng và quyền hủy theo trạng thái diễn ra tiếp trong router và dịch vụ. |
| Control | `DieuKhienKho` | Thực hiện hoàn định lượng khi phù hợp và trừ định lượng món thay thế. |
| Control | `GhiNhatKyKiemToan` | `log_audit()` ghi actor, đối tượng, hành động và lý do. |
| Entity | `ChiTietDonHang_Entity`, `TaiKhoan_Entity`, `NhatKyKiemToan_Entity` | `OrderItem` giữ trạng thái và lý do hủy. `User` cung cấp vai trò. `AuditLog` giữ sự kiện kiểm toán. |
| Entity | `DonHang_Entity`, `ThucDon_Entity`, `CongThucMon_Entity`, `NguyenLieu_Entity`, `GiaoDichKho_Entity`, `ThongBao_Entity` | `Order` cấp ngữ cảnh. `MenuItem` cung cấp món thay thế. `RecipeItem`, `Ingredient` và `StockTransaction` phục vụ hoàn/trừ kho. `Notification` báo KDS về món thay thế. |

**Tiền điều kiện.** Tài khoản đã xác thực và chi tiết món tồn tại trong đơn. Đơn phải ở trạng thái OPEN hoặc BILL_REQUESTED. Backend kiểm tra trạng thái đơn trước khi hủy và xét quyền theo trạng thái món.

| Trạng thái trước | Phục vụ hoặc Khách hàng đủ quyền truy cập | Quản lý hoặc Chủ quán | Xử lý kho khi hủy |
| --- | --- | --- | --- |
| `ORDERED` | Hủy trực tiếp | Hủy trực tiếp | Hoàn theo công thức đang lưu. Nhật ký `NV10_CANCEL_ORDERED`. |
| `UNAVAILABLE` | Xác nhận hủy | Xác nhận hủy | Kho đã được hoàn ở bước báo hết NV06. Nhật ký `NV06_CANCEL_UNAVAILABLE`. |
| `PREPARING`, `READY`, `SERVED` | HTTP 403 | Hủy ngoại lệ, tên người duyệt gắn vào `cancel_reason` | Giữ nguyên tồn vì nguyên liệu có thể đã được dùng. Nhật ký `NV10_CANCEL_OVERRIDE`. |
| `CANCELLED` | HTTP 400 | HTTP 400 | Giữ nguyên tồn. |

**Nhánh đổi và sửa món.** Endpoint `substitute` nhận dòng `ORDERED` hoặc `UNAVAILABLE` và yêu cầu món mới còn khả dụng. Hệ thống hoàn món cũ nếu dòng đang `ORDERED`, trừ kho món mới, lưu hủy dòng cũ, tạo dòng mới `ORDERED` trong cùng lượt, gửi thông báo KDS và ghi `NV06_SUBSTITUTE`. Với món đã chế biến, Quản lý có thể hủy ngoại lệ rồi Phục vụ gửi món thay thế ở một lượt mới. Endpoint sửa số lượng chỉ nhận `ORDERED` và điều chỉnh kho theo chênh lệch.

**Hậu điều kiện.** Hủy thành công để lại dòng `CANCELLED`, lý do và nhật ký. Hệ thống loại dòng này khỏi tổng tiền. Hủy bị từ chối giữ nguyên trạng thái và tồn. Nếu đổi món thành công thì dòng cũ và dòng thay thế cùng tồn tại để giữ dấu vết, còn tổng tiền lấy các dòng hợp lệ.

```mermaid
flowchart LR
    W["Actor Phuc vu"] --> BV["Boundary GD_DanhSachMonBan"]
    M["Actor Quan ly"] --> BA["Boundary GD_DuyetHuyMon"]
    BV --> C["Control DieuKhienHuyMon"]
    BA --> C
    C --> R["Control KiemTraPhanQuyenRBAC"]
    C --> A["Control GhiNhatKyKiemToan"]
    C --> K["Control DieuKhienKho"]
    C --> O["Entity DonHang_Entity"]
    C --> I["Entity ChiTietDonHang_Entity"]
    C --> D["Entity ThucDon_Entity"]
    C --> N["Entity ThongBao_Entity"]
    R --> U["Entity TaiKhoan_Entity"]
    R --> I
    R --> O
    A --> L["Entity NhatKyKiemToan_Entity"]
    K --> F["Entity CongThucMon_Entity"]
    K --> G["Entity NguyenLieu_Entity"]
    K --> S["Entity GiaoDichKho_Entity"]
```

[API Hủy, đổi và sửa món](../webapp/app/routers/orders.py) · [Quy tắc hủy](../webapp/app/services/order_service.py) · [Phụ thuộc RBAC](../webapp/app/core/security.py)

### 1.3. UC-14 Thanh toán, hiển thị bản xem trước VietQR và xuất PDF A5

**Actor chính** là Thu ngân. Chủ quán và Quản lý cũng được phép áp mã và xác nhận thu tiền. NV13 lập chứng từ chờ thu để NV14 xác nhận thanh toán và phát hành biên lai.

| Nhóm | Lớp phân tích | Trách nhiệm và đối chiếu |
| --- | --- | --- |
| Boundary | `GD_HoaDonThanhToan` | Hiển thị dòng hóa đơn, nhận mã giảm giá, phương thức, tiền mặt hoặc tham chiếu giao dịch trong `cashierView.js`. |
| Boundary | `CongVietQR` | Điểm hiển thị nội dung ngân hàng và SVG xem trước trong SPA, qua `renderQrSvg()`. |
| Boundary | `MayInPDF` | Điểm trả tệp từ endpoint PDF để trình duyệt xem, lưu hoặc in. |
| Control | `DieuKhienThanhToan` | `request_bill_for_order()`, `apply_promo_to_invoice()` và `pay_invoice()` điều phối từ lập bill đến ghi nhận thu. |
| Control | `TaoMaVietQRDong` | `serialize_invoice()` tạo payload demo từ ngân hàng, tài khoản, tổng hiện hành và mã hóa đơn. |
| Control | `XuatBienLaiPDF` | `generate_invoice_pdf()` dựng PDF khổ A5 bằng ReportLab, ưu tiên Arial từ Windows để giữ dấu tiếng Việt. |
| Entity | `HoaDon_Entity`, `DonHang_Entity`, `ChiTietDonHang_Entity`, `ThanhToan_Entity` | `Invoice` chứa kết quả chốt, `Order` và `OrderItem` cung cấp dữ liệu tính tiền, `Payment` ghi nhận lần thu. |
| Entity | `KhuyenMai_Entity`, `BoiHoanSuCo_Entity`, `Ban_Entity` | `Promotion` giữ điều kiện ưu đãi, `IssueReport` lưu mức bồi hoàn, `DiningTable` giữ trạng thái phục vụ. |

**Tiền điều kiện.** Thu ngân có phiên hợp lệ khi thu tiền. Đơn còn chỉnh sửa được, có ít nhất một dòng `SERVED` và chỉ có dòng `SERVED` hoặc `CANCELLED`. Khi thu, ca phải hoạt động và hóa đơn phải khớp lần chốt hiện hành.

1. NV13 tính tạm tính từ số lượng và đơn giá chụp tại lúc gọi. Khi Thu ngân, Quản lý hoặc Chủ quán áp mã, dịch vụ kiểm tra mã hoạt động và ngưỡng đơn tối thiểu, tính mức giảm theo phần trăm có trần hoặc theo số tiền cố định. Dịch vụ cộng bồi hoàn của các sự cố `RESOLVED`, giới hạn giảm giá ở tạm tính và làm tròn theo VNĐ.
2. Hóa đơn `PENDING` được tạo hoặc cập nhật. Đơn chuyển `BILL_REQUESTED`, bàn chuyển `PAYING`. Mã tham chiếu hóa đơn có dạng `HDyymmdd-nnnn`, với đuôi lấy từ ID đơn hàng.
3. Khi chọn VietQR, modal hiển thị tổng phải trả và nội dung chuyển khoản đồng bộ theo hóa đơn, kể cả khi tổng thay đổi do áp mã. Ứng dụng lấy giá trị băm của chuỗi nội bộ `qr_payload` để dựng SVG minh họa. Mã QR quét được bằng ứng dụng ngân hàng và đối soát tự động là hai hạng mục tích hợp cần triển khai riêng.
4. Thu ngân xác nhận đã thu. Màn hình phải gửi `expected_total`. Dịch vụ đối chiếu lần chốt, số tiền màn hình đã xác nhận và đơn hiện tại rồi chặn ghi trùng. Với `CASH`, số tiền đưa phải đủ và dịch vụ tính tiền thừa. Với `VIETQR` hoặc `CARD`, dịch vụ ghi số tiền theo hóa đơn và tham chiếu thu được hoặc tham chiếu sinh trong hệ thống. Kết quả tạo `Payment`, đưa hóa đơn và đơn sang `PAID`, ghi `NV14_PAY_INVOICE` và báo cho Phục vụ.
5. Thu ngân mở PDF A5 của hóa đơn đã thu. PDF trình bày mã hóa đơn, bàn, món, tổng và phương thức. Bàn giữ trạng thái `PAYING` đến khi Phục vụ kết thúc phục vụ ở NV15 để chuyển sang `CLEANING`. NV16 xác nhận dọn xong và đưa bàn về `AVAILABLE`.

**Hậu điều kiện.** Lần xác nhận thu thành công được lưu cùng trạng thái `PAID` và có thể tra cứu biên lai. Hóa đơn đã `PAID` bị từ chối nếu áp mã hoặc xác nhận thu lại qua luồng thông thường. Ràng buộc một hóa đơn cho mỗi đơn ở mức CSDL độc lập với kiểm tra lần thu ở mức ứng dụng.

```mermaid
flowchart LR
    A["Actor Thu ngan"] --> UI["Boundary GD_HoaDonThanhToan"]
    UI --> C["Control DieuKhienThanhToan"]
    C --> Q["Control TaoMaVietQRDong"]
    C --> P["Control XuatBienLaiPDF"]
    QB["Boundary CongVietQR"] --> Q
    PB["Boundary MayInPDF"] --> P
    C --> I["Entity HoaDon_Entity"]
    C --> O["Entity DonHang_Entity"]
    C --> D["Entity ChiTietDonHang_Entity"]
    C --> M["Entity ThanhToan_Entity"]
    C --> V["Entity KhuyenMai_Entity"]
    C --> S["Entity BoiHoanSuCo_Entity"]
    C --> T["Entity Ban_Entity"]
    Q --> I
    P --> I
    P --> D
    P --> M
```

[API Hóa đơn và thanh toán](../webapp/app/routers/billing.py) · [Dịch vụ hóa đơn và PDF](../webapp/app/services/billing_service.py) · [Hiển thị thanh toán](../webapp/app/static/js/views/cashierView.js) · [Hàm vẽ SVG](../webapp/app/static/js/utils.js)

## 2. Thiết kế cơ sở dữ liệu và chuẩn hóa

### 2.1. ERD vật lý của 20 bảng

Tất cả bảng có khóa chính `id` kiểu `Integer`. `PK`, `FK` và `UK` lần lượt là khóa chính, khóa ngoại có khai báo và khóa duy nhất. Nét đứt biểu thị quan hệ không định danh, vì khóa ngoại nằm ngoài khóa chính của bảng con. `||` là đúng một, `o|` là không hoặc một, `o{` là không hoặc nhiều. Ví dụ một đơn có tối đa một hóa đơn do `invoices.order_id` là FK duy nhất. Một hóa đơn có thể có nhiều dòng `payments` theo lược đồ, dù luồng nghiệp vụ thông thường xác nhận một lần thanh toán đầy đủ.

```mermaid
erDiagram
    users o|..o{ audit_logs : actor_id
    zones ||..o{ dining_tables : zone_id
    users o|..o{ dining_tables : assigned_waiter_id
    users o|..o{ reservations : customer_id
    dining_tables ||..o{ reservations : table_id
    users o|..o{ shifts : staff_id
    shifts ||..o{ shift_handovers : shift_id
    users o|..o{ shift_handovers : from_user_id
    categories ||..o{ menu_items : category_id
    menu_items ||..o{ recipe_items : menu_item_id
    ingredients ||..o{ recipe_items : ingredient_id
    ingredients ||..o{ stock_transactions : ingredient_id
    dining_tables ||..o{ orders : table_id
    users o|..o{ orders : waiter_id
    users o|..o{ orders : customer_id
    orders ||..o{ order_items : order_id
    menu_items ||..o{ order_items : menu_item_id
    dining_tables ||..o{ table_calls : table_id
    orders ||..o{ issue_reports : order_id
    dining_tables ||..o{ issue_reports : table_id
    orders ||..o| invoices : order_id
    dining_tables ||..o{ invoices : table_id
    users o|..o{ invoices : customer_id
    invoices ||..o{ payments : invoice_id
    users o|..o{ payments : cashier_id
    users {
        int id PK
        varchar(64) username UK
        varchar(256) password_hash
        varchar(120) full_name
        varchar(30) phone
        varchar(120) email
        varchar(32) role
        varchar(80) assigned_zone
        boolean is_active
        boolean must_change_password
        datetime created_at
    }
    audit_logs {
        int id PK
        int actor_id FK
        varchar(120) actor_name
        varchar(32) actor_role
        varchar(64) action
        varchar(64) target_type
        varchar(64) target_id
        text detail
        datetime created_at
    }
    zones {
        int id PK
        varchar(80) name UK
        varchar(40) floor
        varchar(200) description
    }
    dining_tables {
        int id PK
        int zone_id FK
        varchar(20) code UK
        varchar(60) name
        int capacity
        varchar(24) status
        int assigned_waiter_id FK
        int guest_count
        datetime seated_at
        varchar(200) notes
    }
    reservations {
        int id PK
        int customer_id FK
        int table_id FK
        varchar(120) customer_name
        varchar(30) customer_phone
        int guest_count
        datetime reserved_time
        varchar(24) status
        varchar(250) note
        datetime created_at
    }
    shifts {
        int id PK
        varchar(80) name
        varchar(20) shift_date
        varchar(40) time_range
        varchar(80) assigned_zone
        int staff_id FK
        varchar(24) status
        datetime checked_in_at
        datetime closed_at
        float opening_cash
        text notes
    }
    shift_handovers {
        int id PK
        int shift_id FK
        int from_user_id FK
        varchar(120) from_user_name
        int open_tables_count
        int pending_items_count
        int unpaid_invoices_count
        float expected_cash
        float actual_cash
        float qr_revenue
        text handover_notes
        varchar(120) acknowledged_by
        datetime created_at
    }
    categories {
        int id PK
        varchar(80) name UK
        int sort_order
    }
    menu_items {
        int id PK
        int category_id FK
        varchar(120) name
        varchar(250) description
        varchar(20) station
        float price
        float cost_price
        varchar(30) unit
        int prep_minutes
        varchar(50) tag
        boolean is_available
    }
    ingredients {
        int id PK
        varchar(120) name UK
        varchar(30) unit
        float stock_qty
        float min_threshold
        float unit_cost
        datetime updated_at
    }
    recipe_items {
        int id PK
        int menu_item_id FK
        int ingredient_id FK
        float quantity_needed
    }
    stock_transactions {
        int id PK
        int ingredient_id FK
        varchar(24) tx_type
        float delta_qty
        text note
        varchar(120) created_by
        datetime created_at
    }
    promotions {
        int id PK
        varchar(32) code UK
        varchar(120) title
        varchar(20) discount_type
        float discount_value
        float max_discount
        float min_order_amount
        boolean is_active
    }
    orders {
        int id PK
        int table_id FK
        int waiter_id FK
        int customer_id FK
        varchar(24) status
        int current_round
        varchar(250) notes
        datetime opened_at
        datetime closed_at
    }
    order_items {
        int id PK
        int order_id FK
        int menu_item_id FK
        varchar(120) item_name
        varchar(20) station
        int round_no
        int quantity
        float unit_price
        varchar(24) status
        varchar(200) note
        varchar(200) cancel_reason
        varchar(32) created_by_role
        datetime created_at
        datetime updated_at
    }
    table_calls {
        int id PK
        int table_id FK
        varchar(120) requested_by
        varchar(60) call_type
        varchar(200) note
        varchar(20) status
        datetime created_at
        datetime resolved_at
    }
    issue_reports {
        int id PK
        int order_id FK
        int table_id FK
        varchar(60) issue_type
        text description
        varchar(20) severity
        varchar(24) status
        varchar(200) resolution_action
        float discount_compensation
        varchar(120) reported_by
        varchar(120) resolved_by
        datetime created_at
        datetime resolved_at
    }
    invoices {
        int id PK
        varchar(32) invoice_code UK
        int order_id FK, UK
        int table_id FK
        int customer_id FK
        float subtotal
        float discount_amount
        varchar(32) promo_code
        float total_amount
        varchar(20) status
        datetime created_at
        datetime paid_at
    }
    payments {
        int id PK
        int invoice_id FK
        int cashier_id FK
        varchar(120) cashier_name
        varchar(20) method
        float amount
        float cash_given
        float change_amount
        varchar(64) transaction_ref
        datetime paid_at
    }
    notifications {
        int id PK
        varchar(32) target_role
        int target_user_id
        varchar(140) title
        varchar(300) message
        varchar(20) level
        boolean is_read
        datetime created_at
    }
```

### 2.2. Từ điển dữ liệu và ánh xạ Class → Table

Toàn bộ PK và FK khai báo đều là số nguyên. Trong cột kiểu dữ liệu, `VARCHAR(n)`, `FLOAT`, `BOOLEAN`, `DATETIME` và `TEXT` biểu thị kiểu khai báo ORM. Giới hạn độ dài trong SQLite cần được kiểm soát qua lớp nhập liệu nếu nghiệp vụ yêu cầu. Dấu “—” trong cột FK chỉ bảng không có khóa ngoại khai báo.

| Lớp ORM | Bảng | PK | FK | Kiểu dữ liệu và thuộc tính nghiệp vụ chính | Mục đích |
| --- | --- | --- | --- | --- | --- |
| `User` | `users` | `id` | — | `username VARCHAR(64)` duy nhất, `password_hash VARCHAR(256)`, `role VARCHAR(32)`, `is_active BOOLEAN` | Tài khoản và sáu vai trò RBAC. |
| `AuditLog` | `audit_logs` | `id` | `actor_id → users.id` | `action VARCHAR(64)`, `detail TEXT`, `created_at DATETIME` | Truy vết thao tác nghiệp vụ theo actor và đối tượng. |
| `Zone` | `zones` | `id` | — | `name VARCHAR(80)` duy nhất, `floor VARCHAR(40)` | Danh mục khu vực phục vụ. |
| `DiningTable` | `dining_tables` | `id` | `zone_id → zones.id`; `assigned_waiter_id → users.id` | `code VARCHAR(20)` duy nhất, `capacity INTEGER`, `status VARCHAR(24)` | Sơ đồ bàn, trạng thái và phân bàn hiện hành. |
| `Reservation` | `reservations` | `id` | `table_id → dining_tables.id`; `customer_id → users.id` | `reserved_time DATETIME`, `customer_phone VARCHAR(30)`, `status VARCHAR(24)` | Phiếu đặt bàn, liên hệ và xác nhận đến. |
| `Shift` | `shifts` | `id` | `staff_id → users.id` | `shift_date VARCHAR(20)`, `time_range VARCHAR(40)`, `opening_cash FLOAT` | Lịch ca và tiền đầu ca. |
| `ShiftHandover` | `shift_handovers` | `id` | `shift_id → shifts.id`; `from_user_id → users.id` | `open_tables_count INTEGER`, `expected_cash FLOAT`, `actual_cash FLOAT`, `handover_notes TEXT` | Biên bản giao ca, tiền và tồn đọng nghiệp vụ. |
| `Category` | `categories` | `id` | — | `name VARCHAR(80)` duy nhất, `sort_order INTEGER` | Danh mục và thứ tự hiển thị thực đơn. |
| `MenuItem` | `menu_items` | `id` | `category_id → categories.id` | `station VARCHAR(20)`, `price FLOAT`, `cost_price FLOAT`, `is_available BOOLEAN` | Bảng giá, trạm chế biến, khả năng bán. |
| `Ingredient` | `ingredients` | `id` | — | `name VARCHAR(120)` duy nhất, `stock_qty FLOAT`, `min_threshold FLOAT` | Tồn hiện hành và ngưỡng cảnh báo theo đơn vị. |
| `RecipeItem` | `recipe_items` | `id` | `menu_item_id → menu_items.id`; `ingredient_id → ingredients.id` | `quantity_needed FLOAT` | Dòng định mức trong quan hệ N–N món và nguyên liệu. |
| `StockTransaction` | `stock_transactions` | `id` | `ingredient_id → ingredients.id` | `tx_type VARCHAR(24)`, `delta_qty FLOAT`, `note TEXT` | Bút toán số lượng có dấu theo nguyên liệu. |
| `Promotion` | `promotions` | `id` | — | `code VARCHAR(32)` duy nhất, `discount_type VARCHAR(20)`, `discount_value FLOAT` | Quy tắc mã ưu đãi. |
| `Order` | `orders` | `id` | `table_id → dining_tables.id`; `waiter_id → users.id`; `customer_id → users.id` | `status VARCHAR(24)`, `current_round INTEGER`, `opened_at DATETIME` | Phiên dùng bàn và số lượt gọi hiện hành. |
| `OrderItem` | `order_items` | `id` | `order_id → orders.id`; `menu_item_id → menu_items.id` | `round_no INTEGER`, `quantity INTEGER`, `unit_price FLOAT`, `status VARCHAR(24)` | Chi tiết món, giá lúc gọi và tiến độ theo trạm. |
| `TableCall` | `table_calls` | `id` | `table_id → dining_tables.id` | `call_type VARCHAR(60)`, `status VARCHAR(20)`, `resolved_at DATETIME` | Yêu cầu chăm sóc bàn và thời điểm xử lý. |
| `IssueReport` | `issue_reports` | `id` | `order_id → orders.id`; `table_id → dining_tables.id` | `severity VARCHAR(20)`, `description TEXT`, `discount_compensation FLOAT` | Phiếu xử lý sự cố và mức bồi hoàn. |
| `Invoice` | `invoices` | `id` | `order_id → orders.id` duy nhất; `table_id → dining_tables.id`; `customer_id → users.id` | `invoice_code VARCHAR(32)` duy nhất, `subtotal FLOAT`, `discount_amount FLOAT`, `total_amount FLOAT` | Số liệu đã chốt để thu, đối soát và lập biên lai. |
| `Payment` | `payments` | `id` | `invoice_id → invoices.id`; `cashier_id → users.id` | `method VARCHAR(20)`, `amount FLOAT`, `cash_given FLOAT`, `transaction_ref VARCHAR(64)` | Bản ghi lần thu và tham chiếu đối soát. |
| `Notification` | `notifications` | `id` | — | `target_role VARCHAR(32)`, `target_user_id INTEGER`, `is_read BOOLEAN` | Hộp thông báo theo vai trò hoặc người nhận. |

Các trường `notifications.target_user_id`, `invoices.promo_code`, `stock_transactions.created_by`, `issue_reports.reported_by`, `issue_reports.resolved_by`, `table_calls.requested_by` và `shift_handovers.acknowledged_by` mang ngữ nghĩa tham chiếu hoặc lưu tên nghiệp vụ. Chúng được ánh xạ dưới dạng ID hoặc chuỗi thông thường. `audit_logs.target_type` và `target_id` là cặp định danh đa loại dùng cho truy vết.

**Hai bài toán liên kết nhiều đối tượng**

- **Món ↔ Nguyên liệu.** Một món có nhiều nguyên liệu và một nguyên liệu nằm trong nhiều công thức. `recipe_items` lưu định mức cho mỗi cặp, hiện hữu trong ERD và được truy vấn khi gọi món.
- **Thanh toán theo ca.** `Payment.paid_at` được tính vào cửa sổ từ khi nhận ca đến khi đối soát, với biên cuối loại trừ. Bản xem trước tách tiền mặt, VietQR và thẻ. Biên bản `ShiftHandover` gắn với ca và lưu két lý thuyết, tiền đếm thực tế cùng khoản VietQR. Các khoản thẻ vẫn nằm trong sổ `Payment`. Một ca hoạt động cho toàn quán đủ cho quy mô một két của bản minh họa.

- **Nhân viên ↔ Ca ↔ Bàn.** Bản triển khai biểu diễn nhân viên gán trên `shifts.staff_id` và người phụ trách hiện hành trên `dining_tables.assigned_waiter_id`. `shift_handovers` nối ca với người giao theo từng sự kiện bàn giao, lưu số bàn đang phục vụ dưới dạng tổng và thiếu mã bàn cụ thể. Nếu cần lịch phân bàn theo từng ca, thiết kế thêm `shift_assignments(shift_id, user_id, table_id)` với ba FK và khóa phức hợp trên cả bộ ba. Quy tắc mỗi bàn chỉ có một người phụ trách trong một ca có thể thêm `UNIQUE(shift_id, table_id)` nếu bài toán chọn ràng buộc đó. Đây là phương án mở rộng ngoài lược đồ 20 bảng.

[Nguồn ORM tài khoản và nhật ký](../webapp/app/models/user.py) · [Nguồn ORM bàn và ca](../webapp/app/models/table_zone.py) · [Nguồn ORM thực đơn và kho](../webapp/app/models/menu_inventory.py) · [Nguồn ORM đơn và hóa đơn](../webapp/app/models/order_billing.py)

### 2.3. Phân tích 1NF, 2NF, 3NF và BCNF

#### 1NF – Loại nhóm lặp

Một dòng `orders` biểu diễn một phiên phục vụ. Từng món nằm ở một dòng `order_items` và được nối bằng `order_id`, với `round_no` để nhóm theo lần gửi. Ví dụ đơn có hai món ở lượt 1 và một món ở lượt 2 có ba dòng chi tiết với các giá trị lượt lần lượt là 1, 1 và 2. Mỗi dòng có thể được chuyển trạng thái độc lập. KDS lọc theo trạm và hóa đơn tổng hợp theo dòng mà không phải bóc tách một mảng món trong đơn.

#### 2NF – Phụ thuộc đầy đủ vào khóa

Trong mô hình logic của công thức, `(menu_item_id, ingredient_id) → quantity_needed` nếu mỗi nguyên liệu có một định mức cho mỗi món. Chỉ `menu_item_id` chưa xác định được định mức của nguyên liệu nào. Chỉ `ingredient_id` chưa xác định được định mức của món nào. Tên món và đơn vị nguyên liệu nằm ở bảng nguồn tương ứng.

ORM dùng `recipe_items.id` làm PK đơn. Vì vậy việc kiểm tra phụ thuộc bộ phận trên PK đơn là hiển nhiên. Để biểu đạt đầy đủ quy tắc nghiệp vụ và bảo vệ khóa tự nhiên trong dữ liệu, thiết kế logic có thể dùng PK gồm hai FK. Nếu giữ khóa thay thế, bổ sung `UNIQUE(menu_item_id, ingredient_id)` sau khi xử lý các cặp trùng. Lược đồ khởi tạo mới đã có ràng buộc này. SQLite không tự thêm ràng buộc vào tệp tạo bằng phiên bản trước.

#### 3NF và BCNF – Kiểm tra phụ thuộc hàm

Một phụ thuộc không tầm thường `X → A` thỏa 3NF khi `X` là siêu khóa hoặc `A` là thuộc tính thuộc một khóa ứng viên. BCNF yêu cầu mọi vế trái của phụ thuộc không tầm thường đều là siêu khóa.

- **Khu vực bàn.** Chuỗi phụ thuộc là `order.id → table_id`, `dining_tables.id → zone_id`, `zones.id → name`. Nếu đưa `zone_name` vào `orders`, `table_id` sẽ xác định tên khu vực qua một quan hệ bắc cầu và có thể tạo nhiều bản ghi cũ khi đổi tên khu. `serialize_order()` lấy thuộc tính này qua `table.zone.name` khi trả JSON.
- **Dữ liệu tại thời điểm giao dịch.** `order_items.unit_price`, `item_name` và `station` là bản chụp khi gọi. Sau khi cập nhật thực đơn, cùng `menu_item_id` có thể xuất hiện ở các dòng lịch sử với đơn giá khác nhau. Cột `line_total` được tính khi serialize theo `quantity × unit_price`, với giá trị bằng 0 cho món bị loại ở phản hồi đơn.
- **Kiểm tra phụ thuộc nghiệp vụ ngoài DDL.** Nếu áp quy tắc mọi phiếu sự cố trong cùng đơn đều thuộc bàn của đơn, `issue_reports.order_id → table_id` có vế trái có thể lặp ở nhiều phiếu. Thiết kế chuẩn hóa có thể lấy bàn qua `orders`. Bản hiện tại giữ cả hai FK và gán `table_id` từ đơn khi tạo phiếu. Trong `invoices`, `order_id` là khóa ứng viên, vì vậy chỉ riêng việc chụp lại bàn và khách từ đơn chưa tạo lỗi 3NF qua phụ thuộc đó. Hai cột vẫn cần nhất quán với đơn theo chính sách nghiệp vụ.
- **Kết luận phạm vi chuẩn hóa.** Các danh mục và quan hệ chi tiết dùng nguyên tắc chuẩn hóa. Dạng chuẩn của từng bảng phụ thuộc tập phụ thuộc hàm và khóa ứng viên thực sự được bảo đảm. Lược đồ vật lý có ngoại lệ phi chuẩn hóa có chủ đích và một số ràng buộc nghiệp vụ do ứng dụng đảm nhiệm.

#### Thuộc tính dẫn xuất có chủ đích

| Thuộc tính | Phân tích phụ thuộc và mục tiêu lưu trữ | Cơ chế hiện tại và hướng đảm bảo toàn vẹn |
| --- | --- | --- |
| `invoices.total_amount` | Với công thức cố định, `(subtotal, discount_amount) → total_amount`, trong khi hai cột vế trái chưa phải siêu khóa và `total_amount` là thuộc tính không khóa. Đây là ngoại lệ 3NF và BCNF có chủ đích. Lưu số tiền chốt giúp đọc báo cáo nhanh, đối chiếu tổng đã thu và giữ giá trị chứng từ khi ưu đãi hoặc bảng giá về sau thay đổi. | Dịch vụ tính `max(0, round(subtotal - discount_amount, 0))`, ghi các số tiền chung một giao dịch và khóa áp mã, xác nhận thu lại sau `PAID` ở mức ứng dụng. PDF vẫn dựng lại từ dòng món hiện hành. Nếu đặt mục tiêu bảo toàn chứng từ kế toán đã phát hành, cần chụp dòng hóa đơn tại thời điểm phát hành, khóa chỉnh sửa sau phát hành, bảo toàn dữ liệu lịch sử khi xóa và thực hiện hủy, điều chỉnh bằng chứng từ riêng. Tiền nên dùng số nguyên VNĐ hoặc decimal chính xác trong bản triển khai thương mại. |
| `ingredients.stock_qty` | Tồn hiện hành là số dư vật hóa. Với sổ đầy đủ, số dư bằng tồn đầu kỳ cộng tổng `delta_qty` của các bút toán sau mốc đầu kỳ. Đây là phép tổng hợp qua hai bảng, riêng việc lưu số dư chưa chứng minh vi phạm 3NF bên trong `ingredients`. Mục tiêu là kiểm tra đủ nguyên liệu và ngưỡng tồn mà không cộng lại toàn bộ nhật ký mỗi lần gọi món. | Luồng trừ, hoàn và điều chỉnh cập nhật tồn và thêm bút toán trong cùng giao dịch nghiệp vụ. Muốn tái dựng tồn lịch sử đáng tin cậy cần mốc tồn gốc, sổ biến động đầy đủ và đối soát định kỳ. Mẫu seed có khởi tạo trực tiếp số dư, vì vậy tổng giao dịch trong dữ liệu mẫu cần được đọc cùng mốc khởi tạo. |

[Dịch vụ tính và chốt hóa đơn](../webapp/app/services/billing_service.py) · [Dịch vụ kho](../webapp/app/services/inventory_service.py) · [Dữ liệu khởi tạo](../webapp/app/seed.py)

## 3. Bốn mẫu thiết kế GoF trong bài toán quán bia

Các đoạn Python là ví dụ thiết kế chạy độc lập với thư viện chuẩn. Mỗi mục gắn ví dụ với mã chạy hiện tại để phân biệt cơ chế nghiệp vụ, cách tổ chức theo GoF và phần mở rộng đề xuất.

### 3.1. State – Vòng đời bàn và món

**Bối cảnh.** Cùng một yêu cầu có kết quả khác nhau theo trạng thái. Đón khách hợp lệ với bàn trống hoặc đã đặt. Món chỉ được bưng sau khi sẵn sàng. Khi các nhánh này tăng lên, gom chuyển tiếp và điều kiện vào từng đối tượng trạng thái giúp đọc và kiểm thử từng bước.

**Cấu trúc lớp.** `TableContext` giữ một `State` thuộc nhóm trạng thái bàn và gọi `occupy()`, `request_bill()`, `clean()` qua API ngữ cảnh. Các lớp cụ thể gồm `AvailableState`, `ReservedState`, `OccupiedState`, `PayingState` và `CleaningState`. `OrderItemContext` giữ đối tượng trạng thái món, gồm `OrderedState`, `PreparingState`, `ReadyState`, `ServedState`, `UnavailableState` và `CancelledState`. Ví dụ dùng một interface quy tắc chuyển tiếp chung, triển khai bằng phương thức `next_state()` trên từng State. Quyền được truyền từ tầng ứng dụng đã xác thực. Biến `invoice_paid` bảo vệ bước giải phóng bàn có hóa đơn trong ví dụ.

**Chuyển tiếp minh họa của bàn khi đã gọi món**

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE
    AVAILABLE --> RESERVED: Dat ban
    RESERVED --> AVAILABLE: Huy dat
    AVAILABLE --> OCCUPIED: Don khach
    RESERVED --> OCCUPIED: Check in
    OCCUPIED --> PAYING: Chot hoa don
    PAYING --> OCCUPIED: Goi them truoc khi thu tien
    PAYING --> CLEANING: Ket thuc phuc vu sau khi thu
    CLEANING --> AVAILABLE: Xac nhan don xong
```

**Chuyển tiếp của món và các nhánh hủy**

```mermaid
stateDiagram-v2
    [*] --> ORDERED
    ORDERED --> PREPARING: Nhan lam
    ORDERED --> READY: Bao xong truc tiep
    PREPARING --> READY: Bao xong
    READY --> SERVED: Da len ban
    ORDERED --> UNAVAILABLE: Bao het
    PREPARING --> UNAVAILABLE: Bao het
    UNAVAILABLE --> CANCELLED: Xac nhan huy
    ORDERED --> CANCELLED: Huy truoc che bien
    PREPARING --> CANCELLED: Duyet huy ngoai le
    READY --> CANCELLED: Duyet huy ngoai le
    SERVED --> CANCELLED: Duyet huy ngoai le
```

```python
from abc import ABC, abstractmethod


class State(ABC):
    @abstractmethod
    def next_state(self, event: str, *, privileged: bool = False) -> "State":
        raise NotImplementedError

    def reject(self, event: str) -> "State":
        raise ValueError(f"{type(self).__name__} không nhận thao tác {event}.")


class AvailableState(State):
    def next_state(self, event, *, privileged=False):
        if event == "reserve":
            return ReservedState()
        if event == "occupy":
            return OccupiedState()
        return self.reject(event)


class ReservedState(State):
    def next_state(self, event, *, privileged=False):
        if event == "occupy":
            return OccupiedState()
        if event == "cancel_reservation":
            return AvailableState()
        return self.reject(event)


class OccupiedState(State):
    def next_state(self, event, *, privileged=False):
        if event == "request_bill":
            return PayingState()
        return self.reject(event)


class PayingState(State):
    def next_state(self, event, *, privileged=False):
        if event == "finish_service" and privileged:
            return CleaningState()
        if event == "reopen":
            return OccupiedState()
        return self.reject(event)


class CleaningState(State):
    def next_state(self, event, *, privileged=False):
        if event == "clean":
            return AvailableState()
        return self.reject(event)


class TableContext:
    def __init__(self):
        self.state: State = AvailableState()

    def reserve(self):
        self.state = self.state.next_state("reserve")

    def occupy(self):
        self.state = self.state.next_state("occupy")

    def cancel_reservation(self):
        self.state = self.state.next_state("cancel_reservation")

    def request_bill(self):
        self.state = self.state.next_state("request_bill")

    def reopen(self):
        self.state = self.state.next_state("reopen")

    def finish_service(self, *, invoice_paid: bool):
        self.state = self.state.next_state("finish_service", privileged=invoice_paid)

    def clean(self):
        self.state = self.state.next_state("clean")


class OrderedState(State):
    def next_state(self, event, *, privileged=False):
        if event == "prepare":
            return PreparingState()
        if event == "ready":
            return ReadyState()
        if event == "unavailable":
            return UnavailableState()
        if event == "cancel":
            return CancelledState()
        return self.reject(event)


class PreparedItemState(State):
    def next_state(self, event, *, privileged=False):
        if event == "cancel":
            if not privileged:
                raise PermissionError("Cần Quản lý hoặc Chủ quán duyệt hủy.")
            return CancelledState()
        return self.reject(event)


class PreparingState(PreparedItemState):
    def next_state(self, event, *, privileged=False):
        if event == "ready":
            return ReadyState()
        if event == "unavailable":
            return UnavailableState()
        return super().next_state(event, privileged=privileged)


class ReadyState(PreparedItemState):
    def next_state(self, event, *, privileged=False):
        if event == "serve":
            return ServedState()
        return super().next_state(event, privileged=privileged)


class ServedState(PreparedItemState):
    pass


class UnavailableState(State):
    def next_state(self, event, *, privileged=False):
        if event == "cancel":
            return CancelledState()
        return self.reject(event)


class CancelledState(State):
    def next_state(self, event, *, privileged=False):
        return self.reject(event)


class OrderItemContext:
    def __init__(self):
        self.state: State = OrderedState()

    def transition(self, event: str):
        self.state = self.state.next_state(event)

    def cancel(self, role: str):
        self.state = self.state.next_state(
            "cancel", privileged=role in {"MANAGER", "OWNER"}
        )


table = TableContext()
table.reserve()
table.occupy()
table.request_bill()
table.reopen()
assert isinstance(table.state, OccupiedState)
table.request_bill()
table.finish_service(invoice_paid=True)
table.clean()
assert isinstance(table.state, AvailableState)

item = OrderItemContext()
item.transition("prepare")
try:
    item.cancel("WAITER")
except PermissionError:
    assert isinstance(item.state, PreparingState)
else:
    raise AssertionError("Phục vụ đã được phép hủy món đang chế biến.")
item.cancel("MANAGER")
assert isinstance(item.state, CancelledState)

another_item = OrderItemContext()
another_item.transition("ready")
another_item.transition("serve")
assert isinstance(another_item.state, ServedState)
```

**Lợi ích và đối chiếu.** SRP giao điều kiện chuyển tiếp cho lớp trạng thái. OCP cho phép thêm hành vi qua lớp mới và sửa tại các chuyển tiếp có liên quan. Mã chạy lưu trạng thái bằng chuỗi, dùng `transition_kds_status()` và `cancel_item_with_rules()` cho món, cùng `seat_table()`, `finish_service()` và `mark_table_clean()` cho bàn. Ví dụ minh họa cơ chế đa hình và để thao tác ghi kho, audit, commit tại Control. Nhánh giải phóng bàn không có món trong phiên được xử lý riêng trong `finish_service()` của ứng dụng.

[Trạng thái món](../webapp/app/services/order_service.py) · [Trạng thái bàn](../webapp/app/routers/tables_shifts.py)

### 3.2. Factory Method – Tạo bộ xử lý thanh toán

**Bối cảnh.** Tiền mặt cần kiểm tra tiền khách đưa và tính tiền thừa. Chuyển khoản cần ghi tham chiếu ngân hàng. Thẻ cần ghi mã chuẩn chi. Luồng kiểm tra số tiền hóa đơn và gọi bộ xử lý có thể dùng chung.

**Cấu trúc lớp.** `PaymentFactory` là Creator, giữ quy trình chung `record_payment()` và khai báo factory method `create_processor()`. Ba Creator con ghi đè factory method để tạo đúng Product. `PaymentProcessor` là giao diện Product. `CashPaymentProcessor`, `VietQRPaymentProcessor` và `CardPaymentProcessor` xử lý dữ liệu của từng kênh và trả `PaymentReceipt`.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class PaymentReceipt:
    method: str
    amount: int
    reference: str = ""
    change: int = 0


class PaymentProcessor(ABC):
    @abstractmethod
    def confirm(self, amount: int, cash: int, reference: str) -> PaymentReceipt:
        raise NotImplementedError


class CashPaymentProcessor(PaymentProcessor):
    def confirm(self, amount, cash, reference):
        if cash < amount:
            raise ValueError("Khách đưa chưa đủ tiền.")
        return PaymentReceipt("CASH", amount, change=cash - amount)


class ReferencedPaymentProcessor(PaymentProcessor):
    method: str

    def confirm(self, amount, cash, reference):
        reference = reference.strip()
        if not reference:
            raise ValueError(f"Cần mã tham chiếu cho {self.method}.")
        return PaymentReceipt(self.method, amount, reference=reference)


class VietQRPaymentProcessor(ReferencedPaymentProcessor):
    method = "VIETQR"


class CardPaymentProcessor(ReferencedPaymentProcessor):
    method = "CARD"


class PaymentFactory(ABC):
    @abstractmethod
    def create_processor(self) -> PaymentProcessor:
        raise NotImplementedError

    def record_payment(
        self, amount: int, *, cash: int = 0, reference: str = ""
    ) -> PaymentReceipt:
        if amount < 0:
            raise ValueError("Tổng tiền phải từ 0 đồng trở lên.")
        return self.create_processor().confirm(amount, cash, reference)


class CashPaymentFactory(PaymentFactory):
    def create_processor(self):
        return CashPaymentProcessor()


class VietQRPaymentFactory(PaymentFactory):
    def create_processor(self):
        return VietQRPaymentProcessor()


class CardPaymentFactory(PaymentFactory):
    def create_processor(self):
        return CardPaymentProcessor()


payment_factories = {
    "CASH": CashPaymentFactory(),
    "VIETQR": VietQRPaymentFactory(),
    "CARD": CardPaymentFactory(),
}
assert payment_factories["CASH"].record_payment(90_000, cash=100_000).change == 10_000
assert payment_factories["VIETQR"].record_payment(
    90_000, reference="DEMO-QR-01"
).reference == "DEMO-QR-01"
assert payment_factories["CARD"].record_payment(
    90_000, reference="DEMO-POS-01"
).method == "CARD"


class EWalletPaymentProcessor(ReferencedPaymentProcessor):
    method = "E_WALLET"


class EWalletPaymentFactory(PaymentFactory):
    def create_processor(self):
        return EWalletPaymentProcessor()


payment_factories["E_WALLET"] = EWalletPaymentFactory()
wallet_payment = payment_factories["E_WALLET"].record_payment(
    90_000, reference="DEMO-WALLET-01"
)
assert wallet_payment.method == "E_WALLET"
assert wallet_payment.reference == "DEMO-WALLET-01"
```

**Lợi ích và đối chiếu.** Phương thức tạo Product thay đổi qua Creator con, còn `record_payment()` được tái sử dụng. OCP áp dụng tại Creator và các bộ xử lý cũ khi thêm ví ở điểm đăng ký. DIP giữ luồng chung phụ thuộc giao diện `PaymentProcessor`. Ví dụ yêu cầu mã tham chiếu cho riêng các kênh phi tiền mặt và chỉ ghi nhận khoản thu do người dùng xác nhận. Mã chạy dùng nhánh `method == "CASH"` trong `pay_invoice()`, còn `PaymentCreateRequest` chỉ nhận `CASH`, `VIETQR`, `CARD`. Khi đưa ví mới vào sản phẩm, schema, UI và quy trình đối soát cũng cần nhận phương thức đó.

[Dịch vụ ghi nhận thanh toán](../webapp/app/services/billing_service.py) · [Schema thanh toán](../webapp/app/schemas/pos.py)

### 3.3. Strategy – Tính chiết khấu

**Bối cảnh.** Voucher có phần trăm, trần và ngưỡng tối thiểu. Giờ vàng chỉ giảm bia trong khung 16:00 đến trước 18:00 theo giờ địa phương. Bồi hoàn sử dụng khoản tiền đã duyệt của sự cố. Billing cần thay thế được cách tính mà vẫn bảo đảm tổng cuối từ 0 đồng trở lên.

**Cấu trúc lớp.** `DiscountStrategy` nhận đầu vào `BillingFacts` chứa tạm tính, tiền bia đủ điều kiện và giờ tại quán. `PercentageVoucherStrategy`, `HappyHourStrategy` và `IssueCompensationStrategy` triển khai các quy tắc. `BillingCalculator` nhận strategy qua constructor, giới hạn kết quả và trả tạm tính, chiết khấu, tổng. Nếu chính sách cho phép áp nhiều ưu đãi, có thể thêm strategy tổng hợp quy định rõ thứ tự, căn cứ tính và trần.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import time
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True)
class BillingFacts:
    subtotal: int
    eligible_beer_total: int
    local_time: time

    def __post_init__(self):
        if not 0 <= self.eligible_beer_total <= self.subtotal:
            raise ValueError("Tiền bia phải thuộc khoảng từ 0 đến tạm tính.")


def percentage_of(amount: int, rate: Decimal) -> int:
    discount = Decimal(amount) * rate / Decimal(100)
    return int(discount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


class DiscountStrategy(ABC):
    @abstractmethod
    def compute(self, facts: BillingFacts) -> int:
        raise NotImplementedError


@dataclass(frozen=True)
class PercentageVoucherStrategy(DiscountStrategy):
    rate: Decimal
    minimum_subtotal: int
    cap: int | None = None

    def compute(self, facts):
        if facts.subtotal < self.minimum_subtotal:
            return 0
        discount = percentage_of(facts.subtotal, self.rate)
        return min(discount, self.cap) if self.cap is not None else discount


class HappyHourStrategy(DiscountStrategy):
    def compute(self, facts):
        if time(16, 0) <= facts.local_time < time(18, 0):
            return percentage_of(facts.eligible_beer_total, Decimal("15"))
        return 0


@dataclass(frozen=True)
class IssueCompensationStrategy(DiscountStrategy):
    approved_amount: int

    def compute(self, facts):
        return self.approved_amount


@dataclass(frozen=True)
class BillAmount:
    subtotal: int
    discount: int
    total: int


class BillingCalculator:
    def __init__(self, strategy: DiscountStrategy):
        self.strategy = strategy

    def calculate(self, facts: BillingFacts) -> BillAmount:
        discount = max(0, min(facts.subtotal, self.strategy.compute(facts)))
        return BillAmount(facts.subtotal, discount, facts.subtotal - discount)


facts = BillingFacts(300_000, 120_000, time(17, 30))
voucher = PercentageVoucherStrategy(Decimal("10"), 200_000, 25_000)
assert BillingCalculator(voucher).calculate(facts).total == 275_000
happy_hour = BillingCalculator(HappyHourStrategy())
assert happy_hour.calculate(facts).discount == 18_000
assert happy_hour.calculate(BillingFacts(300_000, 120_000, time(18, 0))).discount == 0
assert BillingCalculator(IssueCompensationStrategy(320_000)).calculate(facts).total == 0
```

**Lợi ích và đối chiếu.** DIP giữ bộ tính tiền phụ thuộc giao diện `DiscountStrategy`. SRP giao từng quy tắc cho một chiến lược riêng để kiểm thử giờ biên, trần và ngưỡng độc lập. Trong mã chạy, `_calc_promo_discount()` phân nhánh `PERCENT` và `FIXED`. Hai hàm `request_bill_for_order()` và `apply_promo_to_invoice()` cộng bồi hoàn từ sự cố `RESOLVED`. Happy Hour và lớp Strategy là phần thiết kế mở rộng. Ví dụ dùng `Decimal` và làm tròn nửa lên theo VNĐ. Khi áp dụng mẫu vào phiên bản dùng `Float` cùng `round()`, nhóm cần thống nhất cách làm tròn.

[Dịch vụ chiết khấu và bồi hoàn](../webapp/app/services/billing_service.py)

### 3.4. Observer – Phân phối sự kiện cho KDS và POS

**Bối cảnh.** Sau khi hệ thống ghi thành công một lượt gọi, Bar và Bếp chỉ nhận dòng thuộc trạm. Phục vụ cần nhận tin khi có món `READY`. Mô hình đăng ký quan sát cho phép thêm nơi nhận mà giữ nguyên bộ phát sự kiện.

**Cấu trúc lớp.** `OrderSubject` quản lý đăng ký và chuyển `OrderEvent` sang giao diện `OrderObserver`. `BarStationObserver` và `KitchenStationObserver` lọc sự kiện ticket theo trạm. `WaiterPosObserver` lọc sự kiện món sẵn sàng. Control gọi bộ phát sau khi lưu thành công lượt hoặc chuyển trạng thái món.

```python
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TicketLine:
    table_code: str
    round_no: int
    station: str
    item: str
    quantity: int


@dataclass(frozen=True)
class OrderEvent:
    kind: str
    ticket: TicketLine


class OrderObserver(Protocol):
    def update(self, event: OrderEvent) -> None:
        raise NotImplementedError


class StationObserver:
    station: str

    def __init__(self):
        self.tickets: list[TicketLine] = []

    def update(self, event: OrderEvent) -> None:
        if event.kind == "ORDER_SUBMITTED" and event.ticket.station == self.station:
            self.tickets.append(event.ticket)


class BarStationObserver(StationObserver):
    station = "BAR"


class KitchenStationObserver(StationObserver):
    station = "KITCHEN"


class WaiterPosObserver:
    def __init__(self):
        self.ready_items: list[TicketLine] = []

    def update(self, event: OrderEvent) -> None:
        if event.kind == "ITEM_READY":
            self.ready_items.append(event.ticket)


class OrderSubject:
    def __init__(self):
        self.observers: list[OrderObserver] = []

    def subscribe(self, observer: OrderObserver) -> None:
        if observer not in self.observers:
            self.observers.append(observer)

    def unsubscribe(self, observer: OrderObserver) -> None:
        self.observers.remove(observer)

    def notify(self, event: OrderEvent) -> None:
        for observer in tuple(self.observers):
            observer.update(event)

    def order_submitted(self, tickets: list[TicketLine]) -> None:
        for ticket in tickets:
            self.notify(OrderEvent("ORDER_SUBMITTED", ticket))

    def item_ready(self, ticket: TicketLine) -> None:
        self.notify(OrderEvent("ITEM_READY", ticket))


subject = OrderSubject()
bar = BarStationObserver()
kitchen = KitchenStationObserver()
waiter = WaiterPosObserver()
for observer in (bar, kitchen, waiter):
    subject.subscribe(observer)

beer = TicketLine("T1-01", 1, "BAR", "Bia hơi", 2)
squid = TicketLine("T1-01", 1, "KITCHEN", "Mực nướng", 1)
subject.order_submitted([beer, squid])
assert bar.tickets == [beer]
assert kitchen.tickets == [squid]

subject.item_ready(beer)
assert waiter.ready_items == [beer]

subject.unsubscribe(waiter)
subject.item_ready(squid)
assert waiter.ready_items == [beer]
```

**Lợi ích và đối chiếu.** OCP cho phép đăng ký thêm bảng điều phối hoặc báo cáo theo giao diện chung. DIP tách bộ phát khỏi lớp giao diện cụ thể. Ví dụ thông báo đồng bộ trong một tiến trình và giữ dữ liệu trong bộ nhớ. Ứng dụng thực tế ghi `Notification` cùng nghiệp vụ qua `push_notification()`. SPA đọc lại qua HTTP với chu kỳ polling khoảng 25 giây và KDS tải các dòng món qua API. Nếu chuyển sang phát sự kiện qua mạng và cần giao đáng tin cậy, có thể ghi outbox cùng giao dịch, phát sau commit và dùng mã sự kiện để bên nhận loại trùng.

[Ghi thông báo](../webapp/app/services/audit_service.py) · [Điểm phát sinh sự kiện nghiệp vụ](../webapp/app/services/order_service.py) · [Polling của SPA](../webapp/app/static/js/main.js)

## 4. Sơ đồ gói và thiết kế phân hệ

### 4.1. Sơ đồ ba tầng

Các tên `AuthView` đến `CustomerView` biểu thị các mô-đun hiển thị của một SPA. `AuthService` là tên gói logic của chức năng xác thực, hiện thực trong router đăng nhập và `core/security.py`. Các gói Service khác trên sơ đồ ánh xạ đến mô-đun Python hiện có. API, phân quyền và các nghiệp vụ viết trực tiếp trong router thuộc tầng dịch vụ tại ranh giới HTTP.

```mermaid
flowchart TB
    subgraph PRESENT["Presentation Layer"]
        AUTHV["AuthView"] --> CLIENT["SPA API Client"]
        OWNER["OwnerView"] --> CLIENT
        MANAGER["ManagerView"] --> CLIENT
        WAITER["WaiterView"] --> CLIENT
        KDS["KitchenBarView"] --> CLIENT
        CASHIER["CashierView"] --> CLIENT
        CUSTOMER["CustomerView"] --> CLIENT
    end
    subgraph BUSINESS["Business Service Layer"]
        API["FastAPI Routers"]
        AUTH["AuthService"]
        ORD["OrderService - Goi mon, KDS va diem NV12"]
        BILL["BillingService - VietQR demo va PDF ReportLab A5"]
        INV["InventoryService - Dinh muc BOM va ton kho"]
        AUDIT["AuditService - Kiem toan va thong bao"]
    end
    subgraph DATA["Data Access Layer"]
        ORM["20 SQLAlchemy 2.0 ORM Models"]
        SESSION["SQLAlchemy Engine va SessionLocal"]
        SQLITE["SQLite WAL va Foreign Keys"]
    end
    CLIENT -->|REST JSON| API
    API --> AUTH
    API --> ORD
    API --> BILL
    API --> INV
    API --> AUDIT
    BILL --> ORD
    BILL --> AUDIT
    ORD --> INV
    ORD --> AUDIT
    INV --> AUDIT
    API --> ORM
    AUTH --> ORM
    ORD --> ORM
    BILL --> ORM
    INV --> ORM
    AUDIT --> ORM
    ORM --> SESSION
    SESSION --> SQLITE
```

### 4.2. Ranh giới phân hệ

| Tầng hoặc phân hệ | Trách nhiệm | Điểm vào và triển khai |
| --- | --- | --- |
| Trình diễn | `AuthView` đăng nhập, đăng ký và hiển thị lỗi. `OwnerView` quản trị và xem báo cáo tài chính. `ManagerView` phân ca, phân bàn, xử lý ngoại lệ. `WaiterView` đón khách, gọi và bưng món. `KitchenBarView` điều phối hai trạm. `CashierView` lập, thu, in bill và bàn giao. `CustomerView` đặt bàn, tự gọi món, yêu cầu chăm sóc và xem hóa đơn. | `static/js/views/`, `static/js/main.js` chọn renderer theo role, `api.js` gửi JSON và JWT sang API. Màn hình định kỳ đọc API để làm mới trạng thái. |
| Xác thực và quản trị | Đăng nhập, PBKDF2 cho mật khẩu, phát và xác minh JWT, kiểm tra tài khoản hoạt động và áp quyền vai trò cho endpoint. SPA chọn màn hình theo vai trò. Máy chủ kiểm tra quyền ở API. | `routers/auth.py`, `routers/admin_users.py`, `core/security.py`, gồm `get_current_user()` và `require_roles()`. |
| Bàn, ca và đặt trước | Mở bàn và đơn ban đầu, phân bàn, nhận ca, thống kê khi giao ca, kết thúc phục vụ và dọn bàn theo trình tự. | `routers/tables_shifts.py` với API bàn, đặt bàn và ca trực. Router dùng ORM trực tiếp cho các nghiệp vụ này. |
| Đơn hàng và KDS | Quản lý các lần gọi, định tuyến trạm theo `station`, thực thi vòng đời món, xử lý hủy theo quyền và phát thông báo. Ưu tiên NV12 chấm điểm theo món sẵn sàng, hết món, yêu cầu bàn, sự cố, bàn đang thanh toán và thời gian chờ. | `routers/orders.py`, `services/order_service.py`. `serialize_order()` tính điểm, `list_orders()` sắp theo điểm giảm dần và ID tăng dần khi hòa. |
| Thực đơn và kho | Quản lý danh mục, giá, trạng thái bán, định mức và các bút toán nhập, xuất, điều chỉnh hoặc phát sinh từ đơn. | `routers/menu_inventory.py`, `services/inventory_service.py`. Đơn gọi dịch vụ kho để cập nhật tồn và ghi lịch sử cùng giao dịch. |
| Hóa đơn và thanh toán | Chốt tiền trước khi thu, áp ưu đãi và bồi hoàn, xác nhận thanh toán, trả dữ liệu xem trước VietQR và biên lai PDF A5. | `routers/billing.py`, `services/billing_service.py`. Tái sử dụng quy tắc tính tạm tính trong `order_service.py`. |
| Kiểm toán, thông báo và báo cáo | Ghi sự kiện nghiệp vụ, tạo thông báo theo vai trò hoặc tài khoản và tổng hợp kết quả vận hành. Phản hồi tổng quan cung cấp `estimated_cogs` và `estimated_profit` cho chủ quán. Quản lý vẫn xem giá vốn món trong màn hình thực đơn. Giá vốn tổng hợp của Chủ quán ước tính từ giá vốn thực đơn hiện hành trên các dòng món của hóa đơn đã thu. `top_items` của Quản lý chỉ trả số lượng và doanh thu trước giảm giá. | `services/audit_service.py`, `routers/reports.py`, `routers/admin_users.py` cung cấp truy vấn nhật ký cho chủ quán. |
| Truy xuất dữ liệu | Ánh xạ 20 bảng, xây dựng Engine, tạo session và cấu hình tính toàn vẹn tham chiếu, WAL. Việc ghi dữ liệu đi qua session SQLAlchemy. | `models/`, `core/database.py`. `get_db()` cấp và đóng session, commit do router hoặc dịch vụ thực hiện. SQLite WAL cho phép đọc song song với ghi và vẫn điều phối từng writer. |

### 4.3. Ràng buộc phụ thuộc

1. Trình diễn phụ thuộc vào hợp đồng API qua HTTP, gồm nhiệm vụ gửi dữ liệu qua `apiFetch()` và hiển thị kết quả. Các view truy xuất dữ liệu qua hợp đồng này.
2. Tầng dịch vụ phụ thuộc vào các thực thể và session của tầng dữ liệu. Router ở đầu tầng dịch vụ áp schema, quyền và điều phối Service, hoặc thực thi truy vấn ORM cho nghiệp vụ được cài trực tiếp. Mô hình truy xuất dùng SQLAlchemy với session cấp theo yêu cầu.
3. Các phụ thuộc giữa dịch vụ được định hướng như trên sơ đồ. Billing tái sử dụng phép tính tạm từ Order. Order gọi Inventory để trừ hoặc hoàn. Billing, Order và Inventory có thể gọi Audit. Audit chỉ ghi thực thể và thông báo, kết thúc chuỗi gọi ở tầng dữ liệu.
4. Kiến trúc trình bày các phụ thuộc nghiệp vụ, còn `app/main.py` lắp ghép router, static SPA và khởi tạo ứng dụng. Lỗi hoặc kết quả từ tầng dưới được trả dọc theo lời gọi. Duy trì hướng của đồ thị khi bổ sung tính năng để các gói không tạo vòng phụ thuộc.

[Điểm lắp ghép FastAPI](../webapp/app/main.py) · [Các view của SPA](../webapp/app/static/js/views) · [Danh sách module dịch vụ](../webapp/app/services) · [Cấu hình session và SQLite](../webapp/app/core/database.py)
