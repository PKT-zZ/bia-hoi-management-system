"""Application configuration constants for QuanLyQuanBiaHoi POS & Portal."""
import os
from datetime import timedelta, timezone
from secrets import token_hex

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("BIAHOI_DB_PATH", os.path.join(BASE_DIR, "biahoi.db"))
SECRET_KEY = os.environ.get("BIAHOI_SECRET_KEY") or token_hex(32)
TOKEN_EXPIRE_HOURS = 24
RESTAURANT_TZ = timezone(timedelta(hours=7))

RESTAURANT_INFO = {
    "name": "Bia Hơi Phố Cổ - Hệ thống Quán Nhậu Chuẩn Vị",
    "address": "Số 68 Phố Cổ, Hoàn Kiếm, Hà Nội",
    "phone": "024 3825 6868",
    "bank_name": "Vietcombank (VCB)",
    "bank_account": "1029384756",
    "bank_holder": "NHA HANG BIA HOI PHO CO",
}
