/** Shared UI helpers reused across Waiter, Customer, Cashier and Manager views. */

import { apiFetch, showToast } from "../api.js";
import { escapeHtml, formatMoney, itemStatusBadge, openModal } from "../utils.js";

/** Shared Shift Handover Card used in Waiter (NV17) & Cashier (NV17). */
export function renderHandoverSection(container, preview, handovers, onSubmitted) {
  container.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Bàn giao & Kết ca làm việc (NV17)</div>
            <div class="card-sub">Ca hiện tại: ${escapeHtml(preview.active_shift_name)}</div>
          </div>
        </div>
        <div class="form-grid" style="margin-bottom: 14px;">
          <div class="kpi-card">
            <div class="kpi-label">Bàn đang mở / Thanh toán</div>
            <div class="kpi-value">${preview.open_tables_count}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Món chờ xử lý / HĐ chưa thu</div>
            <div class="kpi-value">${preview.pending_items_count} / ${preview.unpaid_invoices_count}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Tiền mặt lý thuyết (Đầu ca + Thu)</div>
            <div class="kpi-value" style="font-size:18px;">${formatMoney(preview.expected_cash)}</div>
            <div class="kpi-foot">Đầu ca: ${formatMoney(preview.opening_cash)} + Bán TM: ${formatMoney(preview.cash_revenue)}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Doanh thu VietQR và thẻ</div>
            <div class="kpi-value" style="font-size:18px;">${formatMoney(preview.qr_revenue + preview.card_revenue)}</div>
          </div>
        </div>
        <form id="shared-handover-form">
          <div class="form-grid">
            <div class="form-field">
              <label>Tiền mặt kiểm đếm thực tế (VNĐ)</label>
              <input class="input" type="number" name="actual_cash" min="0" step="1" value="${Math.round(preview.expected_cash)}" required />
            </div>
            <div class="form-field">
              <label>Người nhận bàn giao</label>
              <input class="input" name="acknowledged_by" value="Quản lý ca sau" required />
            </div>
          </div>
          <div class="form-field">
            <label>Ghi chú bàn chưa xong / sự cố / vật dụng ca sau</label>
            <textarea class="textarea" name="handover_notes" placeholder="VD: Bàn T1-02 đang chờ thêm đá, két đủ tiền..."></textarea>
          </div>
          <button class="btn btn-primary" type="submit" ${preview.active_shift_id ? "" : "disabled"}>Xác nhận chốt & Bàn giao ca (NV17)</button>
        </form>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Lịch sử biên bản giao ca</div>
            <div class="card-sub">Theo dõi đối soát két tiền & trạng thái bàn cuối ca</div>
          </div>
        </div>
        ${
          handovers.length === 0
            ? `<div class="empty-state">Chưa có biên bản bàn giao nào.</div>`
            : `<div class="stack">
                ${handovers
                  .slice(0, 6)
                  .map(
                    (h) => `
                  <div class="order-card">
                    <div class="row-between">
                      <strong>${escapeHtml(h.from_user_name)} → ${escapeHtml(h.acknowledged_by)}</strong>
                      <span class="badge badge-neutral">Ca #${h.shift_id}</span>
                    </div>
                    <div class="muted" style="font-size:12px; margin-top:4px;">
                      Bàn mở: ${h.open_tables_count} • Món chờ: ${h.pending_items_count} • HĐ chưa thu: ${h.unpaid_invoices_count}
                    </div>
                    <div style="font-size:12px; margin-top:4px;">
                      Két lý thuyết: <strong>${formatMoney(h.expected_cash)}</strong> | Thực tế: <strong>${formatMoney(h.actual_cash)}</strong> | QR: <strong>${formatMoney(h.qr_revenue)}</strong>
                    </div>
                    ${h.handover_notes ? `<div class="muted" style="font-size:12px; margin-top:4px;">Ghi chú: ${escapeHtml(h.handover_notes)}</div>` : ""}
                  </div>
                `
                  )
                  .join("")}
              </div>`
        }
      </div>
    </div>
  `;

  document.getElementById("shared-handover-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await apiFetch("/api/shifts/handover", {
        method: "POST",
        body: {
          shift_id: preview.active_shift_id,
          actual_cash: Number(fd.get("actual_cash") || 0),
          handover_notes: fd.get("handover_notes") || "",
          acknowledged_by: fd.get("acknowledged_by") || "Quản lý ca sau",
        },
      });
      showToast(res.message || "Đã chốt ca thành công.", "success");
      onSubmitted();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

/** Opens Substitute Modal when an item is marked UNAVAILABLE (NV06). */
export function openSubstituteModal(orderItem, menuItems, onDone) {
  const candidates = menuItems.filter((m) => m.is_available && m.id !== orderItem.menu_item_id);
  if (candidates.length === 0) {
    showToast("Hiện không còn món thay thế nào khả dụng trong thực đơn.", "error");
    return;
  }
  openModal(
    `Đổi món thay thế (NV06): ${orderItem.item_name}`,
    `
      <div class="alert-banner warning" style="margin-bottom:12px;">
        Món <strong>${escapeHtml(orderItem.item_name)}</strong> vừa báo tạm hết (${escapeHtml(orderItem.cancel_reason || "Hết nguyên liệu")}). Chọn món thay thế để chuyển ngay sang Bếp/Quầy bia.
      </div>
      <form id="sub-item-form">
        <div class="form-field">
          <label>Chọn món thay thế khả dụng</label>
          <select class="select" name="new_menu_item_id" required>
            ${candidates
              .map(
                (m) =>
                  `<option value="${m.id}">${escapeHtml(m.name)} — ${formatMoney(m.price)} (${m.station === "BAR" ? "Quầy bia" : "Bếp"})</option>`
              )
              .join("")}
          </select>
        </div>
        <div class="form-grid">
          <div class="form-field">
            <label>Số lượng</label>
            <input class="input" type="number" name="quantity" min="1" max="50" value="${orderItem.quantity}" required />
          </div>
          <div class="form-field">
            <label>Ghi chú món mới</label>
            <input class="input" name="note" value="Thay cho ${escapeHtml(orderItem.item_name)}" />
          </div>
        </div>
        <button class="btn btn-primary" type="submit">Xác nhận đổi món (NV06)</button>
      </form>
    `,
    (close) => {
      document.getElementById("sub-item-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          await apiFetch(`/api/order-items/${orderItem.id}/substitute`, {
            method: "POST",
            body: {
              new_menu_item_id: Number(fd.get("new_menu_item_id")),
              quantity: Number(fd.get("quantity")),
              note: fd.get("note") || "",
            },
          });
          showToast("Đã đổi món và đồng bộ lại tồn kho + KDS.", "success");
          close();
          onDone();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }
  );
}

/** Shared POS Order Item table + Cancel / Serve / Substitute action binder. */
export function renderOrderItemsList(items, options) {
  const { canServe = false, canEditQty = false, canCancel = false, canManagerOverride = false } = options;
  if (!items || items.length === 0) {
    return `<div class="empty-state">Chưa có món nào trong đơn. Hãy chọn món từ thực đơn.</div>`;
  }
  return `
    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Lượt / Món</th>
            <th>Trạm</th>
            <th>SL</th>
            <th>Thành tiền</th>
            <th>Trạng thái</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          ${items
            .map((it) => {
              const actions = [];
              if (canServe && it.status === "READY") {
                actions.push(`<button class="btn btn-success btn-sm" data-act="serve" data-id="${it.id}">Lên món (NV07)</button>`);
              }
              if (it.status === "UNAVAILABLE") {
                actions.push(`<button class="btn btn-primary btn-sm" data-act="sub" data-id="${it.id}">Đổi món (NV06)</button>`);
              }
              if (canEditQty && it.status === "ORDERED") {
                actions.push(`<button class="btn btn-secondary btn-sm" data-act="qty" data-id="${it.id}" data-qty="${it.quantity}">Sửa SL</button>`);
              }
              if (canCancel && it.status === "ORDERED") {
                actions.push(`<button class="btn btn-danger btn-sm" data-act="cancel" data-id="${it.id}">Hủy (NV10)</button>`);
              } else if (canManagerOverride && ["PREPARING", "READY", "SERVED"].includes(it.status)) {
                actions.push(`<button class="btn btn-danger btn-sm" data-act="cancel" data-id="${it.id}">Duyệt hủy</button>`);
              }
              return `
                <tr>
                  <td>
                    <div><strong>${escapeHtml(it.item_name)}</strong></div>
                    <div class="muted" style="font-size:11px;">Lượt ${it.round_no}${it.note ? " • " + escapeHtml(it.note) : ""}${it.cancel_reason ? " • " + escapeHtml(it.cancel_reason) : ""}</div>
                  </td>
                  <td><span class="badge badge-neutral">${it.station === "BAR" ? "Quầy bia" : "Bếp"}</span></td>
                  <td>${it.quantity}</td>
                  <td>${formatMoney(it.line_total)}</td>
                  <td>${itemStatusBadge(it.status)}</td>
                  <td><div class="row" style="gap:6px;">${actions.join("") || `<span class="muted">—</span>`}</div></td>
                </tr>
              `;
            })
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

export function bindOrderItemActions(container, order, menuItems, onDone) {
  container.querySelectorAll("[data-act]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const act = btn.dataset.act;
      const itemId = Number(btn.dataset.id);
      const itemObj = (order.items || []).find((x) => x.id === itemId);
      if (!itemObj) return;

      try {
        if (act === "serve") {
          await apiFetch(`/api/order-items/${itemId}/serve`, { method: "POST" });
          showToast(`Đã phục vụ '${itemObj.item_name}' lên bàn ${order.table_code}.`, "success");
          onDone();
        } else if (act === "sub") {
          openSubstituteModal(itemObj, menuItems, onDone);
        } else if (act === "qty") {
          const val = window.prompt(`Nhập số lượng mới cho '${itemObj.item_name}':`, String(itemObj.quantity));
          const num = Number(val);
          if (!val || Number.isNaN(num) || num < 1) return;
          await apiFetch(`/api/order-items/${itemId}`, { method: "PATCH", body: { quantity: num } });
          showToast("Đã cập nhật số lượng món.", "success");
          onDone();
        } else if (act === "cancel") {
          const reason = window.prompt(`Lý do hủy món '${itemObj.item_name}':`, "Khách đổi ý / giảm bớt");
          if (reason === null) return;
          await apiFetch(`/api/order-items/${itemId}/cancel`, {
            method: "POST",
            body: { reason: reason.trim() || "Khách yêu cầu hủy" },
          });
          showToast(`Đã hủy '${itemObj.item_name}' và hoàn kho (NV10).`, "success");
          onDone();
        }
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

/** Shared issue submission modal (NV11). */
export function openIssueReportModal(orderId, tableCode, onDone) {
  openModal(
    `Ghi nhận sự cố / Khiếu nại bàn ${tableCode} (NV11)`,
    `
      <form id="shared-issue-form">
        <div class="form-grid">
          <div class="form-field">
            <label>Loại sự cố</label>
            <select class="select" name="issue_type">
              <option value="Chất lượng bia / món">Chất lượng bia / món</option>
              <option value="Chờ món lâu quá 15 phút">Chờ món lâu quá 15 phút</option>
              <option value="Ra nhầm / thiếu món">Ra nhầm / thiếu món</option>
              <option value="Vệ sinh / cốc vỡ">Vệ sinh / cốc vỡ</option>
            </select>
          </div>
          <div class="form-field">
            <label>Mức độ ưu tiên</label>
            <select class="select" name="severity">
              <option value="MEDIUM">Trung bình (MEDIUM)</option>
              <option value="HIGH">Khẩn cấp (HIGH)</option>
              <option value="LOW">Nhẹ (LOW)</option>
            </select>
          </div>
        </div>
        <div class="form-field">
          <label>Mô tả chi tiết</label>
          <textarea class="textarea" name="description" required placeholder="Mô tả tình trạng cụ thể để Quản lý điều phối xử lý..."></textarea>
        </div>
        <button class="btn btn-danger" type="submit">Gửi báo cáo sự cố (NV11)</button>
      </form>
    `,
    (close) => {
      document.getElementById("shared-issue-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          await apiFetch("/api/issues", {
            method: "POST",
            body: {
              order_id: orderId,
              issue_type: fd.get("issue_type"),
              severity: fd.get("severity"),
              description: fd.get("description"),
            },
          });
          showToast("Đã gửi phiếu sự cố tới Quản lý.", "success");
          close();
          onDone();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }
  );
}

/** Shared Interactive Menu Filter + Add-to-Cart + Submit Round builder (reused by Waiter & Customer). */
export function renderMenuOrderBuilder(container, menuData, cart, options) {
  const { orderId, submitLabel = "Gửi gọi món xuống Bếp/Quầy", onCartChange, onOrderSubmitted } = options;
  const categories = menuData.categories || [];
  const items = menuData.items || [];
  let activeCatId = "ALL";
  let searchText = "";

  function draw() {
    const filtered = items.filter((m) => {
      const matchCat = activeCatId === "ALL" || String(m.category_id) === String(activeCatId);
      const matchSearch = !searchText || m.name.toLowerCase().includes(searchText.toLowerCase());
      return matchCat && matchSearch;
    });
    const cartTotal = cart.reduce((acc, c) => acc + c.price * c.quantity, 0);

    container.innerHTML = `
      <div class="split-pos">
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Thực đơn gọi món (NV03 / NV04 / NV09)</div>
              <div class="card-sub">Chọn món tự động điều phối sang Quầy Bia (BAR) hoặc Bếp Nhậu (KITCHEN)</div>
            </div>
            <input class="input" id="pos-search-input" style="max-width:220px;" placeholder="Tìm bia, đồ nhậu..." value="${escapeHtml(searchText)}" />
          </div>
          <div class="subtabs" style="margin-bottom:12px;">
            <button class="subtab-btn ${activeCatId === "ALL" ? "active" : ""}" data-cat="ALL">Tất cả (${items.length})</button>
            ${categories
              .map(
                (c) =>
                  `<button class="subtab-btn ${String(activeCatId) === String(c.id) ? "active" : ""}" data-cat="${c.id}">${escapeHtml(c.name)}</button>`
              )
              .join("")}
          </div>
          <div class="menu-pos-grid">
            ${filtered
              .map(
                (m) => `
              <div class="menu-item-card ${m.is_available ? "" : "unavailable"}">
                <div>
                  <div class="row-between" style="gap:4px;">
                    <span class="badge ${m.station === "BAR" ? "badge-info" : "badge-warning"}">${m.station === "BAR" ? "Quầy bia" : "Bếp"}</span>
                    ${m.tag ? `<span class="badge badge-neutral">${escapeHtml(m.tag)}</span>` : ""}
                  </div>
                  <div style="font-weight:700; margin-top:6px;">${escapeHtml(m.name)}</div>
                  <div class="muted" style="font-size:11px; margin-top:2px;">${escapeHtml(m.description)}</div>
                </div>
                <div class="row-between" style="margin-top:6px;">
                  <span class="menu-price">${formatMoney(m.price)}</span>
                  ${
                    m.is_available
                      ? `<button class="btn btn-primary btn-sm" data-add-item="${m.id}">+ Thêm</button>`
                      : `<span class="badge badge-danger">Tạm hết</span>`
                  }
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
              <div class="card-title">Giỏ gọi món mới (${cart.reduce((s, x) => s + x.quantity, 0)} phần)</div>
              <div class="card-sub">Bấm gửi để tạo lượt order & trừ kho tự động</div>
            </div>
            ${cart.length > 0 ? `<button class="btn btn-secondary btn-sm" id="pos-clear-cart">Xóa giỏ</button>` : ""}
          </div>
          ${
            cart.length === 0
              ? `<div class="empty-state">Chưa chọn món nào. Bấm "+ Thêm" trên thực đơn bên trái.</div>`
              : `<div class="stack">
                  ${cart
                    .map(
                      (c, idx) => `
                    <div class="order-card" style="padding:10px 12px;">
                      <div class="row-between">
                        <strong>${escapeHtml(c.name)}</strong>
                        <span>${formatMoney(c.price * c.quantity)}</span>
                      </div>
                      <div class="row-between" style="margin-top:6px;">
                        <div class="row" style="gap:6px;">
                          <button class="btn btn-secondary btn-sm" data-cart-dec="${idx}">-</button>
                          <strong>${c.quantity}</strong>
                          <button class="btn btn-secondary btn-sm" data-cart-inc="${idx}">+</button>
                        </div>
                        <input class="input" style="max-width:170px; padding:4px 8px; font-size:12px;" data-cart-note="${idx}" value="${escapeHtml(c.note)}" placeholder="Ít cay / không hành..." />
                      </div>
                    </div>
                  `
                    )
                    .join("")}
                  <div class="row-between" style="padding-top:8px; border-top:1px solid var(--border-color);">
                    <strong>Tạm tính lượt này</strong>
                    <strong style="font-size:17px; color:var(--amber-700);">${formatMoney(cartTotal)}</strong>
                  </div>
                  <button class="btn btn-primary" id="pos-submit-order" style="width:100%; padding:10px;" ${orderId ? "" : "disabled"}>${escapeHtml(submitLabel)}</button>
                </div>`
          }
        </div>
      </div>
    `;

    const searchInput = document.getElementById("pos-search-input");
    searchInput?.addEventListener("input", (e) => {
      searchText = e.target.value;
      draw();
      const restored = document.getElementById("pos-search-input");
      if (restored) {
        restored.focus();
        restored.setSelectionRange(searchText.length, searchText.length);
      }
    });

    container.querySelectorAll("[data-cat]").forEach((b) => {
      b.addEventListener("click", () => {
        activeCatId = b.dataset.cat;
        draw();
      });
    });

    container.querySelectorAll("[data-add-item]").forEach((b) => {
      b.addEventListener("click", () => {
        const mi = items.find((x) => x.id === Number(b.dataset.addItem));
        if (!mi) return;
        const found = cart.find((c) => c.menu_item_id === mi.id);
        if (found) found.quantity += 1;
        else cart.push({ menu_item_id: mi.id, name: mi.name, price: mi.price, quantity: 1, note: "" });
        if (onCartChange) onCartChange(cart);
        draw();
      });
    });

    container.querySelectorAll("[data-cart-dec]").forEach((b) => {
      b.addEventListener("click", () => {
        const idx = Number(b.dataset.cartDec);
        if (cart[idx].quantity > 1) cart[idx].quantity -= 1;
        else cart.splice(idx, 1);
        if (onCartChange) onCartChange(cart);
        draw();
      });
    });

    container.querySelectorAll("[data-cart-inc]").forEach((b) => {
      b.addEventListener("click", () => {
        const idx = Number(b.dataset.cartInc);
        cart[idx].quantity += 1;
        if (onCartChange) onCartChange(cart);
        draw();
      });
    });

    container.querySelectorAll("[data-cart-note]").forEach((inp) => {
      inp.addEventListener("input", () => {
        cart[Number(inp.dataset.cartNote)].note = inp.value;
      });
    });

    document.getElementById("pos-clear-cart")?.addEventListener("click", () => {
      cart.length = 0;
      if (onCartChange) onCartChange(cart);
      draw();
    });

    document.getElementById("pos-submit-order")?.addEventListener("click", async () => {
      if (!orderId || cart.length === 0) return;
      try {
        await apiFetch(`/api/orders/${orderId}/items`, {
          method: "POST",
          body: {
            items: cart.map((c) => ({ menu_item_id: c.menu_item_id, quantity: c.quantity, note: c.note })),
          },
        });
        cart.length = 0;
        if (onCartChange) onCartChange(cart);
        showToast("Đã gửi lượt gọi món xuống Bếp & Quầy bia!", "success");
        onOrderSubmitted();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  draw();
}
