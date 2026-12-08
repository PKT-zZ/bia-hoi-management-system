"""
Render the UML images from PlantUML and the remaining Python specifications.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
DIAGRAMS_DIR = os.path.join(PROJECT_ROOT, "diagrams")
UML_DIR = os.path.join(PROJECT_ROOT, "docs", "uml")

sys.path.insert(0, SCRIPT_DIR)

from activity_specs import ACTIVITY_SPECS
from diagram_engine import (
    SeqParticipant,
    SeqStep,
    UCActor,
    UCEllipse,
    UCLink,
    render_activity_diagram,
    render_mindmap,
    render_sequence_diagram,
    render_usecase_diagram,
)


def build_usecase_diagrams():
    # 2. Module A: Tai khoan & Phan quyen
    render_usecase_diagram(
        os.path.join(DIAGRAMS_DIR, "uc_02_tai_khoan.png"),
        "Hình 5: Sơ đồ Use Case Phân hệ Tài khoản & Phân quyền (RBAC)",
        "Phân hệ A: Tài khoản & Phân quyền",
        [
            UCActor("all", "Tất cả 6 Vai trò", 110, 260, "left"),
            UCActor("owner", "Chủ quán", 110, 520, "left"),
            UCActor("cust", "Khách hàng", 1090, 320, "right"),
        ],
        [
            UCEllipse("login", "Đăng nhập hệ thống (UC-TK-01)", 450, 175, 240, 54),
            UCEllipse("firstpw", "Đổi mật khẩu lần đầu (UC-TK-02)", 790, 175, 250, 54),
            UCEllipse("profile", "Cập nhật thông tin cá nhân (UC-TK-03)", 450, 300, 250, 54),
            UCEllipse("reg", "Đăng ký tài khoản Khách (UC-TK-04)", 790, 320, 250, 54),
            UCEllipse("manage", "Tạo/Khóa/Phân quyền 6 vai trò (UC-TK-05)", 470, 470, 275, 58),
            UCEllipse("audit", "Xem Nhật ký bảo mật & Thao tác (UC-TK-06)", 790, 470, 270, 56),
        ],
        [
            UCLink("all", "login"),
            UCLink("all", "profile"),
            UCLink("cust", "reg"),
            UCLink("owner", "manage"),
            UCLink("owner", "audit"),
            UCLink("firstpw", "login", "extend"),
        ],
        width=1200, height=620,
    )

    # 3. Module B: Ban, Dat ban & Ca lam viec
    render_usecase_diagram(
        os.path.join(DIAGRAMS_DIR, "uc_03_ban_ca.png"),
        "Hình 6: Sơ đồ Use Case Phân hệ Quản lý Bàn, Đặt bàn & Ca làm việc",
        "Phân hệ B: Sơ đồ bàn, Đặt bàn & Ca làm việc (NV01, NV02, NV15-17)",
        [
            UCActor("mgr", "Quản lý / Chủ", 110, 180, "left"),
            UCActor("waiter", "NV Phục vụ", 110, 445, "left"),
            UCActor("cust", "Khách hàng", 1090, 270, "right"),
            UCActor("cashier", "Thu ngân", 1090, 470, "right"),
        ],
        [
            UCEllipse("zone", "Cấu hình Khu vực & Sơ đồ bàn", 460, 155, 245, 52),
            UCEllipse("assign", "Phân công ca & khu vực phụ trách", 680, 225, 255, 52),
            UCEllipse("checkin", "Nhận ca (NV01)", 480, 290, 250, 54),
            UCEllipse("book", "Đặt bàn trước Online", 770, 300, 220, 52),
            UCEllipse("seat", "Đón khách & Mở bàn (NV02)", 450, 380, 235, 52),
            UCEllipse("finish", "Kết thúc phục vụ bàn (NV15)", 770, 410, 245, 54),
            UCEllipse("clean", "Xác nhận đã dọn bàn (NV16)", 475, 545, 245, 54),
            UCEllipse("handover", "Bàn giao & Kết thúc ca (NV17)", 770, 500, 245, 54),
        ],
        [
            UCLink("mgr", "zone"),
            UCLink("mgr", "assign"),
            UCLink("waiter", "checkin"),
            UCLink("waiter", "seat"),
            UCLink("waiter", "clean"),
            UCLink("waiter", "finish"),
            UCLink("waiter", "handover"),
            UCLink("cust", "book"),
            UCLink("cust", "seat"),
            UCLink("cashier", "checkin"),
            UCLink("cashier", "finish"),
            UCLink("cashier", "handover"),
        ],
        width=1200, height=640,
    )

    # 4. Module C: Goi mon & Cham soc ban
    render_usecase_diagram(
        os.path.join(DIAGRAMS_DIR, "uc_04_goi_mon.png"),
        "Hình 7: Sơ đồ Use Case Phân hệ Gọi món, Chăm sóc bàn & Xử lý sự cố",
        "Phân hệ C: Nghiệp vụ Phục vụ bàn (NV03, NV04, NV08-NV12)",
        [
            UCActor("cust", "Khách hàng", 110, 230, "left"),
            UCActor("waiter", "NV Phục vụ", 110, 490, "left"),
            UCActor("mgr", "Quản lý", 1090, 360, "right"),
        ],
        [
            UCEllipse("menu", "Xem Menu & Tư vấn món (NV03)", 450, 155, 240, 52),
            UCEllipse("order", "Gọi món & Gọi bổ sung (NV04, NV09)", 770, 180, 260, 54),
            UCEllipse("care", "Gửi & Xử lý yêu cầu hỗ trợ bàn (NV08)", 450, 285, 260, 54),
            UCEllipse("cancel", "Thay đổi / Hủy món đã gọi (NV10)", 770, 325, 255, 54),
            UCEllipse("issue", "Ghi nhận & Xử lý sự cố phục vụ (NV11)", 770, 455, 265, 54),
            UCEllipse("multi", "Giám sát ưu tiên đa bàn (NV12)", 450, 455, 250, 54),
        ],
        [
            UCLink("cust", "menu"),
            UCLink("cust", "order"),
            UCLink("cust", "care"),
            UCLink("waiter", "menu"),
            UCLink("waiter", "order"),
            UCLink("waiter", "care"),
            UCLink("waiter", "cancel"),
            UCLink("waiter", "issue"),
            UCLink("waiter", "multi"),
            UCLink("mgr", "cancel"),
            UCLink("mgr", "issue"),
        ],
        width=1200, height=620,
    )

    # 5. Module D: Bep / Quay bia & Kho
    render_usecase_diagram(
        os.path.join(DIAGRAMS_DIR, "uc_05_bep_quay.png"),
        "Hình 8: Sơ đồ Use Case Phân hệ Điều phối Bếp/Quầy bia & Kho",
        "Phân hệ D: Chế biến Bếp/Quầy & Quản lý Kho Bia hơi (NV05-NV07)",
        [
            UCActor("kds", "NV Bếp / Quầy bia", 110, 260, "left"),
            UCActor("waiter", "NV Phục vụ", 110, 490, "left"),
            UCActor("owner", "Chủ / Quản lý", 1090, 280, "right"),
        ],
        [
            UCEllipse("recv", "Nhận & Cập nhật tiến độ món (NV05)", 460, 165, 260, 54),
            UCEllipse("oos", "Báo món không thể phục vụ (NV06)", 460, 300, 255, 54),
            UCEllipse("serve", "Nhận món Sẵn sàng & Giao bàn (NV07)", 460, 455, 260, 54),
            UCEllipse("inv", "Quản lý Kho bom bia & Nhập xuất", 790, 240, 255, 54),
            UCEllipse("alert", "Cảnh báo tồn thấp & Khóa món tự động", 790, 385, 265, 56),
        ],
        [
            UCLink("kds", "recv"),
            UCLink("kds", "oos"),
            UCLink("waiter", "serve"),
            UCLink("owner", "inv"),
            UCLink("owner", "alert"),
        ],
        width=1200, height=600,
    )

    # 7. Module F: Bao cao thong ke
    render_usecase_diagram(
        os.path.join(DIAGRAMS_DIR, "uc_07_bao_cao.png"),
        "Hình 10: Sơ đồ Use Case Phân hệ Báo cáo & Thống kê",
        "Phân hệ F: Báo cáo Điều hành & Tài chính",
        [
            UCActor("owner", "Chủ quán", 110, 265, "left"),
            UCActor("mgr", "Quản lý", 1090, 275, "right"),
        ],
        [
            UCEllipse("rev", "Xem doanh thu từ hóa đơn đã thu", 600, 175, 300, 54),
            UCEllipse("top", "Xem danh sách món bán chạy", 600, 260, 300, 54),
            UCEllipse("perf", "Xem hiện trạng bàn, tồn thấp và sự cố", 600, 345, 300, 54),
            UCEllipse("cost", "Xem giá vốn và lãi gộp ước tính", 600, 430, 300, 54),
        ],
        [
            UCLink("owner", "rev"),
            UCLink("owner", "top"),
            UCLink("owner", "perf"),
            UCLink("owner", "cost"),
            UCLink("mgr", "rev"),
            UCLink("mgr", "top"),
            UCLink("mgr", "perf"),
        ],
        width=1200, height=580,
    )


def build_sequence_diagrams():
    # Seq 1: Dang nhap & Doi mat khau lan dau + RBAC
    render_sequence_diagram(
        os.path.join(DIAGRAMS_DIR, "seq_01_dang_nhap_phan_quyen.png"),
        "Hình 11: Biểu đồ tuần tự Đăng nhập, Đổi mật khẩu lần đầu & Phân quyền 6 vai trò",
        [
            SeqParticipant("u", "Người dùng", "actor"),
            SeqParticipant("ui", "GD Đăng nhập", "boundary"),
            SeqParticipant("ctrl", "ĐK Xác thực & RBAC", "control"),
            SeqParticipant("ent", "QL Tài khoản", "entity"),
            SeqParticipant("db", "Cơ sở dữ liệu", "database"),
        ],
        [
            SeqStep("divider", text="Phần 1: Đăng nhập & Xác thực RBAC"),
            SeqStep("msg", "u", "ui", "Nhập Username & Password, bấm Đăng nhập"),
            SeqStep("msg", "ui", "ctrl", "POST /api/auth/login(username, password)"),
            SeqStep("msg", "ctrl", "ent", "timTaiKhoan(username)"),
            SeqStep("msg", "ent", "db", "SELECT * FROM users WHERE username=?"),
            SeqStep("ret", "db", "ent", "Bản ghi User (role, hash, active)"),
            SeqStep("ret", "ent", "ctrl", "Dữ liệu tài khoản"),
            SeqStep("self", "ctrl", "", "Verify PBKDF2-SHA256 & trạng thái Active"),
            SeqStep("alt_start", text="Tài khoản khóa hoặc sai thông tin"),
            SeqStep("ret", "ctrl", "ui", "401/403 Thông báo lỗi đăng nhập"),
            SeqStep("ret", "ui", "u", "Hiển thị cảnh báo lỗi"),
            SeqStep("alt_else", text="Đăng nhập hợp lệ"),
            SeqStep("self", "ctrl", "", "Sinh Token HMAC-SHA256 chứa user_id & role"),
            SeqStep("ret", "ctrl", "ui", "200 OK (Token, Role, must_change_password)"),
            SeqStep("ret", "ui", "u", "Mở màn hình theo vai trò khi không cần đổi mật khẩu"),
            SeqStep("alt_end"),
            SeqStep("divider", text="Phần 2: Đổi mật khẩu lần đầu (nếu cờ = True)"),
            SeqStep("msg", "u", "ui", "Nhập Mật khẩu cũ & Mật khẩu mới"),
            SeqStep("msg", "ui", "ctrl", "POST /api/auth/change-password"),
            SeqStep("msg", "ctrl", "ent", "capNhatMatKhau(user_id, new_hash)"),
            SeqStep("msg", "ent", "db", "Lưu mật khẩu băm và bỏ cờ yêu cầu đổi mật khẩu"),
            SeqStep("ret", "db", "ent", "OK"),
            SeqStep("ret", "ctrl", "ui", "Hiển thị màn hình theo vai trò sau khi đổi mật khẩu"),
        ],
    )

    # Seq 4: Xu ly het mon NV06
    render_sequence_diagram(
        os.path.join(DIAGRAMS_DIR, "seq_04_xu_ly_het_mon.png"),
        "Hình 14: Biểu đồ tuần tự Báo hết món & Đề xuất thay thế (NV06)",
        [
            SeqParticipant("kds", "NV Bếp / Quầy", "actor"),
            SeqParticipant("ui", "GD KDS Bếp/Quầy", "boundary"),
            SeqParticipant("ctrl", "ĐK Điều phối món", "control"),
            SeqParticipant("menu", "QL Thực đơn", "entity"),
            SeqParticipant("noti", "QL Thông báo", "entity"),
            SeqParticipant("db", "Cơ sở dữ liệu", "database"),
        ],
        [
            SeqStep("msg", "kds", "ui", "Bấm Báo hết món trên ticket & nhập lý do"),
            SeqStep("msg", "ui", "ctrl", "Gửi lý do và lựa chọn ngừng bán"),
            SeqStep("msg", "ctrl", "db", "Nếu món đang đặt/đang làm: chuyển UNAVAILABLE, hoàn kho"),
            SeqStep("opt_start", text="Nhân viên chọn ngừng bán món"),
            SeqStep("msg", "ctrl", "menu", "Tắt khả dụng món trong thực đơn"),
            SeqStep("msg", "menu", "db", "Lưu is_available = false"),
            SeqStep("opt_end"),
            SeqStep("msg", "ctrl", "noti", "Báo cho vai trò Phục vụ và khách gắn với đơn nếu có"),
            SeqStep("msg", "noti", "db", "INSERT INTO notifications"),
            SeqStep("ret", "ctrl", "ui", "200 OK - Đã báo hết & thông báo Phục vụ"),
            SeqStep("ret", "ui", "kds", "Ẩn ticket khỏi hàng đợi chế biến"),
        ],
        col_width=195,
    )

    # Seq 9: Nhap kho bia hoi & Xem bao cao Chu quan
    render_sequence_diagram(
        os.path.join(DIAGRAMS_DIR, "seq_09_quan_ly_kho_bao_cao.png"),
        "Hình 19: Biểu đồ tuần tự Nhập kho bom bia & Xem Dashboard Doanh thu Chủ quán",
        [
            SeqParticipant("ow", "Chủ quán / Quản lý", "actor"),
            SeqParticipant("ui", "GD Kho & Báo cáo", "boundary"),
            SeqParticipant("ctrl", "ĐK Kho & Thống kê", "control"),
            SeqParticipant("inv", "QL Kho nguyên liệu", "entity"),
            SeqParticipant("rep", "QL Báo cáo", "entity"),
            SeqParticipant("db", "Cơ sở dữ liệu", "database"),
        ],
        [
            SeqStep("msg", "ow", "ui", "Nhập kho bom bia hơi 50L / nguyên liệu mới"),
            SeqStep("msg", "ui", "ctrl", "POST /api/inventory/{ingredient_id}/adjust"),
            SeqStep("msg", "ctrl", "inv", "congTonVaGhiPhieuNhap(id, qty)"),
            SeqStep("msg", "inv", "db", "UPDATE ingredients & INSERT stock_transactions"),
            SeqStep("ret", "ctrl", "ui", "Cập nhật tồn và khả dụng theo định lượng"),
            SeqStep("msg", "ow", "ui", "Mở báo cáo tổng quan theo quyền"),
            SeqStep("msg", "ui", "ctrl", "GET /api/reports/overview"),
            SeqStep("msg", "ctrl", "rep", "Tổng hợp doanh thu, món bán chạy và tồn thấp"),
            SeqStep("msg", "rep", "db", "Đọc hóa đơn đã thu, dòng món và tồn kho"),
            SeqStep("ret", "db", "rep", "Các dữ liệu phục vụ tổng hợp"),
            SeqStep("ret", "ctrl", "ui", "Hiển thị báo cáo. Chỉ Chủ quán có giá vốn và lãi gộp ước tính"),
        ],
        col_width=195,
    )



PLANTUML_NAMES = (
    "robustness_uc04",
    "01_usecase_tong_quat",
    "uc_06_thanh_toan",
    "class_diagram",
    "class_kho",
    "class_ban_ca",
    "state_ban_order",
    "state_dong_mon",
    "state_hoa_don",
    "seq_02_dat_ban_don_khach",
    "seq_03_goi_mon_gui_bep",
    "seq_05_phuc_vu_cham_soc",
    "seq_06_huy_mon_su_co",
    "seq_07_thanh_toan_qr_pdf",
    "seq_08_ban_giao_ca",
    "act_nv01",
    "act_nv02",
    "act_nv04",
    "act_nv09",
    "act_nv10",
    "act_nv13",
    "act_nv14",
    "act_nv17",
    "act_dat_ban_qr",
)
LEGACY_USECASE_NAME = "01_usecase_tong_quat"


def render_plantuml(jar: Path) -> None:
    sources = [str(Path(UML_DIR, f"{name}.puml")) for name in PLANTUML_NAMES]
    subprocess.run(
        ["java", "-DPLANTUML_SECURITY_PROFILE=SECURE", "-jar", str(jar),
         "-charset", "UTF-8", "-failfast2", "-tpng", "-o", DIAGRAMS_DIR, *sources],
        check=True,
    )
    Path(DIAGRAMS_DIR, f"{LEGACY_USECASE_NAME}.png").replace(Path(DIAGRAMS_DIR, "uc_01_tong_quat.png"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plantuml", type=Path, required=True, help="Path to plantuml.jar")
    parser.add_argument("--updated-only", action="store_true", help="Export only the PlantUML sources")
    args = parser.parse_args()
    os.makedirs(DIAGRAMS_DIR, exist_ok=True)
    render_plantuml(args.plantuml)
    if args.updated_only:
        return

    render_mindmap(
        os.path.join(DIAGRAMS_DIR, "mindmap_nhuoc_diem.png"),
        "Hình 3: Sơ đồ tư duy Nhược điểm quy trình quản lý quán bia hơi thủ công",
    )
    build_usecase_diagrams()
    build_sequence_diagrams()
    for spec in ACTIVITY_SPECS:
        if Path(spec["filename"]).stem in PLANTUML_NAMES:
            continue
        render_activity_diagram(
            os.path.join(DIAGRAMS_DIR, spec["filename"]),
            spec["title"], spec["lanes"], spec["nodes"], spec["edges"],
        )


if __name__ == "__main__":
    main()
