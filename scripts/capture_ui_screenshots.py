"""Start isolated local FastAPI server + headless MS Edge CDP, test real UI clicks & capture screenshots."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

import uvicorn

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEBAPP_DIR = os.path.join(ROOT_DIR, "webapp")
DIAGRAMS_DIR = os.path.join(ROOT_DIR, "diagrams")
EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

if WEBAPP_DIR not in sys.path:
    sys.path.insert(0, WEBAPP_DIR)


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class MinimalCDP:
    """Zero-dependency WebSocket client for Chrome/Edge DevTools Protocol."""

    def __init__(self, ws_url: str):
        assert ws_url.startswith("ws://")
        host_port, path = ws_url[5:].split("/", 1)
        host, port_s = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=15)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self.seq = 0
        self.console_errors: list[str] = []

    def _send_frame(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", n))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_exact(self, n: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < n:
            part = self.sock.recv(n - len(chunks))
            if not part:
                raise ConnectionError("WebSocket closed")
            chunks.extend(part)
        return bytes(chunks)

    def _recv_msg(self) -> dict:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            masked = bool(b2 & 0x80)
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else b""
            payload = self._recv_exact(length)
            if masked:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x8:
                raise ConnectionError("WebSocket close frame")
            if opcode == 0x9:  # ping -> pong
                continue
            if opcode == 0x1:
                msg = json.loads(payload.decode("utf-8"))
                if msg.get("method") == "Runtime.exceptionThrown":
                    self.console_errors.append(json.dumps(msg["params"], ensure_ascii=False))
                return msg

    def call(self, method: str, params: dict | None = None) -> dict:
        self.seq += 1
        cmd_id = self.seq
        self._send_frame(json.dumps({"id": cmd_id, "method": method, "params": params or {}}))
        while True:
            msg = self._recv_msg()
            if msg.get("id") == cmd_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP error on {method}: {msg['error']}")
                return msg.get("result", {})

    def eval_js(self, expr: str):
        res = self.call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in res:
            self.console_errors.append(json.dumps(res["exceptionDetails"], ensure_ascii=False))
        return res.get("result", {}).get("value")

    def screenshot(self, out_path: str) -> None:
        res = self.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
        raw = base64.b64decode(res["data"])
        with open(out_path, "wb") as f:
            f.write(raw)

    def close(self) -> None:
        self.sock.close()


def wait_until(fn, timeout: float = 8.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if fn():
            return
        time.sleep(0.15)
    raise TimeoutError("Timed out waiting for UI state")


def main() -> int:
    if not os.path.exists(EDGE_PATH):
        print(f"Edge not found at {EDGE_PATH}")
        return 1

    os.makedirs(DIAGRAMS_DIR, exist_ok=True)
    tmp_dir = tempfile.mkdtemp(prefix="biahoi_ui_")
    os.environ["BIAHOI_DB_PATH"] = os.path.join(tmp_dir, "ui_db.db")

    from app.main import app  # noqa: WPS433

    web_port = find_free_port()
    cdp_port = find_free_port()
    base_url = f"http://127.0.0.1:{web_port}"

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=web_port, log_level="warning"))
    server.install_signal_handlers = lambda: None
    srv_thread = threading.Thread(target=server.run, daemon=True)
    srv_thread.start()

    wait_until(lambda: urllib.request.urlopen(f"{base_url}/api/health", timeout=2).status == 200)

    edge_profile = os.path.join(tmp_dir, "edge_profile")
    proc = subprocess.Popen(
        [
            EDGE_PATH,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={edge_profile}",
            "--window-size=1440,920",
            base_url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        targets = []

        def _ready():
            nonlocal targets
            try:
                raw = urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json/list", timeout=2).read()
                targets = [t for t in json.loads(raw.decode()) if t.get("type") == "page"]
                return len(targets) > 0
            except Exception:
                return False

        wait_until(_ready, timeout=12.0)
        cdp = MinimalCDP(targets[0]["webSocketDebuggerUrl"])
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1440, "height": 920, "deviceScaleFactor": 1, "mobile": False})

        # 1. Login screen
        wait_until(lambda: bool(cdp.eval_js("document.querySelectorAll('[data-demo-user]').length === 6")))
        time.sleep(0.3)
        cdp.screenshot(os.path.join(DIAGRAMS_DIR, "ui_login.png"))
        print("Saved ui_login.png")

        # 2. Click through roles via genuine UI buttons
        role_screens = [
            ("chuquan", "ui_owner.png", "Chủ quán"),
            ("quanly", "ui_manager.png", "Quản lý"),
            ("phucvu1", "ui_waiter.png", "Phục vụ"),
            ("bepquay", "ui_kds.png", "Bếp"),
            ("thungan", "ui_cashier.png", "Thu ngân"),
            ("khachhang", "ui_customer.png", "Khách hàng"),
        ]
        for username, fname, expected_text in role_screens:
            clicked = cdp.eval_js(
                f"(() => {{ const b = document.querySelector('[data-demo-user=\"{username}\"]'); if (b) {{ b.click(); return true; }} return false; }})()"
            )
            print(f"Clicked {username}: {clicked}")
            try:
                wait_until(
                    lambda txt=expected_text: bool(
                        cdp.eval_js(
                            f"Boolean(document.body.innerText.includes({json.dumps(txt)}) && document.querySelector('#main-content .card, #main-content .kpi-card'))"
                        )
                    ),
                    timeout=12.0,
                )
            except TimeoutError:
                print("DEBUG URL:", cdp.eval_js("location.href"))
                print("DEBUG TEXT:", cdp.eval_js("document.body.innerText.slice(0, 600)"))
                print("DEBUG MAIN:", cdp.eval_js("document.getElementById('main-content')?.innerHTML?.slice(0, 600) || ''"))
                print("DEBUG ERRORS:", cdp.console_errors)
                raise
            time.sleep(0.35)
            cdp.eval_js("(() => { const t = document.getElementById('toast-root'); if (t) t.innerHTML = ''; })()")
            cdp.screenshot(os.path.join(DIAGRAMS_DIR, fname))
            print(f"Saved {fname}")
            # Logout cleanly back to login page for next role test
            cdp.eval_js("document.getElementById('btn-logout').click()")
            wait_until(lambda: bool(cdp.eval_js("document.querySelectorAll('[data-demo-user]').length === 6")))

        if cdp.console_errors:
            print("JS RUNTIME ERRORS:", cdp.console_errors)
            return 2
        print("UI verification completed with 0 JS runtime errors.")
        cdp.close()
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()
        server.should_exit = True
        srv_thread.join(timeout=4)
        try:
            from app.core.database import engine
            engine.dispose()
        except Exception:
            pass
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
