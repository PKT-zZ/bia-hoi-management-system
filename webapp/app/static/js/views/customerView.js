/** Customer Self-Service Portal: Menu Browse, Table Reservation, Seated QR Self-Order (NV04/09), Table Care (NV08), Issues (NV11) & Invoices (NV13/PDF). */

import { apiFetch, getInvoicePdfUrl, showToast } from "../api.js";
import {
  bindOrderItemActions,
  openIssueReportModal,
  renderMenuOrderBuilder,
  renderOrderItemsList,
} from "../components/posShared.js";
import { getSubTab, setSubTab, state } from "../state.js";
import {
  escapeHtml,
  formatDateTime,
  formatMoney,
  invoiceStatusBadge,
  orderStatusBadge,
  renderQrSvg,
  tableStatusBadge,
} from "../utils.js";

export async function renderCustomerView(container, ctx) {
  const tab = getSubTab("customer", "mytable");
  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab-btn ${tab === "mytable" ? "active" : ""}" data-tab="mytable">Bàn của tôi & Tự gọi món QR</button>
      <button class="subtab-btn ${tab === "menu" ? "active" : ""}" data-tab="menu">Thực đơn Quán Bia Hơi</button>
      <button class="subtab-btn ${tab === "reserve" ? "active" : ""}" data-tab="reserve">Đặt bàn trước</button>
      <button class="subtab-btn ${tab === "invoices" ? "active" : ""}" data-tab="invoices">Hóa đơn & Biên lai PDF</button>
    </div>
    <div id="customer-tab-body"></div>
  `;
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setSubTab("customer", btn.dataset.tab);
      renderCustomerView(container, ctx);
    });
  });

  const body = document.getElementById("customer-tab-body");
  const [menuRes, tablesRes, ordersRes, resRes, invRes] = await Promise.all([
    apiFetch("/api/menu"),
    apiFetch("/api/tables"),
    apiFetch("/api/orders?status=ACTIVE"),
    apiFetch("/api/reservations"),
    apiFetch("/api/invoices"),
  ]);

  const tables = tablesRes.tables || [];
  const orders = ordersRes.orders || [];
  const reservations = resRes.reservations || [];
  const invoices = invRes.invoices || [];

  if (tab === "mytable") {
    renderCustomerMyTable(body, { menuData: menuRes, tables, orders, reservations, ctx });
  } else if (tab === "menu") {
    renderCustomerPublicMenu(body, menuRes);
  } else if (tab === "reserve") {
    renderCustomerReservations(body, { tables, reservations, ctx });
  } else {
    renderCustomerInvoices(body, invoices);
  }
}

function renderCustomerMyTable(body, { menuData, tables, orders, reservations, ctx }) {
  const activeOrders = orders.filter((o) => ["OPEN", "BILL_REQUESTED"].includes(o.status));
  const myOrder = activeOrders[0];

  if (!myOrder) {
    const availTables = tables.filter((t) => t.status === "AVAILABLE");
    const myRes = reservations.filter((r) => r.status === "CONFIRMED");

    body.innerHTML = `
      <div class="alert-banner info" style="margin-bottom:18px;">
        <div>
          <strong>Bạn chưa mở bàn nào tại quán!</strong> Chọn bàn trống để mô phỏng mở phiên tự gọi món, hoặc nhận bàn theo phiếu đặt của bạn.
        </div>
      </div>

      ${
        myRes.length > 0
          ? `<div class="card" style="margin-bottom:18px;">
              <div class="card-header"><div class="card-title">Phiếu đặt bàn sắp tới của bạn (${myRes.length})</div></div>
              <div class="grid-2">
                ${myRes
                  .map(
                    (r) => `
                  <div class="order-card row-between">
                    <div>
                      <strong>Bàn ${escapeHtml(r.table_code)} (${escapeHtml(r.table_name)})</strong>
                      <div class="muted" style="font-size:12px;">${r.guest_count} khách • ${formatDateTime(r.reserved_time)}</div>
                    </div>
                    <button class="btn btn-primary btn-sm" data-cust-seat="${r.table_id}" data-res-id="${r.id}" data-guests="${r.guest_count}">Check-in vào bàn</button>
                  </div>
                `
                  )
                  .join("")}
              </div>
            </div>`
          : ""
      }

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Mô phỏng chọn bàn & tự gọi món (NV02 / NV04)</div>
            <div class="card-sub">Chọn một bàn đang Trống nếu bạn đang ngồi tại bàn đó</div>
          </div>
        </div>
        ${
          availTables.length === 0
            ? `<div class="empty-state">Hiện các bàn đều đang bận. Vui lòng liên hệ Phục vụ hoặc đặt bàn khung giờ khác.</div>`
            : `<div class="table-map-grid">
                ${availTables
                  .map(
                    (t) => `
                  <div class="table-tile status-${t.status}">
                    <div class="row-between">
                      <strong>${escapeHtml(t.code)}</strong>
                      ${tableStatusBadge(t.status)}
                    </div>
                    <div style="font-weight:600;">${escapeHtml(t.name)}</div>
                    <div class="muted" style="font-size:12px;">${escapeHtml(t.zone_name)} • ${t.capacity} ghế</div>
                    <button class="btn btn-primary btn-sm" data-cust-seat="${t.id}" data-guests="${Math.min(4, t.capacity)}">Ngồi bàn này & Gọi món</button>
                  </div>
                `
                  )
                  .join("")}
              </div>`
        }
      </div>
    `;

    body.querySelectorAll("[data-cust-seat]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/tables/${btn.dataset.custSeat}/seat`, {
            method: "POST",
            body: {
              guest_count: Number(btn.dataset.guests || 4),
              reservation_id: btn.dataset.resId ? Number(btn.dataset.resId) : null,
              notes: "Khách mở phiên tự gọi món",
            },
          });
          showToast("Chào mừng quý khách! Bàn đã sẵn sàng để gọi món.", "success");
          ctx.refresh();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
    return;
  }

  const careButtons = [
    ["Thêm đá", "Xin thêm đá lạnh"],
    ["Thêm cốc", "Xin thêm cốc sạch"],
    ["Thêm bia", "Nhân viên qua bàn hỗ trợ rót bia"],
    ["Khăn giấy / Đũa", "Xin thêm khăn giấy & đũa thìa"],
    ["Thu dọn", "Thu dọn đĩa/cốc thừa trên bàn"],
  ];

  body.innerHTML = `
    <div class="card" style="margin-bottom:18px;">
      <div class="row-between">
        <div>
          <div class="row" style="gap:8px;">
            <h2 style="font-size:19px;">Bàn ${escapeHtml(myOrder.table_code)} — ${escapeHtml(myOrder.table_name)}</h2>
            ${orderStatusBadge(myOrder.status)}
          </div>
          <div class="muted" style="font-size:12px; margin-top:2px;">
            ${escapeHtml(myOrder.zone_name)} • Lượt hiện tại: #${myOrder.current_round} • Tạm tính: <strong style="color:var(--amber-700);">${formatMoney(myOrder.subtotal)}</strong>
          </div>
        </div>
        <div class="row" style="gap:8px;">
          <button class="btn btn-danger btn-sm" id="cust-issue-btn">Báo sự cố món/bia (NV11)</button>
          <button class="btn btn-dark btn-sm" id="cust-req-bill-btn">Yêu cầu thanh toán (NV13)</button>
        </div>
      </div>

      <div style="margin-top:12px; padding-top:12px; border-top:1px solid var(--border-color);">
        <div style="font-size:12px; font-weight:700; color:var(--text-secondary); margin-bottom:8px;">Gọi nhanh hỗ trợ tại bàn (NV08):</div>
        <div class="row" style="gap:8px;">
          ${careButtons
            .map(
              ([label, note]) =>
                `<button class="btn btn-secondary btn-sm" data-quick-care="${escapeHtml(label)}" data-note="${escapeHtml(note)}">+ ${escapeHtml(label)}</button>`
            )
            .join("")}
        </div>
      </div>
    </div>

    ${
      myOrder.unavailable_count > 0
        ? `<div class="alert-banner danger" style="margin-bottom:18px;"><div><strong>Thông báo từ Bếp/Quầy (NV06):</strong> Có ${myOrder.unavailable_count} món vừa báo hết nguyên liệu. Quý khách vui lòng bấm nút "Đổi món (NV06)" ngay bên dưới để đổi sang món khác!</div></div>`
        : ""
    }

    <div class="card" style="margin-bottom:18px;">
      <div class="card-header">
        <div>
          <div class="card-title">Tiến độ món đã gọi (${(myOrder.items || []).length} dòng)</div>
          <div class="card-sub">Theo dõi trực tiếp trạng thái Bếp & Quầy bia (NV05) • Tự hủy/sửa số lượng khi món chưa chế biến (NV10)</div>
        </div>
      </div>
      <div id="cust-items-slot">
        ${renderOrderItemsList(myOrder.items || [], {
          canServe: false,
          canEditQty: true,
          canCancel: true,
          canManagerOverride: false,
        })}
      </div>
    </div>

    <div id="cust-menu-builder"></div>
  `;

  bindOrderItemActions(document.getElementById("cust-items-slot"), myOrder, menuData.items || [], ctx.refresh);

  body.querySelectorAll("[data-quick-care]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/tables/${myOrder.table_id}/calls`, {
          method: "POST",
          body: { call_type: btn.dataset.quickCare, note: btn.dataset.note },
        });
        showToast(`Đã gửi yêu cầu '${btn.dataset.quickCare}' tới nhân viên phục vụ!`, "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  document.getElementById("cust-issue-btn")?.addEventListener("click", () => {
    openIssueReportModal(myOrder.id, myOrder.table_code, ctx.refresh);
  });

  document.getElementById("cust-req-bill-btn")?.addEventListener("click", async () => {
    try {
      const inv = await apiFetch(`/api/orders/${myOrder.id}/request-bill`, { method: "POST", body: {} });
      showToast(`Đã chốt hóa đơn ${inv.invoice_code} — mời quý khách xem tại tab Hóa đơn!`, "success");
      setSubTab("customer", "invoices");
      ctx.refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  renderMenuOrderBuilder(document.getElementById("cust-menu-builder"), menuData, state.customerCart, {
    orderId: myOrder.id,
    submitLabel: `Đặt thêm món vào bàn ${myOrder.table_code} (Lượt ${myOrder.current_round + 1})`,
    onOrderSubmitted: ctx.refresh,
  });
}

function renderCustomerPublicMenu(body, menuData) {
  const cats = menuData.categories || [];
  const items = menuData.items || [];
  body.innerHTML = `
    <div class="stack">
      ${cats
        .map((c) => {
          const catItems = items.filter((m) => m.category_id === c.id);
          return `
            <div class="card">
              <div class="card-header"><div class="card-title">${escapeHtml(c.name)} (${catItems.length} món)</div></div>
              <div class="menu-pos-grid">
                ${catItems
                  .map(
                    (m) => `
                  <div class="menu-item-card ${m.is_available ? "" : "unavailable"}">
                    <div>
                      <div class="row-between">
                        <strong>${escapeHtml(m.name)}</strong>
                        ${m.tag ? `<span class="badge badge-warning">${escapeHtml(m.tag)}</span>` : ""}
                      </div>
                      <div class="muted" style="font-size:12px; margin-top:4px;">${escapeHtml(m.description)}</div>
                    </div>
                    <div class="row-between" style="margin-top:8px;">
                      <span class="menu-price">${formatMoney(m.price)} / ${escapeHtml(m.unit)}</span>
                      ${m.is_available ? `<span class="badge badge-success">Sẵn có</span>` : `<span class="badge badge-danger">Tạm hết</span>`}
                    </div>
                  </div>
                `
                  )
                  .join("")}
              </div>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

function renderCustomerReservations(body, { tables, reservations, ctx }) {
  const availTables = tables.filter((t) => t.status === "AVAILABLE");
  const u = state.user;
  body.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Đặt bàn trực tuyến trước khi đến quán</div>
            <div class="card-sub">Chọn bàn theo khu vực & khung giờ dự kiến</div>
          </div>
        </div>
        ${
          availTables.length === 0
            ? `<div class="empty-state">Hiện không còn bàn trống để đặt trực tuyến.</div>`
            : `<form id="cust-res-form">
                <div class="form-field">
                  <label>Chọn bàn còn trống</label>
                  <select class="select" name="table_id">
                    ${availTables.map((t) => `<option value="${t.id}">${escapeHtml(t.code)} — ${escapeHtml(t.name)} (${escapeHtml(t.zone_name)}, ${t.capacity} ghế)</option>`).join("")}
                  </select>
                </div>
                <div class="form-grid">
                  <div class="form-field"><label>Tên người đặt</label><input class="input" name="customer_name" value="${escapeHtml(u.full_name)}" required /></div>
                  <div class="form-field"><label>Số điện thoại</label><input class="input" name="customer_phone" value="${escapeHtml(u.phone || "0901234567")}" required /></div>
                </div>
                <div class="form-grid">
                  <div class="form-field"><label>Số lượng khách</label><input class="input" type="number" name="guest_count" value="4" min="1" max="30" required /></div>
                  <div class="form-field"><label>Ngày giờ hẹn (YYYY-MM-DD HH:MM)</label><input class="input" name="reserved_time" value="${new Date().toISOString().slice(0, 10)} 18:30" required /></div>
                </div>
                <div class="form-field"><label>Yêu cầu riêng</label><input class="input" name="note" placeholder="Ngồi khu thoáng, giữ bia hơi mát..." /></div>
                <button class="btn btn-primary" type="submit">Xác nhận đặt bàn</button>
              </form>`
        }
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Lịch sử đặt bàn của bạn (${reservations.length})</div>
            <div class="card-sub">Bạn có thể hủy trước khi check-in vào bàn</div>
          </div>
        </div>
        ${
          reservations.length === 0
            ? `<div class="empty-state">Bạn chưa có lịch đặt bàn nào.</div>`
            : `<div class="stack">
                ${reservations
                  .map(
                    (r) => `
                  <div class="order-card">
                    <div class="row-between">
                      <strong>Bàn ${escapeHtml(r.table_code)} (${escapeHtml(r.table_name)})</strong>
                      <span class="badge ${r.status === "CONFIRMED" ? "badge-info" : r.status === "CHECKED_IN" ? "badge-success" : "badge-neutral"}">${escapeHtml(r.status)}</span>
                    </div>
                    <div class="muted" style="font-size:12px; margin-top:4px;">${r.guest_count} khách • Hẹn lúc: ${formatDateTime(r.reserved_time)}</div>
                    ${
                      r.status === "CONFIRMED"
                        ? `<div style="margin-top:8px;"><button class="btn btn-secondary btn-sm" data-cust-cancel-res="${r.id}">Hủy đặt bàn</button></div>`
                        : ""
                    }
                  </div>
                `
                  )
                  .join("")}
              </div>`
        }
      </div>
    </div>
  `;

  document.getElementById("cust-res-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch("/api/reservations", {
        method: "POST",
        body: {
          table_id: Number(fd.get("table_id")),
          customer_name: fd.get("customer_name"),
          customer_phone: fd.get("customer_phone"),
          guest_count: Number(fd.get("guest_count")),
          reserved_time: fd.get("reserved_time"),
          note: fd.get("note") || "",
        },
      });
      showToast("Đặt bàn thành công! Quán đã giữ chỗ cho bạn.", "success");
      ctx.refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  body.querySelectorAll("[data-cust-cancel-res]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/reservations/${btn.dataset.custCancelRes}/cancel`, { method: "POST" });
        showToast("Đã hủy phiếu đặt bàn.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

function renderCustomerInvoices(body, invoices) {
  if (invoices.length === 0) {
    body.innerHTML = `<div class="card"><div class="empty-state">Bạn chưa có hóa đơn nào. Sau khi dùng bữa, bấm "Yêu cầu thanh toán (NV13)" để xem hóa đơn và hình VietQR mô phỏng.</div></div>`;
    return;
  }

  body.innerHTML = `
    <div class="stack">
      ${invoices
        .map(
          (inv) => `
        <div class="card">
          <div class="row-between" style="margin-bottom:10px;">
            <div>
              <strong class="mono" style="font-size:16px;">${escapeHtml(inv.invoice_code)}</strong> — Bàn <strong>${escapeHtml(inv.table_code)}</strong>
              <div class="muted" style="font-size:12px;">Tạo lúc: ${formatDateTime(inv.created_at)} ${inv.paid_at ? "• Thanh toán: " + formatDateTime(inv.paid_at) : ""}</div>
            </div>
            <div class="row" style="gap:8px;">
              ${invoiceStatusBadge(inv.status)}
              <a class="btn btn-secondary btn-sm" target="_blank" href="${getInvoicePdfUrl(inv.id)}">Tải biên lai PDF</a>
            </div>
          </div>

          <div class="grid-2" style="align-items:center;">
            <div>
              <div class="muted" style="font-size:12px;">
                ${(inv.items || []).map((it) => `${it.quantity}x ${escapeHtml(it.item_name)} (${formatMoney(it.line_total)})`).join("<br/>")}
              </div>
              <div style="margin-top:8px;">
                Tạm tính: ${formatMoney(inv.subtotal)} • Giảm giá: ${formatMoney(inv.discount_amount)}
                <div style="font-size:18px; font-weight:800; color:var(--amber-700);">Tổng cộng: ${formatMoney(inv.total_amount)}</div>
              </div>
            </div>
            ${
              inv.status === "PENDING"
                ? `<div class="vietqr-box">
                    <div class="qr-frame">${renderQrSvg(inv.qr_payload || inv.invoice_code, 110)}</div>
                    <div style="font-size:12px;">
                      <strong>VietQR mô phỏng</strong><br/>
                      ${escapeHtml(inv.bank_info?.bank_name || "Vietcombank")} • STK <span class="mono">${escapeHtml(inv.bank_info?.bank_account || "")}</span><br/>
                      Thu ngân sẽ xác nhận ngay sau khi nhận chuyển khoản.
                    </div>
                  </div>`
                : `<div class="order-card" style="background:var(--success-bg); border-color:var(--success-border);">
                    <strong style="color:var(--success-text);">Đã hoàn tất thanh toán</strong>
                    <div style="font-size:12px; margin-top:4px;">Phương thức: ${(inv.payments || [])[0]?.method || "—"} • Thu ngân: ${(inv.payments || [])[0]?.cashier_name || "—"}</div>
                  </div>`
            }
          </div>
        </div>
      `
        )
        .join("")}
    </div>
  `;
}
