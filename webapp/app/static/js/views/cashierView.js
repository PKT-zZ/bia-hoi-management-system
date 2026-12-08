/** Cashier View: Billing Queue (NV13), Cash Change & VietQR Payment (NV14), PDF Receipt & Shift Handover (NV17). */

import { apiFetch, getInvoicePdfUrl, showToast } from "../api.js";
import { renderHandoverSection } from "../components/posShared.js";
import { getSubTab, setSubTab } from "../state.js";
import {
  escapeHtml,
  formatDateTime,
  formatMoney,
  invoiceStatusBadge,
  openModal,
  renderQrSvg,
} from "../utils.js";

export async function renderCashierView(container, ctx) {
  const tab = getSubTab("cashier", "queue");
  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab-btn ${tab === "queue" ? "active" : ""}" data-tab="queue">Chờ thanh toán & Thu tiền (NV13/NV14)</button>
      <button class="subtab-btn ${tab === "history" ? "active" : ""}" data-tab="history">Hóa đơn đã thu & In PDF</button>
      <button class="subtab-btn ${tab === "handover" ? "active" : ""}" data-tab="handover">Chốt két & Giao ca (NV17)</button>
    </div>
    <div id="cashier-tab-body"></div>
  `;
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setSubTab("cashier", btn.dataset.tab);
      renderCashierView(container, ctx);
    });
  });

  const body = document.getElementById("cashier-tab-body");
  if (tab === "handover") {
    const [preview, shiftsRes] = await Promise.all([
      apiFetch("/api/shifts/handover-preview"),
      apiFetch("/api/shifts"),
    ]);
    renderHandoverSection(body, preview, shiftsRes.handovers || [], ctx.refresh);
    if (!preview.active_shift_id) {
      const scheduled = (shiftsRes.shifts || []).filter((shift) => shift.status === "SCHEDULED");
      const section = document.createElement("div");
      section.className = "card";
      section.style.marginBottom = "18px";
      section.innerHTML = scheduled.length
        ? `<form id="cashier-shift-checkin" class="form-grid">
            <div class="form-field">
              <label for="cashier-shift-id">Ca chưa nhận</label>
              <select class="select" id="cashier-shift-id" name="shift_id">
                ${scheduled.map((shift) => `<option value="${shift.id}">${escapeHtml(shift.name)} • ${escapeHtml(shift.shift_date)} ${escapeHtml(shift.time_range)}</option>`).join("")}
              </select>
            </div>
            <div class="form-field"><button class="btn btn-primary">Nhận ca</button></div>
          </form>`
        : '<div class="empty-state">Chưa có ca được phân công.</div>';
      body.prepend(section);
      section.querySelector("form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const shiftId = new FormData(event.currentTarget).get("shift_id");
        try {
          const result = await apiFetch(`/api/shifts/${shiftId}/check-in`, { method: "POST" });
          showToast(result.message, "success");
          ctx.refresh();
        } catch (error) {
          showToast(error.message, "error");
        }
      });
    }
    return;
  }

  const [invRes, ordersRes, promoRes] = await Promise.all([
    apiFetch("/api/invoices"),
    apiFetch("/api/orders?status=OPEN"),
    apiFetch("/api/promotions"),
  ]);
  const invoices = invRes.invoices || [];
  const pendingInvs = invoices.filter((i) => i.status === "PENDING");
  const paidInvs = invoices.filter((i) => i.status === "PAID");
  const openOrders = ordersRes.orders || [];
  const promos = (promoRes.promotions || []).filter((p) => p.is_active);

  if (tab === "history") {
    body.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Lịch sử hóa đơn đã thanh toán (${paidInvs.length})</div>
            <div class="card-sub">Xem lại chi tiết, mã giao dịch VietQR và tải biên lai PDF A5</div>
          </div>
        </div>
        ${
          paidInvs.length === 0
            ? `<div class="empty-state">Chưa có hóa đơn nào đã thanh toán.</div>`
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead><tr><th>Mã HĐ</th><th>Bàn</th><th>Tạm tính / Giảm</th><th>Thực thu</th><th>Phương thức</th><th>PDF</th></tr></thead>
                  <tbody>
                    ${paidInvs
                      .map((inv) => {
                        const pay = (inv.payments || [])[0];
                        return `
                        <tr>
                          <td class="mono"><strong>${escapeHtml(inv.invoice_code)}</strong><div class="muted" style="font-size:11px;">${formatDateTime(inv.paid_at)}</div></td>
                          <td>${escapeHtml(inv.table_code)} (${escapeHtml(inv.table_name)})</td>
                          <td>${formatMoney(inv.subtotal)}<div class="muted" style="font-size:11px;">Giảm: ${formatMoney(inv.discount_amount)} ${inv.promo_code ? "(" + escapeHtml(inv.promo_code) + ")" : ""}</div></td>
                          <td><strong style="color:var(--success-text);">${formatMoney(inv.total_amount)}</strong></td>
                          <td>${pay ? `<span class="badge badge-info">${escapeHtml(pay.method)}</span><div class="mono muted" style="font-size:11px;">${escapeHtml(pay.transaction_ref || "Tiền mặt")}</div>` : "—"}</td>
                          <td><a class="btn btn-secondary btn-sm" target="_blank" href="${getInvoicePdfUrl(inv.id)}">Xuất PDF</a></td>
                        </tr>
                      `;
                      })
                      .join("")}
                  </tbody>
                </table>
              </div>`
        }
      </div>
    `;
    return;
  }

  body.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Hóa đơn chờ thu tiền (NV13)</div>
        <div class="kpi-value" style="color:var(--amber-700);">${pendingInvs.length}</div>
        <div class="kpi-foot">Tổng tiền chờ thu: ${formatMoney(pendingInvs.reduce((s, i) => s + i.total_amount, 0))}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Bàn đang phục vụ có thể chốt bill</div>
        <div class="kpi-value">${openOrders.length}</div>
        <div class="kpi-foot">Chuyển từ OPEN → PENDING</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Đã thu trong hệ thống</div>
        <div class="kpi-value" style="color:var(--success-text);">${formatMoney(paidInvs.reduce((s, i) => s + i.total_amount, 0))}</div>
        <div class="kpi-foot">${paidInvs.length} hóa đơn hoàn tất</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Mã khuyến mãi khả dụng</div>
        <div class="kpi-value">${promos.length}</div>
        <div class="kpi-foot">${promos.map((p) => p.code).join(", ") || "Không có"}</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Hóa đơn chờ thanh toán (NV14)</div>
            <div class="card-sub">Kiểm món, áp mã giảm giá & xác nhận thu Tiền mặt / VietQR</div>
          </div>
        </div>
        ${
          pendingInvs.length === 0
            ? `<div class="empty-state">Hiện không có bàn nào chờ thanh toán.</div>`
            : `<div class="stack">
                ${pendingInvs
                  .map(
                    (inv) => `
                  <div class="order-card">
                    <div class="row-between">
                      <div>
                        <strong class="mono">${escapeHtml(inv.invoice_code)}</strong> — Bàn <strong>${escapeHtml(inv.table_code)}</strong>
                      </div>
                      ${invoiceStatusBadge(inv.status)}
                    </div>
                    <div class="muted" style="font-size:12px; margin:6px 0;">
                      ${(inv.items || []).map((it) => `${it.quantity}x ${escapeHtml(it.item_name)}`).join(", ")}
                    </div>
                    <div class="row-between" style="margin-top:8px;">
                      <div>
                        <span class="muted">Tạm tính ${formatMoney(inv.subtotal)} • Giảm ${formatMoney(inv.discount_amount)}</span>
                        <div style="font-size:17px; font-weight:800; color:var(--amber-700);">Phải thu: ${formatMoney(inv.total_amount)}</div>
                      </div>
                      <div class="row" style="gap:6px;">
                        <a class="btn btn-secondary btn-sm" target="_blank" href="${getInvoicePdfUrl(inv.id)}">Tạm tính PDF</a>
                        <button class="btn btn-primary btn-sm" data-open-pay="${inv.id}">Thu tiền / VietQR</button>
                      </div>
                    </div>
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
            <div class="card-title">Chốt tạm tính nhanh từ Bàn đang mở (NV13)</div>
            <div class="card-sub">Thu ngân cũng có thể chủ động chốt hóa đơn khi khách ra quầy báo tính tiền</div>
          </div>
        </div>
        ${
          openOrders.length === 0
            ? `<div class="empty-state">Không có đơn OPEN nào.</div>`
            : `<div class="stack">
                ${openOrders
                  .map(
                    (o) => `
                  <div class="order-card row-between">
                    <div>
                      <strong>Bàn ${escapeHtml(o.table_code)}</strong> <span class="muted">(${escapeHtml(o.zone_name)})</span>
                      <div class="muted" style="font-size:12px;">${(o.items || []).length} dòng món • Tạm tính ${formatMoney(o.subtotal)}</div>
                    </div>
                    <button class="btn btn-dark btn-sm" data-cashier-bill="${o.id}">Chốt bill NV13</button>
                  </div>
                `
                  )
                  .join("")}
              </div>`
        }
      </div>
    </div>
  `;

  body.querySelectorAll("[data-cashier-bill]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/orders/${btn.dataset.cashierBill}/request-bill`, { method: "POST", body: {} });
        showToast("Đã chốt hóa đơn sang trạng thái Chờ thu tiền.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-open-pay]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const inv = invoices.find((x) => x.id === Number(btn.dataset.openPay));
      if (inv) openPaymentModal(inv, promos, ctx.refresh);
    });
  });
}

function openPaymentModal(inv, promos, onDone) {
  let currentInv = inv;
  let method = "VIETQR";

  openModal(`Thanh toán hóa đơn ${inv.invoice_code} — Bàn ${inv.table_code} (NV14)`, `<div id="pay-modal-inner"></div>`, (close) => {
    const inner = document.getElementById("pay-modal-inner");

    function draw() {
      const bank = currentInv.bank_info || {};
      const qrSvg = renderQrSvg(currentInv.qr_payload || currentInv.invoice_code, 136);
      inner.innerHTML = `
        <div class="table-wrap" style="max-height:170px; overflow-y:auto; margin-bottom:12px;">
          <table class="data-table">
            <thead><tr><th>Món</th><th>SL</th><th>Đơn giá</th><th>Thành tiền</th></tr></thead>
            <tbody>
              ${(currentInv.items || [])
                .map(
                  (it) =>
                    `<tr><td>${escapeHtml(it.item_name)}</td><td>${it.quantity}</td><td>${formatMoney(it.unit_price)}</td><td>${formatMoney(it.line_total)}</td></tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>

        <div class="row-between" style="margin-bottom:10px; gap:8px;">
          <select class="select" id="promo-select" style="flex:1;">
            <option value="">-- Chọn mã khuyến mãi / nhập bên cạnh --</option>
            ${promos.map((p) => `<option value="${escapeHtml(p.code)}" ${currentInv.promo_code === p.code ? "selected" : ""}>${escapeHtml(p.code)} — ${escapeHtml(p.title)}</option>`).join("")}
          </select>
          <input class="input" id="promo-custom-input" style="max-width:130px;" placeholder="Mã code..." value="${escapeHtml(currentInv.promo_code)}" />
          <button class="btn btn-secondary btn-sm" id="apply-promo-btn" type="button">Áp mã</button>
        </div>

        <div class="order-card" style="background:var(--zinc-50); margin-bottom:12px;">
          <div class="row-between"><span>Tạm tính:</span><strong>${formatMoney(currentInv.subtotal)}</strong></div>
          <div class="row-between"><span>Giảm giá & Bồi hoàn:</span><strong style="color:var(--success-text);">- ${formatMoney(currentInv.discount_amount)}</strong></div>
          <div class="row-between" style="font-size:17px; margin-top:4px;"><strong>Tổng thanh toán:</strong><strong style="color:var(--amber-700);">${formatMoney(currentInv.total_amount)}</strong></div>
        </div>

        <div class="subtabs" style="margin-bottom:12px; padding-bottom:8px;">
          <button class="subtab-btn ${method === "VIETQR" ? "active" : ""}" type="button" data-pay-method="VIETQR">Chuyển khoản VietQR</button>
          <button class="subtab-btn ${method === "CASH" ? "active" : ""}" type="button" data-pay-method="CASH">Tiền mặt tại quầy</button>
          <button class="subtab-btn ${method === "CARD" ? "active" : ""}" type="button" data-pay-method="CARD">Thẻ POS (mô phỏng)</button>
        </div>

        <form id="confirm-pay-form">
          ${
            method === "VIETQR"
              ? `
              <div class="vietqr-box" style="margin-bottom:12px;">
                <div class="qr-frame">${qrSvg}</div>
                <div style="flex:1; min-width:190px;">
                  <div style="font-weight:700;">Xem trước VietQR mô phỏng</div>
                  <div style="font-size:12px; margin-top:4px;">Ngân hàng: <strong>${escapeHtml(bank.bank_name || "Vietcombank")}</strong></div>
                  <div style="font-size:12px;">STK: <strong class="mono">${escapeHtml(bank.bank_account || "0011004567899")}</strong></div>
                  <div style="font-size:12px;">Chủ TK: <strong>${escapeHtml(bank.bank_holder || "")}</strong></div>
                  <div style="font-size:12px;">Nội dung CK: <strong class="mono">${escapeHtml(currentInv.invoice_code)}</strong></div>
                </div>
              </div>
              <div class="form-field">
                <label>Mã tham chiếu ghi nhận (tùy chọn)</label>
                <input class="input" name="transaction_ref" placeholder="VCB-FT2600..." />
              </div>
            `
              : method === "CASH"
              ? `
              <div class="form-grid">
                <div class="form-field">
                  <label>Khách đưa tiền mặt (VNĐ)</label>
                  <input class="input" type="number" id="cash-given-inp" name="cash_given" min="${Math.ceil(currentInv.total_amount)}" step="1" value="${Math.ceil(currentInv.total_amount / 50000) * 50000 || Math.ceil(currentInv.total_amount)}" required />
                </div>
                <div class="form-field">
                  <label>Tiền thừa trả khách</label>
                  <div class="input" id="cash-change-preview" style="background:var(--success-bg); font-weight:700; color:var(--success-text);">0đ</div>
                </div>
              </div>
            `
              : `
              <div class="form-field">
                <label>Mã chuẩn chi POS quẹt thẻ</label>
                <input class="input" name="transaction_ref" placeholder="POS-AUTH-..." />
              </div>
            `
          }
          <div class="row-between" style="margin-top:10px;">
            <a class="btn btn-secondary" target="_blank" href="${getInvoicePdfUrl(currentInv.id)}">Xem PDF trước</a>
            <button class="btn btn-success" type="submit">Xác nhận ĐÃ THU TIỀN (NV14)</button>
          </div>
        </form>
      `;

      inner.querySelectorAll("[data-pay-method]").forEach((b) => {
        b.addEventListener("click", () => {
          method = b.dataset.payMethod;
          draw();
        });
      });

      document.getElementById("promo-select")?.addEventListener("change", (e) => {
        const inp = document.getElementById("promo-custom-input");
        if (inp && e.target.value) inp.value = e.target.value;
      });

      document.getElementById("apply-promo-btn")?.addEventListener("click", async () => {
        const code = document.getElementById("promo-custom-input")?.value.trim();
        if (!code) return;
        try {
          currentInv = await apiFetch(`/api/invoices/${currentInv.id}/apply-promo`, {
            method: "POST",
            body: { promo_code: code },
          });
          showToast(`Đã áp mã '${code}' thành công.`, "success");
          draw();
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      const cashInp = document.getElementById("cash-given-inp");
      const changeBox = document.getElementById("cash-change-preview");
      const syncChange = () => {
        if (!cashInp || !changeBox) return;
        const diff = Number(cashInp.value || 0) - currentInv.total_amount;
        changeBox.textContent = diff >= 0 ? formatMoney(diff) : "Chưa đủ tiền!";
      };
      if (cashInp) {
        syncChange();
        cashInp.addEventListener("input", syncChange);
      }

      document.getElementById("confirm-pay-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          await apiFetch(`/api/invoices/${currentInv.id}/pay`, {
            method: "POST",
            body: {
              method,
              expected_total: currentInv.total_amount,
              cash_given: Number(fd.get("cash_given") || currentInv.total_amount),
              transaction_ref: fd.get("transaction_ref") || "",
            },
          });
          showToast(`Đã thu ${formatMoney(currentInv.total_amount)} (${method}) cho bàn ${currentInv.table_code}!`, "success");
          close();
          onDone();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }

    draw();
  });
}
