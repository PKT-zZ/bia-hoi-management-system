"""Comprehensive End-to-End API, RBAC (6 Roles), Inventory & NV01-NV17 Workflow Tests."""
from __future__ import annotations

import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import uvicorn

WEBAPP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if WEBAPP_DIR not in sys.path:
    sys.path.insert(0, WEBAPP_DIR)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class QuanLyQuanBiaHoiE2ETests(unittest.TestCase):
    server: uvicorn.Server
    server_thread: threading.Thread
    tmp_dir: tempfile.TemporaryDirectory
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir = tempfile.TemporaryDirectory()
        db_file = os.path.join(cls.tmp_dir.name, "test_biahoi.db")
        os.environ["BIAHOI_DB_PATH"] = db_file

        from app.main import app  # noqa: WPS433

        port = _find_free_port()
        cls.base_url = f"http://127.0.0.1:{port}"
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        cls.server = uvicorn.Server(config)
        cls.server.install_signal_handlers = lambda: None
        cls.server_thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.server_thread.start()

        deadline = time.time() + 15.0
        while time.time() < deadline:
            try:
                status, data = cls.http("GET", "/api/health")
                if status == 200 and data.get("status") == "ok":
                    return
            except Exception:
                time.sleep(0.15)
        raise RuntimeError("Uvicorn test server failed to become ready in time.")

    @classmethod
    def tearDownClass(cls) -> None:
        if hasattr(cls, "server"):
            cls.server.should_exit = True
        if hasattr(cls, "server_thread"):
            cls.server_thread.join(timeout=5.0)
        try:
            from app.core.database import engine
            engine.dispose()
        except Exception:
            pass
        if hasattr(cls, "tmp_dir"):
            shutil.rmtree(cls.tmp_dir.name, ignore_errors=True)

    @classmethod
    def http(
        cls,
        method: str,
        path: str,
        body: dict | None = None,
        token: str | None = None,
        expect_json: bool = True,
    ) -> tuple[int, dict | bytes]:
        url = f"{cls.base_url}{path}"
        headers: dict[str, str] = {}
        data_bytes = None
        if body is not None:
            data_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"

        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw.decode("utf-8")) if expect_json else raw)
        except urllib.error.HTTPError as err:
            raw = err.read()
            if expect_json:
                try:
                    return err.code, json.loads(raw.decode("utf-8"))
                except Exception:
                    return err.code, {"detail": raw.decode("utf-8", errors="replace")}
            return err.code, raw

    @classmethod
    def login(cls, username: str, password: str = "123456") -> tuple[str, dict]:
        status, data = cls.http("POST", "/api/auth/login", {"username": username, "password": password})
        if status != 200:
            raise AssertionError(f"Login failed for {username}: {status} {data}")
        return data["access_token"], data["user"]

    def test_01_health_and_static_assets(self):
        status, data = self.http("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

        for asset_path in (
            "/",
            "/static/css/tokens.css",
            "/static/css/app.css",
            "/static/js/main.js",
            "/static/js/components/posShared.js",
            "/static/js/views/authView.js",
            "/static/js/views/ownerView.js",
            "/static/js/views/managerView.js",
            "/static/js/views/waiterView.js",
            "/static/js/views/kitchenBarView.js",
            "/static/js/views/cashierView.js",
            "/static/js/views/customerView.js",
        ):
            st, raw = self.http("GET", asset_path, expect_json=False)
            self.assertEqual(st, 200, f"Asset missing: {asset_path}")
            self.assertGreater(len(raw), 50)

    def test_02_auth_register_and_password_lifecycle(self):
        st, demo = self.http("GET", "/api/auth/demo-accounts")
        self.assertEqual(st, 200)
        self.assertEqual(len(demo["accounts"]), 6)

        st_bad, _ = self.http("POST", "/api/auth/login", {"username": "chuquan", "password": "wrong"})
        self.assertEqual(st_bad, 401)

        st_reg, reg_data = self.http(
            "POST",
            "/api/auth/register",
            {
                "username": "khachtest99",
                "password": "pass1234",
                "full_name": "Khách Tự Đăng Ký",
                "phone": "0988777666",
                "email": "test@example.com",
            },
        )
        self.assertEqual(st_reg, 201)
        self.assertEqual(reg_data["user"]["role"], "CUSTOMER")

        owner_tok, _ = self.login("chuquan")
        st_u, new_user = self.http(
            "POST",
            "/api/users",
            {
                "username": "phucvu_new",
                "password": "temp123",
                "full_name": "Phục vụ Mới",
                "role": "WAITER",
                "assigned_zone": "Tầng 1",
                "must_change_password": True,
            },
            token=owner_tok,
        )
        self.assertEqual(st_u, 201)
        self.assertTrue(new_user["must_change_password"])

        tok_new, u_new = self.login("phucvu_new", "temp123")
        self.assertTrue(u_new["must_change_password"])

        self.assertEqual(self.http("GET", "/api/auth/me", token=tok_new)[0], 200)
        self.assertEqual(self.http("GET", "/api/orders", token=tok_new)[0], 403)

        st_cp, cp_data = self.http(
            "POST",
            "/api/auth/change-password",
            {"old_password": "temp123", "new_password": "newpass999"},
            token=tok_new,
        )
        self.assertEqual(st_cp, 200)
        self.assertFalse(cp_data["user"]["must_change_password"])

        st_old, _ = self.http("POST", "/api/auth/login", {"username": "phucvu_new", "password": "temp123"})
        self.assertEqual(st_old, 401)

        st_lock, locked = self.http("PATCH", f"/api/users/{new_user['id']}", {"is_active": False}, token=owner_tok)
        self.assertEqual(st_lock, 200)
        self.assertFalse(locked["is_active"])
        st_l2, _ = self.http("POST", "/api/auth/login", {"username": "phucvu_new", "password": "newpass999"})
        self.assertEqual(st_l2, 403)

    def test_03_rbac_matrix_enforcement(self):
        st_unauth, _ = self.http("GET", "/api/orders")
        self.assertEqual(st_unauth, 401)

        owner_tok, _ = self.login("chuquan")
        mgr_tok, _ = self.login("quanly")
        waiter_tok, _ = self.login("phucvu1")
        kds_tok, _ = self.login("bepquay")
        cashier_tok, _ = self.login("thungan")
        cust_tok, _ = self.login("khachhang")

        for path in ("/api/users", "/api/kds/items", "/api/inventory", "/api/reports/overview", "/api/issues", "/api/table-calls"):
            st, _ = self.http("GET", path, token=cust_tok)
            self.assertEqual(st, 403, f"Customer should get 403 on {path}")

        for path in ("/api/users", "/api/reports/overview", "/api/inventory"):
            st, _ = self.http("GET", path, token=waiter_tok)
            self.assertEqual(st, 403, f"Waiter should get 403 on {path}")

        st_inv_kds, _ = self.http("GET", "/api/invoices", token=kds_tok)
        self.assertEqual(st_inv_kds, 403)
        public_menu = self.expect(200, "GET", "/api/menu")
        self.assertTrue(all("cost_price" not in item for item in public_menu["items"]))
        self.expect(403, "GET", "/api/menu/manage", kds_tok)
        private_menu = self.expect(200, "GET", "/api/menu/manage", mgr_tok)
        self.assertTrue(all("cost_price" in item for item in private_menu["items"]))

        st_price_kds, _ = self.http("PATCH", "/api/menu/items/1", {"price": 99999}, token=kds_tok)
        self.assertEqual(st_price_kds, 403)

        st_rep_cash, _ = self.http("GET", "/api/reports/overview", token=cashier_tok)
        self.assertEqual(st_rep_cash, 403)
        st_kds_cash, _ = self.http("GET", "/api/kds/items", token=cashier_tok)
        self.assertEqual(st_kds_cash, 403)

        st_usr_mgr, _ = self.http(
            "POST",
            "/api/users",
            {"username": "illegalmgr", "password": "123456", "full_name": "Illegal", "role": "WAITER"},
            token=mgr_tok,
        )
        self.assertEqual(st_usr_mgr, 403)
        st_rep_mgr, rep_mgr = self.http("GET", "/api/reports/overview", token=mgr_tok)
        self.assertEqual(st_rep_mgr, 200)
        self.assertNotIn("estimated_cogs", rep_mgr)
        self.assertNotIn("estimated_profit", rep_mgr)
        self.assertTrue(rep_mgr["top_items"])
        self.assertTrue(all("cost" not in item for item in rep_mgr["top_items"]))

        st_rep_own, rep_own = self.http("GET", "/api/reports/overview", token=owner_tok)
        self.assertEqual(st_rep_own, 200)
        self.assertIn("estimated_cogs", rep_own)
        self.assertIn("estimated_profit", rep_own)
        self.assertTrue(all("cost" in item for item in rep_own["top_items"]))

    def test_04_full_17_workflows_and_pdf_receipt(self):
        owner_tok, _ = self.login("chuquan")
        mgr_tok, _ = self.login("quanly")
        waiter_tok, _ = self.login("phucvu1")
        kds_tok, _ = self.login("bepquay")
        cashier_tok, _ = self.login("thungan")
        cust_tok, _ = self.login("khachvip")

        # Close the seeded shift before starting the next cash-register window.
        prev = self.http("GET", "/api/shifts/handover-preview", token=cashier_tok)[1]
        if prev["active_shift_id"]:
            self.assertEqual(self.http("POST", "/api/shifts/handover", {
                "shift_id": prev["active_shift_id"], "actual_cash": prev["expected_cash"]
            }, token=cashier_tok)[0], 200)

        # NV01: Create & Check-in Shift
        st_sc, shift = self.http(
            "POST",
            "/api/shifts",
            {
                "name": "Ca Tối Kiểm Thử",
                "shift_date": "2026-11-12",
                "time_range": "18:00 - 23:00",
                "assigned_zone": "Sân vườn",
                "opening_cash": 1000000,
            },
            token=mgr_tok,
        )
        self.assertEqual(st_sc, 201)
        st_ci, _ = self.http("POST", f"/api/shifts/{shift['id']}/check-in", token=waiter_tok)
        self.assertEqual(st_ci, 200)

        _, tbl_res = self.http("GET", "/api/tables", token=waiter_tok)
        avail_tbl = next(t for t in tbl_res["tables"] if t["status"] == "AVAILABLE")
        table_id = avail_tbl["id"]

        # Reserve -> Cancel -> Reserve -> Seat (NV02)
        st_r1, r1 = self.http(
            "POST",
            "/api/reservations",
            {
                "table_id": table_id,
                "customer_name": "Khách VIP",
                "customer_phone": "0912345678",
                "guest_count": 4,
                "reserved_time": self.future_time(),
            },
            token=cust_tok,
        )
        self.assertEqual(st_r1, 201)
        st_rc, _ = self.http("POST", f"/api/reservations/{r1['id']}/cancel", token=cust_tok)
        self.assertEqual(st_rc, 200)

        st_r2, r2 = self.http(
            "POST",
            "/api/reservations",
            {
                "table_id": table_id,
                "customer_name": "Khách VIP Checkin",
                "customer_phone": "0912345678",
                "guest_count": 4,
                "reserved_time": self.future_time(),
            },
            token=cust_tok,
        )
        self.assertEqual(st_r2, 201)

        st_seat, seat_data = self.http(
            "POST",
            f"/api/tables/{table_id}/seat",
            {"guest_count": 4, "reservation_id": r2["id"], "notes": "Bàn VIP"},
            token=waiter_tok,
        )
        self.assertEqual(st_seat, 200)
        order_id = seat_data["order_id"]

        _, menu_res = self.http("GET", "/api/menu")
        avail_menu = [m for m in menu_res["items"] if m["is_available"]]
        bar_item = next(m for m in avail_menu if m["station"] == "BAR")
        kitchen_items = [m for m in avail_menu if m["station"] == "KITCHEN"]
        self.assertGreaterEqual(len(kitchen_items), 3)
        k1, k2, k3 = kitchen_items[0], kitchen_items[1], kitchen_items[2]

        _, inv_before = self.http("GET", "/api/inventory", token=owner_tok)
        total_stock_before = sum(i["stock_qty"] for i in inv_before["ingredients"])

        # NV04: Add Round 1 items
        st_add, ord_after_r1 = self.http(
            "POST",
            f"/api/orders/{order_id}/items",
            {
                "items": [
                    {"menu_item_id": bar_item["id"], "quantity": 4, "note": "Ít bọt"},
                    {"menu_item_id": k1["id"], "quantity": 1, "note": ""},
                    {"menu_item_id": k2["id"], "quantity": 1, "note": ""},
                ]
            },
            token=waiter_tok,
        )
        self.assertEqual(st_add, 201)
        self.assertGreaterEqual(len(ord_after_r1["items"]), 3)

        _, inv_after = self.http("GET", "/api/inventory", token=owner_tok)
        total_stock_after = sum(i["stock_qty"] for i in inv_after["ingredients"])
        self.assertLess(total_stock_after, total_stock_before)

        bar_oi = next(i for i in ord_after_r1["items"] if i["menu_item_id"] == bar_item["id"])
        k1_oi = next(i for i in ord_after_r1["items"] if i["menu_item_id"] == k1["id"])
        k2_oi = next(i for i in ord_after_r1["items"] if i["menu_item_id"] == k2["id"])

        # NV06: Kitchen marks k2 OUT_OF_STOCK & disables menu item -> Substitute with k3
        st_oos, oos_res = self.http(
            "POST",
            f"/api/order-items/{k2_oi['id']}/out-of-stock",
            {"reason": "Hết nguyên liệu tươi", "disable_menu_item": True},
            token=kds_tok,
        )
        self.assertEqual(st_oos, 200)
        self.assertEqual(oos_res["status"], "UNAVAILABLE")

        st_dis, _ = self.http(
            "POST",
            f"/api/orders/{order_id}/items",
            {"items": [{"menu_item_id": k2["id"], "quantity": 1}]},
            token=waiter_tok,
        )
        self.assertEqual(st_dis, 400)

        st_sub, sub_ord = self.http(
            "POST",
            f"/api/order-items/{k2_oi['id']}/substitute",
            {"new_menu_item_id": k3["id"], "quantity": 1, "note": "Đổi sang món k3"},
            token=waiter_tok,
        )
        self.assertEqual(st_sub, 200)
        k3_oi = next(i for i in sub_ord["items"] if i["menu_item_id"] == k3["id"] and i["status"] == "ORDERED")
        self.http("PATCH", f"/api/menu/items/{k2['id']}", {"is_available": True}, token=kds_tok)

        # NV05 + NV10 RBAC Check
        self.http("POST", f"/api/order-items/{bar_oi['id']}/prepare", token=kds_tok)
        self.http("POST", f"/api/order-items/{k1_oi['id']}/prepare", token=kds_tok)

        st_w_cancel_late, _ = self.http(
            "POST",
            f"/api/order-items/{k1_oi['id']}/cancel",
            {"reason": "Waiter tries late cancel"},
            token=waiter_tok,
        )
        self.assertEqual(st_w_cancel_late, 403)

        st_mgr_cancel, mgr_cancel_res = self.http(
            "POST",
            f"/api/order-items/{k1_oi['id']}/cancel",
            {"reason": "Quản lý duyệt hủy"},
            token=mgr_tok,
        )
        self.assertEqual(st_mgr_cancel, 200)
        self.assertEqual(mgr_cancel_res["status"], "CANCELLED")

        # NV09 + NV10 Ordered Cancel by Customer
        st_r2_add, ord_r2 = self.http(
            "POST",
            f"/api/orders/{order_id}/items",
            {"items": [{"menu_item_id": bar_item["id"], "quantity": 2, "note": "Lượt 2"}]},
            token=cust_tok,
        )
        self.assertEqual(st_r2_add, 201)
        extra_oi = max(ord_r2["items"], key=lambda x: x["id"])
        st_cust_cancel, cust_cancel_res = self.http(
            "POST",
            f"/api/order-items/{extra_oi['id']}/cancel",
            {"reason": "Khách bấm nhầm"},
            token=cust_tok,
        )
        self.assertEqual(st_cust_cancel, 200)
        self.assertEqual(cust_cancel_res["status"], "CANCELLED")

        # NV05 READY -> NV07 SERVE
        for oi_id in (bar_oi["id"], k3_oi["id"]):
            st_rdy, _ = self.http("POST", f"/api/order-items/{oi_id}/ready", token=kds_tok)
            self.assertEqual(st_rdy, 200)
            st_srv, _ = self.http("POST", f"/api/order-items/{oi_id}/serve", token=waiter_tok)
            self.assertEqual(st_srv, 200)

        # NV08 Table Care Call + Resolve
        st_call, call_res = self.http(
            "POST",
            f"/api/tables/{table_id}/calls",
            {"call_type": "Thêm đá", "note": "1 xô đá nhỏ"},
            token=cust_tok,
        )
        self.assertEqual(st_call, 201)
        st_res_call, _ = self.http("POST", f"/api/table-calls/{call_res['id']}/resolve", token=waiter_tok)
        self.assertEqual(st_res_call, 200)

        # NV11 Issue Report + RBAC Compensation
        st_iss, iss_res = self.http(
            "POST",
            "/api/issues",
            {"order_id": order_id, "issue_type": "Chờ món lâu", "description": "Khách đợi 20 phút", "severity": "HIGH"},
            token=cust_tok,
        )
        self.assertEqual(st_iss, 201)

        st_w_iss, _ = self.http(
            "POST",
            f"/api/issues/{iss_res['id']}/resolve",
            {"status": "RESOLVED", "resolution_action": "Giảm giá", "discount_compensation": 20000},
            token=waiter_tok,
        )
        self.assertEqual(st_w_iss, 403)

        st_m_iss, _ = self.http(
            "POST",
            f"/api/issues/{iss_res['id']}/resolve",
            {"status": "RESOLVED", "resolution_action": "Xin lỗi & giảm bù 20k", "discount_compensation": 20000},
            token=mgr_tok,
        )
        self.assertEqual(st_m_iss, 200)

        # NV13 Request Bill -> NV14 Pay + PDF
        st_bill, inv = self.http("POST", f"/api/orders/{order_id}/request-bill", {}, token=waiter_tok)
        self.assertEqual(st_bill, 200)
        self.assertEqual(inv["status"], "PENDING")
        self.assertGreaterEqual(inv["discount_amount"], 20000)

        if inv["total_amount"] > 1000:
            st_under, _ = self.http(
                "POST",
                f"/api/invoices/{inv['id']}/pay",
                {"method": "CASH", "cash_given": 500, "expected_total": inv["total_amount"]},
                token=cashier_tok,
            )
            self.assertEqual(st_under, 400)

        st_pay, pay_res = self.http(
            "POST",
            f"/api/invoices/{inv['id']}/pay",
            {"method": "VIETQR", "transaction_ref": "VCB-TEST-888", "expected_total": inv["total_amount"]},
            token=cashier_tok,
        )
        self.assertEqual(st_pay, 200)
        self.assertEqual(pay_res["invoice"]["status"], "PAID")

        st_pdf, pdf_bytes = self.http("GET", f"/api/invoices/{inv['id']}/pdf?token={cust_tok}", expect_json=False)
        self.assertEqual(st_pdf, 200)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"), "PDF invoice must start with %PDF-")
        self.assertGreater(len(pdf_bytes), 1000)

        # NV15 Finish Service -> NV16 Mark Clean
        st_fin, fin_tbl = self.http("POST", f"/api/tables/{table_id}/finish-service", token=waiter_tok)
        self.assertEqual(st_fin, 200)
        self.assertEqual(fin_tbl["status"], "CLEANING")

        st_cln, cln_tbl = self.http("POST", f"/api/tables/{table_id}/mark-clean", token=waiter_tok)
        self.assertEqual(st_cln, 200)
        self.assertEqual(cln_tbl["status"], "AVAILABLE")

        # NV17 Shift Handover
        st_hp, preview = self.http("GET", "/api/shifts/handover-preview", token=cashier_tok)
        self.assertEqual(st_hp, 200)
        st_ho, ho_res = self.http(
            "POST",
            "/api/shifts/handover",
            {
                "shift_id": shift["id"],
                "actual_cash": preview["expected_cash"],
                "handover_notes": "Bàn giao ca test hoàn tất",
                "acknowledged_by": "Quản lý ca đêm",
            },
            token=cashier_tok,
        )
        self.assertEqual(st_ho, 200)
        self.assertIn("handover_id", ho_res)

    @staticmethod
    def future_time():
        return (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()

    def expect(self, code, method, path, token=None, body=None):
        actual, data = self.http(method, path, body, token=token)
        self.assertEqual(actual, code, f"{method} {path}: {data}")
        return data

    def new_table(self, code, capacity=4):
        manager, _ = self.login("quanly")
        zone_id = self.expect(200, "GET", "/api/zones")["zones"][0]["id"]
        return self.expect(201, "POST", "/api/tables", manager, {
            "zone_id": zone_id, "code": code, "name": f"Bàn {code}", "capacity": capacity
        })["id"]

    def open_order(self, code, waiter):
        table_id = self.new_table(code)
        return self.expect(200, "POST", f"/api/tables/{table_id}/seat", waiter, {"guest_count": 2})["order_id"]

    def add_beer(self, order_id, waiter, quantity=1):
        menu = self.expect(200, "GET", "/api/menu")
        beer = next(m for m in menu["items"] if m["price"] == 15000 and m["station"] == "BAR")
        result = self.expect(201, "POST", f"/api/orders/{order_id}/items", waiter, {
            "items": [{"menu_item_id": beer["id"], "quantity": quantity}]
        })
        return max(i["id"] for i in result["items"])

    def serve(self, item_id, waiter):
        kds, _ = self.login("bepquay")
        self.expect(200, "POST", f"/api/order-items/{item_id}/ready", kds)
        self.expect(200, "POST", f"/api/order-items/{item_id}/serve", waiter)

    def start_shift(self, opening, manager, cashier):
        shift = self.expect(201, "POST", "/api/shifts", manager, {
            "name": f"Ca kiểm thử {opening}", "shift_date": self.future_time()[:10],
            "opening_cash": opening
        })
        self.expect(200, "POST", f"/api/shifts/{shift['id']}/check-in", cashier)
        return shift["id"]

    def close_shift(self, shift_id, cashier, actual_cash):
        return self.expect(200, "POST", "/api/shifts/handover", cashier, {
            "shift_id": shift_id, "actual_cash": actual_cash
        })

    def test_05_reopen_bill_and_lock_paid_order(self):
        waiter, _ = self.login("phucvu1")
        manager, _ = self.login("quanly")
        cashier, _ = self.login("thungan")
        kds, _ = self.login("bepquay")
        guest, _ = self.login("khachhang")
        open_shift = self.expect(200, "GET", "/api/shifts/handover-preview", cashier)["active_shift_id"]
        if open_shift is None:
            self.start_shift(300000, manager, cashier)

        table_id = self.new_table("HD-TEST")
        order_id = self.expect(200, "POST", f"/api/tables/{table_id}/seat", guest, {"guest_count": 2})["order_id"]
        order_path = f"/api/orders/{order_id}"
        first = self.add_beer(order_id, waiter)
        self.expect(200, "POST", f"/api/order-items/{first}/ready", kds)
        self.expect(400, "POST", f"{order_path}/request-bill", waiter)
        self.expect(200, "POST", f"/api/order-items/{first}/serve", waiter)
        invoice = self.expect(200, "POST", f"{order_path}/request-bill", waiter)
        self.assertEqual(invoice["total_amount"], 15000)
        inv_path = f"/api/invoices/{invoice['id']}"

        extra = self.add_beer(order_id, waiter, quantity=2)
        self.assertEqual(self.expect(200, "GET", order_path, waiter)["table_status"], "OCCUPIED")
        self.assertEqual(self.expect(200, "GET", inv_path, cashier)["status"], "STALE")
        self.expect(409, "POST", f"{inv_path}/pay", cashier, {"method": "CASH", "cash_given": 15000, "expected_total": 15000})
        self.expect(409, "POST", f"{inv_path}/apply-promo", cashier, {"promo_code": "BIAHOI10"})
        self.assertEqual(self.http("GET", f"{inv_path}/pdf", token=cashier, expect_json=False)[0], 409)
        pending = self.expect(200, "GET", "/api/invoices?status=PENDING", cashier)["invoices"]
        self.assertNotIn(invoice["id"], [i["id"] for i in pending])

        self.serve(extra, waiter)
        issue = self.expect(201, "POST", "/api/issues", waiter, {
            "order_id": order_id, "issue_type": "Phục vụ", "description": "Đợi lâu"
        })
        revised = self.expect(200, "POST", f"{order_path}/request-bill", waiter)
        self.assertEqual((invoice["id"], revised["total_amount"]), (revised["id"], 45000))
        self.expect(409, "POST", f"{inv_path}/pay", cashier, {"method": "VIETQR", "expected_total": 15000})
        compensation = {"resolution_action": "Giảm bù", "discount_compensation": 5000}
        self.expect(200, "POST", f"/api/issues/{issue['id']}/resolve", manager, compensation)
        self.expect(409, "POST", f"{inv_path}/pay", cashier, {"method": "VIETQR", "expected_total": 45000})
        final = self.expect(200, "POST", f"{order_path}/request-bill", waiter)
        self.assertEqual(final["total_amount"], 40000)
        self.expect(201, "POST", "/api/promotions", manager, {
            "code": "BILLTEST", "title": "Ưu đãi kiểm thử", "discount_type": "FIXED", "discount_value": 1000
        })
        for token in (guest, waiter):
            self.expect(403, "POST", f"{order_path}/request-bill", token, {"promo_code": "BILLTEST"})
        discounted = self.expect(200, "POST", f"{inv_path}/apply-promo", cashier, {"promo_code": "BILLTEST"})
        self.assertEqual(discounted["total_amount"], 39000)
        for token in (guest, waiter):
            repeated = self.expect(200, "POST", f"{order_path}/request-bill", token, {})
            self.assertEqual((repeated["id"], repeated["promo_code"], repeated["total_amount"]),
                             (discounted["id"], "BILLTEST", 39000))
        self.expect(422, "POST", f"{inv_path}/pay", cashier, {"method": "VIETQR"})
        self.expect(422, "POST", f"{inv_path}/pay", cashier, {"method": "VIETQR", "expected_total": None})

        def pay(_):
            return self.http("POST", f"{inv_path}/pay", {"method": "VIETQR", "expected_total": 39000}, cashier)[0]

        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(pay, range(2))), [200, 400])
        paid = self.expect(200, "GET", inv_path, cashier)
        self.assertEqual(len(paid["payments"]), 1)
        self.assertEqual(paid["payments"][0]["amount"], 39000)
        for verb, path, actor, body in (
            ("POST", f"{order_path}/items", manager, {"items": [{"menu_item_id": 1}]}),
            ("POST", f"/api/order-items/{first}/cancel", manager, {}),
            ("POST", f"/api/order-items/{first}/substitute", manager, {"new_menu_item_id": 1}),
            ("PATCH", f"/api/order-items/{first}", manager, {"quantity": 3}),
            ("POST", f"/api/order-items/{first}/out-of-stock", kds, {}),
            ("POST", f"/api/order-items/{first}/prepare", kds, None),
            ("POST", f"/api/order-items/{first}/ready", kds, None),
            ("POST", f"/api/order-items/{first}/serve", waiter, None),
            ("POST", f"{inv_path}/apply-promo", cashier, {"promo_code": "BIAHOI10"}),
            ("POST", f"/api/issues/{issue['id']}/resolve", manager, compensation),
        ):
            with self.subTest(path=path):
                self.expect(400, verb, path, actor, body)
        current = self.expect(200, "GET", order_path, waiter)
        self.assertEqual(current["subtotal"], 45000)
        self.expect(200, "POST", f"/api/tables/{current['table_id']}/finish-service", waiter)
        self.expect(400, "POST", f"/api/order-items/{first}/cancel", manager, {})

    def test_06_customer_object_ownership_and_reservation_validation(self):
        customer, user = self.login("khachhang")
        other, other_user = self.login("khachvip")
        waiter, _ = self.login("phucvu1")
        kds, _ = self.login("bepquay")
        cashier, _ = self.login("thungan")
        table_id = self.new_table("RBAC-TEST", capacity=2)
        seat = f"/api/tables/{table_id}/seat"
        reservation = {
            "table_id": table_id, "guest_count": 2, "customer_name": "Khách kiểm thử",
            "customer_phone": "0900000000", "reserved_time": self.future_time()
        }
        for invalid in ("ngày mai", "2026-99-11 19:00", "2000-01-01 19:00", "2099-01-01"):
            self.expect(422, "POST", "/api/reservations", customer, {**reservation, "reserved_time": invalid})
        self.expect(400, "POST", "/api/reservations", customer, {**reservation, "guest_count": 3})
        self.expect(400, "POST", seat, waiter, {"guest_count": 3})
        self.expect(403, "POST", seat, customer, {"guest_count": 2, "customer_id": other_user["id"]})
        res = self.expect(201, "POST", "/api/reservations", customer, reservation)
        for token, can_read in ((customer, True), (waiter, True), (other, False)):
            visible = self.expect(200, "GET", "/api/reservations", token)["reservations"]
            self.assertEqual(res["id"] in {row["id"] for row in visible}, can_read)
        for token in (kds, cashier):
            self.expect(403, "GET", "/api/reservations", token)
        checkin = {"guest_count": 2, "reservation_id": res["id"]}
        self.expect(409, "POST", seat, other, {"guest_count": 2})
        self.expect(403, "POST", seat, other, checkin)
        wrong_table = self.new_table("RBAC-WRONG")
        self.expect(409, "POST", f"/api/tables/{wrong_table}/seat", waiter, checkin)
        self.expect(403, "POST", f"/api/reservations/{res['id']}/cancel", other)
        order = self.expect(200, "POST", seat, customer, checkin)["order_id"]
        self.assertEqual(self.expect(200, "GET", f"/api/orders/{order}", customer)["customer_id"], user["id"])
        self.expect(403, "GET", f"/api/orders/{order}", other)

        race_table = self.new_table("RBAC-RACE")
        race_path = f"/api/tables/{race_table}/seat"

        def seat_same_table(token):
            return self.http("POST", race_path, {"guest_count": 2}, token)[0]

        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(seat_same_table, (customer, other))), [200, 409])

        walk_in = self.open_order("RBAC-WALKIN", waiter)
        walk_path = f"/api/orders/{walk_in}"
        guest_table = self.expect(200, "GET", walk_path, waiter)["table_id"]
        self.expect(403, "GET", walk_path, customer)
        self.expect(403, "POST", f"{walk_path}/request-bill", customer)
        self.expect(403, "POST", f"/api/tables/{guest_table}/calls", customer, {"call_type": "Thêm đá"})
        item_id = self.add_beer(walk_in, waiter)
        self.expect(403, "POST", f"/api/order-items/{item_id}/cancel", customer, {})
        self.serve(item_id, waiter)
        invoice_id = self.expect(200, "POST", f"{walk_path}/request-bill", waiter)["id"]
        for role in (kds, customer):
            self.expect(403, "GET", f"/api/invoices/{invoice_id}", role)
            self.assertEqual(self.http("GET", f"/api/invoices/{invoice_id}/pdf", token=role, expect_json=False)[0], 403)

    def test_07_handover_counts_only_shift_transactions(self):
        manager, _ = self.login("quanly")
        waiter, _ = self.login("phucvu1")
        cashier, _ = self.login("thungan")
        path = "/api/shifts/handover-preview"
        active = self.expect(200, "GET", path, cashier)
        if active["active_shift_id"]:
            self.close_shift(active["active_shift_id"], cashier, active["expected_cash"])

        def pay_new_bill(code, quantity, method):
            order_id = self.open_order(code, waiter)
            self.serve(self.add_beer(order_id, waiter, quantity), waiter)
            inv = self.expect(200, "POST", f"/api/orders/{order_id}/request-bill", waiter)
            self.expect(200, "POST", f"/api/invoices/{inv['id']}/pay", cashier, {
                "method": method, "cash_given": 100000, "expected_total": inv["total_amount"]
            })

        first = self.start_shift(100000, manager, cashier)
        pay_new_bill("CA1-TM", 1, "CASH")
        pay_new_bill("CA1-THE", 2, "CARD")
        a = self.expect(200, "GET", f"{path}?shift_id={first}", cashier)
        self.assertEqual((a["cash_revenue"], a["qr_revenue"], a["card_revenue"], a["expected_cash"]),
                         (15000, 0, 30000, 115000))
        self.close_shift(first, cashier, 115000)
        self.expect(409, "POST", f"/api/shifts/{first}/check-in", cashier)

        second = self.start_shift(200000, manager, cashier)
        pay_new_bill("CA2-TM", 3, "CASH")
        pay_new_bill("CA2-QR", 2, "VIETQR")
        self.expect(200, "POST", f"/api/shifts/{second}/check-in", cashier)
        b = self.expect(200, "GET", path, cashier)
        self.assertEqual((b["active_shift_id"], b["cash_revenue"], b["qr_revenue"], b["card_revenue"],
                          b["expected_cash"], b["total_revenue"]),
                         (second, 45000, 30000, 0, 245000, 75000))
        self.expect(409, "POST", "/api/shifts/handover", cashier, {"shift_id": first, "actual_cash": 1})
        handover = self.close_shift(second, cashier, 244000)
        entries = self.expect(200, "GET", "/api/shifts", cashier)["handovers"]
        entry = next(h for h in entries if h["id"] == handover["handover_id"])
        self.assertEqual((entry["shift_id"], entry["expected_cash"], entry["actual_cash"], entry["qr_revenue"]),
                         (second, 245000, 244000, 30000))

    def test_08_stock_rollback_and_one_restore(self):
        owner, _ = self.login("chuquan")
        waiter, _ = self.login("phucvu1")
        kds, _ = self.login("bepquay")
        order_id = self.open_order("KHO-TEST", waiter)
        path = f"/api/orders/{order_id}/items"
        beer = next(m for m in self.expect(200, "GET", "/api/menu")["items"] if m["price"] == 15000)

        def beer_stock():
            items = self.expect(200, "GET", "/api/inventory", owner)["ingredients"]
            return next(i["stock_qty"] for i in items if "Bom Bia Hơi Hà Nội" in i["name"])

        before = beer_stock()
        reports_path = "/api/reports/overview"
        initial_report = self.expect(200, "GET", reports_path, owner)
        self.expect(404, "POST", path, waiter, {"items": [
            {"menu_item_id": beer["id"], "quantity": 1}, {"menu_item_id": -1}
        ]})
        self.assertEqual(beer_stock(), before)
        item_id = self.add_beer(order_id, waiter, quantity=2)
        self.assertLess(beer_stock(), before)
        with_open_order = self.expect(200, "GET", reports_path, owner)
        for key in ("total_revenue", "estimated_cogs", "estimated_profit", "top_items"):
            self.assertEqual(initial_report[key], with_open_order[key])
        self.expect(200, "POST", f"/api/order-items/{item_id}/out-of-stock", kds, {"disable_menu_item": False})
        self.assertEqual(beer_stock(), before)
        self.expect(200, "POST", f"/api/order-items/{item_id}/cancel", waiter, {})
        self.assertEqual(beer_stock(), before)
        self.expect(400, "POST", f"/api/order-items/{item_id}/cancel", waiter, {})
        self.assertEqual(beer_stock(), before)


    def test_09_closed_order_isolated_from_next_table_session(self):
        guest_a, _ = self.login("khachhang")
        guest_b, user_b = self.login("khachvip")
        waiter, _ = self.login("phucvu1")
        table_id = self.new_table("PHIEN-TEST")
        seat_path = f"/api/tables/{table_id}/seat"
        call_path = f"/api/tables/{table_id}/calls"

        order_a = self.expect(200, "POST", seat_path, guest_a, {"guest_count": 2})["order_id"]
        self.expect(200, "POST", f"/api/tables/{table_id}/finish-service", waiter)
        self.expect(200, "POST", f"/api/tables/{table_id}/mark-clean", waiter)

        order_b = self.expect(200, "POST", seat_path, guest_b, {
            "guest_count": 3, "notes": "TEST-PRIVATE-TABLE-NOTE"
        })["order_id"]
        self.assertNotEqual(order_a, order_b)
        call = self.expect(201, "POST", call_path, guest_b, {
            "call_type": "Thêm đá", "note": "TEST-PRIVATE-NOTE"
        })

        current = self.expect(200, "GET", f"/api/orders/{order_b}", guest_b)
        self.assertEqual(current["table_status"], "OCCUPIED")
        self.assertEqual([(c["id"], c["note"], c["requested_by"]) for c in current["open_calls"]],
                         [(call["id"], "TEST-PRIVATE-NOTE", user_b["full_name"])])
        self.assertGreater(current["priority_score"], 0)

        visible_a = self.expect(200, "GET", "/api/tables", guest_a)["tables"]
        public_table = next(table for table in visible_a if table["id"] == table_id)
        self.assertEqual(public_table["status"], "OCCUPIED")
        self.assertEqual(public_table["guest_count"], 0)
        self.assertIsNone(public_table["seated_at"])
        self.assertEqual(public_table["notes"], "")
        self.assertIsNone(public_table["active_order_id"])
        self.assertIsNone(public_table["active_order_status"])

        visible_b = self.expect(200, "GET", "/api/tables", guest_b)["tables"]
        own_table = next(table for table in visible_b if table["id"] == table_id)
        self.assertEqual(own_table["guest_count"], 3)
        self.assertIsNotNone(own_table["seated_at"])
        self.assertEqual(own_table["notes"], "TEST-PRIVATE-TABLE-NOTE")
        self.assertEqual(own_table["active_order_id"], order_b)

        old_path = f"/api/orders/{order_a}"
        history = self.expect(200, "GET", old_path, guest_a)
        self.assertEqual(history["status"], "CLOSED")
        self.assertEqual(history["table_id"], table_id)
        self.assertEqual(history["open_calls"], [])
        self.assertEqual(history["open_issues"], [])
        self.assertEqual(history["table_status"], "")
        for key in ("ready_count", "unavailable_count", "waiting_minutes", "priority_score"):
            self.assertEqual(history[key], 0)

        all_orders = self.expect(200, "GET", "/api/orders?status=ALL", guest_a)
        listed = next(order for order in all_orders["orders"] if order["id"] == order_a)
        self.assertEqual(listed, history)
        self.expect(403, "GET", f"/api/orders/{order_b}", guest_a)


if __name__ == "__main__":
    unittest.main(verbosity=2)
