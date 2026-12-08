/** Shared formatting, status badges, deterministic VietQR SVG & modal helpers. */

export function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function formatMoney(value) {
  const num = Math.round(Number(value) || 0);
  return num.toLocaleString("vi-VN") + "đ";
}

export function formatDateTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso.endsWith("Z") ? iso : iso + "Z");
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
  });
}

const TABLE_STATUS_MAP = {
  AVAILABLE: ["Trống", "badge-success"],
  RESERVED: ["Đã đặt trước", "badge-info"],
  OCCUPIED: ["Đang phục vụ", "badge-warning"],
  PAYING: ["Chờ thanh toán", "badge-purple"],
  CLEANING: ["Chờ dọn", "badge-neutral"],
};

export function tableStatusBadge(status) {
  const [label, cls] = TABLE_STATUS_MAP[status] || [status, "badge-neutral"];
  return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
}

const ITEM_STATUS_MAP = {
  ORDERED: ["Đã đặt", "badge-warning"],
  PREPARING: ["Đang làm", "badge-info"],
  READY: ["Sẵn sàng", "badge-success"],
  SERVED: ["Đã lên bàn", "badge-neutral"],
  UNAVAILABLE: ["Tạm hết", "badge-danger"],
  CANCELLED: ["Đã hủy", "badge-danger"],
};

export function itemStatusBadge(status) {
  const [label, cls] = ITEM_STATUS_MAP[status] || [status, "badge-neutral"];
  return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
}

const ORDER_STATUS_MAP = {
  OPEN: ["Đang phục vụ", "badge-warning"],
  BILL_REQUESTED: ["Chờ thu tiền", "badge-purple"],
  PAID: ["Đã thanh toán", "badge-success"],
  CLOSED: ["Đã đóng bàn", "badge-neutral"],
};

export function orderStatusBadge(status) {
  const [label, cls] = ORDER_STATUS_MAP[status] || [status, "badge-neutral"];
  return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
}

const INVOICE_STATUS_MAP = {
  PENDING: ["Chờ thanh toán", "badge-warning"],
  STALE: ["Cần lập lại", "badge-danger"],
  PAID: ["Đã thanh toán", "badge-success"],
};

export function invoiceStatusBadge(status) {
  const [label, cls] = INVOICE_STATUS_MAP[status] || [status, "badge-neutral"];
  return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
}

const ROLE_COLOR_MAP = {
  OWNER: "badge-danger",
  MANAGER: "badge-purple",
  WAITER: "badge-warning",
  KITCHEN_BAR: "badge-info",
  CASHIER: "badge-success",
  CUSTOMER: "badge-neutral",
};

export function roleBadge(role, label) {
  const cls = ROLE_COLOR_MAP[role] || "badge-neutral";
  return `<span class="badge ${cls}">${escapeHtml(label || role)}</span>`;
}

/** Deterministic offline SVG QR pattern for VietQR preview & customer scan card. */
export function renderQrSvg(payload, size = 148) {
  const cells = 21;
  let hash = 2166136261;
  for (let i = 0; i < payload.length; i += 1) {
    hash ^= payload.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }

  const isFinder = (r, c) =>
    (r < 7 && c < 7) || (r < 7 && c >= cells - 7) || (r >= cells - 7 && c < 7);

  const finderOn = (r, c, r0, c0) => {
    const dr = r - r0;
    const dc = c - c0;
    if (dr === 0 || dr === 6 || dc === 0 || dc === 6) return true;
    if (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4) return true;
    return false;
  };

  let rects = "";
  const cell = size / cells;
  for (let r = 0; r < cells; r += 1) {
    for (let c = 0; c < cells; c += 1) {
      let on = false;
      if (r < 7 && c < 7) on = finderOn(r, c, 0, 0);
      else if (r < 7 && c >= cells - 7) on = finderOn(r, c, 0, cells - 7);
      else if (r >= cells - 7 && c < 7) on = finderOn(r, c, cells - 7, 0);
      else if (!isFinder(r, c)) {
        const seed = hash ^ (r * 73856093) ^ (c * 19349663);
        on = ((seed >>> 0) % 11) < 5;
      }
      if (on) {
        rects += `<rect x="${(c * cell).toFixed(2)}" y="${(r * cell).toFixed(2)}" width="${cell.toFixed(2)}" height="${cell.toFixed(2)}" fill="#18181b"/>`;
      }
    }
  }
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" xmlns="http://www.w3.org/2000/svg"><rect width="${size}" height="${size}" fill="#ffffff"/>${rects}</svg>`;
}

export function openModal(title, bodyHtml, onMount = null) {
  const root = document.getElementById("modal-root");
  if (!root) return;
  root.innerHTML = `
    <div class="modal-backdrop" id="modal-backdrop">
      <div class="modal-box" role="dialog" aria-modal="true">
        <div class="row-between" style="margin-bottom: 14px;">
          <h3 style="font-size: 16px; font-weight: 700;">${escapeHtml(title)}</h3>
          <button class="btn btn-secondary btn-sm" id="modal-close-btn">Đóng</button>
        </div>
        <div id="modal-body">${bodyHtml}</div>
      </div>
    </div>
  `;
  const close = () => closeModal();
  document.getElementById("modal-close-btn")?.addEventListener("click", close);
  document.getElementById("modal-backdrop")?.addEventListener("click", (e) => {
    if (e.target.id === "modal-backdrop") close();
  });
  if (onMount) onMount(close);
}

export function closeModal() {
  const root = document.getElementById("modal-root");
  if (root) root.innerHTML = "";
}
