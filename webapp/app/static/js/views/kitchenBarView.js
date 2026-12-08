/** Kitchen & Bar Dual-Lane KDS View (NV05 Preparation Flow & NV06 Out-of-Stock Alert). */

import { apiFetch, showToast } from "../api.js";
import { getSubTab, setSubTab } from "../state.js";
import { escapeHtml, formatMoney, itemStatusBadge } from "../utils.js";

export async function renderKitchenBarView(container, ctx) {
  const tab = getSubTab("kitchen", "kds");
  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab-btn ${tab === "kds" ? "active" : ""}" data-tab="kds">Bảng KDS 2 Trạm (NV05 / NV06)</button>
      <button class="subtab-btn ${tab === "availability" ? "active" : ""}" data-tab="availability">Bật / Tắt Hết Món Nhanh (NV06)</button>
    </div>
    <div id="kds-tab-body"></div>
  `;
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setSubTab("kitchen", btn.dataset.tab);
      renderKitchenBarView(container, ctx);
    });
  });

  const body = document.getElementById("kds-tab-body");
  if (tab === "kds") {
    await renderKdsBoard(body, ctx);
  } else {
    await renderAvailabilityBoard(body, ctx);
  }
}

async function renderKdsBoard(body, ctx) {
  const res = await apiFetch("/api/kds/items");
  const items = res.items || [];
  const barItems = items.filter((i) => i.station === "BAR");
  const kitchenItems = items.filter((i) => i.station === "KITCHEN");

  const renderLane = (title, subtitle, laneItems) => `
    <div class="kds-lane">
      <div class="card-header">
        <div>
          <div class="card-title">${escapeHtml(title)} (${laneItems.length})</div>
          <div class="card-sub">${escapeHtml(subtitle)}</div>
        </div>
      </div>
      ${
        laneItems.length === 0
          ? `<div class="empty-state">Hiện không có món nào chờ chế biến ở trạm này.</div>`
          : `<div class="stack">
              ${laneItems
                .map(
                  (it) => `
                <div class="kds-ticket status-${it.status}">
                  <div class="row-between">
                    <div>
                      <strong style="font-size:15px;">Bàn ${escapeHtml(it.table_code)}</strong>
                      <span class="muted" style="font-size:12px;"> • ${escapeHtml(it.zone_name)} • Lượt ${it.round_no}</span>
                    </div>
                    <div class="row" style="gap:6px;">
                      <span class="badge ${it.wait_minutes >= 12 ? "badge-danger" : "badge-neutral"}">Chờ ${it.wait_minutes} phút</span>
                      ${itemStatusBadge(it.status)}
                    </div>
                  </div>
                  <div style="font-size:15px; font-weight:700;">
                    ${it.quantity}x ${escapeHtml(it.item_name)}
                  </div>
                  ${it.note ? `<div class="muted" style="font-size:12px;">Ghi chú: ${escapeHtml(it.note)}</div>` : ""}
                  <div class="row" style="gap:8px; margin-top:4px;">
                    ${
                      it.status === "ORDERED"
                        ? `<button class="btn btn-dark btn-sm" data-kds-prep="${it.id}">Nhận làm (NV05)</button>`
                        : ""
                    }
                    ${
                      it.status === "ORDERED" || it.status === "PREPARING"
                        ? `<button class="btn btn-success btn-sm" data-kds-ready="${it.id}">Báo xong / Sẵn sàng</button>
                           <button class="btn btn-danger btn-sm" data-kds-oos="${it.id}" data-name="${escapeHtml(it.item_name)}">Báo hết (NV06)</button>`
                        : `<span class="badge badge-success">Đang chờ Phục vụ bưng bàn (NV07)</span>`
                    }
                  </div>
                </div>
              `
                )
                .join("")}
            </div>`
      }
    </div>
  `;

  body.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Quầy Bia Hơi & Đồ Uống (BAR)</div>
        <div class="kpi-value">${barItems.length}</div>
        <div class="kpi-foot">Món đang chờ / rót</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Bếp Nhậu & Nướng (KITCHEN)</div>
        <div class="kpi-value">${kitchenItems.length}</div>
        <div class="kpi-foot">Món đang chế biến</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Đang nấu / rót (PREPARING)</div>
        <div class="kpi-value">${items.filter((i) => i.status === "PREPARING").length}</div>
        <div class="kpi-foot">Trong lò / vòi</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Sẵn sàng trả bàn (READY)</div>
        <div class="kpi-value" style="color:var(--success-text);">${items.filter((i) => i.status === "READY").length}</div>
        <div class="kpi-foot">Đã đẩy thông báo Phục vụ</div>
      </div>
    </div>

    <div class="kds-grid">
      ${renderLane("Quầy Bia Hơi & Đồ Uống (BAR)", "Rót bia cốc, bia ca 2L, đá lạnh & đồ uống nhanh", barItems)}
      ${renderLane("Bếp Nhậu (KITCHEN)", "Lạc luộc, nem, bò xào, nướng, lẩu & đồ ăn nóng", kitchenItems)}
    </div>
  `;

  body.querySelectorAll("[data-kds-prep]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/order-items/${btn.dataset.kdsPrep}/prepare`, { method: "POST" });
        showToast("Đã nhận chế biến món.", "info");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-kds-ready]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/order-items/${btn.dataset.kdsReady}/ready`, { method: "POST" });
        showToast("Món đã Sẵn sàng — đã báo Phục vụ ra bưng!", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-kds-oos]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const reason = window.prompt(`Lý do báo hết món '${btn.dataset.name}' (NV06):`, "Hết nguyên liệu trong ca tối");
      if (reason === null) return;
      try {
        await apiFetch(`/api/order-items/${btn.dataset.kdsOos}/out-of-stock`, {
          method: "POST",
          body: { reason: reason.trim() || "Hết nguyên liệu", disable_menu_item: true },
        });
        showToast(`Đã báo hết '${btn.dataset.name}' & khóa tạm trên thực đơn.`, "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

async function renderAvailabilityBoard(body, ctx) {
  const menuRes = await apiFetch("/api/menu");
  const items = menuRes.items || [];

  body.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Bật / Tắt trạng thái Còn/Hết món tại Bếp & Quầy (NV06)</div>
          <div class="card-sub">Nhân viên Bếp/Quầy được khóa nhanh món hết nguyên liệu (không được sửa giá)</div>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Món</th><th>Trạm</th><th>Giá</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
          <tbody>
            ${items
              .map(
                (m) => `
              <tr>
                <td><strong>${escapeHtml(m.name)}</strong></td>
                <td><span class="badge badge-neutral">${m.station === "BAR" ? "Quầy bia" : "Bếp"}</span></td>
                <td>${formatMoney(m.price)}</td>
                <td>${m.is_available ? `<span class="badge badge-success">Còn bán</span>` : `<span class="badge badge-danger">Tạm hết</span>`}</td>
                <td>
                  <button class="btn ${m.is_available ? "btn-danger" : "btn-success"} btn-sm" data-kds-toggle-menu="${m.id}" data-avail="${m.is_available ? "1" : "0"}">
                    ${m.is_available ? "Đánh dấu Tạm hết" : "Mở bán lại"}
                  </button>
                </td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  body.querySelectorAll("[data-kds-toggle-menu]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/menu/items/${btn.dataset.kdsToggleMenu}`, {
          method: "PATCH",
          body: { is_available: btn.dataset.avail !== "1" },
        });
        showToast("Đã cập nhật trạng thái Còn/Hết trên toàn hệ thống.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}
