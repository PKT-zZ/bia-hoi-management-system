/** Waiter View: Priority Multi-Table Monitor (NV12), Zone Map (NV02/15/16), POS Ordering (NV03-11, NV13) & Shifts (NV01/17). */

import { apiFetch, showToast } from "../api.js";
import {
  bindOrderItemActions,
  openIssueReportModal,
  renderHandoverSection,
  renderMenuOrderBuilder,
  renderOrderItemsList,
} from "../components/posShared.js";
import { getSubTab, setSubTab, state } from "../state.js";
import {
  escapeHtml,
  formatDateTime,
  formatMoney,
  openModal,
  orderStatusBadge,
  tableStatusBadge,
} from "../utils.js";

export async function renderWaiterView(container, ctx) {
  const tab = getSubTab("waiter", "monitor");
  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab-btn ${tab === "monitor" ? "active" : ""}" data-tab="monitor">Sơ đồ Bàn & Ưu tiên (NV12)</button>
      <button class="subtab-btn ${tab === "pos" ? "active" : ""}" data-tab="pos">Gọi món & Phục vụ bàn (POS)</button>
      <button class="subtab-btn ${tab === "reservations" ? "active" : ""}" data-tab="reservations">Đặt bàn trước</button>
      <button class="subtab-btn ${tab === "handover" ? "active" : ""}" data-tab="handover">Nhận ca / Bàn giao (NV01/NV17)</button>
    </div>
    <div id="waiter-tab-body"></div>
  `;
  container.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setSubTab("waiter", btn.dataset.tab);
      renderWaiterView(container, ctx);
    });
  });

  const body = document.getElementById("waiter-tab-body");
  if (tab === "handover") {
    await renderWaiterShiftTab(body, ctx);
    return;
  }

  const [zonesRes, tablesRes, ordersRes, callsRes, menuRes, resRes] = await Promise.all([
    apiFetch("/api/zones"),
    apiFetch("/api/tables"),
    apiFetch("/api/orders?status=ACTIVE"),
    apiFetch("/api/table-calls"),
    apiFetch("/api/menu"),
    apiFetch("/api/reservations"),
  ]);

  const zones = zonesRes.zones || [];
  const tables = tablesRes.tables || [];
  const orders = ordersRes.orders || [];
  const calls = callsRes.calls || [];
  const menuData = menuRes;
  const reservations = resRes.reservations || [];
  state.menuCache = menuData;

  if (tab === "monitor") {
    renderWaiterMonitor(body, { zones, tables, orders, calls, reservations, ctx });
  } else if (tab === "pos") {
    renderWaiterPos(body, { orders, menuData, ctx });
  } else {
    renderWaiterReservations(body, { tables, reservations, ctx });
  }
}

function renderWaiterMonitor(body, { zones, tables, orders, calls, reservations, ctx }) {
  const readyQueue = [];
  orders.forEach((o) => {
    (o.items || []).forEach((it) => {
      if (it.status === "READY") readyQueue.push({ ...it, table_code: o.table_code, order_id: o.id });
    });
  });

  let activeZone = "ALL";

  function draw() {
    const shownTables =
      activeZone === "ALL" ? tables : tables.filter((t) => String(t.zone_id) === String(activeZone));

    body.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Món SẴN SÀNG bưng (NV07)</div>
          <div class="kpi-value" style="color:var(--success-text);">${readyQueue.length}</div>
          <div class="kpi-foot">Ưu tiên số 1 từ Quầy bia & Bếp</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Yêu cầu chăm sóc bàn (NV08)</div>
          <div class="kpi-value" style="color:var(--warning-text);">${calls.length}</div>
          <div class="kpi-foot">Xin đá, thêm cốc, dọn bàn</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Bàn đang phục vụ / Thu tiền</div>
          <div class="kpi-value">${tables.filter((t) => ["OCCUPIED", "PAYING"].includes(t.status)).length} / ${tables.length}</div>
          <div class="kpi-foot">Chờ dọn (NV16): ${tables.filter((t) => t.status === "CLEANING").length} bàn</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Đơn có món tạm hết (NV06)</div>
          <div class="kpi-value" style="color:var(--danger-text);">${orders.filter((o) => o.unavailable_count > 0).length}</div>
          <div class="kpi-foot">Cần báo khách đổi món</div>
        </div>
      </div>

      ${
        readyQueue.length > 0 || calls.length > 0
          ? `<div class="grid-2" style="margin-bottom:18px;">
              <div class="card">
                <div class="card-header">
                  <div>
                    <div class="card-title">Hàng chờ Trả món lên bàn (NV07)</div>
                    <div class="card-sub">Bấm xác nhận ngay khi bưng món tới bàn</div>
                  </div>
                </div>
                ${
                  readyQueue.length === 0
                    ? `<div class="empty-state">Chưa có món READY.</div>`
                    : `<div class="stack">
                        ${readyQueue
                          .map(
                            (it) => `
                          <div class="order-card row-between" style="padding:10px 12px;">
                            <div>
                              <strong>Bàn ${escapeHtml(it.table_code)}</strong>: ${it.quantity}x <strong>${escapeHtml(it.item_name)}</strong>
                              <div class="muted" style="font-size:11px;">${it.station === "BAR" ? "Quầy bia" : "Bếp"} • Lượt ${it.round_no}</div>
                            </div>
                            <button class="btn btn-success btn-sm" data-quick-serve="${it.id}">Đã bưng bàn</button>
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
                    <div class="card-title">Yêu cầu chăm sóc bàn đang mở (NV08)</div>
                    <div class="card-sub">Khách bấm trên điện thoại hoặc phục vụ tạo</div>
                  </div>
                </div>
                ${
                  calls.length === 0
                    ? `<div class="empty-state">Không có yêu cầu hỗ trợ nào.</div>`
                    : `<div class="stack">
                        ${calls
                          .map(
                            (c) => `
                          <div class="order-card row-between" style="padding:10px 12px;">
                            <div>
                              <strong>Bàn ${escapeHtml(c.table_code)} — ${escapeHtml(c.call_type)}</strong>
                              <div class="muted" style="font-size:12px;">${escapeHtml(c.note || "Hỗ trợ ngay")} • ${escapeHtml(c.requested_by)}</div>
                            </div>
                            <button class="btn btn-dark btn-sm" data-resolve-call="${c.id}">Hoàn tất</button>
                          </div>
                        `
                          )
                          .join("")}
                      </div>`
                }
              </div>
            </div>`
          : ""
      }

      <div class="grid-2" style="grid-template-columns: 1.55fr 1fr;">
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Sơ đồ Bàn theo Khu vực (NV02 / NV15 / NV16)</div>
              <div class="card-sub">Chọn bàn trống để nhận khách hoặc bàn đang mở để gọi món</div>
            </div>
          </div>
          <div class="subtabs" style="margin-bottom:12px;">
            <button class="subtab-btn ${activeZone === "ALL" ? "active" : ""}" data-zone-filter="ALL">Tất cả (${tables.length})</button>
            ${zones
              .map(
                (z) =>
                  `<button class="subtab-btn ${String(activeZone) === String(z.id) ? "active" : ""}" data-zone-filter="${z.id}">${escapeHtml(z.name)}</button>`
              )
              .join("")}
          </div>
          <div class="table-map-grid">
            ${shownTables
              .map((t) => {
                const resMatch = reservations.find((r) => r.table_id === t.id && r.status === "CONFIRMED");
                return `
                  <div class="table-tile status-${t.status}">
                    <div class="row-between">
                      <strong>${escapeHtml(t.code)}</strong>
                      ${tableStatusBadge(t.status)}
                    </div>
                    <div style="font-weight:600; font-size:13px;">${escapeHtml(t.name)}</div>
                    <div class="muted" style="font-size:11px;">
                      ${escapeHtml(t.zone_name)} • ${t.capacity} ghế ${t.assigned_waiter_name ? "• " + escapeHtml(t.assigned_waiter_name) : ""}
                    </div>
                    ${t.guest_count > 0 ? `<div style="font-size:12px;">Đang ngồi: <strong>${t.guest_count} khách</strong></div>` : ""}
                    ${resMatch ? `<div style="font-size:11px; color:var(--info-text);">Đặt trước: ${escapeHtml(resMatch.customer_name)}</div>` : ""}
                    <div class="row" style="gap:6px; margin-top:4px;">
                      ${
                        t.status === "AVAILABLE" || t.status === "RESERVED"
                          ? `<button class="btn btn-primary btn-sm" data-seat-table="${t.id}" data-res-id="${resMatch ? resMatch.id : ""}">Nhận khách (NV02)</button>`
                          : ""
                      }
                      ${
                        t.active_order_id
                          ? `<button class="btn btn-dark btn-sm" data-open-pos="${t.active_order_id}">Gọi món / Đơn</button>`
                          : ""
                      }
                      ${
                        t.active_order_status === "PAID" || (t.status === "OCCUPIED" && t.active_order_id)
                          ? `<button class="btn btn-secondary btn-sm" data-finish-table="${t.id}" title="Kết thúc phục vụ khi bàn đã thanh toán xong hoặc chưa phát sinh món">Đóng bàn (NV15)</button>`
                          : ""
                      }
                      ${
                        t.status === "CLEANING"
                          ? `<button class="btn btn-success btn-sm" data-clean-table="${t.id}">Đã dọn sạch (NV16)</button>`
                          : ""
                      }
                    </div>
                  </div>
                `;
              })
              .join("")}
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Xếp hạng Ưu tiên Đa bàn (NV12)</div>
              <div class="card-sub">Tự động chấm điểm theo món sẵn sàng, món hết, bàn gọi hỗ trợ & thời gian chờ</div>
            </div>
          </div>
          ${
            orders.length === 0
              ? `<div class="empty-state">Chưa có bàn nào đang mở.</div>`
              : `<div class="stack">
                  ${orders
                    .map(
                      (o) => `
                    <div class="order-card ${o.priority_score >= 100 ? "priority-high" : ""}">
                      <div class="row-between">
                        <strong>Bàn ${escapeHtml(o.table_code)}</strong>
                        <span class="badge ${o.priority_score >= 100 ? "badge-danger" : "badge-neutral"}">Điểm ưu tiên: ${o.priority_score}</span>
                      </div>
                      <div class="row" style="gap:4px; margin-top:6px;">
                        ${orderStatusBadge(o.status)}
                        ${o.ready_count > 0 ? `<span class="badge badge-success">${o.ready_count} món SẴN SÀNG</span>` : ""}
                        ${o.unavailable_count > 0 ? `<span class="badge badge-danger">${o.unavailable_count} món HẾT</span>` : ""}
                        ${o.open_calls.length > 0 ? `<span class="badge badge-warning">${o.open_calls.length} gọi hỗ trợ</span>` : ""}
                        ${o.waiting_minutes > 0 ? `<span class="badge badge-neutral">Chờ ${o.waiting_minutes}p</span>` : ""}
                      </div>
                      <div class="row-between" style="margin-top:8px;">
                        <strong>${formatMoney(o.subtotal)}</strong>
                        <button class="btn btn-primary btn-sm" data-open-pos="${o.id}">Xử lý bàn</button>
                      </div>
                    </div>
                  `
                    )
                    .join("")}
                </div>`
          }
        </div>
      </div>
    `;

    body.querySelectorAll("[data-zone-filter]").forEach((b) => {
      b.addEventListener("click", () => {
        activeZone = b.dataset.zoneFilter;
        draw();
      });
    });

    body.querySelectorAll("[data-quick-serve]").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/order-items/${b.dataset.quickServe}/serve`, { method: "POST" });
          showToast("Đã xác nhận bưng món lên bàn (NV07).", "success");
          ctx.refresh();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    body.querySelectorAll("[data-resolve-call]").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/table-calls/${b.dataset.resolveCall}/resolve`, { method: "POST" });
          showToast("Đã hoàn tất hỗ trợ bàn (NV08).", "success");
          ctx.refresh();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    body.querySelectorAll("[data-seat-table]").forEach((b) => {
      b.addEventListener("click", () => {
        const tbl = tables.find((x) => x.id === Number(b.dataset.seatTable));
        const resId = b.dataset.resId ? Number(b.dataset.resId) : null;
        openSeatModal(tbl, resId, (orderId) => {
          state.selectedOrderId = orderId;
          setSubTab("waiter", "pos");
          ctx.refresh();
        });
      });
    });

    body.querySelectorAll("[data-open-pos]").forEach((b) => {
      b.addEventListener("click", () => {
        state.selectedOrderId = Number(b.dataset.openPos);
        setSubTab("waiter", "pos");
        ctx.refresh();
      });
    });

    body.querySelectorAll("[data-finish-table]").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/tables/${b.dataset.finishTable}/finish-service`, { method: "POST" });
          showToast("Đã đóng bàn và chuyển sang Chờ dọn (NV15).", "success");
          ctx.refresh();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    body.querySelectorAll("[data-clean-table]").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/tables/${b.dataset.cleanTable}/mark-clean`, { method: "POST" });
          showToast("Bàn đã dọn sạch và sẵn sàng đón khách mới (NV16).", "success");
          ctx.refresh();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  draw();
}

function openSeatModal(tbl, reservationId, onSeated) {
  openModal(
    `Mở bàn & Xếp chỗ (NV02): ${tbl.code} — ${tbl.name}`,
    `
      <form id="seat-table-form">
        <div class="form-grid">
          <div class="form-field">
            <label>Số lượng khách</label>
            <input class="input" type="number" name="guest_count" min="1" max="30" value="${Math.min(4, tbl.capacity)}" required />
          </div>
          <div class="form-field">
            <label>Sức chứa tiêu chuẩn</label>
            <input class="input" value="${tbl.capacity} ghế (${escapeHtml(tbl.zone_name)})" disabled />
          </div>
        </div>
        <div class="form-field">
          <label>Ghi chú nhận bàn</label>
          <input class="input" name="notes" placeholder="VD: Khách quen, ngồi gần quạt mát..." />
        </div>
        <button class="btn btn-primary" type="submit">Xác nhận nhận khách & Mở Order</button>
      </form>
    `,
    (close) => {
      document.getElementById("seat-table-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          const res = await apiFetch(`/api/tables/${tbl.id}/seat`, {
            method: "POST",
            body: {
              guest_count: Number(fd.get("guest_count")),
              reservation_id: reservationId || null,
              notes: fd.get("notes") || "",
            },
          });
          showToast(`Đã mở bàn ${tbl.code} -> Đơn #${res.order_id}`, "success");
          close();
          onSeated(res.order_id);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }
  );
}

function renderWaiterPos(body, { orders, menuData, ctx }) {
  if (orders.length === 0) {
    body.innerHTML = `<div class="card"><div class="empty-state">Hiện chưa có bàn nào đang mở. Hãy sang tab "Sơ đồ Bàn" để nhận khách (NV02).</div></div>`;
    return;
  }

  let selectedOrder = orders.find((o) => o.id === state.selectedOrderId) || orders[0];
  state.selectedOrderId = selectedOrder.id;
  const canOverrideCancel = ["OWNER", "MANAGER"].includes(state.user.role);

  body.innerHTML = `
    <div class="card" style="margin-bottom:18px;">
      <div class="row-between" style="margin-bottom:12px;">
        <div class="row" style="gap:10px;">
          <strong>Đang thao tác bàn:</strong>
          <select class="select" id="waiter-order-select" style="width:auto; min-width:250px;">
            ${orders
              .map(
                (o) =>
                  `<option value="${o.id}" ${o.id === selectedOrder.id ? "selected" : ""}>Bàn ${escapeHtml(o.table_code)} (${escapeHtml(o.zone_name)}) — ${formatMoney(o.subtotal)}</option>`
              )
              .join("")}
          </select>
          ${orderStatusBadge(selectedOrder.status)}
        </div>
        <div class="row" style="gap:8px;">
          <button class="btn btn-secondary btn-sm" id="waiter-call-btn">+ Chăm sóc bàn (NV08)</button>
          <button class="btn btn-danger btn-sm" id="waiter-issue-btn">Báo sự cố (NV11)</button>
          ${
            selectedOrder.status !== "PAID"
              ? `<button class="btn btn-dark btn-sm" id="waiter-bill-btn">Chốt hóa đơn (NV13)</button>`
              : `<span class="badge badge-success">Đã thanh toán — Có thể đóng bàn ở Sơ đồ</span>`
          }
        </div>
      </div>

      ${
        selectedOrder.unavailable_count > 0
          ? `<div class="alert-banner danger" style="margin-bottom:12px;"><div><strong>Cảnh báo NV06:</strong> Có ${selectedOrder.unavailable_count} món Bếp/Quầy vừa báo hết! Hãy bấm "Đổi món (NV06)" ngay bên dưới.</div></div>`
          : ""
      }

      <div id="waiter-items-slot">
        ${renderOrderItemsList(selectedOrder.items || [], {
          canServe: true,
          canEditQty: true,
          canCancel: true,
          canManagerOverride: canOverrideCancel,
        })}
      </div>
    </div>

    <div id="waiter-menu-builder"></div>
  `;

  document.getElementById("waiter-order-select")?.addEventListener("change", (e) => {
    state.selectedOrderId = Number(e.target.value);
    ctx.refresh();
  });

  bindOrderItemActions(document.getElementById("waiter-items-slot"), selectedOrder, menuData.items || [], ctx.refresh);

  document.getElementById("waiter-call-btn")?.addEventListener("click", () => {
    openModal(
      `Ghi nhận yêu cầu hỗ trợ bàn ${selectedOrder.table_code} (NV08)`,
      `
        <form id="waiter-call-form">
          <div class="form-field">
            <label>Loại yêu cầu</label>
            <select class="select" name="call_type">
              <option value="Thêm đá">Thêm đá lạnh</option>
              <option value="Thêm cốc">Thêm cốc uống bia</option>
              <option value="Khăn giấy / Đũa thìa">Khăn giấy / Đũa thìa</option>
              <option value="Thu dọn mặt bàn">Thu dọn vỏ chai / mặt bàn</option>
            </select>
          </div>
          <div class="form-field"><label>Ghi chú thêm</label><input class="input" name="note" placeholder="VD: Thêm 1 xô đá lớn" /></div>
          <button class="btn btn-primary" type="submit">Lưu yêu cầu bàn</button>
        </form>
      `,
      (close) => {
        document.getElementById("waiter-call-form")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await apiFetch(`/api/tables/${selectedOrder.table_id}/calls`, {
              method: "POST",
              body: { call_type: fd.get("call_type"), note: fd.get("note") || "" },
            });
            showToast("Đã ghi nhận yêu cầu chăm sóc bàn.", "success");
            close();
            ctx.refresh();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      }
    );
  });

  document.getElementById("waiter-issue-btn")?.addEventListener("click", () => {
    openIssueReportModal(selectedOrder.id, selectedOrder.table_code, ctx.refresh);
  });

  document.getElementById("waiter-bill-btn")?.addEventListener("click", async () => {
    try {
      await apiFetch(`/api/orders/${selectedOrder.id}/request-bill`, { method: "POST", body: {} });
      showToast(`Đã gửi yêu cầu thanh toán bàn ${selectedOrder.table_code} sang Thu ngân (NV13)!`, "success");
      ctx.refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  renderMenuOrderBuilder(document.getElementById("waiter-menu-builder"), menuData, state.waiterCart, {
    orderId: selectedOrder.status === "PAID" ? null : selectedOrder.id,
    submitLabel: `Gửi gọi món (Lượt ${selectedOrder.current_round + 1}) xuống Bếp/Quầy`,
    onOrderSubmitted: ctx.refresh,
  });
}

function renderWaiterReservations(body, { tables, reservations, ctx }) {
  const availTables = tables.filter((t) => t.status === "AVAILABLE");
  body.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Danh sách Phiếu Đặt Bàn (${reservations.length})</div>
            <div class="card-sub">Check-in mở bàn ngay khi khách đặt trước đến quán</div>
          </div>
        </div>
        ${
          reservations.length === 0
            ? `<div class="empty-state">Chưa có phiếu đặt bàn nào.</div>`
            : `<div class="stack">
                ${reservations
                  .map(
                    (r) => `
                  <div class="order-card">
                    <div class="row-between">
                      <strong>Bàn ${escapeHtml(r.table_code)} — ${escapeHtml(r.customer_name)}</strong>
                      <span class="badge ${r.status === "CONFIRMED" ? "badge-info" : r.status === "CHECKED_IN" ? "badge-success" : "badge-neutral"}">${escapeHtml(r.status)}</span>
                    </div>
                    <div class="muted" style="font-size:12px; margin-top:4px;">
                      SĐT: ${escapeHtml(r.customer_phone)} • ${r.guest_count} khách • Giờ hẹn: ${formatDateTime(r.reserved_time)}
                    </div>
                    ${r.note ? `<div class="muted" style="font-size:12px;">Ghi chú: ${escapeHtml(r.note)}</div>` : ""}
                    ${
                      r.status === "CONFIRMED"
                        ? `<div class="row" style="gap:8px; margin-top:8px;">
                            <button class="btn btn-primary btn-sm" data-checkin-res="${r.id}" data-table-id="${r.table_id}" data-guests="${r.guest_count}">Khách đã đến (Mở bàn)</button>
                            <button class="btn btn-secondary btn-sm" data-cancel-res="${r.id}">Hủy đặt</button>
                          </div>`
                        : ""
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
            <div class="card-title">Ghi nhận khách đặt bàn qua điện thoại</div>
            <div class="card-sub">Giữ chỗ ngay cho bàn đang trống</div>
          </div>
        </div>
        ${
          availTables.length === 0
            ? `<div class="empty-state">Hiện tại tất cả bàn đều đang bận hoặc đã đặt.</div>`
            : `<form id="waiter-create-res-form">
                <div class="form-field">
                  <label>Chọn bàn trống</label>
                  <select class="select" name="table_id">
                    ${availTables.map((t) => `<option value="${t.id}">${escapeHtml(t.code)} — ${escapeHtml(t.name)} (${t.capacity} ghế)</option>`).join("")}
                  </select>
                </div>
                <div class="form-grid">
                  <div class="form-field"><label>Tên khách</label><input class="input" name="customer_name" required /></div>
                  <div class="form-field"><label>Số điện thoại</label><input class="input" name="customer_phone" required /></div>
                </div>
                <div class="form-grid">
                  <div class="form-field"><label>Số khách</label><input class="input" type="number" name="guest_count" value="6" min="1" max="30" required /></div>
                  <div class="form-field"><label>Giờ hẹn (YYYY-MM-DD HH:MM)</label><input class="input" name="reserved_time" value="${new Date().toISOString().slice(0, 10)} 19:00" required /></div>
                </div>
                <div class="form-field"><label>Ghi chú</label><input class="input" name="note" placeholder="Bàn mát, chuẩn bị trước lạc luộc..." /></div>
                <button class="btn btn-primary" type="submit">Xác nhận giữ bàn</button>
              </form>`
        }
      </div>
    </div>
  `;

  body.querySelectorAll("[data-checkin-res]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const res = await apiFetch(`/api/tables/${btn.dataset.tableId}/seat`, {
          method: "POST",
          body: {
            guest_count: Number(btn.dataset.guests || 4),
            reservation_id: Number(btn.dataset.checkinRes),
            notes: "Check-in từ phiếu đặt trước",
          },
        });
        state.selectedOrderId = res.order_id;
        setSubTab("waiter", "pos");
        showToast("Đã check-in bàn đặt trước thành công!", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  body.querySelectorAll("[data-cancel-res]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/reservations/${btn.dataset.cancelRes}/cancel`, { method: "POST" });
        showToast("Đã hủy phiếu đặt bàn và trả bàn về Trống.", "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  document.getElementById("waiter-create-res-form")?.addEventListener("submit", async (e) => {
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
      showToast("Đã giữ bàn cho khách thành công.", "success");
      ctx.refresh();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

async function renderWaiterShiftTab(body, ctx) {
  const [shiftsRes, preview] = await Promise.all([
    apiFetch("/api/shifts"),
    apiFetch("/api/shifts/handover-preview"),
  ]);
  const shifts = shiftsRes.shifts || [];

  body.innerHTML = `
    <div class="card" style="margin-bottom:18px;">
      <div class="card-header">
        <div>
          <div class="card-title">Lịch ca & Nhận ca đầu ngày (NV01)</div>
          <div class="card-sub">Bấm Nhận ca để bắt đầu phiên phục vụ & kiểm tra thiết bị POS</div>
        </div>
      </div>
      <div class="grid-3">
        ${shifts
          .map(
            (s) => `
          <div class="order-card">
            <div class="row-between">
              <strong>${escapeHtml(s.name)}</strong>
              <span class="badge ${s.status === "ACTIVE" ? "badge-success" : s.status === "CLOSED" ? "badge-neutral" : "badge-info"}">${escapeHtml(s.status)}</span>
            </div>
            <div class="muted" style="font-size:12px; margin:4px 0;">${escapeHtml(s.shift_date)} • ${escapeHtml(s.time_range)} • ${escapeHtml(s.assigned_zone)}</div>
            ${
              s.status === "SCHEDULED"
                ? `<button class="btn btn-primary btn-sm" data-checkin-shift="${s.id}">Nhận ca ngay (NV01)</button>`
                : s.status === "ACTIVE"
                ? `<span class="muted" style="font-size:12px;">Đang trực (${escapeHtml(s.staff_name || "Bạn")})</span>`
                : `<span class="muted" style="font-size:12px;">Đã chốt ca</span>`
            }
          </div>
        `
          )
          .join("")}
      </div>
    </div>
    <div id="waiter-handover-slot"></div>
  `;

  body.querySelectorAll("[data-checkin-shift]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const res = await apiFetch(`/api/shifts/${btn.dataset.checkinShift}/check-in`, { method: "POST" });
        showToast(res.message, "success");
        ctx.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  renderHandoverSection(document.getElementById("waiter-handover-slot"), preview, shiftsRes.handovers || [], ctx.refresh);
}
