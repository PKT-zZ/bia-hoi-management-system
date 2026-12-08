# Hệ thống quản lý và phục vụ quán Bia Hơi Phố Cổ

Bài tập lớn học phần **Phân tích và Thiết kế Hệ thống (MI3120)**, thực hiện bởi **nhóm 10, lớp 174372** dưới sự hướng dẫn của **TS. Lê Hải Hà**.

Ứng dụng mô phỏng 17 nghiệp vụ BT01 của quán Bia Hơi Phố Cổ (Lạc Viên), từ nhận ca và đón khách đến chốt hóa đơn, dọn bàn và bàn giao ca. Máy chủ dùng FastAPI, Pydantic và SQLAlchemy với SQLite. Giao diện JavaScript phục vụ sáu vai trò.

## Luồng nghiệp vụ

- Khách xem thực đơn và đặt bàn. Nhân viên phục vụ nhận bàn, gọi món theo từng lượt và theo dõi trạng thái món.
- Bếp và quầy có hàng chờ riêng. Nhân viên từng trạm nhận chế biến, báo hoàn thành hoặc báo hết món. Quản lý duyệt các yêu cầu hủy và bồi hoàn.
- Thu ngân áp dụng ưu đãi, ghi nhận tiền mặt, VietQR mô phỏng hoặc thẻ mô phỏng, rồi xuất biên lai PDF và bàn giao két cuối ca.
- Quản lý và chủ quán theo dõi tồn kho, phân ca, doanh thu và tình hình vận hành theo quyền của từng vai trò.

## Hồ sơ dự án

- [Báo cáo MI3120](Bao_Cao_MI3120.pdf) và [nguồn LaTeX](docs/Bao_Cao_MI3120/README.md).
- [Khảo sát, phân tích và thiết kế](docs/Phan_Tich_Thiet_Ke_He_Thong.md), [đặc tả 17 nghiệp vụ](docs/Dac_Ta_17_Nghiep_Vu_BT01.md) và [hồ sơ học thuật bổ sung](docs/Bo_Sung_Bao_Cao_Hoc_Thuat.md).
- [Kịch bản bảo vệ và tạo dữ liệu B01](docs/Kich_Ban_Demo_Bao_Ve.md).

| Thư mục | Nội dung |
|---|---|
| [`webapp/`](webapp/) | Mã nguồn API, giao diện, lược đồ SQLite, dữ liệu mẫu và kiểm thử HTTP |
| [`docs/Bao_Cao_MI3120/`](docs/Bao_Cao_MI3120/) | Nguồn LaTeX, tài nguyên và hướng dẫn biên dịch báo cáo |
| [`docs/uml/`](docs/uml/) | Nguồn PlantUML và danh mục sơ đồ |
| [`diagrams/`](diagrams/) | Ảnh sơ đồ UML và ảnh giao diện |
| [`scripts/`](scripts/) | Đặc tả và công cụ tái tạo sơ đồ |

## Khởi chạy trên máy

Từ thư mục gốc, dùng Python 3.10 trở lên để cài thư viện và khởi động máy chủ.

```powershell
python -m pip install -r webapp/requirements.txt
python webapp/run.py
```

Trên Windows, có thể khởi động bằng `Chay_Web_BiaHoi.bat` sau khi cài thư viện. Máy chủ tự tạo lược đồ và nạp dữ liệu mẫu vào `webapp/app/biahoi.db` khi khởi chạy với cơ sở dữ liệu trống. [Mở giao diện tại 127.0.0.1:8000](http://127.0.0.1:8000).

Kịch bản B01 dùng cơ sở dữ liệu riêng để có đúng mã bàn, định lượng món và tồn kho đầu ca. Chạy bước chuẩn bị trong cùng cửa sổ PowerShell dùng để khởi động máy chủ để ứng dụng nhận `BIAHOI_DB_PATH`. [Chuẩn bị dữ liệu và chạy kịch bản B01](docs/Kich_Ban_Demo_Bao_Ve.md#12-bộ-dữ-liệu-b01-dùng-riêng-cho-trình-diễn).

Mật khẩu của các tài khoản mẫu là `123456`. Máy chủ mặc định lắng nghe loopback. Nếu thiếu `BIAHOI_SECRET_KEY`, mỗi lần khởi động sinh một khóa ngẫu nhiên và cần đăng nhập lại sau khi khởi động lại. Có thể cấu hình một khóa riêng qua biến môi trường để giữ phiên giữa các lần khởi động.

| Vai trò | Tài khoản mẫu | Chức năng chính |
|---|---|---|
| Chủ quán | `chuquan` | Tài khoản, kiểm toán, kho, doanh thu, giá vốn và lợi nhuận ước tính |
| Quản lý | `quanly` | Phân ca và phân bàn, thực đơn, duyệt hủy và bồi hoàn, báo cáo vận hành |
| Phục vụ | `phucvu1`, `phucvu2` | Nhận ca, mở bàn, gửi và giao món, chăm sóc, chốt đơn, dọn bàn |
| Bếp / Quầy | `bepquay` | Hàng chờ hai trạm, nhận làm, báo xong và báo hết |
| Thu ngân | `thungan` | Nhận ca, ghi nhận tiền, áp ưu đãi, tải PDF và bàn giao két |
| Khách hàng | `khachhang`, `khachvip` | Xem thực đơn, đặt bàn, mô phỏng chọn bàn để gọi món và xem hóa đơn của mình |

Chốt hóa đơn khi đã giao các món tính tiền và xử lý các món còn vướng. Nếu gọi thêm, hủy món hoặc đổi bồi hoàn trước khi thu, cần lập lại hóa đơn. Thu ngân xác nhận khoản thu trong ca đang hoạt động. VietQR và thẻ là các phương thức ghi nhận mô phỏng. Màn hình lấy dữ liệu định kỳ qua HTTP.

## Kiểm thử và tái tạo hồ sơ

```powershell
python -B -m unittest discover -s webapp/tests -v
```

Biên lai PDF cần Arial thường và đậm trên Windows, hoặc DejaVu Sans thường và đậm tại `/usr/share/fonts/truetype/dejavu` trên Linux. Windows là môi trường trình diễn đã kiểm tra.

Bộ kiểm thử khởi động Uvicorn trên một cổng loopback ngẫu nhiên và dùng SQLite tạm. Xem [phạm vi và kết quả trong báo cáo](Bao_Cao_MI3120.pdf).

```powershell
python scripts/generate_diagrams.py --plantuml path/to/plantuml.jar --updated-only
.\docs\Bao_Cao_MI3120\build.ps1
```

Cần Java và PlantUML 1.2025.10 để xuất ảnh UML. Bỏ `--updated-only` để xuất thêm các hình dựng từ đặc tả Python. [Danh mục nguồn UML và lệnh tái tạo](docs/uml/README.md). Báo cáo sử dụng XeLaTeX và các gói ghi trong [hướng dẫn LaTeX](docs/Bao_Cao_MI3120/README.md).
