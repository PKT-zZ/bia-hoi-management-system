# Kịch bản demo bảo vệ đồ án MI3120

**Hệ thống Quản lý và Phục vụ Quán Bia Hơi Phố Cổ (Lạc Viên)**  
**Thời lượng trình diễn trực tiếp** 6 phút 30 giây, trong khung 5–7 phút. Phần vấn đáp thực hiện sau demo.

Kịch bản theo một bàn từ nhận khách, gọi món hai lượt, chế biến song song đến thanh toán, đóng bàn và bàn giao ca. Ba người có thể chia vai thành người thuyết trình, người điều khiển trình duyệt và người theo dõi thời gian kiêm mở video dự phòng.

## 1. Chuẩn bị trước giờ bảo vệ

### 1.1. Môi trường và máy chủ

- [ ] Mở PowerShell ở thư mục gốc dự án. Dùng Python 3.10 trở lên. Chạy các lệnh kiểm tra sau và cài thư viện trước buổi bảo vệ nếu thiếu.
- [ ] Đối chiếu cổng 8000. Lệnh `Get-NetTCPConnection` trả về dòng kết quả nếu có tiến trình đang lắng nghe trên cổng đó. Dừng máy chủ demo cũ bằng **Ctrl+C** trong cửa sổ đã khởi chạy máy chủ. Phần 5 có cách đổi cổng khi ứng dụng khác đang dùng cổng 8000.
- [ ] Sau khi tạo dữ liệu B01 tại mục 1.2, khởi động trong **cùng cửa sổ PowerShell** để máy chủ đọc đúng `BIAHOI_DB_PATH`. Có thể chạy `.\Chay_Web_BiaHoi.bat` hoặc `python webapp/run.py`. File BAT tự mở trình duyệt ở cổng 8000. Giữ cửa sổ server mở trong toàn bộ demo.
- [ ] Mở `http://127.0.0.1:8000/api/health`. Kết quả cần có `"status":"ok"`. Kiểm tra cả `http://localhost:8000` và `http://127.0.0.1:8000` trên chính máy trình chiếu.

```powershell
python --version
python -c "import fastapi, uvicorn, sqlalchemy, pydantic, reportlab, PIL"
# Cài trước giờ bảo vệ nếu kiểm tra import báo thiếu gói.
python -m pip install -r webapp/requirements.txt
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
```

### 1.2. Bộ dữ liệu B01 dùng riêng cho trình diễn

Dữ liệu gốc dùng mã bàn `T1-03` cho bàn trống trong nhà, bán ca bia 1,5 lít, chuyển lạc về `KITCHEN` và có món Bê tái chanh. Đoạn chuẩn bị dưới đây khởi tạo một cơ sở dữ liệu tạm cho kịch bản B01, bổ sung đúng định lượng 2 lít và đúng trạm, đồng thời chuyển đơn mẫu đang mở của `khachhang` ở T1-01 thành đơn của khách vãng lai trong bản demo. Giữ đơn hoạt động và lịch sử của các bàn mẫu để thể hiện NV12, số liệu bàn giao và dashboard. Bàn B01 bắt đầu ở `AVAILABLE` và chưa có người phụ trách. Mỗi lần tổng duyệt, dừng server và chạy lại đoạn này để lấy tệp SQLite mới.

```powershell
$env:BIAHOI_DB_PATH = Join-Path ([System.IO.Path]::GetTempPath()) (
    "biahoi-demo-{0}.db" -f [guid]::NewGuid().ToString("N")
)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
@'
import sys
from pathlib import Path

sys.path.insert(0, str(Path("webapp").resolve()))

from app.core.database import SessionLocal, engine
from app.models import Category, DiningTable, Ingredient, MenuItem, Order, RecipeItem, User, Zone
from app.seed import init_db_and_seed

with SessionLocal() as db:
    init_db_and_seed(db, engine)
    zone = db.query(Zone).filter_by(name="Trong nhà - Tầng 1").one()
    db.add(DiningTable(zone_id=zone.id, code="B01", name="Bàn demo B01", capacity=4))
    customer = db.query(User).filter_by(username="khachhang").one()
    demo_table = db.query(DiningTable).filter_by(code="T1-01").one()
    active_seed_order = db.query(Order).filter_by(
        table_id=demo_table.id, customer_id=customer.id, status="OPEN"
    ).one()
    active_seed_order.customer_id = None

    beef = Ingredient(
        name="Bò và măng (demo)", unit="phần",
        stock_qty=20, min_threshold=4, unit_cost=90000,
    )
    db.add(beef)
    db.flush()

    beer = db.query(Ingredient).filter_by(name="Bom Bia Hơi Hà Nội (Lít)").one()
    peanuts = db.query(Ingredient).filter_by(name="Lạc tươi / rang").one()
    demo_menu = (
        ("Ca bia Hà Nội 2L", "Bia hơi & Đồ uống", "BAR", 50000, "Ca", 3, beer, 2.0),
        ("Lạc luộc (demo BAR)", "Món nhậu nhanh", "BAR", 25000, "Đĩa", 3, peanuts, 1.0),
        ("Bò xào măng", "Món nóng & Đặc sản", "KITCHEN", 150000, "Đĩa", 8, beef, 1.0),
    )
    for name, category_name, station, price, unit, minutes, ingredient, quantity in demo_menu:
        category = db.query(Category).filter_by(name=category_name).one()
        item = MenuItem(
            category_id=category.id, name=name, station=station, price=price,
            cost_price=ingredient.unit_cost * quantity, unit=unit, prep_minutes=minutes,
        )
        db.add(item)
        db.flush()
        db.add(RecipeItem(
            menu_item_id=item.id, ingredient_id=ingredient.id, quantity_needed=quantity
        ))
    db.commit()
    print("B01 demo ready; beer stock:", beer.stock_qty)
'@ | python -X utf8 -
if ($LASTEXITCODE -ne 0) { throw "Demo database preparation failed." }
```

Dòng `B01 demo ready; beer stock: 185.0` xác nhận đã khởi tạo xong. Khởi động máy chủ như mục 1.1. Kết quả đầu ca cần có **185 lít** tại dòng **Bom Bia Hơi Hà Nội (Lít)**. Giữ nguyên món có sẵn **Mực một nắng nướng sa tế** và voucher `BIAHOI10`. Chỉ thao tác trên B01 khi ghi hình.

| Lượt | Món trên màn hình | Trạm | Số lượng | Đơn giá |
| --- | --- | --- | ---: | ---: |
| 1 | Ca bia Hà Nội 2L | `BAR` | 2 | 50.000 đ/ca |
| 1 | Lạc luộc (demo BAR) | `BAR` | 1 | 25.000 đ/đĩa |
| 1 | Bò xào măng | `KITCHEN` | 1 | 150.000 đ/đĩa |
| 1 | Mực một nắng nướng sa tế | `KITCHEN` | 1 | 210.000 đ/con |
| 2 | Ca bia Hà Nội 2L | `BAR` | 1 | 50.000 đ/ca |

### 1.3. Cửa sổ, tài khoản và dữ liệu đã đăng nhập

SPA lưu token vào `localStorage` theo origin. Cấu hình dưới đây dùng hai hostname trên một máy chủ và tách vùng lưu trữ giữa Chrome, Edge thường và Edge InPrivate. Dùng đúng hostname đã đăng nhập khi chuyển vai. Nếu máy có một trình duyệt, dùng các hồ sơ trình duyệt độc lập tương ứng ba cửa sổ.

| Cửa sổ | Tab | Địa chỉ | Vai trò | Tên đăng nhập | Mật khẩu demo |
| --- | --- | --- | --- | --- | --- |
| 1, Chrome thường | A | `http://localhost:8000` | Quản lý | `quanly` | `123456` |
| 1, Chrome thường | B | `http://127.0.0.1:8000` | Thu ngân | `thungan` | `123456` |
| 2, Edge thường | C | `http://localhost:8000` | Phục vụ | `phucvu1` | `123456` |
| 2, Edge thường | D | `http://127.0.0.1:8000` | Bếp & Quầy | `bepquay` | `123456` |
| 3, Edge InPrivate | E | `http://localhost:8000` | Khách hàng | `khachhang` | `123456` |
| 3, Edge InPrivate | F | `http://127.0.0.1:8000` | Chủ quán | `chuquan` | `123456` |

- [ ] Mở tab A → **Ca trực & Phân bàn (NV01)**. Kiểm tra B01 có nhãn **Trống** và chưa gán phục vụ. Chừa màn hình bảng phân bàn ở vị trí B01.
- [ ] Mở tab C → **Sơ đồ Bàn & Ưu tiên (NV12)**, tab D → **Bảng KDS 2 Trạm (NV05 / NV06)** và tab B → **Chờ thanh toán & Thu tiền (NV13/NV14)**.
- [ ] Để tab E xuất hiện B01 khi đến lượt khách gọi món, đặt trước bằng chính tài khoản `khachhang`. Vào **Đặt bàn trước**, chọn **B01 — Bàn demo B01**, để tên **Đỗ Minh Quân**, số điện thoại `0912345678` và `4` khách. Nhập ngày giờ dự kiến theo định dạng `YYYY-MM-DD HH:MM`, chọn một giờ trong tương lai theo giờ Việt Nam, ghi chú `Demo MI3120` rồi bấm **Xác nhận đặt bàn**. B01 chuyển từ xanh lá **Trống** sang xanh lam **Đã đặt trước**. Về **Bàn của tôi & Tự gọi món QR**, giữ nguyên phiếu chờ phục vụ check-in. Luồng này dùng cổng khách hàng mô phỏng việc gọi món tại bàn, còn phiếu đặt liên kết đơn với tài khoản khách khi phục vụ nhận khách.
- [ ] Ở tab F, mở **Kho Bom Bia & Nguyên liệu**, kiểm tra 185 lít và giữ sẵn tab. Thử PDF một hóa đơn mẫu từ tab B → **Hóa đơn đã thu & In PDF** → **Xuất PDF**, rồi quay lại hàng chờ. Kiểm tra chữ có dấu và tải biên lai bằng trình xem PDF của trình duyệt khi cần lưu tệp. Các font được bộ sinh PDF dùng trên Windows là Arial thường và Arial đậm.
- [ ] Trước lúc bắt đầu tính giờ, tại tab B vào **Chốt két & Giao ca (NV17)** và bàn giao ca mẫu đang hoạt động. Giữ số tiền gợi ý **2.460.000 đ** trong dữ liệu mới. Bước này giải phóng ca để phục vụ nhận **Ca tối bảo vệ** sau khi quản lý tạo ở mốc 0:00.
- [ ] Ghi một lượt tổng duyệt thành MP4, kèm cảnh hai trạm KDS, 403, PDF, Audit và bàn giao. Lưu video và ảnh PDF mẫu trên ổ cục bộ, chép một bản sang USB, thử phát video không cần mạng và đánh dấu thời điểm của từng cảnh. Sau tổng duyệt, tạo lại dữ liệu sạch với mục 1.2 rồi đặt trước B01 lại theo checklist.
- [ ] Dùng **Làm mới** trong app khi vừa thao tác ở tab khác. Polling của SPA chạy mỗi 25 giây khi không có hộp thoại và không đang nhập liệu. Khi chuẩn bị qua nhiều tab, kiểm tra tên vai trò ở góc trên và tránh để cửa sổ in che tab thao tác.

Các nhãn thao tác trong checklist và kịch bản lấy từ thành phần [Phục vụ](../webapp/app/static/js/views/waiterView.js), [Khách hàng](../webapp/app/static/js/views/customerView.js), [Thu ngân](../webapp/app/static/js/views/cashierView.js) và [cấu hình phiên trình duyệt](../webapp/app/static/js/api.js).

## 2. Kịch bản Golden Path trong 6 phút 30 giây

### 0:00–1:00 · Phân ca và đón khách

| Mốc | Tab | Thao tác | Kết quả trên màn hình |
| --- | --- | --- | --- |
| 0:00–0:20 | A · Quản lý | Trong **Ca trực & Phân bàn (NV01)**, bấm **+ Tạo ca trực mới**. Nhập **Ca tối bảo vệ**, ngày demo, khung **17:30 - 23:30**, khu vực **Trong nhà - Tầng 1**, két đầu ca `1500000`. Bấm **Lưu ca làm việc**. | Ca xuất hiện ở trạng thái `SCHEDULED`. |
| 0:20–0:32 | A · Quản lý | Tại B01, chọn **Lê Văn Tuấn** trong ô **Phục vụ phụ trách**. | B01 được gán cho `phucvu1`. |
| 0:32–0:45 | C · Phục vụ | Mở **Nhận ca / Bàn giao (NV01/NV17)**, tìm **Ca tối bảo vệ**, bấm **Nhận ca ngay (NV01)**. | Ca chuyển `ACTIVE`, hiện tên người trực. |
| 0:45–1:00 | C · Phục vụ | Vào **Sơ đồ Bàn & Ưu tiên (NV12)**, chọn **Trong nhà - Tầng 1**, bấm **Nhận khách (NV02)** trên B01 có dòng đặt trước. Giữ `4` khách, bấm **Xác nhận nhận khách & Mở Order**. | B01 đổi từ xanh lam **Đã đặt trước** sang vàng hổ phách **Đang phục vụ** (`OCCUPIED`). Phiếu đặt là `CHECKED_IN`, POS tự mở đúng B01 với đơn `OPEN`. |

### 1:00–2:30 · Gọi món lượt 1, tách KDS và trừ kho

| Mốc | Tab | Thao tác | Kết quả trên màn hình |
| --- | --- | --- | --- |
| 1:00–1:35 | C · Phục vụ | Trong **Gọi món & Phục vụ bàn (POS)**, kiểm tra ô chọn đơn hiện **Bàn B01**. Tìm từng tên theo bảng món tại mục 1.2 và bấm **+ Thêm**. Với ca bia bấm **+ Thêm** hai lần hoặc tăng số lượng trong giỏ. Kiểm tra 4 dòng với 5 phần, tạm tính `485.000 đ` rồi bấm **Gửi gọi món** ở cuối giỏ. | Sau gửi, dòng món đều mang **Lượt 1** và **Đã đặt** (`ORDERED`). Nhãn nút ở lần gửi đầu có thể ghi **Lượt 2** vì giao diện cộng 1 vào `current_round` khởi tạo. Máy chủ gán lượt đầu dựa trên đơn chưa có món. |
| 1:35–1:58 | D · Bếp & Quầy | Bấm **Làm mới** tại **Bảng KDS 2 Trạm (NV05 / NV06)**. Chỉ vào các phiếu mang mã B01. | **Quầy Bia Hơi & Đồ Uống (BAR)** có bia và lạc. **Bếp Nhậu (KITCHEN)** có bò và mực. Mỗi phiếu hiện mã bàn, lượt, số lượng và trạng thái. |
| 1:58–2:30 | F · Chủ quán → D · Bếp & Quầy | Trong **Kho Bom Bia & Nguyên liệu**, bấm **Làm mới** và chỉ dòng bom bia còn **181 lít**. Cuộn đến **Biến động Nhập / Xuất / Tự động trừ bán**, tìm dòng bom bia loại `ORDER_DEDUCT` với biến động `-4` lít và ghi chú xuất bán hai ca. Quay về tab D. | Hội đồng đối chiếu được kết quả ngay sau khi gửi đơn. |

### 2:30–3:30 · Chế biến và bưng món theo ưu tiên

| Mốc | Tab | Thao tác | Kết quả trên màn hình |
| --- | --- | --- | --- |
| 2:30–2:53 | D · Bếp & Quầy | Trên phiếu **2x Ca bia Hà Nội 2L** của B01, bấm **Nhận làm (NV05)** rồi **Báo xong / Sẵn sàng**. Với **Lạc luộc (demo BAR)** và **Bò xào măng** của B01, bấm **Báo xong / Sẵn sàng**. Với **Mực một nắng nướng sa tế**, chỉ bấm **Nhận làm (NV05)**. | Bia thể hiện đủ `ORDERED → PREPARING → READY`. Lạc và bò cũng `READY`. Mực giữ **Đang làm** (`PREPARING`) để thử quyền hủy. |
| 2:53–3:12 | C · Phục vụ | Mở **Sơ đồ Bàn & Ưu tiên (NV12)**. Bấm **Làm mới** và mở **Thông báo** nếu cần. Chỉ vào **Món sẵn sàng - B01 (NV07)** và **Hàng chờ Trả món lên bàn (NV07)**. | Có thông báo trong giao diện và ba dòng B01 đang sẵn sàng. B01 được cộng điểm ưu tiên theo số dòng `READY`. |
| 3:12–3:30 | C · Phục vụ | Đóng bảng thông báo nếu đang mở. Bấm **Đã bưng bàn** cho bia, lạc và bò của B01. Có thể bấm **Lên món (NV07)** ở dòng tương ứng trong POS. | Ba dòng chuyển **Đã lên bàn** (`SERVED`). `READY` rời hàng chờ sau khi xác nhận. |

### 3:30–4:30 · Khách gọi thêm và quản lý duyệt hủy

| Mốc | Tab | Thao tác | Kết quả trên màn hình |
| --- | --- | --- | --- |
| 3:30–3:45 | E · Khách hàng | Bấm **Làm mới** ở **Bàn của tôi & Tự gọi món QR**, kiểm tra tiêu đề **Bàn B01**. Tìm **Ca bia Hà Nội 2L**, bấm **+ Thêm** một lần rồi **Đặt thêm món vào bàn B01 (Lượt 2)**. Có thể bật chế độ mô phỏng thiết bị di động khi tổng duyệt. | Cùng đơn B01 có `current_round = 2` với một dòng bia mới. Kho bom bia còn **179 lít**. |
| 3:45–3:55 | D · Bếp & Quầy → C · Phục vụ | Ở D, bấm **Làm mới**, tìm đúng phiếu bia **B01 • Lượt 2**, bấm **Báo xong / Sẵn sàng**. Ở C, bấm **Làm mới** rồi **Đã bưng bàn** cho ca bia lượt 2. | Ca thứ ba là `SERVED`. Mực vẫn là `PREPARING`. |
| 3:55–4:12 | C · Phục vụ | Bấm **Gọi món / Đơn** của B01, chỉ dòng mực **Đang làm** và ô thao tác trống. Chiếu ảnh kiểm thử đã chuẩn bị tại mục 2.1, hoặc chạy phép thử API đã tập dượt ngay tại tab C. | Phục vụ chỉ thấy **Hủy (NV10)** ở trạng thái `ORDERED`. Máy chủ trả **HTTP 403 Forbidden** khi nhận yêu cầu hủy mực đang chế biến từ `phucvu1`. |
| 4:12–4:30 | A · Quản lý | Vào **Sự cố (NV11) & Duyệt hủy (NV10)**. Tìm **B01: 1x Mực một nắng nướng sa tế** có trạng thái `PREPARING`. Bấm **Duyệt hủy**, nhập `Khách đổi ý khi bếp đã nhận làm` và xác nhận. | `CANCELLED`, Audit có `NV10_CANCEL_OVERRIDE` và tên người duyệt. Nhánh hủy sau chế biến giữ nguyên lượng mực đã xuất. Giá mực được loại khỏi bill. |

### 4:30–5:30 · Chốt bill, xác nhận VietQR mô phỏng, xuất PDF và dọn bàn

| Mốc | Tab | Thao tác | Kết quả trên màn hình |
| --- | --- | --- | --- |
| 4:30–4:41 | B · Thu ngân | Trong **Chờ thanh toán & Thu tiền (NV13/NV14)**, bấm **Làm mới**, tìm B01 trong **Chốt tạm tính nhanh từ Bàn đang mở (NV13)**, bấm **Chốt bill NV13**. Trước khi chốt, các món bán đã được bưng và mực đã hủy. | Bill `PENDING`, B01 **Chờ thanh toán** (`PAYING`). Tạm tính `3 × 50.000 + 25.000 + 150.000 = 325.000 đ`. |
| 4:41–4:58 | B · Thu ngân | Ở thẻ B01, bấm **Thu tiền / VietQR**, chọn `BIAHOI10` và bấm **Áp mã**. Chọn **Chuyển khoản VietQR** nếu tab phương thức đang ở lựa chọn khác. Đối chiếu **Tổng thanh toán** và **Nội dung CK**. Nhập `DEMO-B01` ở ô mã tham chiếu rồi bấm **Xác nhận ĐÃ THU TIỀN (NV14)**. | Giảm `32.500 đ` và phải thu **292.500 đ**. Chuỗi dữ liệu của hình VietQR mô phỏng cập nhật theo số tiền và mã hóa đơn. Thao tác thu ngân ghi nhận thanh toán mô phỏng, dùng dữ liệu demo trong suốt buổi trình diễn. |
| 4:58–5:13 | B · Thu ngân | Chọn **Hóa đơn đã thu & In PDF**, tìm B01 theo mã vừa nhận và bấm **Xuất PDF**. Trình duyệt mở biên lai ở tab mới. Chỉ khổ A5, chữ tiếng Việt, mã chứng từ và số tiền **292.500 đ**. Nếu cần tệp, bấm nút tải trong trình xem PDF rồi quay lại các tab demo. | Hóa đơn `PAID`, phương thức `VIETQR`, tham chiếu `DEMO-B01`. |
| 5:13–5:30 | C · Phục vụ | Mở **Sơ đồ Bàn & Ưu tiên (NV12)**, bấm **Làm mới**. Ở B01, lần lượt bấm **Đóng bàn (NV15)** và **Đã dọn sạch (NV16)**. | Thu tiền đổi trạng thái đơn sang `PAID`. Đóng bàn chuyển đơn `CLOSED` và bàn **Chờ dọn** (`CLEANING`). Dọn xong đưa bàn về xanh lá **Trống** (`AVAILABLE`). |

Hình trên màn hình thu ngân được vẽ bằng SVG từ chuỗi `qr_payload`, có tính minh họa cho số tiền theo hóa đơn. Hội đồng xem xác nhận của thu ngân trên ứng dụng và không cần thao tác chuyển tiền. [Sinh dữ liệu hóa đơn và biên lai](../webapp/app/services/billing_service.py), [cách vẽ SVG](../webapp/app/static/js/utils.js).

### 5:30–6:30 · Bàn giao ca và dashboard Chủ quán

| Mốc | Tab | Thao tác | Kết quả trên màn hình |
| --- | --- | --- | --- |
| 5:30–5:54 | B · Thu ngân | Mở **Chốt két & Giao ca (NV17)**. Kiểm tra dòng **Ca hiện tại: Ca tối bảo vệ**. Với đúng bộ dữ liệu chuẩn bị, giữ **Tiền mặt kiểm đếm thực tế** là `1500000`, nhập người nhận **Quản lý ca sau**, ghi chú `B01 đã thanh toán VietQR 292.500 đ, bàn đã dọn`. Bấm **Xác nhận chốt & Bàn giao ca (NV17)**. | Két lý thuyết **1.500.000 đ** do ca này chưa thu tiền mặt. VietQR **292.500 đ** từ B01. Các khoản thu trước thời điểm nhận ca thuộc dữ liệu lịch sử. Biên bản xuất hiện trong lịch sử, ca chuyển `CLOSED`. |
| 5:54–6:07 | F · Chủ quán | Mở **Tổng quan & Lợi nhuận**, bấm **Làm mới**. Chỉ doanh thu thực thu, giá vốn và lợi nhuận gộp ước tính. | Doanh thu trong bộ dữ liệu là `1.815.900 đ`. Trường giá vốn và lợi nhuận chỉ có trong phản hồi tổng quan của Chủ quán. |
| 6:07–6:19 | F · Chủ quán | Mở **Kho Bom Bia & Nguyên liệu**, chỉ dòng **Bom Bia Hơi Hà Nội (Lít)** và hai giao dịch xuất bán 4 lít và 2 lít. | Tồn còn **179 lít**, giảm tổng **6 lít** cho 3 ca bia. |
| 6:19–6:30 | F · Chủ quán | Mở **Nhật ký hệ thống (Audit)**. Chỉ dòng `NV10_CANCEL_OVERRIDE` của Trần Thị Lan và lý do đã nhập. Có thể chỉ thêm dòng `NV17_SHIFT_HANDOVER` của Vũ Thu Hà cạnh thời điểm chốt ca. | Hội đồng đối chiếu người thao tác, vai trò, hành động, đối tượng, thời điểm và nội dung đã lưu. |

**Dấu mốc cuối demo** B01 `AVAILABLE`, đơn `CLOSED`, hóa đơn `PAID`, ca `CLOSED`, tồn bia 179 lít và có dấu vết hủy mực theo RBAC. Các bàn mẫu khác tiếp tục có thể đang phục vụ hoặc chờ thu như số liệu xuất hiện trong biên bản.

### 2.1. Chuẩn bị bằng chứng HTTP 403

Bộ kiểm thử `test_04_full_17_workflows_and_pdf_receipt` có kiểm tra quyền hủy muộn của phục vụ trả `403` và quyền quản lý trả trạng thái `CANCELLED`. Để chiếu bằng chứng trực tiếp trên B01, tập dượt phép thử dưới đây trên một lượt diễn test. Trong tab C đã đăng nhập `phucvu1`, mở **DevTools → Console** sau khi Bếp nhận làm mực và trước khi Quản lý duyệt. HTTP và thông báo lỗi được hiển thị, còn token chỉ dùng làm header cho ứng dụng cùng origin.

```javascript
(async () => {
  const token = localStorage.getItem("bia_hoi_access_token");
  const headers = new Headers({ Authorization: "Bearer " + token });
  const account = await fetch("/api/auth/me", { headers }).then((response) => response.json());
  if (account.username !== "phucvu1") {
    throw new Error("Hãy thực hiện kiểm thử tại tab Phục vụ phucvu1.");
  }
  const data = await fetch("/api/orders?status=ACTIVE", { headers })
    .then((response) => response.json());
  const order = data.orders.find((candidate) => candidate.table_code === "B01");
  const item = order?.items.find((candidate) =>
    candidate.item_name === "Mực một nắng nướng sa tế" && candidate.status === "PREPARING"
  );
  if (!item) throw new Error("B01 chưa có mực ở trạng thái PREPARING.");
  headers.set("Content-Type", "application/json");
  const response = await fetch("/api/order-items/" + item.id + "/cancel", {
    method: "POST",
    headers,
    body: JSON.stringify({ reason: "Thử quyền NV10 tại buổi demo" }),
  });
  console.log("HTTP", response.status, (await response.json()).detail);
})();
```

Có thể giữ ảnh chụp từ lượt tập để cả cảnh hủy món vừa khung 30 giây. Bản demo tiếp tục dùng màn hình Quản lý để duyệt hủy. [Bộ kiểm thử hệ thống](../webapp/tests/test_system.py), [chuyển trạng thái và quyền hủy](../webapp/app/services/order_service.py).

## 3. Sáu câu thuyết minh khi chuyển cảnh

1. **Mở ca và nhận khách.** “NV01 phân công người phụ trách bàn và NV02 ghi nhận một lần phục vụ mới. Quy tắc trạng thái xác định khi nào bàn được nhận khách và khi nào được đưa về trạng thái trống.”
2. **Gửi lượt 1.** “Trong mô hình BCE, giao diện nhận yêu cầu, lớp điều khiển xử lý lượt gọi, còn `RecipeItem` liên kết món với nguyên liệu. Hai ca có định lượng 2 lít tạo giao dịch kho giảm 4 lít.”
3. **Bếp, quầy và phục vụ.** “KDS phân phiếu theo `station`. Khi món sẵn sàng, dịch vụ lưu thông báo và hàng chờ NV12 tăng ưu tiên cho bàn có món cần bưng.”
4. **Gọi thêm và hủy món.** “Hai lượt thuộc cùng một đơn nhưng giữ lịch sử riêng ở `round_no`. Khi món đang chế biến, RBAC yêu cầu quyền Quản lý hoặc Chủ quán và ghi lại quyết định duyệt hủy.”
5. **Thanh toán.** “Hóa đơn lưu tạm tính, giảm giá và số phải thu. Mã chứng từ và số tiền được đưa vào dữ liệu hiển thị VietQR mô phỏng, còn biên lai A5 đọc từ hóa đơn đã ghi nhận.”
6. **Bàn giao và kiểm toán.** “Biên bản giữ số bàn mở, món chờ và kết quả đối soát tiền. Chủ quán xem báo cáo chi phí ước tính và truy vết ai đã duyệt hủy mực.”

## 4. Sáu câu hỏi vấn đáp và câu trả lời mẫu

### 4.1. Vì sao không tách “Kiểm tra bàn trống” thành Use Case `«include»`?

Mục tiêu của phục vụ là đón khách và mở phiên phục vụ. Kiểm tra trạng thái bàn là bước bắt buộc của luồng nhận khách, được thể hiện bằng điều kiện rẽ nhánh trong đặc tả và bởi lớp điều khiển trong BCE. Bàn `AVAILABLE` có thể nhận khách, bàn `RESERVED` đi theo nhánh nhận khách đã đặt và các trạng thái khác dẫn tới thông báo xung đột. `«include»` phù hợp khi có một hành vi bắt buộc đáng tách ra và dùng chung giữa các ca sử dụng. Ở đây, “bàn trống” là điều kiện được hai nghiệp vụ nhận khách và đặt bàn diễn giải khác nhau. [Bộ định tuyến bàn và ca](../webapp/app/routers/tables_shifts.py).

### 4.2. Nếu hai phục vụ đồng thời mở bàn hoặc gọi món thì điều gì xảy ra?

API giữ quyền ghi SQLite bằng `BEGIN IMMEDIATE` trước khi đọc trạng thái bàn. Yêu cầu thứ hai kiểm tra trạng thái sau giao dịch trước và nhận `HTTP 409` nếu bàn đã có phiên đang phục vụ. API gửi món cũng giữ quyền ghi trước khi xác định số lượt và kiểm tra tồn kho. Bộ kiểm thử đã chạy hai yêu cầu cạnh tranh khi mở bàn và khi xác nhận thu. [Định tuyến bàn](../webapp/app/routers/tables_shifts.py), [thêm món](../webapp/app/services/order_service.py), [cấu hình giao dịch SQLite](../webapp/app/core/database.py).

### 4.3. Nhóm kiểm soát bọt bia và cặn đáy như thế nào?

Ứng dụng quản lý số lít tổng hợp của nguyên liệu **Bom Bia Hơi Hà Nội (Lít)**. Khi gọi món, `deduct_stock_for_menu_item` trừ số lít theo công thức và tạo dòng `ORDER_DEDUCT`. Sau kiểm kê, Chủ quán ghi lượng hao hụt bằng **Xuất hủy** hoặc qua nghiệp vụ điều chỉnh tồn, có số lượng, lý do, người thực hiện và thời điểm. Hủy trước chế biến hoàn lại định lượng. Hủy sau chế biến loại tiền món trên hóa đơn, giữ lượng đã sử dụng. Nếu cần đo bọt và cặn từng bom, nhóm sẽ bổ sung định danh lô/bom và đo tồn khi mở, khi đóng, sau đó đối chiếu dung tích với lít bán và xuất hủy. [Dịch vụ kho](../webapp/app/services/inventory_service.py), [giao diện kho Chủ quán](../webapp/app/static/js/views/ownerView.js).

### 4.4. Bốn GoF pattern được minh họa ở đâu trong mã?

| Mẫu | Mã đang chạy có trách nhiệm tương ứng | Thiết kế hướng đối tượng được trình bày trong báo cáo |
| --- | --- | --- |
| State | `DiningTable` và `OrderItem` lưu trạng thái. `seat_table` và `transition_kds_status` kiểm tra điều kiện chuyển. | `TableContext` cùng các lớp trạng thái cụ thể đóng gói hành vi được phép. |
| Factory Method | `pay_invoice` tạo bản ghi `Payment` và phân nhánh theo phương thức. | Các lớp tạo bộ xử lý kế thừa `PaymentFactory` để chọn sản phẩm tiền mặt, VietQR hoặc thẻ. |
| Strategy | `_calc_promo_discount` tính theo `discount_type`, bộ lập bill cộng bồi hoàn đã duyệt. | `BillingCalculator` nhận `DiscountStrategy`, có thể thay chiến lược voucher, Happy Hour hoặc bồi hoàn. |
| Observer | `add_items_to_order` và `transition_kds_status` gọi `push_notification`, SPA đọc thông báo và làm mới theo polling. | `OrderSubject` phát sự kiện tới các đối tượng quan sát Bếp, Quầy và Phục vụ sau khi giao dịch thành công. |

“Nếu thầy cô muốn xem lớp cụ thể, em sẽ mở `Payment` hoặc `OrderItem` và hàm đang điều phối. Các lớp GoF đầy đủ là mẫu thiết kế minh họa trong báo cáo bổ sung.” [Báo cáo học thuật](Bo_Sung_Bao_Cao_Hoc_Thuat.md), [dịch vụ đơn](../webapp/app/services/order_service.py), [dịch vụ hóa đơn](../webapp/app/services/billing_service.py).

### 4.5. Lưu `total_amount` trong `invoices` có vi phạm 3NF không?

Nếu áp dụng bất biến `total_amount = max(0, round(subtotal - discount_amount))` trong cùng quan hệ, cặp `(subtotal, discount_amount)` xác định `total_amount` mà cặp này không phải siêu khóa. Theo định nghĩa phụ thuộc hàm, đây là dư thừa có chủ đích so với dạng chuẩn 3NF. Nhóm giữ tổng kết toán để lưu số tiền đã chốt với khách và đọc lại chứng từ nhanh. `order_items.unit_price` ghi đơn giá lúc gọi, độc lập với giá menu về sau. Service tính lại các số khi bill còn `PENDING`, chặn áp thêm mã khi bill `PAID` và chặn ghi nhận thu lại trên hóa đơn đã thanh toán. Khi triển khai thực tế cần thêm ràng buộc nhất quán và quy trình điều chỉnh có truy vết ở cấp chứng từ. [Các hàm lập bill, áp khuyến mãi và thu tiền](../webapp/app/services/billing_service.py).

### 4.6. Nếu có thêm hai tuần, nhóm ưu tiên nâng cấp gì?

Tuần đầu, nhóm ưu tiên tính đúng của giao dịch giờ cao điểm. Nhóm kiểm tra thêm nhiều tổ hợp thao tác đồng thời, ví dụ chốt và gọi thêm ở hai máy. Bản hiện tại tuần tự hóa thao tác ghi và có kiểm thử mở bàn, xác nhận thu đồng thời. Tuần sau, nhóm chuyển xem tiến độ sang thông báo WebSocket theo vai trò có cơ chế nối lại, giữ truy vấn trạng thái để đồng bộ sau mất kết nối. Với thanh toán, nhóm chuẩn hóa mã QR theo giao diện của đơn vị tích hợp và kiểm thử đối soát bằng dữ liệu thử nghiệm trước khi chấp nhận xác nhận ngân hàng. Đặt bàn đã có trong phiên bản demo. Phần nâng cấp phù hợp ở nghiệp vụ đó là thời hạn giữ bàn và xử lý vắng mặt.

## 5. Xử lý sự cố trong phòng bảo vệ

Dành tối đa 30 giây cho lần xử lý trực tiếp ở mỗi cảnh. Khi cần chuyển dự phòng, mở MP4 đúng mốc đã đánh dấu và tiếp tục lời thuyết minh ở bước đang trình bày.

| Sự cố | Trong 30 giây | Dự phòng tại cảnh |
| --- | --- | --- |
| Cổng 8000 bận | Dùng `Get-NetTCPConnection -LocalPort 8000 -State Listen` để xác định PID. Nếu là máy chủ demo đã biết, dừng nó bằng **Ctrl+C** tại terminal gốc rồi chạy lại. Nếu là ứng dụng khác, chạy `$env:PORT = '8001'` rồi `python webapp/run.py` trong phiên giữ `BIAHOI_DB_PATH`, mở hai hostname ở cổng 8001 và đăng nhập lại. | Chuẩn bị sẵn cửa sổ trình duyệt ở cổng dự phòng khi thiết lập máy. Nếu đang trình bày, mở MP4 trong lúc người hỗ trợ chuyển cổng. |
| PDF lỗi dấu tiếng Việt | Mở PDF kiểm chứng đã lưu. Khi tổng duyệt, kiểm tra `Test-Path "$env:WINDIR\Fonts\arial.ttf"` và `Test-Path "$env:WINDIR\Fonts\arialbd.ttf"`. Nếu thiếu Arial hoặc máy không có đường dẫn mà mã dùng, chuyển đầu ra trực tiếp sang PDF mẫu đã lưu. | Chiếu bill của B01 trên SPA và mở PDF mẫu để giới thiệu khổ A5 cùng bố cục biên lai. |
| Trình duyệt nạp JavaScript cũ | Dùng **Ctrl+Shift+R** trên đúng tab. Khi đang nhập giỏ hoặc lý do hủy, lưu ý tải lại sẽ mất trạng thái cục bộ chưa gửi. Kiểm tra tên vai trò và mở lại đúng tab nghiệp vụ sau khi nạp trang. | Chuyển sang cửa sổ chuẩn bị sẵn hoặc phát đoạn MP4 tương ứng. |
| Mất Internet hoặc LAN | Trên máy trình chiếu, mở `http://127.0.0.1:8000/api/health` hoặc thay `8000` bằng cổng đang chạy. Nếu trả `"status":"ok"`, tiếp tục bằng các cửa sổ cùng máy. Bản chạy mặc định lắng nghe ở loopback và dùng SQLite cục bộ. | Dùng tab E mô phỏng điện thoại ngay trên máy nếu thiết bị ngoài không truy cập được. Mở MP4 cục bộ nếu mất kết nối thiết bị trình chiếu. |
| B01 sai trạng thái hoặc dữ liệu lẫn với lượt tập | Kiểm tra mã bàn, hostname, tên tài khoản và dùng **Làm mới**. Chỉ bấm tiếp nếu đúng đơn B01. | Phát cảnh đã quay. Sau buổi trình bày có thể tạo lại một tệp demo mới bằng mục 1.2. |
| Giao diện vừa nhận món chưa đổi trạng thái | Bấm **Làm mới**, lọc đúng phiếu **B01** và đúng số lượt. Chờ phản hồi xác nhận trước khi chuyển tab hoặc bấm bước kế tiếp. | Chiếu ảnh/đoạn KDS và thông báo đã chuẩn bị. |
