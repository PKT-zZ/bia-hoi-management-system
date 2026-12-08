"""Idempotent initial database seed with 6 demo role accounts, menu, kegs/inventory, tables and realistic active session."""
from __future__ import annotations

from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.database import Base
from app.core.security import hash_password
from app.models import (
    AuditLog,
    Category,
    DiningTable,
    Ingredient,
    Invoice,
    IssueReport,
    MenuItem,
    Notification,
    Order,
    OrderItem,
    Payment,
    Promotion,
    RecipeItem,
    Reservation,
    Shift,
    StockTransaction,
    TableCall,
    User,
    Zone,
)


def init_db_and_seed(db: Session, bind_engine) -> None:
    Base.metadata.create_all(bind=bind_engine)
    if db.query(User).count() > 0:
        return

    pw = hash_password("123456")

    # 1. Users covering ALL 6 roles
    owner = User(username="chuquan", password_hash=pw, full_name="Nguyễn Đức Minh", phone="0901000001", email="chuquan@biahoiphoco.vn", role="OWNER", assigned_zone="Toàn quán")
    manager = User(username="quanly", password_hash=pw, full_name="Trần Thị Lan", phone="0901000002", email="quanly@biahoiphoco.vn", role="MANAGER", assigned_zone="Toàn quán")
    waiter1 = User(username="phucvu1", password_hash=pw, full_name="Lê Văn Tuấn", phone="0901000003", email="tuan@biahoiphoco.vn", role="WAITER", assigned_zone="Trong nhà & Sân vườn")
    waiter2 = User(username="phucvu2", password_hash=pw, full_name="Phạm Quang Hùng", phone="0901000004", email="hung@biahoiphoco.vn", role="WAITER", assigned_zone="Phòng VIP")
    kitchen = User(username="bepquay", password_hash=pw, full_name="Hoàng Anh Dũng", phone="0901000005", email="bep@biahoiphoco.vn", role="KITCHEN_BAR", assigned_zone="Bếp & Quầy Bia")
    cashier = User(username="thungan", password_hash=pw, full_name="Vũ Thu Hà", phone="0901000006", email="thungan@biahoiphoco.vn", role="CASHIER", assigned_zone="Quầy Thu ngân")
    customer1 = User(username="khachhang", password_hash=pw, full_name="Đỗ Minh Quân", phone="0912345678", email="minhquan@gmail.com", role="CUSTOMER", assigned_zone="")
    customer2 = User(username="khachvip", password_hash=pw, full_name="Bùi Hải Nam", phone="0988776655", email="hainam@gmail.com", role="CUSTOMER", assigned_zone="")

    db.add_all([owner, manager, waiter1, waiter2, kitchen, cashier, customer1, customer2])
    db.flush()

    # 2. Zones & 12 Tables
    z1 = Zone(name="Trong nhà - Tầng 1", floor="Tầng 1", description="Không gian quạt trần mát mẻ gần quầy bom bia tươi")
    z2 = Zone(name="Sân vườn Thoáng mát", floor="Ngoài trời", description="Khu vực vỉa hè/sân vườn rộng rãi cho nhóm đông")
    z3 = Zone(name="Phòng VIP Máy lạnh", floor="Tầng 2", description="Phòng riêng điều hòa phục vụ tiếp khách & liên hoan")
    db.add_all([z1, z2, z3])
    db.flush()

    now = datetime.utcnow()
    tables_data = [
        (z1.id, "T1-01", "Bàn 01 (Cửa sổ)", 4, "OCCUPIED", waiter1.id, 4, now - timedelta(minutes=35)),
        (z1.id, "T1-02", "Bàn 02 (Giữa sảnh)", 6, "OCCUPIED", waiter1.id, 5, now - timedelta(minutes=18)),
        (z1.id, "T1-03", "Bàn 03 (Gần quầy)", 4, "AVAILABLE", waiter1.id, 0, None),
        (z1.id, "T1-04", "Bàn 04 (Góc tường)", 6, "CLEANING", waiter1.id, 0, None),
        (z1.id, "T1-05", "Bàn 05 (Bàn dài)", 8, "AVAILABLE", waiter1.id, 0, None),
        (z2.id, "SV-01", "Sân vườn 01", 6, "PAYING", waiter1.id, 6, now - timedelta(minutes=65)),
        (z2.id, "SV-02", "Sân vườn 02", 8, "AVAILABLE", waiter1.id, 0, None),
        (z2.id, "SV-03", "Sân vườn 03", 10, "AVAILABLE", waiter1.id, 0, None),
        (z2.id, "SV-04", "Sân vườn 04", 4, "AVAILABLE", waiter1.id, 0, None),
        (z3.id, "VIP-01", "VIP Hoa Mai", 10, "AVAILABLE", waiter2.id, 0, None),
        (z3.id, "VIP-02", "VIP Phố Cổ", 12, "RESERVED", waiter2.id, 0, None),
        (z3.id, "VIP-03", "VIP Hoàng Gia", 16, "AVAILABLE", waiter2.id, 0, None),
    ]
    tables = {}
    for zid, code, name, cap, st, wid, gc, sat in tables_data:
        t = DiningTable(zone_id=zid, code=code, name=name, capacity=cap, status=st, assigned_waiter_id=wid, guest_count=gc, seated_at=sat)
        db.add(t)
        tables[code] = t
    db.flush()

    # 3. Categories & Menu Items
    c_beer = Category(name="Bia hơi & Đồ uống", sort_order=1)
    c_quick = Category(name="Món nhậu nhanh", sort_order=2)
    c_hot = Category(name="Món nóng & Đặc sản", sort_order=3)
    c_combo = Category(name="Lẩu & Combo hội họp", sort_order=4)
    db.add_all([c_beer, c_quick, c_hot, c_combo])
    db.flush()

    menu_specs = [
        ("Bia hơi Hà Nội (Cốc 500ml)", c_beer.id, "BAR", 15000, 6500, "Cốc", 2, "Bán chạy", "Rót tươi từ bom lạnh 2-4°C chuẩn vị"),
        ("Ca Bia hơi Hà Nội (1.5 Lít)", c_beer.id, "BAR", 42000, 19000, "Ca", 3, "Bán chạy", "Tiết kiệm cho nhóm 3-4 người"),
        ("Tháp Bia hơi tươi (3 Lít)", c_beer.id, "BAR", 82000, 38000, "Tháp", 4, "Đặc sản", "Có lõi giữ đá lạnh xuyên suốt bàn tiệc"),
        ("Bia Trúc Bạch (Chai 330ml)", c_beer.id, "BAR", 28000, 16000, "Chai", 2, "", "Bia chai cao cấp ủ lạnh"),
        ("Nước ngọt Coca / Trà đá ca", c_beer.id, "BAR", 18000, 7000, "Lon/Ca", 2, "", "Đồ uống không cồn kèm đá sạch"),
        ("Lạc luộc / Lạc rang húng lìu", c_quick.id, "KITCHEN", 25000, 9000, "Đĩa", 3, "Bán chạy", "Món khai vị truyền thống quán bia"),
        ("Nem chua rán Phố Cổ", c_quick.id, "KITCHEN", 65000, 32000, "Đĩa", 7, "Bán chạy", "Giòn rụm kèm tương ớt tự pha"),
        ("Đậu phụ Mơ tẩm hành", c_quick.id, "KITCHEN", 45000, 16000, "Đĩa", 6, "", "Đậu rán vàng giòn rưới mỡ hành"),
        ("Nộm tai heo hoa chuối", c_quick.id, "KITCHEN", 85000, 42000, "Đĩa", 8, "", "Chua ngọt giòn sần sật chống ngán"),
        ("Dồi sụn nướng than hoa", c_hot.id, "KITCHEN", 110000, 56000, "Đĩa", 12, "Đặc sản", "Thơm nức mùi húng quế & sụn giòn"),
        ("Bê tái chanh cuốn rau", c_hot.id, "KITCHEN", 165000, 95000, "Đĩa", 12, "Đặc sản", "Thịt bê non mềm chấm tương gừng"),
        ("Mực một nắng nướng sa tế", c_hot.id, "KITCHEN", 210000, 130000, "Con", 18, "Chế biến lâu", "Mực dày ngọt thịt, nướng 15-18 phút"),
        ("Chân gà rút xương chiên mắm", c_hot.id, "KITCHEN", 115000, 58000, "Đĩa", 10, "Bán chạy", "Đậm đà sốt tỏi ớt giòn"),
        ("Khoai tây chiên bơ tỏi", c_quick.id, "KITCHEN", 55000, 20000, "Đĩa", 7, "", "Vàng giòn phục vụ nhanh"),
        ("Lẩu riêu cua bắp bò sườn sụn", c_combo.id, "KITCHEN", 380000, 220000, "Nồi", 20, "Chế biến lâu", "Nồi lớn cho 4-6 người kèm rau bún"),
        ("Combo Nhậu 4 Người (8 cốc + 4 món)", c_combo.id, "KITCHEN", 390000, 205000, "Combo", 12, "Bán chạy", "8 cốc bia hơi + Lạc + Đậu + Nem chua rán + Dồi sụn"),
    ]
    menu_items = {}
    for name, cid, st, price, cost, unit, prep, tag, desc in menu_specs:
        mi = MenuItem(category_id=cid, name=name, station=st, price=price, cost_price=cost, unit=unit, prep_minutes=prep, tag=tag, description=desc, is_available=True)
        db.add(mi)
        menu_items[name] = mi
    db.flush()

    # 4. Ingredients (Kho bia & nguyên liệu) + Recipes
    ings_data = [
        ("Bom Bia Hơi Hà Nội (Lít)", "lít", 185.0, 40.0, 12500),
        ("Bia Trúc Bạch Chai", "chai", 48.0, 12.0, 16000),
        ("Nước ngọt & Trà đá", "lon", 60.0, 15.0, 7000),
        ("Lạc tươi / rang", "phần", 35.0, 8.0, 9000),
        ("Nem chua rán", "phần", 24.0, 8.0, 32000),
        ("Đậu phụ Mơ", "phần", 28.0, 8.0, 16000),
        ("Tai heo & Hoa chuối", "phần", 14.0, 5.0, 42000),
        ("Dồi sụn tươi", "phần", 18.0, 5.0, 56000),
        ("Thịt bê non", "phần", 7.0, 8.0, 95000),  # Intentional low stock for warning demo!
        ("Mực một nắng", "con", 9.0, 4.0, 130000),
        ("Bắp bò & Riêu cua lẩu", "nồi", 10.0, 3.0, 220000),
    ]
    ings = {}
    for name, unit, qty, thresh, ucost in ings_data:
        ing = Ingredient(name=name, unit=unit, stock_qty=qty, min_threshold=thresh, unit_cost=ucost)
        db.add(ing)
        ings[name] = ing
    db.flush()

    recipe_links = [
        ("Bia hơi Hà Nội (Cốc 500ml)", "Bom Bia Hơi Hà Nội (Lít)", 0.5),
        ("Ca Bia hơi Hà Nội (1.5 Lít)", "Bom Bia Hơi Hà Nội (Lít)", 1.5),
        ("Tháp Bia hơi tươi (3 Lít)", "Bom Bia Hơi Hà Nội (Lít)", 3.0),
        ("Bia Trúc Bạch (Chai 330ml)", "Bia Trúc Bạch Chai", 1.0),
        ("Nước ngọt Coca / Trà đá ca", "Nước ngọt & Trà đá", 1.0),
        ("Lạc luộc / Lạc rang húng lìu", "Lạc tươi / rang", 1.0),
        ("Nem chua rán Phố Cổ", "Nem chua rán", 1.0),
        ("Đậu phụ Mơ tẩm hành", "Đậu phụ Mơ", 1.0),
        ("Nộm tai heo hoa chuối", "Tai heo & Hoa chuối", 1.0),
        ("Dồi sụn nướng than hoa", "Dồi sụn tươi", 1.0),
        ("Bê tái chanh cuốn rau", "Thịt bê non", 1.0),
        ("Mực một nắng nướng sa tế", "Mực một nắng", 1.0),
        ("Lẩu riêu cua bắp bò sườn sụn", "Bắp bò & Riêu cua lẩu", 1.0),
        ("Combo Nhậu 4 Người (8 cốc + 4 món)", "Bom Bia Hơi Hà Nội (Lít)", 4.0),
        ("Combo Nhậu 4 Người (8 cốc + 4 món)", "Nem chua rán", 1.0),
    ]
    for m_name, i_name, qn in recipe_links:
        db.add(RecipeItem(menu_item_id=menu_items[m_name].id, ingredient_id=ings[i_name].id, quantity_needed=qn))

    db.add(StockTransaction(ingredient_id=ings["Bom Bia Hơi Hà Nội (Lít)"].id, tx_type="IMPORT", delta_qty=200.0, note="Nhập 4 bom bia hơi Hà Nội đầu ngày", created_by=owner.full_name))

    # 5. Promotions
    db.add_all([
        Promotion(code="BIAHOI10", title="Giảm 10% tối đa 150k (Đơn từ 300k)", discount_type="PERCENT", discount_value=10, max_discount=150000, min_order_amount=300000),
        Promotion(code="VIP20", title="Ưu đãi VIP giảm 20% tối đa 300k (Đơn từ 1tr)", discount_type="PERCENT", discount_value=20, max_discount=300000, min_order_amount=1000000),
        Promotion(code="GIAM50K", title="Giảm 50.000đ cho đơn từ 250.000đ", discount_type="FIXED", discount_value=50000, max_discount=50000, min_order_amount=250000),
    ])

    # 6. Active Shift + Reservation + Realistic Open Orders + Historical Paid Invoices
    shift_today = Shift(
        name="Ca Tối - Cuối Tuần",
        shift_date=now.strftime("%Y-%m-%d"),
        time_range="17:30 - 23:30",
        assigned_zone="Toàn quán",
        staff_id=waiter1.id,
        status="ACTIVE",
        checked_in_at=now - timedelta(hours=2),
        opening_cash=1500000.0,
    )
    db.add(shift_today)

    db.add(Reservation(
        customer_id=customer1.id,
        table_id=tables["VIP-02"].id,
        customer_name=customer1.full_name,
        customer_phone=customer1.phone,
        guest_count=8,
        reserved_time=now + timedelta(hours=1),
        status="CONFIRMED",
        note="Chuẩn bị sẵn 2 tháp bia hơi lạnh & đá",
    ))

    # Open order at T1-01 (linked to customer1 for immediate customer portal testing!)
    ord1 = Order(table_id=tables["T1-01"].id, waiter_id=waiter1.id, customer_id=customer1.id, status="OPEN", current_round=2, opened_at=now - timedelta(minutes=32))
    db.add(ord1)
    db.flush()
    db.add_all([
        OrderItem(order_id=ord1.id, menu_item_id=menu_items["Ca Bia hơi Hà Nội (1.5 Lít)"].id, item_name="Ca Bia hơi Hà Nội (1.5 Lít)", station="BAR", round_no=1, quantity=2, unit_price=42000, status="SERVED", created_by_role="WAITER"),
        OrderItem(order_id=ord1.id, menu_item_id=menu_items["Lạc luộc / Lạc rang húng lìu"].id, item_name="Lạc luộc / Lạc rang húng lìu", station="KITCHEN", round_no=1, quantity=1, unit_price=25000, status="SERVED", created_by_role="WAITER"),
        OrderItem(order_id=ord1.id, menu_item_id=menu_items["Nem chua rán Phố Cổ"].id, item_name="Nem chua rán Phố Cổ", station="KITCHEN", round_no=1, quantity=1, unit_price=65000, status="READY", note="Thêm tương ớt", created_by_role="WAITER"),
        OrderItem(order_id=ord1.id, menu_item_id=menu_items["Dồi sụn nướng than hoa"].id, item_name="Dồi sụn nướng than hoa", station="KITCHEN", round_no=2, quantity=1, unit_price=110000, status="PREPARING", created_by_role="CUSTOMER"),
        OrderItem(order_id=ord1.id, menu_item_id=menu_items["Bia hơi Hà Nội (Cốc 500ml)"].id, item_name="Bia hơi Hà Nội (Cốc 500ml)", station="BAR", round_no=2, quantity=4, unit_price=15000, status="ORDERED", note="Ít bọt", created_by_role="CUSTOMER"),
    ])

    # Open order at T1-02 + Table Call
    ord2 = Order(table_id=tables["T1-02"].id, waiter_id=waiter1.id, status="OPEN", current_round=1, opened_at=now - timedelta(minutes=16))
    db.add(ord2)
    db.flush()
    db.add_all([
        OrderItem(order_id=ord2.id, menu_item_id=menu_items["Tháp Bia hơi tươi (3 Lít)"].id, item_name="Tháp Bia hơi tươi (3 Lít)", station="BAR", round_no=1, quantity=1, unit_price=82000, status="SERVED"),
        OrderItem(order_id=ord2.id, menu_item_id=menu_items["Bê tái chanh cuốn rau"].id, item_name="Bê tái chanh cuốn rau", station="KITCHEN", round_no=1, quantity=1, unit_price=165000, status="ORDERED"),
    ])
    db.add(TableCall(table_id=tables["T1-02"].id, requested_by="Bàn T1-02", call_type="Thêm đá & cốc lạnh", note="Khách xin thêm 2 cốc thủy tinh", status="OPEN"))

    # Pending bill at SV-01 waiting at Cashier (NV13 -> NV14)
    ord3 = Order(table_id=tables["SV-01"].id, waiter_id=waiter1.id, customer_id=customer2.id, status="BILL_REQUESTED", current_round=2, opened_at=now - timedelta(minutes=65))
    db.add(ord3)
    db.flush()
    db.add_all([
        OrderItem(order_id=ord3.id, menu_item_id=menu_items["Tháp Bia hơi tươi (3 Lít)"].id, item_name="Tháp Bia hơi tươi (3 Lít)", station="BAR", round_no=1, quantity=2, unit_price=82000, status="SERVED"),
        OrderItem(order_id=ord3.id, menu_item_id=menu_items["Lẩu riêu cua bắp bò sườn sụn"].id, item_name="Lẩu riêu cua bắp bò sườn sụn", station="KITCHEN", round_no=1, quantity=1, unit_price=380000, status="SERVED"),
        OrderItem(order_id=ord3.id, menu_item_id=menu_items["Chân gà rút xương chiên mắm"].id, item_name="Chân gà rút xương chiên mắm", station="KITCHEN", round_no=2, quantity=1, unit_price=115000, status="SERVED"),
    ])
    db.add(Invoice(
        invoice_code="HD261112-0003",
        order_id=ord3.id,
        table_id=tables["SV-01"].id,
        customer_id=customer2.id,
        subtotal=659000,
        discount_amount=0,
        total_amount=659000,
        status="PENDING",
    ))

    # Historical Paid Orders so Owner/Manager financial report has immediate data
    hist_specs = [
        (tables["T1-03"].id, customer1.id, "HD261112-0001", 626000, 62600, 563400, "BIAHOI10", "VIETQR", now - timedelta(hours=3)),
        (tables["VIP-01"].id, customer2.id, "HD261112-0002", 1200000, 240000, 960000, "VIP20", "CASH", now - timedelta(hours=1, minutes=30)),
    ]
    for tid, cid, code, sub, disc, tot, pcode, meth, ts in hist_specs:
        ho = Order(table_id=tid, waiter_id=waiter1.id, customer_id=cid, status="CLOSED", opened_at=ts - timedelta(hours=1), closed_at=ts)
        db.add(ho)
        db.flush()
        db.add(OrderItem(order_id=ho.id, menu_item_id=menu_items["Tháp Bia hơi tươi (3 Lít)"].id, item_name="Tháp Bia hơi tươi (3 Lít)", station="BAR", quantity=3 if meth == "VIETQR" else 10, unit_price=82000, status="SERVED", created_at=ts))
        db.add(OrderItem(order_id=ho.id, menu_item_id=menu_items["Lẩu riêu cua bắp bò sườn sụn"].id, item_name="Lẩu riêu cua bắp bò sườn sụn", station="KITCHEN", quantity=1, unit_price=380000, status="SERVED", created_at=ts))
        inv = Invoice(invoice_code=code, order_id=ho.id, table_id=tid, customer_id=cid, subtotal=sub, discount_amount=disc, promo_code=pcode, total_amount=tot, status="PAID", created_at=ts, paid_at=ts)
        db.add(inv)
        db.flush()
        db.add(Payment(invoice_id=inv.id, cashier_id=cashier.id, cashier_name=cashier.full_name, method=meth, amount=tot, cash_given=tot, change_amount=0, transaction_ref=f"SEED-{code}", paid_at=ts))

    db.add(IssueReport(order_id=ord2.id, table_id=tables["T1-02"].id, issue_type="Món chậm", description="Khách bàn T1-02 hỏi món Bê tái chanh hơi lâu", severity="MEDIUM", status="OPEN", reported_by=waiter1.full_name))
    db.add_all([
        Notification(target_role="OWNER", title="Cảnh báo tồn kho thấp", message="'Thịt bê non' chỉ còn 7 phần (ngưỡng 8). Nên nhập thêm trước giờ cao điểm.", level="WARNING"),
        Notification(target_role="MANAGER", title="Sự cố bàn T1-02 (NV11)", message="Món Bê tái chanh đang chờ lâu cần ưu tiên.", level="URGENT"),
        Notification(target_role="WAITER", title="Món sẵn sàng - T1-01 (NV07)", message="1x Nem chua rán Phố Cổ đã xong, vui lòng bưng ra bàn.", level="SUCCESS"),
        Notification(target_role="CASHIER", title="Yêu cầu thanh toán - SV-01 (NV13)", message="Hóa đơn HD261112-0003 (659,000đ) đang chờ thu tiền.", level="INFO"),
    ])
    db.add(AuditLog(actor_id=owner.id, actor_name=owner.full_name, actor_role=owner.role, action="SYSTEM_SEED", target_type="Database", target_id="0", detail="Khởi tạo dữ liệu mẫu Hệ thống Quản lý Quán Bia Hơi (6 vai trò)"))
    db.commit()
