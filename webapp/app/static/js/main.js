/** Main SPA Shell, Auth bootstrap, RBAC routing, Notifications & Profile modals. */

import { apiFetch, getToken, setToken, showToast } from "./api.js";
import {
  NAV_ITEMS,
  ROLE_DEFAULT_VIEW,
  VIEW_META,
  getAllowedViewsForUser,
  state,
} from "./state.js";
import { escapeHtml, formatDateTime, openModal, roleBadge } from "./utils.js";
import { renderAuthView } from "./views/authView.js";
import { renderOwnerView } from "./views/ownerView.js";
import { renderManagerView } from "./views/managerView.js";
import { renderWaiterView } from "./views/waiterView.js";
import { renderKitchenBarView } from "./views/kitchenBarView.js";
import { renderCashierView } from "./views/cashierView.js";
import { renderCustomerView } from "./views/customerView.js";

let pollTimer = null;

export async function refreshCurrentView() {
  if (!state.user) return;

  const allowed = getAllowedViewsForUser(state.user);
  if (!allowed.includes(state.activeView)) {
    state.activeView = ROLE_DEFAULT_VIEW[state.user.role] || allowed[0];
  }

  await loadNotifications();
  renderShellChrome();

  const content = document.getElementById("main-content");
  if (!content) return;

  const ctx = { refresh: refreshCurrentView };
  try {
    switch (state.activeView) {
      case "owner":
        await renderOwnerView(content, ctx);
        break;
      case "manager":
        await renderManagerView(content, ctx);
        break;
      case "waiter":
        await renderWaiterView(content, ctx);
        break;
      case "kitchen":
        await renderKitchenBarView(content, ctx);
        break;
      case "cashier":
        await renderCashierView(content, ctx);
        break;
      case "customer":
      default:
        await renderCustomerView(content, ctx);
        break;
    }
  } catch (err) {
    content.innerHTML = `<div class="alert-banner danger"><div><strong>Không thể tải dữ liệu:</strong> ${escapeHtml(err.message)}</div><button class="btn btn-secondary btn-sm" id="retry-view-btn">Thử lại</button></div>`;
    document.getElementById("retry-view-btn")?.addEventListener("click", () => refreshCurrentView());
  }
}

async function loadNotifications() {
  if (!state.user) return;
  try {
    state.notifications = await apiFetch("/api/notifications");
  } catch {
    // ignore transient poll failure
  }
}

function renderShellChrome() {
  const user = state.user;
  const allowed = getAllowedViewsForUser(user);
  const meta = VIEW_META[state.activeView] || VIEW_META.customer;
  const unread = state.notifications.unread_count || 0;

  const appRoot = document.getElementById("app-root");
  if (!document.getElementById("main-content")) {
    appRoot.innerHTML = `
      <div class="app-layout">
        <aside class="sidebar" id="app-sidebar"></aside>
        <div class="main-column">
          <header class="topbar" id="app-topbar"></header>
          <main class="content-area" id="main-content"></main>
        </div>
      </div>
      <div id="notif-drawer-slot"></div>
    `;
  }

  const sidebar = document.getElementById("app-sidebar");
  let lastSection = "";
  const navHtml = NAV_ITEMS.filter((it) => allowed.includes(it.id))
    .map((it) => {
      const secHeader =
        it.section !== lastSection ? `<div class="nav-section-label">${escapeHtml(it.section)}</div>` : "";
      lastSection = it.section;
      const activeCls = state.activeView === it.id ? "active" : "";
      return `
        ${secHeader}
        <button class="nav-item ${activeCls}" data-nav-view="${it.id}">
          <span class="nav-item-main">${escapeHtml(it.label)}</span>
        </button>
      `;
    })
    .join("");

  sidebar.innerHTML = `
    <div class="sidebar-header">
      <div class="sidebar-logo">BH</div>
      <div>
        <div class="sidebar-brand-name">Bia Hơi Phố Cổ</div>
        <div class="sidebar-brand-sub">Hệ thống POS & OOAD RBAC</div>
      </div>
    </div>
    <div class="sidebar-role-pill">
      <div class="sidebar-role-label">${escapeHtml(user.role_label)}</div>
      <div class="sidebar-user-name">${escapeHtml(user.full_name)}</div>
      <div class="sidebar-user-meta">@${escapeHtml(user.username)}${user.assigned_zone ? " • " + escapeHtml(user.assigned_zone) : ""}</div>
    </div>
    <nav class="sidebar-nav">${navHtml}</nav>
    <div class="sidebar-footer">
      <button class="btn btn-ghost-dark btn-sm" id="btn-open-profile">Hồ sơ & Đổi mật khẩu</button>
      <button class="btn btn-ghost-dark btn-sm" id="btn-logout">Đăng xuất</button>
    </div>
  `;

  sidebar.querySelectorAll("[data-nav-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeView = btn.dataset.navView;
      sidebar.classList.remove("open");
      refreshCurrentView();
    });
  });

  document.getElementById("btn-open-profile")?.addEventListener("click", openProfileModal);
  document.getElementById("btn-logout")?.addEventListener("click", handleLogout);

  const topbar = document.getElementById("app-topbar");
  topbar.innerHTML = `
    <div class="topbar-left">
      <button class="mobile-menu-btn" id="btn-mobile-menu">Menu</button>
      <div>
        <div class="topbar-title">${escapeHtml(meta.title)}</div>
        <div class="topbar-subtitle">${escapeHtml(meta.subtitle)}</div>
      </div>
    </div>
    <div class="topbar-actions">
      ${roleBadge(user.role, user.role_label)}
      <button class="btn btn-secondary btn-sm" id="btn-refresh-now">Làm mới</button>
      <button class="btn btn-secondary btn-sm" id="btn-toggle-notif">
        Thông báo ${unread > 0 ? `<span class="badge badge-danger">${unread}</span>` : `(0)`}
      </button>
    </div>
  `;

  document.getElementById("btn-mobile-menu")?.addEventListener("click", () => {
    sidebar.classList.toggle("open");
  });
  document.getElementById("btn-refresh-now")?.addEventListener("click", () => refreshCurrentView());
  document.getElementById("btn-toggle-notif")?.addEventListener("click", () => {
    state.notifOpen = !state.notifOpen;
    renderNotificationDrawer();
  });

  renderNotificationDrawer();
}

function renderNotificationDrawer() {
  const slot = document.getElementById("notif-drawer-slot");
  if (!slot) return;
  if (!state.notifOpen) {
    slot.innerHTML = "";
    return;
  }
  const items = state.notifications.notifications || [];
  slot.innerHTML = `
    <div class="notif-popover">
      <div class="row-between" style="margin-bottom: 10px;">
        <strong>Thông báo vai trò (${state.notifications.unread_count || 0} chưa đọc)</strong>
        <div class="row" style="gap:6px;">
          <button class="btn btn-secondary btn-sm" id="btn-read-all-notif">Đọc hết</button>
          <button class="btn btn-secondary btn-sm" id="btn-close-notif">Đóng</button>
        </div>
      </div>
      ${
        items.length === 0
          ? `<div class="empty-state">Chưa có thông báo mới.</div>`
          : items
              .map(
                (n) => `
            <div class="notif-item ${n.is_read ? "" : "unread"}">
              <div class="row-between">
                <strong style="font-size:13px;">${escapeHtml(n.title)}</strong>
                <span class="muted" style="font-size:11px;">${formatDateTime(n.created_at)}</span>
              </div>
              <div style="font-size:12px; color:var(--text-secondary); margin-top:4px;">${escapeHtml(n.message)}</div>
            </div>
          `
              )
              .join("")
      }
    </div>
  `;
  document.getElementById("btn-close-notif")?.addEventListener("click", () => {
    state.notifOpen = false;
    renderNotificationDrawer();
  });
  document.getElementById("btn-read-all-notif")?.addEventListener("click", async () => {
    await apiFetch("/api/notifications/read-all", { method: "POST" });
    await loadNotifications();
    renderShellChrome();
    showToast("Đã đánh dấu đọc toàn bộ thông báo.", "success");
  });
}

function openProfileModal(forcePassword = false) {
  const u = state.user;
  openModal(
    forcePassword ? "Bắt buộc đổi mật khẩu lần đầu" : "Hồ sơ cá nhân & Bảo mật",
    `
      ${
        forcePassword
          ? `<div class="alert-banner warning" style="margin-bottom:12px;">Tài khoản của bạn đang dùng mật khẩu mặc định do Chủ quán cấp/khôi phục. Vui lòng đổi mật khẩu mới (tối thiểu 6 ký tự).</div>`
          : ""
      }
      <form id="profile-form" style="margin-bottom:18px;">
        <div class="form-grid">
          <div class="form-field">
            <label>Họ và tên</label>
            <input class="input" name="full_name" value="${escapeHtml(u.full_name)}" required />
          </div>
          <div class="form-field">
            <label>Số điện thoại</label>
            <input class="input" name="phone" value="${escapeHtml(u.phone)}" />
          </div>
        </div>
        <div class="form-field">
          <label>Email</label>
          <input class="input" name="email" type="email" value="${escapeHtml(u.email)}" />
        </div>
        <button class="btn btn-secondary btn-sm" type="submit">Lưu thông tin hồ sơ</button>
      </form>

      <hr style="border:none; border-top:1px solid var(--border-color); margin:14px 0;" />
      <h4 style="margin-bottom:10px;">Đổi mật khẩu</h4>
      <form id="change-pw-form">
        <div class="form-grid">
          <div class="form-field">
            <label>Mật khẩu hiện tại</label>
            <input class="input" name="old_password" type="password" required />
          </div>
          <div class="form-field">
            <label>Mật khẩu mới (từ 6 ký tự)</label>
            <input class="input" name="new_password" type="password" minlength="6" required />
          </div>
        </div>
        <button class="btn btn-primary" type="submit">Cập nhật mật khẩu</button>
      </form>
    `,
    (close) => {
      document.getElementById("profile-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          state.user = await apiFetch("/api/auth/profile", {
            method: "PATCH",
            body: {
              full_name: fd.get("full_name"),
              phone: fd.get("phone"),
              email: fd.get("email"),
            },
          });
          showToast("Đã cập nhật hồ sơ.", "success");
          renderShellChrome();
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      document.getElementById("change-pw-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          const res = await apiFetch("/api/auth/change-password", {
            method: "POST",
            body: {
              old_password: fd.get("old_password"),
              new_password: fd.get("new_password"),
            },
          });
          state.user = res.user;
          showToast(res.message || "Đổi mật khẩu thành công.", "success");
          close();
          renderShellChrome();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }
  );
}

export function onAuthenticated(authResponse) {
  setToken(authResponse.access_token);
  state.user = authResponse.user;
  state.activeView = ROLE_DEFAULT_VIEW[state.user.role] || "customer";
  state.notifOpen = false;
  state.selectedOrderId = null;
  state.selectedTableId = null;
  state.waiterCart = [];
  state.customerCart = [];
  startPolling();
  refreshCurrentView();
  if (state.user.must_change_password) {
    openProfileModal(true);
  }
}

function handleLogout() {
  stopPolling();
  setToken("");
  state.user = null;
  state.notifOpen = false;
  const toastRoot = document.getElementById("toast-root");
  if (toastRoot) toastRoot.innerHTML = "";
  renderAuthPage();
}

function startPolling() {
  stopPolling();
  pollTimer = setInterval(() => {
    const hasModal = document.getElementById("modal-root")?.innerHTML.trim() !== "";
    const activeTag = document.activeElement?.tagName;
    if (!hasModal && !["INPUT", "TEXTAREA", "SELECT"].includes(activeTag)) {
      refreshCurrentView();
    }
  }, 25000);
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function renderAuthPage() {
  const root = document.getElementById("app-root");
  renderAuthView(root, onAuthenticated);
}

async function boot() {
  const token = getToken();
  if (!token) {
    renderAuthPage();
    return;
  }
  try {
    state.user = await apiFetch("/api/auth/me");
    state.activeView = ROLE_DEFAULT_VIEW[state.user.role] || "customer";
    startPolling();
    await refreshCurrentView();
    if (state.user.must_change_password) {
      openProfileModal(true);
    }
  } catch {
    setToken("");
    renderAuthPage();
  }
}

boot();
