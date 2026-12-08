# Báo cáo MI3120

Bản LaTeX của báo cáo *Hệ thống quản lý và phục vụ quán bia hơi* dùng quy cách của mẫu báo cáo Tính toán song song. Trang bìa, khổ A4, kiểu chữ, cách đánh số chương, mục lục và chú thích hình, bảng được kế thừa từ mẫu. Nội dung các chương và thông tin học phần được biên soạn theo đồ án MI3120.

## Biên dịch trên Windows

Cài MiKTeX hoặc TeX Live có XeLaTeX và các gói LaTeX mà mẫu sử dụng, gồm `fontspec`, `geometry`, `setspace`, `amsmath`, `amssymb`, `graphicx`, `booktabs`, `tabularx`, `longtable`, `pdflscape`, `xcolor`, `fvextra`, `needspace`, `tikz`, `pgfornament`, `xurl` và `hyperref`. Mẫu dùng Times New Roman và Consolas khi máy có các phông này, hoặc dùng TeX Gyre Termes và Latin Modern Mono.

Từ thư mục `docs/Bao_Cao_MI3120`, chạy lệnh sau trong PowerShell.

```powershell
.\build.ps1
```

Script chạy XeLaTeX nhiều lượt để cập nhật mục lục, số trang và tham chiếu chéo. Bản `Bao_Cao_MI3120.pdf` được xuất ở thư mục gốc dự án. Các tệp trung gian nằm ở thư mục tạm và được dọn sau khi biên dịch thành công. Dùng `-BuildDirectory` để giữ nhật ký trong một thư mục chỉ định, hoặc `-OutputDirectory` để chọn vị trí xuất PDF. Khi XeLaTeX ở ngoài `PATH` và thư mục cài MiKTeX mặc định, dùng `-XeLaTeXPath` để chỉ đường dẫn đến chương trình.

## Sửa báo cáo

- `config/metadata.tex` lưu thông tin bìa. Có thể điền mã lớp, số nhóm và các dòng họ tên, mã số sinh viên theo danh sách chính thức của MI3120. Bìa tự ẩn các mục còn để trống.
- `chapters/` chứa các chương theo thứ tự trong `main.tex`. `references.tex` chứa tài liệu tham khảo và `appendices/` lưu các mô hình hoặc thao tác tái lập cần tra cứu.
- `figures/` giữ logo và hình dành riêng cho báo cáo. Ảnh giao diện và sơ đồ dùng chung nằm trong `../../diagrams/`, tính từ thư mục chứa `main.tex`. Giữ cấu trúc thư mục của dự án khi biên dịch để LaTeX tìm được các hình này.
