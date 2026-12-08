# Nguồn sơ đồ

| Ảnh trong `diagrams/` | Nguồn |
|---|---|
| `uc_01_tong_quat.png` | `01_usecase_tong_quat.puml` |
| Hình Robustness UC04, các hình lớp, vòng đời, `uc_06_thanh_toan.png` và các hình tuần tự, hoạt động được liệt kê trong `PLANTUML_NAMES` | Tệp `.puml` cùng tên |
| Các ảnh Use Case và tuần tự còn lại, sơ đồ tư duy | `scripts/generate_diagrams.py` và `scripts/diagram_engine.py` |
| Các ảnh hoạt động còn lại | Nguồn chính là các nút và nhánh trong `scripts/activity_specs.py`. ZIP kèm nguồn chính. Bản phác thảo PlantUML của nhóm này được lưu trong bản phát triển. |

Từ thư mục gốc, dùng Java trên PATH và PlantUML 1.2025.10.

```powershell
python scripts/generate_diagrams.py --plantuml path/to/plantuml.jar --updated-only
```

Bỏ `--updated-only` khi cần xuất cả các hình từ nguồn Python. Ảnh giao diện được lấy riêng.
