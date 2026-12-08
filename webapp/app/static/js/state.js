/** Global application state, 6-role RBAC route guards & shared view context. */

export const ROLE_DEFAULT_VIEW = {
  OWNER: "owner",
  MANAGER: "manager",
  WAITER: "waiter",
  KITCHEN_BAR: "kitchen",
  CASHIER: "cashier",
  CUSTOMER: "customer",
};

export const VIEW_META = {
  owner: { title: "Cổng Chủ quán (Owner)", subtitle: "Doanh thu, lợi nhuận, kho bia hơi, ma trận RBAC & nhật ký hệ thống" },
  manager: { title: "Điều hành Quản lý (Manager)", subtitle: "Ca trực, phân bàn, thực đơn, khuyến mãi, duyệt hủy & sự cố" },
  waiter: { title: "Phục vụ bàn (Waiter POS)", subtitle: "Ưu tiên đa bàn (NV12), gọi món, lên món, chăm sóc bàn & chốt bàn" },
  kitchen: { title: "Bếp & Quầy Bia Hơi (KDS)", subtitle: "Điều phối chế biến theo trạm (NV05) & báo hết nguyên liệu (NV06)" },
  cashier: { title: "Quầy Thu Ngân (Cashier)", subtitle: "Chốt hóa đơn (NV13), VietQR / Tiền mặt (NV14), PDF & giao ca (NV17)" },
  customer: { title: "Cổng Khách Hàng (Customer)", subtitle: "Thực đơn, đặt bàn trước, QR gọi món tại bàn, hỗ trợ & hóa đơn" },
};

export const ROLE_ALLOWED_VIEWS = {
  OWNER: ["owner", "manager", "waiter", "kitchen", "cashier"],
  MANAGER: ["manager", "waiter", "kitchen", "cashier"],
  WAITER: ["waiter"],
  KITCHEN_BAR: ["kitchen"],
  CASHIER: ["cashier"],
  CUSTOMER: ["customer"],
};

export const NAV_ITEMS = [
  { id: "owner", label: "Chủ quán & RBAC", section: "Quản trị" },
  { id: "manager", label: "Quản lý vận hành", section: "Quản trị" },
  { id: "waiter", label: "Phục vụ bàn POS", section: "Vận hành tại bàn" },
  { id: "kitchen", label: "KDS Bếp & Quầy bia", section: "Vận hành tại bàn" },
  { id: "cashier", label: "Thu ngân & VietQR", section: "Thanh toán" },
  { id: "customer", label: "Khách hàng / Tự gọi món", section: "Khách hàng" },
];

export const state = {
  user: null,
  activeView: "waiter",
  subTab: {},
  notifications: { unread_count: 0, notifications: [] },
  notifOpen: false,
  selectedOrderId: null,
  selectedTableId: null,
  waiterCart: [], // [{menu_item_id, name, price, quantity, note}]
  customerCart: [],
  menuCache: { categories: [], items: [] },
};

export function getAllowedViewsForUser(user) {
  if (!user) return [];
  return ROLE_ALLOWED_VIEWS[user.role] || ["customer"];
}

export function getSubTab(viewId, defaultTab) {
  return state.subTab[viewId] || defaultTab;
}

export function setSubTab(viewId, tab) {
  state.subTab[viewId] = tab;
}
