/** Owner View: Revenue/Profit Analytics, 6-Role RBAC & Users, Beer Keg Inventory & Audit Logs. */

import { apiFetch, showToast } from "../api.js";
import { getSubTab, setSubTab, state } from "../state.js";
import { escapeHtml, formatDateTime, formatMoney, openModal, roleBadge } from "../utils.js";

export async function renderOwnerView(container, ctx) {
  const tab = getSubTab("owner", "dashboard");

  const tabsHtml = `
    <div class="subtabs">
      <button class="subtab-btn ${tab === "dashboard" ? "active" : ""}" data-tab="dashboard">Tổng quan & Lợi nhuận</button>
      <button class="subtab-btn ${tab === "rbac" ? "active" : ""}" data-tab="rbac">Tài khoản & Ma trận RBAC</button>
      <button class="subtab-btn ${tab === "inventory" ? "active" : ""}" data-tab="inventory">Kho Bom Bia & Nguyên liệu</button>
      <button class="subtab-btn ${tab === "audit" ? "active" : ""}" data-tab="audit">Nhật ký hệ thống (Audit)</button>
    </div>
    <div id="owner-tab-body"></div>
  `;
  container.innerHTML = tabsHtml;
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setSubTab("owner", btn.dataset.tab);
      renderOwnerView(container, ctx);
    });
  });

  const body = document.getElementById("owner-tab-body");
  if (tab === "dashboard") {
    await renderOwnerDashboard(body);
  } else if (tab === "rbac") {
    await renderOwnerRbac(body, ctx);
  } else if (tab === "inventory") {
    await renderOwnerInventory(body, ctx);
  } else {
    await renderOwnerAudit(body);
  }
}

async function renderOwnerDashboard(body) {
  const ov = await apiFetch("/api/reports/overview");
  const pmEntries = Object.entries(ov.payment_methods || {});
  const tc = ov.table_counts || {};

  body.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Tổng doanh thu đã thu (${ov.paid_invoice_count} HĐ)</div>
        <div class="kpi-value" style="color:var(--success-text);">${formatMoney(ov.total_revenue)}</div>
        <div class="kpi-foot">Đã giảm giá: ${formatMoney(ov.total_discount)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Giá vốn ước tính (COGS)</div>
        <div class="kpi-value">${formatMoney(ov.estimated_cogs || 0)}</div>
        <div class="kpi-foot">Chỉ hiển thị cho Chủ quán</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Lợi nhuận gộp ước tính</div>
        <div class="kpi-value" style="color:var(--amber-700);">${formatMoney(ov.estimated_profit || 0)}</div>
        <div class="kpi-foot">Chờ thu: ${formatMoney(ov.pending_amount)} (${ov.pending_invoice_count} HĐ)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Công suất bàn & Cảnh báo</div>
        <div class="kpi-value">${(tc.OCCUPIED || 0) + (tc.PAYING || 0)} / ${ov.total_tables}</div>
        <div class="kpi-foot">Kho thấp: <strong>${ov.low_stock.length}</strong> • Sự cố mở: <strong>${ov.open_issues}</strong></div>
      </div>
    </div>

    ${
      ov.low_stock.length > 0
        ? `<div class="alert-banner warning" style="margin-bottom:18px;">
            <div>
              <strong>Cảnh báo tồn kho sắp hết:</strong>
              ${ov.low_stock.map((i) => `${escapeHtml(i.name)} (${i.stock_qty} ${escapeHtml(i.unit)} ≤ ngưỡng ${i.min_threshold})`).join(" • ")}
            </div>
            <button class="btn btn-dark btn-sm" id="jump-inv-btn">Nhập kho ngay</button>
          </div>`
        : ""
    }

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Top món bán chạy (Bia hơi & Đồ nhậu)</div>
            <div class="card-sub">Thống kê theo số lượng & doanh thu</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Món</th><th>SL</th><th>Doanh thu</th><th>Giá vốn</th></tr></thead>
            <tbody>
              ${(ov.top_items || [])
                .map(
                  (it) => `<tr><td><strong>${escapeHtml(it.name)}</strong></td><td>${it.qty}</td><td>${formatMoney(it.revenue)}</td><td>${formatMoney(it.cost)}</td></tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Cơ cấu thanh toán & Trạng thái bàn</div>
            <div class="card-sub">Theo dõi dòng tiền Tiền mặt / VietQR / Thẻ</div>
          </div>
        </div>
        <div class="stack">
          ${pmEntries
            .map(
              ([m, val]) => `
            <div class="order-card row-between">
              <strong>Phương thức ${escapeHtml(m)}</strong>
              <span style="font-weight:800; color:var(--amber-700);">${formatMoney(val)}</span>
            </div>
          `
            )
            .join("") || `<div class="empty-state">Chưa có giao dịch thanh toán.</div>`}
          <div class="order-card">
            <div style="font-weight:700; margin-bottom:6px;">Phân bố ${ov.total_tables} bàn hiện tại</div>
            <div class="row">
              <span class="badge badge-success">Trống: ${tc.AVAILABLE || 0}</span>
              <span class="badge badge-info">Đặt trước: ${tc.RESERVED || 0}</span>
              <span class="badge badge-warning">Đang ngồi: ${tc.OCCUPIED || 0}</span>
              <span class="badge badge-purple">Thanh toán: ${tc.PAYING || 0}</span>
              <span class="badge badge-neutral">Chờ dọn: ${tc.CLEANING || 0}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;

  document.getElementById("jump-inv-btn")?.addEventListener("click", () => {
    setSubTab("owner", "inventory");
    document.querySelector('[data-tab="inventory"]')?.click();
  });
}

async function renderOwnerRbac(body, ctx) {
  const [usersRes, matrixRes] = await Promise.all([
    apiFetch("/api/users"),
    apiFetch("/api/auth/rbac-matrix"),
  ]);
  const users = usersRes.users || [];
  const roles = matrixRes.roles || [];

  body.innerHTML = `
    <div class="stack">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Quản lý tài khoản nhân sự & khách hàng (${users.length})</div>
            <div class="card-sub">Tạo tài khoản nhân viên mới, chuyển vai trò, khóa/mở khóa hoặc đặt lại mật khẩu</div>
          </div>
          <button class="btn btn-primary btn-sm" id="btn-create-user">+ Cấp tài khoản mới</button>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Tài khoản</th>
                <th>Họ tên & Liên hệ</th>
                <th>Vai trò RBAC</th>
                <th>Khu vực trực</th>
                <th>Trạng thái</th>
                <th>Điều chỉnh</th>
              </tr>
            </thead>
            <tbody>
              ${users
                .map(
                  (u) => `
                <tr>
                  <td class="mono"><strong>@${escapeHtml(u.username)}</strong></td>
                  <td>
                    <div>${escapeHtml(u.full_name)}</div>
                    <div class="muted" style="font-size:11px;">${escapeHtml(u.phone)} ${u.email ? "• " + escapeHtml(u.email) : ""}</div>
                  </td>
                  <td>${roleBadge(u.role, u.role_label)}</td>
                  <td>${escapeHtml(u.assigned_zone || "—")}</td>
                  <td>${u.is_active ? `<span class="badge badge-success">Hoạt động</span>` : `<span class="badge badge-danger">Đã khóa</span>`}</td>
                  <td>
                    <div class="row" style="gap:6px;">
                      <select class="select" style="width:auto; padding:4px 8px; font-size:12px;" data-user-role="${u.id}">
                        ${roles.map((r) => `<option value="${r.role}" ${r.role === u.role ? "selected" : ""}>${escapeHtml(r.label)}</option>`).join("")}
                      </select>
                      <button class="btn btn-secondary btn-sm" data-reset-pw="${u.id}">Reset MK</button>
                      ${
                        u.id !== state.user.id
                          ? `<button class="btn ${u.is_active ? "btn-danger" : "btn-success"} btn-sm" data-toggle-active="${u.id}" data-active="${u.is_active ? "1" : "0"}">${u.is_active ? "Khóa" : "Mở khóa"}</button>`
                          : `<span class="muted" style="font-size:11px;">Đang đăng nhập</span>`
                      }
                    </div>
                  </td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Ma trận Phân quyền RBAC (6 Vai trò)</div>
            <div class="card-sub">Đặc tả quyền hạn thực thi tại Backend API (require_roles) và Frontend Shell</div>
          </div>
        </div>
        <div class="grid-3">
          ${roles
            .map(
              (r) => `
            <div class="order-card">
              <div class="row-between" style="margin-bottom:8px;">
                ${roleBadge(r.role, r.label)}
                <span class="mono muted" style="font-size:11px;">${escapeHtml(r.role)}</span>
              </div>
              <div class="row" style="gap:4px;">
                ${(r.permissions || []).map((p) => `<span class="badge badge-neutral">${escapeHtml(p)}</span>`).join("")}
              </div>
            </div>
          `
            )
            .join("")}
        </div>
      </div>
    </div>
  `;

  body.querySelectorAll("[data-user-role]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await apiFetch(`/api/users/${sel.dataset.userRole}`, {
          method: "PATCH",
          body: { role: sel.value },
        });
        showToast("Đã cập nhật vai trò RBAC.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-toggle-active]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const nextActive = btn.dataset.active !== "1";
      try {
        await apiFetch(`/api/users/${btn.dataset.toggleActive}`, {
          method: "PATCH",
          body: { is_active: nextActive },
        });
        showToast(nextActive ? "Đã mở khóa tài khoản." : "Đã khóa tài khoản.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-reset-pw]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const res = await apiFetch(`/api/users/${btn.dataset.resetPw}/reset-password`, { method: "POST" });
        showToast(res.message, "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  document.getElementById("btn-create-user")?.addEventListener("click", () => {
    openModal(
      "Cấp tài khoản nhân viên / khách hàng mới",
      `
        <form id="create-user-form">
          <div class="form-grid">
            <div class="form-field">
              <label>Tên đăng nhập</label>
              <input class="input" name="username" required placeholder="phucvu3" />
            </div>
            <div class="form-field">
              <label>Vai trò RBAC</label>
              <select class="select" name="role">
                ${roles.map((r) => `<option value="${r.role}">${escapeHtml(r.label)}</option>`).join("")}
              </select>
            </div>
          </div>
          <div class="form-grid">
            <div class="form-field">
              <label>Họ và tên</label>
              <input class="input" name="full_name" required />
            </div>
            <div class="form-field">
              <label>Số điện thoại</label>
              <input class="input" name="phone" />
            </div>
          </div>
          <div class="form-grid">
            <div class="form-field">
              <label>Khu vực phụ trách</label>
              <input class="input" name="assigned_zone" placeholder="Tầng 1 / Quầy bia / Phòng VIP" />
            </div>
            <div class="form-field">
              <label>Mật khẩu khởi tạo</label>
              <input class="input" name="password" value="123456" minlength="4" required />
            </div>
          </div>
          <button class="btn btn-primary" type="submit">Tạo tài khoản</button>
        </form>
      `,
      (close) => {
        document.getElementById("create-user-form")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch("/api/users", {
              method: "POST",
              body: {
                username: fd.get("username"),
                role: fd.get("role"),
                full_name: fd.get("full_name"),
                phone: fd.get("phone") || "",
                assigned_zone: fd.get("assigned_zone") || "",
                password: fd.get("password"),
                must_change_password: true,
              },
            });
            showToast("Đã tạo tài khoản thành công (bắt buộc đổi MK lần đầu).", "success");
            close();
            ctx.refresh();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      }
    );
  });
}

async function renderOwnerInventory(body, ctx) {
  const inv = await apiFetch("/api/inventory");
  const ings = inv.ingredients || [];
  const txs = inv.transactions || [];

  body.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Kho Bom Bia Hơi & Nguyên liệu (${ings.length})</div>
            <div class="card-sub">Tự động trừ theo công thức món và tự bật/tắt trạng thái Hết món (NV06)</div>
          </div>
          <button class="btn btn-primary btn-sm" id="btn-add-ing">+ Thêm nguyên liệu</button>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Nguyên liệu</th><th>Tồn hiện tại</th><th>Ngưỡng</th><th>Thao tác</th></tr></thead>
            <tbody>
              ${ings
                .map(
                  (i) => `
                <tr>
                  <td>
                    <strong>${escapeHtml(i.name)}</strong>
                    <div class="muted" style="font-size:11px;">Giá vốn: ${formatMoney(i.unit_cost)} / ${escapeHtml(i.unit)}</div>
                  </td>
                  <td><strong style="color:${i.is_low ? "var(--danger-text)" : "var(--success-text)"};">${i.stock_qty} ${escapeHtml(i.unit)}</strong></td>
                  <td>${i.min_threshold} ${escapeHtml(i.unit)}</td>
                  <td>
                    <div class="row" style="gap:6px;">
                      <button class="btn btn-success btn-sm" data-inv-import="${i.id}" data-name="${escapeHtml(i.name)}" data-unit="${escapeHtml(i.unit)}">+ Nhập kho</button>
                      <button class="btn btn-secondary btn-sm" data-inv-export="${i.id}" data-name="${escapeHtml(i.name)}" data-unit="${escapeHtml(i.unit)}">- Xuất hủy</button>
                    </div>
                  </td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Biến động Nhập / Xuất / Tự động trừ bán</div>
            <div class="card-sub">40 giao dịch kho gần nhất</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Nguyên liệu</th><th>Loại</th><th>Biến động</th><th>Ghi chú</th></tr></thead>
            <tbody>
              ${txs
                .slice(0, 18)
                .map(
                  (t) => `
                <tr>
                  <td><strong>${escapeHtml(t.ingredient_name)}</strong><div class="muted" style="font-size:11px;">${escapeHtml(t.created_by)} • ${formatDateTime(t.created_at)}</div></td>
                  <td><span class="badge ${t.delta_qty >= 0 ? "badge-success" : "badge-warning"}">${escapeHtml(t.tx_type)}</span></td>
                  <td class="mono">${t.delta_qty >= 0 ? "+" : ""}${t.delta_qty}</td>
                  <td>${escapeHtml(t.note)}</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  body.querySelectorAll("[data-inv-import], [data-inv-export]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const isImport = Boolean(btn.dataset.invImport);
      const id = btn.dataset.invImport || btn.dataset.invExport;
      const qtyStr = window.prompt(
        `${isImport ? "Nhập thêm" : "Xuất/Hao hụt"} '${btn.dataset.name}' (${btn.dataset.unit}):`,
        isImport ? "50" : "5"
      );
      const qty = Number(qtyStr);
      if (!qtyStr || Number.isNaN(qty) || qty <= 0) return;
      try {
        await apiFetch(`/api/inventory/${id}/adjust`, {
          method: "POST",
          body: {
            delta_qty: qty,
            tx_type: isImport ? "IMPORT" : "EXPORT",
            note: isImport ? "Nhập thêm bom/hàng mới" : "Xuất điều chỉnh / hao hụt",
          },
        });
        showToast("Đã cập nhật kho và đồng bộ khả dụng thực đơn.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  document.getElementById("btn-add-ing")?.addEventListener("click", () => {
    openModal(
      "Thêm nguyên liệu / bom bia mới vào kho",
      `
        <form id="add-ing-form">
          <div class="form-grid">
            <div class="form-field"><label>Tên nguyên liệu</label><input class="input" name="name" required /></div>
            <div class="form-field"><label>Đơn vị tính</label><input class="input" name="unit" value="Kg" required /></div>
          </div>
          <div class="form-grid">
            <div class="form-field"><label>Tồn ban đầu</label><input class="input" type="number" name="stock_qty" value="20" min="0" step="0.5" required /></div>
            <div class="form-field"><label>Ngưỡng cảnh báo thấp</label><input class="input" type="number" name="min_threshold" value="5" min="0" step="0.5" required /></div>
          </div>
          <div class="form-field"><label>Đơn giá vốn (VNĐ)</label><input class="input" type="number" name="unit_cost" value="50000" min="0" required /></div>
          <button class="btn btn-primary" type="submit">Lưu vào kho</button>
        </form>
      `,
      (close) => {
        document.getElementById("add-ing-form")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch("/api/inventory", {
              method: "POST",
              body: {
                name: fd.get("name"),
                unit: fd.get("unit"),
                stock_qty: Number(fd.get("stock_qty")),
                min_threshold: Number(fd.get("min_threshold")),
                unit_cost: Number(fd.get("unit_cost")),
              },
            });
            showToast("Đã thêm nguyên liệu mới.", "success");
            close();
            ctx.refresh();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      }
    );
  });
}

async function renderOwnerAudit(body) {
  const res = await apiFetch("/api/users/audit-logs/list?limit=80");
  const logs = res.logs || [];
  body.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Nhật ký kiểm toán hệ thống (${logs.length} bản ghi gần nhất)</div>
          <div class="card-sub">Ghi nhận mọi thao tác NV01–NV17, hủy món, hoàn tiền, phân quyền</div>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Thời gian</th><th>Người thao tác</th><th>Hành động</th><th>Đối tượng</th><th>Chi tiết</th></tr></thead>
          <tbody>
            ${logs
              .map(
                (l) => `
              <tr>
                <td class="mono" style="font-size:12px;">${formatDateTime(l.created_at)}</td>
                <td><strong>${escapeHtml(l.actor_name)}</strong> <span class="muted">(${escapeHtml(l.actor_role)})</span></td>
                <td><span class="badge badge-info">${escapeHtml(l.action)}</span></td>
                <td class="mono">${escapeHtml(l.target_type)} #${l.target_id}</td>
                <td>${escapeHtml(l.detail)}</td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}
