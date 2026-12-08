/** Authentication & 6-Role Demo Quick-Login View + Customer Self-Registration. */

import { apiFetch, showToast } from "../api.js";
import { escapeHtml } from "../utils.js";

export async function renderAuthView(container, onAuthenticated) {
  let demoAccounts = [];
  try {
    const res = await apiFetch("/api/auth/demo-accounts");
    demoAccounts = res.accounts || [];
  } catch {
    demoAccounts = [];
  }

  container.innerHTML = `
    <div class="auth-shell">
      <section class="auth-hero">
        <div>
          <div class="brand-lockup">
            <div class="brand-logo">BH</div>
            <div>
              <div style="font-weight:800; font-size:18px;">BIA HƠI PHỐ CỔ — LẠC VIÊN</div>
              <div style="font-size:12px; color:var(--zinc-400);">Hệ thống Quản lý & Phục vụ Quán Bia Hơi (OOAD RBAC)</div>
            </div>
          </div>

          <h1 class="auth-hero-title">Điều hành <span>17 nghiệp vụ</span> quán bia hơi trên một nền tảng thống nhất.</h1>
          <p class="auth-hero-sub">
            Phân quyền chuẩn 6 vai trò (Chủ quán, Quản lý, Phục vụ, Bếp/Quầy bia, Thu ngân, Khách hàng), đồng bộ KDS hai trạm, tồn kho bom bia theo lít và xuất hóa đơn PDF tích hợp VietQR.
          </p>

          <div class="demo-section-title">Đăng nhập nhanh theo 6 vai trò (Mật khẩu mẫu: 123456)</div>
          <div class="demo-grid" id="demo-cards-grid">
            ${demoAccounts
              .map(
                (acc) => `
              <button class="demo-card" type="button" data-demo-user="${escapeHtml(acc.username)}">
                <div class="demo-card-top">
                  <span class="demo-role-badge">${escapeHtml(acc.role_label)}</span>
                  <span class="demo-user">@${escapeHtml(acc.username)}</span>
                </div>
                <div class="demo-desc">${escapeHtml(acc.desc)}</div>
              </button>
            `
              )
              .join("")}
          </div>
        </div>

        <div class="auth-hero-footer">
          <span>Kiến trúc: FastAPI + SQLAlchemy + SQLite + Vanilla JS SPA</span>
          <span>Đồ án Phân tích & Thiết kế Hệ thống (BT01)</span>
        </div>
      </section>

      <section class="auth-panel">
        <div class="auth-card">
          <div class="tab-switch">
            <button class="tab-switch-btn active" id="tab-login-btn" type="button">Đăng nhập</button>
            <button class="tab-switch-btn" id="tab-reg-btn" type="button">Đăng ký Khách hàng</button>
          </div>

          <form id="login-form">
            <h2 style="font-size:20px; margin-bottom:4px;">Chào mừng trở lại</h2>
            <p class="muted" style="margin-bottom:18px;">Nhập tài khoản hoặc chọn nhanh vai trò bên trái để trải nghiệm phân quyền.</p>
            <div class="form-field">
              <label>Tên đăng nhập</label>
              <input class="input" name="username" id="login-username" placeholder="chuquan, quanly, phucvu1..." required />
            </div>
            <div class="form-field">
              <label>Mật khẩu</label>
              <input class="input" name="password" id="login-password" type="password" value="123456" required />
            </div>
            <div id="login-error" style="color:var(--danger-text); font-size:12px; margin-bottom:10px;"></div>
            <button class="btn btn-primary" style="width:100%; padding:10px 14px;" type="submit">Đăng nhập vào hệ thống</button>
          </form>

          <form id="register-form" style="display:none;">
            <h2 style="font-size:20px; margin-bottom:4px;">Tạo tài khoản Khách hàng</h2>
            <p class="muted" style="margin-bottom:18px;">Tự động cấp quyền Khách hàng (đặt bàn trước, QR gọi món, xem hóa đơn).</p>
            <div class="form-field">
              <label>Họ và tên</label>
              <input class="input" name="full_name" placeholder="Nguyễn Văn An" required />
            </div>
            <div class="form-grid">
              <div class="form-field">
                <label>Tên đăng nhập</label>
                <input class="input" name="username" placeholder="khachmoi99" required />
              </div>
              <div class="form-field">
                <label>Số điện thoại</label>
                <input class="input" name="phone" placeholder="090xxxxxxx" />
              </div>
            </div>
            <div class="form-grid">
              <div class="form-field">
                <label>Email</label>
                <input class="input" name="email" type="email" placeholder="email@domain.com" />
              </div>
              <div class="form-field">
                <label>Mật khẩu</label>
                <input class="input" name="password" type="password" minlength="4" required />
              </div>
            </div>
            <div id="register-error" style="color:var(--danger-text); font-size:12px; margin-bottom:10px;"></div>
            <button class="btn btn-dark" style="width:100%; padding:10px 14px;" type="submit">Đăng ký & Vào cổng khách hàng</button>
          </form>
        </div>
      </section>
    </div>
  `;

  const loginForm = document.getElementById("login-form");
  const regForm = document.getElementById("register-form");
  const tabLogin = document.getElementById("tab-login-btn");
  const tabReg = document.getElementById("tab-reg-btn");

  tabLogin?.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabReg.classList.remove("active");
    loginForm.style.display = "block";
    regForm.style.display = "none";
  });
  tabReg?.addEventListener("click", () => {
    tabReg.classList.add("active");
    tabLogin.classList.remove("active");
    loginForm.style.display = "none";
    regForm.style.display = "block";
  });

  async function doLogin(username, password) {
    const errEl = document.getElementById("login-error");
    errEl.textContent = "";
    try {
      const data = await apiFetch("/api/auth/login", {
        method: "POST",
        body: { username, password },
      });
      showToast(`Xin chào ${data.user.full_name} (${data.user.role_label})`, "success");
      onAuthenticated(data);
    } catch (err) {
      errEl.textContent = err.message;
    }
  }

  loginForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    const fd = new FormData(loginForm);
    doLogin(String(fd.get("username") || "").trim(), String(fd.get("password") || ""));
  });

  container.querySelectorAll("[data-demo-user]").forEach((btn) => {
    btn.addEventListener("click", () => {
      doLogin(btn.dataset.demoUser, "123456");
    });
  });

  regForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(regForm);
    const errEl = document.getElementById("register-error");
    errEl.textContent = "";
    try {
      const data = await apiFetch("/api/auth/register", {
        method: "POST",
        body: {
          full_name: fd.get("full_name"),
          username: fd.get("username"),
          phone: fd.get("phone") || "",
          email: fd.get("email") || "",
          password: fd.get("password"),
        },
      });
      showToast("Đăng ký tài khoản khách hàng thành công!", "success");
      onAuthenticated(data);
    } catch (err) {
      errEl.textContent = err.message;
    }
  });
}
