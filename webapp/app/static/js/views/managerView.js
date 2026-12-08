/** Manager View: Shifts (NV01/NV17), Zones & Table Waiter Assignment, Menu & Promos, Cancel Override (NV10) & Issues (NV11). */

import { apiFetch, showToast } from "../api.js";
import { getSubTab, setSubTab } from "../state.js";
import { escapeHtml, formatDateTime, formatMoney, openModal, tableStatusBadge } from "../utils.js";

export async function renderManagerView(container, ctx) {
  const tab = getSubTab("manager", "shifts_tables");

  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab-btn ${tab === "shifts_tables" ? "active" : ""}" data-tab="shifts_tables">Ca trực & Phân bàn (NV01)</button>
      <button class="subtab-btn ${tab === "menu_promo" ? "active" : ""}" data-tab="menu_promo">Thực đơn & Khuyến mãi (NV03)</button>
      <button class="subtab-btn ${tab === "issues_cancel" ? "active" : ""}" data-tab="issues_cancel">Sự cố (NV11) & Duyệt hủy (NV10)</button>
    </div>
    <div id="manager-tab-body"></div>
  `;
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setSubTab("manager", btn.dataset.tab);
      renderManagerView(container, ctx);
    });
  });

  const body = document.getElementById("manager-tab-body");
  if (tab === "shifts_tables") {
    await renderShiftsAndTables(body, ctx);
  } else if (tab === "menu_promo") {
    await renderMenuAndPromos(body, ctx);
  } else {
    await renderIssuesAndCancels(body, ctx);
  }
}

async function renderShiftsAndTables(body, ctx) {
  const [shiftsRes, tablesRes, zonesRes, usersRes] = await Promise.all([
    apiFetch("/api/shifts"),
    apiFetch("/api/tables"),
    apiFetch("/api/zones"),
    apiFetch("/api/users?role=WAITER"),
  ]);
  const shifts = shiftsRes.shifts || [];
  const tables = tablesRes.tables || [];
  const zones = zonesRes.zones || [];
  const waiters = usersRes.users || [];

  body.innerHTML = `
    <div class="stack">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Phân công Bàn theo Khu vực & Nhân viên phục vụ (${tables.length} bàn)</div>
            <div class="card-sub">Chọn phục vụ phụ trách từng bàn để hệ thống ưu tiên đơn đúng khu vực (NV01, NV12)</div>
          </div>
          <button class="btn btn-primary btn-sm" id="btn-new-table">+ Thêm bàn mới</button>
        </div>
        <div class="table-map-grid">
          ${tables
            .map(
              (t) => `
            <div class="table-tile status-${t.status}">
              <div class="row-between">
                <strong>${escapeHtml(t.code)} — ${escapeHtml(t.name)}</strong>
                ${tableStatusBadge(t.status)}
              </div>
              <div class="muted" style="font-size:12px;">${escapeHtml(t.zone_name)} • ${t.capacity} ghế</div>
              <div class="form-field" style="margin-bottom:0;">
                <label>Phục vụ phụ trách</label>
                <select class="select" data-assign-table="${t.id}" style="padding:6px 8px; font-size:12px;">
                  <option value="">-- Chung toàn quán --</option>
                  ${waiters
                    .map(
                      (w) => `<option value="${w.id}" ${t.assigned_waiter_id === w.id ? "selected" : ""}>${escapeHtml(w.full_name)}</option>`
                    )
                    .join("")}
                </select>
              </div>
            </div>
          `
            )
            .join("")}
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Lịch phân ca làm việc (NV01)</div>
            <div class="card-sub">Điều phối nhân sự theo khung giờ & két tiền đầu ca</div>
          </div>
          <button class="btn btn-dark btn-sm" id="btn-new-shift">+ Tạo ca trực mới</button>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Tên ca</th><th>Ngày & Khung giờ</th><th>Khu vực</th><th>Nhân sự</th><th>Két đầu ca</th><th>Trạng thái</th></tr></thead>
            <tbody>
              ${shifts
                .map(
                  (s) => `
                <tr>
                  <td><strong>${escapeHtml(s.name)}</strong></td>
                  <td>${escapeHtml(s.shift_date)} • ${escapeHtml(s.time_range)}</td>
                  <td>${escapeHtml(s.assigned_zone)}</td>
                  <td>${escapeHtml(s.staff_name || "Chưa gán")}</td>
                  <td>${formatMoney(s.opening_cash)}</td>
                  <td><span class="badge ${s.status === "ACTIVE" ? "badge-success" : s.status === "CLOSED" ? "badge-neutral" : "badge-info"}">${escapeHtml(s.status)}</span></td>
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

  body.querySelectorAll("[data-assign-table]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await apiFetch(`/api/tables/${sel.dataset.assignTable}/assign`, {
          method: "PATCH",
          body: { assigned_waiter_id: sel.value ? Number(sel.value) : null },
        });
        showToast("Đã cập nhật phân công phục vụ bàn.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  document.getElementById("btn-new-table")?.addEventListener("click", () => {
    openModal(
      "Thêm bàn mới vào sơ đồ quán",
      `
        <form id="mgr-add-table">
          <div class="form-field">
            <label>Khu vực</label>
            <select class="select" name="zone_id">
              ${zones.map((z) => `<option value="${z.id}">${escapeHtml(z.name)} (${escapeHtml(z.floor)})</option>`).join("")}
            </select>
          </div>
          <div class="form-grid">
            <div class="form-field"><label>Mã bàn</label><input class="input" name="code" placeholder="T1-06" required /></div>
            <div class="form-field"><label>Tên hiển thị</label><input class="input" name="name" placeholder="Bàn 6 Sảnh Chính" required /></div>
          </div>
          <div class="form-field"><label>Số ghế</label><input class="input" type="number" name="capacity" value="6" min="1" max="30" required /></div>
          <button class="btn btn-primary" type="submit">Tạo bàn</button>
        </form>
      `,
      (close) => {
        document.getElementById("mgr-add-table")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch("/api/tables", {
              method: "POST",
              body: {
                zone_id: Number(fd.get("zone_id")),
                code: fd.get("code"),
                name: fd.get("name"),
                capacity: Number(fd.get("capacity")),
              },
            });
            showToast("Đã thêm bàn mới.", "success");
            close();
            ctx.refresh();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      }
    );
  });

  document.getElementById("btn-new-shift")?.addEventListener("click", () => {
    const today = new Date().toISOString().slice(0, 10);
    openModal(
      "Tạo lịch phân ca làm việc",
      `
        <form id="mgr-add-shift">
          <div class="form-field"><label>Tên ca</label><input class="input" name="name" placeholder="Ca Tối Cuối Tuần" required /></div>
          <div class="form-grid">
            <div class="form-field"><label>Ngày trực</label><input class="input" name="shift_date" value="${today}" required /></div>
            <div class="form-field"><label>Khung giờ</label><input class="input" name="time_range" value="18:00 - 23:00" required /></div>
          </div>
          <div class="form-grid">
            <div class="form-field"><label>Khu vực</label><input class="input" name="assigned_zone" value="Toàn quán" required /></div>
            <div class="form-field"><label>Két tiền đầu ca</label><input class="input" type="number" name="opening_cash" value="1500000" min="0" required /></div>
          </div>
          <button class="btn btn-primary" type="submit">Lưu ca làm việc</button>
        </form>
      `,
      (close) => {
        document.getElementById("mgr-add-shift")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch("/api/shifts", {
              method: "POST",
              body: {
                name: fd.get("name"),
                shift_date: fd.get("shift_date"),
                time_range: fd.get("time_range"),
                assigned_zone: fd.get("assigned_zone"),
                opening_cash: Number(fd.get("opening_cash")),
              },
            });
            showToast("Đã tạo ca làm việc mới.", "success");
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

async function renderMenuAndPromos(body, ctx) {
  const [menuRes, promoRes] = await Promise.all([apiFetch("/api/menu/manage"), apiFetch("/api/promotions")]);
  const cats = menuRes.categories || [];
  const items = menuRes.items || [];
  const promos = promoRes.promotions || [];

  body.innerHTML = `
    <div class="stack">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Quản lý Thực đơn & Giá bán (${items.length} món)</div>
            <div class="card-sub">Thêm món mới, điều chỉnh giá, chuyển trạm Bếp/Quầy bia hoặc khóa món tạm hết (NV03, NV06)</div>
          </div>
          <button class="btn btn-primary btn-sm" id="btn-add-menu">+ Thêm món mới</button>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Món</th><th>Danh mục & Trạm</th><th>Giá bán</th><th>Giá vốn</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
            <tbody>
              ${items
                .map(
                  (m) => `
                <tr>
                  <td><strong>${escapeHtml(m.name)}</strong><div class="muted" style="font-size:11px;">${escapeHtml(m.unit)} • ~${m.prep_minutes} phút ${m.tag ? "• " + escapeHtml(m.tag) : ""}</div></td>
                  <td>${escapeHtml(m.category_name)} • <span class="badge badge-neutral">${m.station === "BAR" ? "Quầy bia" : "Bếp"}</span></td>
                  <td><strong>${formatMoney(m.price)}</strong></td>
                  <td>${formatMoney(m.cost_price)}</td>
                  <td>${m.is_available ? `<span class="badge badge-success">Đang phục vụ</span>` : `<span class="badge badge-danger">Tạm hết</span>`}</td>
                  <td>
                    <div class="row" style="gap:6px;">
                      <button class="btn btn-secondary btn-sm" data-toggle-menu="${m.id}" data-avail="${m.is_available ? "1" : "0"}">${m.is_available ? "Báo hết" : "Mở bán lại"}</button>
                      <button class="btn btn-secondary btn-sm" data-edit-price="${m.id}" data-price="${m.price}" data-name="${escapeHtml(m.name)}">Sửa giá</button>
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
            <div class="card-title">Chương trình Khuyến mãi / Voucher (${promos.length})</div>
            <div class="card-sub">Áp dụng trực tiếp tại màn hình Thu ngân hoặc Yêu cầu thanh toán</div>
          </div>
          <button class="btn btn-dark btn-sm" id="btn-add-promo">+ Tạo mã khuyến mãi</button>
        </div>
        <div class="grid-3">
          ${promos
            .map(
              (p) => `
            <div class="order-card">
              <div class="row-between">
                <span class="badge badge-warning mono">${escapeHtml(p.code)}</span>
                <span class="badge ${p.is_active ? "badge-success" : "badge-neutral"}">${p.is_active ? "Đang chạy" : "Tắt"}</span>
              </div>
              <div style="font-weight:700; margin-top:6px;">${escapeHtml(p.title)}</div>
              <div class="muted" style="font-size:12px; margin-top:4px;">
                Giảm ${p.discount_type === "PERCENT" ? `${p.discount_value}% (tối đa ${formatMoney(p.max_discount)})` : formatMoney(p.discount_value)} • Đơn tối thiểu ${formatMoney(p.min_order_amount)}
              </div>
            </div>
          `
            )
            .join("")}
        </div>
      </div>
    </div>
  `;

  body.querySelectorAll("[data-toggle-menu]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/menu/items/${btn.dataset.toggleMenu}`, {
          method: "PATCH",
          body: { is_available: btn.dataset.avail !== "1" },
        });
        showToast("Đã cập nhật trạng thái món.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-edit-price]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const val = window.prompt(`Nhập giá bán mới cho '${btn.dataset.name}':`, btn.dataset.price);
      const price = Number(val);
      if (!val || Number.isNaN(price) || price <= 0) return;
      try {
        await apiFetch(`/api/menu/items/${btn.dataset.editPrice}`, {
          method: "PATCH",
          body: { price },
        });
        showToast("Đã cập nhật giá bán mới.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  document.getElementById("btn-add-menu")?.addEventListener("click", () => {
    openModal(
      "Thêm món mới vào thực đơn",
      `
        <form id="mgr-add-menu">
          <div class="form-grid">
            <div class="form-field">
              <label>Danh mục</label>
              <select class="select" name="category_id">
                ${cats.map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join("")}
              </select>
            </div>
            <div class="form-field">
              <label>Trạm chế biến</label>
              <select class="select" name="station">
                <option value="KITCHEN">Bếp nhậu (KITCHEN)</option>
                <option value="BAR">Quầy bia hơi & Đồ uống (BAR)</option>
              </select>
            </div>
          </div>
          <div class="form-field"><label>Tên món</label><input class="input" name="name" required /></div>
          <div class="form-grid">
            <div class="form-field"><label>Giá bán (VNĐ)</label><input class="input" type="number" name="price" min="1000" value="85000" required /></div>
            <div class="form-field"><label>Giá vốn ước tính</label><input class="input" type="number" name="cost_price" min="0" value="40000" required /></div>
          </div>
          <div class="form-grid">
            <div class="form-field"><label>Đơn vị</label><input class="input" name="unit" value="Đĩa" required /></div>
            <div class="form-field"><label>Nhãn nổi bật</label><input class="input" name="tag" placeholder="Món mới / Đặc sản" /></div>
          </div>
          <button class="btn btn-primary" type="submit">Lưu món mới</button>
        </form>
      `,
      (close) => {
        document.getElementById("mgr-add-menu")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch("/api/menu/items", {
              method: "POST",
              body: {
                category_id: Number(fd.get("category_id")),
                station: fd.get("station"),
                name: fd.get("name"),
                price: Number(fd.get("price")),
                cost_price: Number(fd.get("cost_price")),
                unit: fd.get("unit"),
                tag: fd.get("tag") || "",
                is_available: true,
              },
            });
            showToast("Đã thêm món mới vào thực đơn.", "success");
            close();
            ctx.refresh();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      }
    );
  });

  document.getElementById("btn-add-promo")?.addEventListener("click", () => {
    openModal(
      "Tạo mã khuyến mãi mới",
      `
        <form id="mgr-add-promo">
          <div class="form-grid">
            <div class="form-field"><label>Mã voucher</label><input class="input" name="code" placeholder="BIAHE20" required /></div>
            <div class="form-field"><label>Loại giảm giá</label><select class="select" name="discount_type"><option value="PERCENT">Phần trăm (%)</option><option value="FIXED">Số tiền cố định (đ)</option></select></div>
          </div>
          <div class="form-field"><label>Tên chương trình</label><input class="input" name="title" placeholder="Ưu đãi hè giảm 20%" required /></div>
          <div class="form-grid">
            <div class="form-field"><label>Giá trị (% hoặc đ)</label><input class="input" type="number" name="discount_value" value="10" min="1" required /></div>
            <div class="form-field"><label>Giảm tối đa (VNĐ)</label><input class="input" type="number" name="max_discount" value="100000" min="0" required /></div>
          </div>
          <div class="form-field"><label>Đơn tối thiểu (VNĐ)</label><input class="input" type="number" name="min_order_amount" value="200000" min="0" required /></div>
          <button class="btn btn-primary" type="submit">Kích hoạt mã</button>
        </form>
      `,
      (close) => {
        document.getElementById("mgr-add-promo")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch("/api/promotions", {
              method: "POST",
              body: {
                code: fd.get("code"),
                title: fd.get("title"),
                discount_type: fd.get("discount_type"),
                discount_value: Number(fd.get("discount_value")),
                max_discount: Number(fd.get("max_discount")),
                min_order_amount: Number(fd.get("min_order_amount")),
              },
            });
            showToast("Đã tạo mã khuyến mãi mới.", "success");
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

async function renderIssuesAndCancels(body, ctx) {
  const [issuesRes, ordersRes] = await Promise.all([
    apiFetch("/api/issues"),
    apiFetch("/api/orders?status=ACTIVE"),
  ]);
  const issues = issuesRes.issues || [];
  const orders = ordersRes.orders || [];
  const activeLateItems = [];
  orders.forEach((o) => {
    (o.items || []).forEach((it) => {
      if (["PREPARING", "READY", "SERVED"].includes(it.status)) {
        activeLateItems.push({ ...it, table_code: o.table_code });
      }
    });
  });

  body.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Xử lý Sự cố & Bồi hoàn (NV11)</div>
            <div class="card-sub">Chỉ Quản lý / Chủ quán được duyệt mức giảm giá bồi hoàn vào hóa đơn</div>
          </div>
        </div>
        ${
          issues.length === 0
            ? `<div class="empty-state">Hiện không có sự cố nào được ghi nhận.</div>`
            : `<div class="stack">
                ${issues
                  .map(
                    (isr) => `
                  <div class="order-card">
                    <div class="row-between">
                      <strong>Bàn ${escapeHtml(isr.table_code)} — ${escapeHtml(isr.issue_type)}</strong>
                      <span class="badge ${isr.status === "RESOLVED" ? "badge-success" : isr.severity === "HIGH" ? "badge-danger" : "badge-warning"}">${escapeHtml(isr.status)} (${escapeHtml(isr.severity)})</span>
                    </div>
                    <div style="margin-top:6px; font-size:13px;">${escapeHtml(isr.description)}</div>
                    <div class="muted" style="font-size:11px; margin-top:4px;">Báo bởi: ${escapeHtml(isr.reported_by)} • ${formatDateTime(isr.created_at)}</div>
                    ${
                      isr.status === "RESOLVED"
                        ? `<div style="margin-top:6px; font-size:12px; color:var(--success-text);">Đã xử lý (${escapeHtml(isr.resolved_by)}): ${escapeHtml(isr.resolution_action)} • Bồi hoàn: ${formatMoney(isr.discount_compensation)}</div>`
                        : `<div style="margin-top:8px;"><button class="btn btn-primary btn-sm" data-resolve-issue="${isr.id}" data-table="${escapeHtml(isr.table_code)}">Xử lý & Duyệt bồi hoàn</button></div>`
                    }
                  </div>
                `
                  )
                  .join("")}
              </div>`
        }
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Phê duyệt Hủy món sau khi đã vào Bếp (NV10)</div>
            <div class="card-sub">Phục vụ chỉ tự hủy món ở trạng thái ORDERED; Quản lý duyệt hủy món PREPARING / READY / SERVED</div>
          </div>
        </div>
        ${
          activeLateItems.length === 0
            ? `<div class="empty-state">Không có món đang chế biến / đã ra cần xét hủy.</div>`
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead><tr><th>Bàn / Món</th><th>Trạng thái</th><th>Thành tiền</th><th>Phê duyệt</th></tr></thead>
                  <tbody>
                    ${activeLateItems
                      .map(
                        (it) => `
                      <tr>
                        <td><strong>${escapeHtml(it.table_code)}</strong>: ${it.quantity}x ${escapeHtml(it.item_name)}</td>
                        <td><span class="badge badge-info">${escapeHtml(it.status)}</span></td>
                        <td>${formatMoney(it.line_total)}</td>
                        <td><button class="btn btn-danger btn-sm" data-mgr-cancel="${it.id}" data-name="${escapeHtml(it.item_name)}">Duyệt hủy</button></td>
                      </tr>
                    `
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>`
        }
      </div>
    </div>
  `;

  body.querySelectorAll("[data-resolve-issue]").forEach((btn) => {
    btn.addEventListener("click", () => {
      openModal(
        `Xử lý sự cố bàn ${btn.dataset.table} (NV11)`,
        `
          <form id="mgr-resolve-issue-form">
            <div class="form-field">
              <label>Phương án xử lý</label>
              <input class="input" name="resolution_action" value="Xin lỗi khách, đổi mẻ bia tươi mới và giảm bù hóa đơn" required />
            </div>
            <div class="form-field">
              <label>Mức giảm giá bồi hoàn trực tiếp vào hóa đơn (VNĐ)</label>
              <input class="input" type="number" name="discount_compensation" value="30000" min="0" step="5000" required />
            </div>
            <button class="btn btn-primary" type="submit">Xác nhận giải quyết sự cố</button>
          </form>
        `,
        (close) => {
          document.getElementById("mgr-resolve-issue-form")?.addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
              await apiFetch(`/api/issues/${btn.dataset.resolveIssue}/resolve`, {
                method: "POST",
                body: {
                  status: "RESOLVED",
                  resolution_action: fd.get("resolution_action"),
                  discount_compensation: Number(fd.get("discount_compensation") || 0),
                },
              });
              showToast("Đã giải quyết sự cố & cập nhật bồi hoàn hóa đơn.", "success");
              close();
              ctx.refresh();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        }
      );
    });
  });

  body.querySelectorAll("[data-mgr-cancel]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const reason = window.prompt(`Nhập lý do Quản lý duyệt hủy món '${btn.dataset.name}':`, "Quản lý duyệt hủy theo yêu cầu bàn / sự cố");
      if (reason === null) return;
      try {
        await apiFetch(`/api/order-items/${btn.dataset.mgrCancel}/cancel`, {
          method: "POST",
          body: { reason: reason.trim() || "Quản lý phê duyệt hủy món" },
        });
        showToast("Đã duyệt hủy món và ghi nhật ký kiểm toán.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}
