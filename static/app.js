const API_BASE_URL = (() => {
  const configured = String(window.JATI_API_BASE_URL || "")
    .trim()
    .replace(/\/+$/, "");
  if (configured) return configured;

  const { protocol, hostname, port } = window.location;
  const localHost = hostname === "127.0.0.1" || hostname === "localhost";
  const liveServerPorts = new Set(["5500", "5501"]);
  const openedOutsideBackend =
    protocol === "file:" || (localHost && liveServerPorts.has(port));

  // Backend Jati Lima menggunakan JATI_PORT dengan nilai bawaan 8000.
  // Ketika UI dibuka melalui Live Server, request API harus tetap menuju
  // backend, bukan kembali ke origin frontend pada port 5500.
  if (openedOutsideBackend) {
    return `http://${hostname || "127.0.0.1"}:8000`;
  }
  return "";
})();

function apiUrl(path) {
  if (!API_BASE_URL || !String(path).startsWith("/")) return path;
  return `${API_BASE_URL}${path}`;
}

function storageGet(key) {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function storageSet(key, value) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // The app still works for the active page when storage is unavailable.
  }
}

function storageRemove(key) {
  try {
    window.localStorage.removeItem(key);
  } catch {
    // Ignore unavailable or blocked storage.
  }
}

function readStoredUser() {
  const raw = storageGet("jati_user");
  if (!raw) return null;
  try {
    const value = JSON.parse(raw);
    return value && typeof value === "object" ? value : null;
  } catch {
    storageRemove("jati_user");
    storageRemove("jati_token");
    return null;
  }
}

const state = {
  token: storageGet("jati_token") || "",
  user: readStoredUser(),
  page: "dashboard",
  menus: [],
  categories: [],
  cart: [],
  category: "all",
  search: "",
  payment: "",
  orderType: "dine_in",
  orderDraft: { customerName: "", tableNumber: "", notes: "", cashReceived: "", qrisConfirmed: false },
  chartMetric: "revenue",
  kitchenTimer: null,
  clockTimer: null,
  badgeTimer: null,
  kitchenCount: 0,
  notificationCount: 0,
  notificationFilter: "unread",
  orderSubmitting: false,
  orderRequestId: null,
  reportStart: dateOffset(-6),
  reportEnd: dateOffset(0),
  reportPage: 1,
  reportPageSize: 10,
};

const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];

function icon(name, size = 19) {
  const paths = {
    eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z"/><circle cx="12" cy="12" r="2.5"/>',
    eyeOff:
      '<path d="m3 3 18 18"/><path d="M10.6 10.7a2.5 2.5 0 0 0 2.8 2.7"/><path d="M9.9 4.2A11.5 11.5 0 0 1 12 4c6.5 0 10 8 10 8a18.5 18.5 0 0 1-2.3 3.4"/><path d="M6.6 6.6C3.6 8.5 2 12 2 12s3.5 6 10 6c1.4 0 2.7-.3 3.8-.7"/>',
    dashboard:
      '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
    cart: '<circle cx="9" cy="20" r="1"/><circle cx="19" cy="20" r="1"/><path d="M3 4h2l2.5 11h11l2-8H6"/>',
    kitchen:
      '<path d="M5 3v8"/><path d="M9 3v8"/><path d="M5 7h4"/><path d="M7 11v10"/><path d="M15 3c3 3 3 7 0 10v8"/>',
    menu: '<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
    report:
      '<path d="M4 19V9"/><path d="M10 19V5"/><path d="M16 19v-7"/><path d="M22 19H2"/>',
    logout:
      '<path d="M10 17l5-5-5-5"/><path d="M15 12H3"/><path d="M21 3v18"/>',
    plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    revenue:
      '<path d="M12 2v20"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7H14a3.5 3.5 0 0 1 0 7H6"/>',
    receipt:
      '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2Z"/><path d="M9 7h6"/><path d="M9 11h6"/>',
    average: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    qris: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><path d="M14 14h3v3h-3z"/><path d="M19 14h2v7h-7v-2"/>',
    chevron: '<path d="m9 18 6-6-6-6"/>',
    table:
      '<path d="M4 8h16"/><path d="M6 8v12"/><path d="M18 8v12"/><rect x="3" y="4" width="18" height="4" rx="1"/>',
    bag: '<path d="M6 8h12l1 13H5L6 8Z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    trash:
      '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="m19 6-1 15H6L5 6"/><path d="M10 11v5"/><path d="M14 11v5"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4Z"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    refresh: '<path d="M20 7h-5V2"/><path d="M20 7a9 9 0 1 0 1 7"/>',
    download:
      '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/>',
    close: '<path d="m6 6 12 12"/><path d="m18 6-12 12"/>',
    check: '<path d="m5 12 4 4L19 6"/>',
    alert:
      '<path d="M12 4 3 20h18Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    empty: '<path d="M4 7h16v13H4z"/><path d="M8 7V4h8v3"/><path d="M9 12h6"/>',
    menuDots:
      '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
    burger: '<path d="M4 7h16"/><path d="M4 12h16"/><path d="M4 17h16"/>',
    printer:
      '<path d="M6 9V3h12v6"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="7"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    spark:
      '<path d="m12 3 1.4 4.6L18 9l-4.6 1.4L12 15l-1.4-4.6L6 9l4.6-1.4Z"/><path d="m19 15 .7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7Z"/>',
    wallet: '<path d="M3 6h15a3 3 0 0 1 3 3v9H5a2 2 0 0 1-2-2Z"/><path d="M3 7V5a2 2 0 0 1 2-2h12v3"/><path d="M16 11h5v4h-5a2 2 0 0 1 0-4Z"/>',
    package: '<path d="m21 8-9-5-9 5 9 5Z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/>',
  };
  return `<svg class="icon" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${paths[name] || paths.menuDots}</svg>`;
}

function formatIDR(value) {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value || 0);
}
function dateOffset(days) {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return localDateValue(date);
}

function localDateValue(date = new Date()) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function parseLocalDateTime(value) {
  if (!value) return null;
  const parsed = new Date(String(value).replace(" ", "T"));
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function dateTime(value) {
  const parsed = parseLocalDateTime(value);
  if (!parsed) return "-";
  return new Intl.DateTimeFormat("id-ID", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(parsed);
}

function timeOnly(value) {
  const parsed = parseLocalDateTime(value);
  if (!parsed) return "-";
  return new Intl.DateTimeFormat("id-ID", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(parsed);
}

function humanDate(value) {
  const parsed = new Date(`${value}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return escapeHTML(value);
  return new Intl.DateTimeFormat("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

function shortDay(value) {
  const parsed = new Date(`${value}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return "-";
  return new Intl.DateTimeFormat("id-ID", { weekday: "short" })
    .format(parsed)
    .replace(".", "");
}

function roleLabel(role) {
  return (
    { owner: "Pemilik", cashier: "Kasir", kitchen: "Dapur / Barista" }[role] ||
    role
  );
}
function orderTypeLabel(type) {
  return type === "dine_in" ? "Dine in" : "Takeaway";
}
function statusLabel(status) {
  return (
    {
      new: "Pesanan Baru",
      preparing: "Sedang Dibuat",
      ready: "Siap Diambil",
      completed: "Selesai",
      cancelled: "Dibatalkan",
    }[status] || status
  );
}
function initials(name = "JL") {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((x) => x[0])
    .join("")
    .toUpperCase();
}
function escapeHTML(value = "") {
  return String(value).replace(
    /[&<>'"]/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[
        c
      ],
  );
}

const MENU_ACCENTS = new Set([
  "amber",
  "brown",
  "cream",
  "green",
  "rose",
  "lime",
  "red",
  "orange",
  "navy",
  "yellow",
  "gold",
  "purple",
]);

function safeAccent(value) {
  return MENU_ACCENTS.has(value) ? value : "amber";
}

function setAriaExpanded(element, expanded) {
  if (element) element.setAttribute("aria-expanded", String(Boolean(expanded)));
}

function closeFloatingMenus() {
  $("#profile-menu")?.classList.add("hidden");
  $("#mobile-profile-menu")?.classList.add("hidden");
  setAriaExpanded($("#profile-button"), false);
  setAriaExpanded($("#mobile-profile"), false);
}

const API_TIMEOUT_MS = 15000;

async function api(path, options = {}) {
  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };
  if (options.body != null && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (state.token) headers.Authorization = `Bearer ${state.token}`;

  const requestUrl = apiUrl(path);
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), API_TIMEOUT_MS);
  let response;
  try {
    response = await fetch(requestUrl, {
      ...options,
      headers,
      signal: options.signal || controller.signal,
    });
  } catch (error) {
    const backend = API_BASE_URL || window.location.origin;
    if (error?.name === "AbortError") {
      throw new Error("Permintaan melewati batas waktu. Periksa koneksi dan coba kembali.");
    }
    throw new Error(
      `Backend tidak dapat dihubungi di ${backend}. Pastikan server Jati Lima sedang berjalan.`,
    );
  } finally {
    clearTimeout(timeoutId);
  }

  const type = response.headers.get("content-type") || "";
  let payload = null;
  if (type.includes("application/json")) {
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
  }

  if (response.status === 401 && path !== "/api/login") {
    logout(false);
    throw new Error(payload?.message || "Sesi berakhir");
  }
  if (response.status === 401 && path === "/api/login") {
    throw new Error(payload?.message || "Email atau password tidak sesuai.");
  }
  if (response.status === 404) {
    throw new Error(payload?.message || "Endpoint API tidak ditemukan.");
  }
  if (response.status === 405) {
    throw new Error(
      payload?.message ||
        "Endpoint login tidak menerima metode request. Periksa alamat backend dan metode POST.",
    );
  }
  if (!response.ok) {
    throw new Error(
      payload?.message || `Permintaan gagal (${response.status}).`,
    );
  }
  return payload;
}

function toast(message, type = "success", title, options = {}) {
  const root = $("#toast-root");
  if (!root) return;
  const variants = {
    success: { icon: "check", title: "Berhasil", duration: 4500 },
    error: { icon: "alert", title: "Terjadi masalah", duration: 8000 },
    warning: { icon: "alert", title: "Perlu diperiksa", duration: 6000 },
    info: { icon: "info", title: "Informasi", duration: 5000 },
  };
  const variant = variants[type] || variants.info;
  const duration = Number(options.duration || variant.duration);
  const node = document.createElement("div");
  node.className = `toast ${type}`;
  node.setAttribute("role", type === "error" ? "alert" : "status");
  node.innerHTML = `<span class="toast-icon">${icon(variant.icon, 16)}</span><span class="toast-copy"><b>${escapeHTML(title || variant.title)}</b><small>${escapeHTML(message)}</small></span><button type="button" aria-label="Tutup notifikasi">${icon("close", 15)}</button><i class="toast-progress" aria-hidden="true" style="animation-duration:${duration}ms"></i>`;
  root.appendChild(node);
  const dismiss = () => node.remove();
  node.querySelector("button").onclick = dismiss;
  if (duration > 0) setTimeout(dismiss, duration);
}

function setLoading(button, loading, label = "Memproses...") {
  if (!button) return;
  if (loading) {
    button.dataset.old = button.innerHTML;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    button.innerHTML = `<span class="button-spinner" aria-hidden="true"></span>${escapeHTML(label)}`;
  } else {
    button.removeAttribute("aria-busy");
    button.disabled = false;
    button.innerHTML = button.dataset.old || button.innerHTML;
  }
}

function closeModal() {
  const root = $("#modal-root");
  if (root) root.innerHTML = "";
  document.body.classList.remove("modal-open");
}

function openConfirmModal({
  title,
  message,
  confirmLabel = "Lanjutkan",
  cancelLabel = "Batal",
  danger = false,
}) {
  return new Promise((resolve) => {
    const root = $("#modal-root");
    const finish = (result) => {
      closeModal();
      resolve(result);
    };
    root.innerHTML = `<div class="modal-backdrop" data-modal-backdrop><div class="modal confirm-modal" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title" aria-describedby="confirm-message"><button type="button" class="icon-button modal-close" data-confirm-cancel aria-label="Tutup dialog">${icon("close")}</button><div class="confirm-icon ${danger ? "danger" : ""}">${icon(danger ? "alert" : "spark", 24)}</div><h2 id="confirm-title">${escapeHTML(title)}</h2><p id="confirm-message">${escapeHTML(message)}</p><div class="modal-footer"><button type="button" class="button ghost" data-confirm-cancel>${escapeHTML(cancelLabel)}</button><button type="button" id="confirm-action" class="button ${danger ? "danger solid" : "primary"}">${escapeHTML(confirmLabel)}</button></div></div></div>`;
    document.body.classList.add("modal-open");
    $$("[data-confirm-cancel]", root).forEach(
      (button) => (button.onclick = () => finish(false)),
    );
    $("#confirm-action", root).onclick = () => finish(true);
    $("[data-modal-backdrop]", root).onclick = (event) => {
      if (event.target === event.currentTarget) finish(false);
    };
    setTimeout(() => $("#confirm-action", root)?.focus(), 0);
  });
}

function setupLogin() {
  const passwordToggle = $("#toggle-password");
  const passwordInput = $("#login-password");
  const updatePasswordToggle = () => {
    const hidden = passwordInput.type === "password";
    passwordToggle.innerHTML = icon(hidden ? "eye" : "eyeOff");
    passwordToggle.setAttribute(
      "aria-label",
      hidden ? "Tampilkan password" : "Sembunyikan password",
    );
  };
  updatePasswordToggle();
  passwordToggle.onclick = () => {
    passwordInput.type =
      passwordInput.type === "password" ? "text" : "password";
    updatePasswordToggle();
  };
  $$(".demo-accounts button").forEach((button) => {
    button.onclick = () => {
      const credentials = {
        owner: ["owner@jati5.local", "owner123"],
        cashier: ["cashier@jati5.local", "kasir123"],
        kitchen: ["kitchen@jati5.local", "dapur123"],
      }[button.dataset.demo];
      $("#login-email").value = credentials[0];
      passwordInput.value = credentials[1];
      $$(".demo-accounts button").forEach((item) =>
        item.classList.toggle("active", item === button),
      );
    };
  });
  $("#login-form").onsubmit = async (event) => {
    event.preventDefault();
    const button = $("#login-button");
    setLoading(button, true, "Memeriksa akun...");
    try {
      const result = await api("/api/login", {
        method: "POST",
        body: JSON.stringify({
          email: $("#login-email").value.trim(),
          password: passwordInput.value,
        }),
      });
      state.token = result.token;
      state.user = result.user;
      storageSet("jati_token", state.token);
      storageSet("jati_user", JSON.stringify(state.user));
      startApp();
    } catch (error) {
      toast(error.message, "error", "Login gagal");
      passwordInput.focus();
      passwordInput.select();
    } finally {
      setLoading(button, false);
    }
  };
}

function navigation() {
  const all = [
    {
      id: "dashboard",
      label: "Dashboard",
      icon: "dashboard",
      roles: ["owner", "cashier"],
      group: "Utama",
    },
    {
      id: "orders",
      label: "Pemesanan",
      icon: "cart",
      roles: ["owner", "cashier"],
      group: "Operasional",
    },
    {
      id: "kitchen",
      label: "Antrean Dapur",
      icon: "kitchen",
      roles: ["owner", "cashier", "kitchen"],
      group: "Operasional",
    },
    {
      id: "notifications",
      label: "Notifikasi",
      icon: "bell",
      roles: ["owner", "cashier", "kitchen"],
      group: "Operasional",
    },
    {
      id: "menu",
      label: "Kelola Menu",
      icon: "menu",
      roles: ["owner"],
      group: "Manajemen",
    },
    {
      id: "reports",
      label: "Laporan",
      icon: "report",
      roles: ["owner", "cashier"],
      group: "Manajemen",
    },
  ];
  const items = all.filter((x) => x.roles.includes(state.user.role));
  let current = "";
  return items
    .map(
      (item) =>
        `${item.group !== current ? `<div class="nav-group-label">${(current = item.group)}</div>` : ""}<button class="nav-item ${state.page === item.id ? "active" : ""}" data-page="${item.id}">${icon(item.icon)}<span>${item.label}</span>${item.id === "kitchen" ? `<span id="kitchen-badge" class="badge ${state.kitchenCount ? "" : "hidden"}">${state.kitchenCount}</span>` : ""}${item.id === "notifications" ? `<span id="notification-badge" class="badge ${state.notificationCount ? "" : "hidden"}">${state.notificationCount}</span>` : ""}</button>`,
    )
    .join("");
}

async function updateDatabaseHealth() {
  const card = $("#database-status");
  const title = $("#database-status-title");
  const detail = $("#database-status-detail");
  if (!card || !title || !detail) return;
  card.dataset.state = "checking";
  title.textContent = "Memeriksa database";
  detail.textContent = "Menjalankan health check...";
  try {
    const result = await api("/api/health");
    const database = result.data || {};
    card.dataset.state = database.connected && database.writable ? "ready" : "error";
    title.textContent = database.connected && database.writable ? "Database aktif" : "Database terbatas";
    detail.textContent = database.connected
      ? `${database.engine} ${database.version} · schema v${database.schema_version} · dapat ditulis`
      : "Koneksi database tidak tersedia";
  } catch (error) {
    card.dataset.state = "error";
    title.textContent = "Database tidak tersedia";
    detail.textContent = error.message;
  }
}

function startApp() {
  $("#login-screen").classList.add("hidden");
  $("#app-shell").classList.remove("hidden");

  const displayName = state.user.name.split(" - ")[0];
  const role = roleLabel(state.user.role);
  const init = initials(state.user.name);
  $("#profile-name").textContent = displayName;
  $("#profile-role").textContent = role;
  $("#profile-menu-name").textContent = displayName;
  $("#profile-menu-email").textContent = state.user.email;
  $("#mobile-profile-name").textContent = displayName;
  $("#mobile-profile-role").textContent = role;
  $("#mobile-profile-email").textContent = state.user.email;
  $$(".avatar").forEach((avatar) => (avatar.textContent = init));

  $("#logout-button").innerHTML = `${icon("logout")}<span>Keluar</span>`;
  $("#profile-logout").innerHTML = `${icon("logout", 16)} Keluar dari akun`;
  $("#mobile-profile-logout").innerHTML =
    `${icon("logout", 16)} Keluar dari akun`;
  $("#quick-order-button").innerHTML =
    `${icon("plus", 16)}<span>Pesanan baru</span>`;
  $("#quick-order-button").setAttribute("aria-label", "Buat pesanan baru");

  state.page = state.user.role === "kitchen" ? "kitchen" : "dashboard";
  renderNav();
  navigate(state.page);

  $("#logout-button").onclick = () => logout();
  $("#profile-logout").onclick = () => logout();
  $("#mobile-profile-logout").onclick = () => logout();
  $("#quick-order-button").onclick = () => navigate("orders");

  $("#profile-button").onclick = (event) => {
    event.stopPropagation();
    const menu = $("#profile-menu");
    const expanded = menu.classList.contains("hidden");
    closeFloatingMenus();
    menu.classList.toggle("hidden", !expanded);
    setAriaExpanded($("#profile-button"), expanded);
  };

  $("#mobile-profile").onclick = (event) => {
    event.stopPropagation();
    const menu = $("#mobile-profile-menu");
    const expanded = menu.classList.contains("hidden");
    closeFloatingMenus();
    menu.classList.toggle("hidden", !expanded);
    setAriaExpanded($("#mobile-profile"), expanded);
  };

  $("#mobile-menu-button").innerHTML = icon("burger");
  $("#mobile-menu-button").onclick = () =>
    setSidebar(!$(".sidebar").classList.contains("open"));
  $("#sidebar-overlay").onclick = () => setSidebar(false);

  clearInterval(state.clockTimer);
  clearInterval(state.badgeTimer);
  updateClock();
  updateDatabaseHealth();
  updateKitchenBadge();
  updateNotificationBadge();
  state.clockTimer = setInterval(updateClock, 30000);
  state.badgeTimer = setInterval(() => {
    updateKitchenBadge();
    updateNotificationBadge();
  }, 20000);
}

function setSidebar(open) {
  $(".sidebar")?.classList.toggle("open", open);
  $("#sidebar-overlay")?.classList.toggle("visible", open);
  document.body.classList.toggle("nav-open", open);
  setAriaExpanded($("#mobile-menu-button"), open);
  $("#mobile-menu-button")?.setAttribute(
    "aria-label",
    open ? "Tutup navigasi" : "Buka navigasi",
  );
}

function renderNav() {
  $("#main-nav").innerHTML = navigation();
  $$("#main-nav [data-page]").forEach(
    (button) =>
      (button.onclick = () => {
        navigate(button.dataset.page);
        setSidebar(false);
      }),
  );
}

async function updateKitchenBadge() {
  if (!state.token || !state.user) return;
  try {
    const result = await api(
      "/api/kitchen-queue",
    );
    state.kitchenCount = result.data.length;
    const badge = $("#kitchen-badge");
    if (badge) {
      badge.textContent = String(state.kitchenCount);
      badge.classList.toggle("hidden", !state.kitchenCount);
    }
  } catch {
    // Badge is non-critical and should not interrupt the active workflow.
  }
}

async function updateNotificationBadge() {
  if (!state.token || !state.user) return;
  try {
    const result = await api("/api/notifications/count");
    state.notificationCount = Number(result.unread || 0);
    const badge = $("#notification-badge");
    if (badge) {
      badge.textContent = state.notificationCount > 99 ? "99+" : String(state.notificationCount);
      badge.classList.toggle("hidden", !state.notificationCount);
    }
  } catch {
    // Badge is non-critical and should not interrupt the active workflow.
  }
}

async function logout(callApi = true) {
  if (callApi) {
    try {
      await api("/api/logout", { method: "POST", body: "{}" });
    } catch {}
  }
  clearInterval(state.kitchenTimer);
  clearInterval(state.clockTimer);
  clearInterval(state.badgeTimer);
  state.kitchenTimer = null;
  state.clockTimer = null;
  state.badgeTimer = null;
  state.kitchenCount = 0;
  state.notificationCount = 0;
  state.notificationFilter = "unread";
  state.orderSubmitting = false;
  state.orderRequestId = null;
  state.token = "";
  state.user = null;
  state.cart = [];
  state.category = "all";
  state.search = "";
  state.payment = "";
  state.orderType = "dine_in";
  state.orderDraft = { customerName: "", tableNumber: "", notes: "", cashReceived: "", qrisConfirmed: false };
  storageRemove("jati_token");
  storageRemove("jati_user");
  closeFloatingMenus();
  setSidebar(false);
  $("#app-shell").classList.add("hidden");
  $("#login-screen").classList.remove("hidden");
}

function updateClock() {
  const target = $("#live-clock");
  if (!target) return;
  target.textContent = new Intl.DateTimeFormat("id-ID", {
    weekday: "long",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date());
}

const pageMeta = {
  dashboard: ["Ringkasan operasional", "Dashboard"],
  orders: ["Point of sale", "Pemesanan"],
  kitchen: ["Alur produksi", "Antrean Dapur"],
  notifications: ["Informasi terbaru", "Notifikasi"],
  menu: ["Katalog dan persediaan", "Kelola Menu"],
  reports: ["Analitik transaksi", "Laporan Penjualan"],
};
function canAccessPage(page) {
  const access = {
    owner: ["dashboard", "orders", "kitchen", "notifications", "menu", "reports"],
    cashier: ["dashboard", "orders", "kitchen", "notifications", "reports"],
    kitchen: ["kitchen", "notifications"],
  };
  return Boolean(state.user && access[state.user.role]?.includes(page));
}

async function navigate(page) {
  if (!canAccessPage(page)) {
    page = state.user?.role === "kitchen" ? "kitchen" : "dashboard";
  }
  clearInterval(state.kitchenTimer);
  state.kitchenTimer = null;
  state.page = page;
  closeFloatingMenus();
  renderNav();
  const meta = pageMeta[page] || pageMeta.dashboard;
  $("#page-kicker").textContent = meta[0];
  $("#page-title").textContent = meta[1];
  $("#quick-order-button").classList.toggle(
    "hidden",
    state.user.role === "kitchen" || page === "orders",
  );
  const root = $("#page-content");
  root.innerHTML =
    '<div class="page-loading"><div class="skeleton"></div><div class="skeleton"></div></div>';
  try {
    if (page === "dashboard") await renderDashboard();
    if (page === "orders") await renderPOS();
    if (page === "kitchen") await renderKitchen();
    if (page === "notifications") await renderNotifications();
    if (page === "menu") await renderMenuAdmin();
    if (page === "reports") await renderReports();
    window.scrollTo({ top: 0, behavior: "smooth" });
  } catch (error) {
    root.innerHTML = `<div class="card empty-state page-error">${icon("alert", 44)}<h3>Halaman tidak dapat dimuat</h3><p>${escapeHTML(error.message)}</p><button id="retry-page" type="button" class="button primary compact">Coba lagi</button></div>`;
    $("#retry-page")?.addEventListener("click", () => navigate(page));
    toast(error.message, "error");
  }
}

function trendClass(value) {
  return value < 0 ? "trend-tag down" : "trend-tag";
}
function trendText(value) {
  return `${value >= 0 ? "+" : ""}${value}% dibanding kemarin`;
}
function statusBadge(status) {
  return `<span class="status-badge status-${status}">${statusLabel(status)}</span>`;
}
function menuAvatar(menu) {
  return `<span class="menu-avatar art-${safeAccent(menu.accent)}">${escapeHTML(menu.initials || initials(menu.name))}</span>`;
}

async function renderDashboard() {
  const { data } = await api("/api/dashboard");
  const maxTop = Math.max(...data.top_menus.map((item) => item.qty), 1);
  const topMenus = data.top_menus.length
    ? data.top_menus
        .map(
          (menu, index) =>
            `<div class="top-menu-row"><span class="menu-avatar art-${["amber", "green", "red", "navy", "purple"][index] || "amber"}">${escapeHTML(initials(menu.name))}</span><div><b>${escapeHTML(menu.name)}</b><small>${menu.qty} item terjual</small><div class="progress"><i style="width:${Math.round((menu.qty / maxTop) * 100)}%"></i></div></div><strong>${formatIDR(menu.revenue)}</strong></div>`,
        )
        .join("")
    : `<div class="empty-state compact-empty">${icon("empty", 34)}<p>Belum ada data penjualan menu.</p></div>`;
  const lowStockText = data.low_stock.length
    ? data.low_stock
        .map((item) => `${escapeHTML(item.name)} (${item.stock})`)
        .join(", ")
    : "Belum ada menu yang berada di bawah batas stok minimum.";
  const insightAction =
    state.user.role === "owner"
      ? `<button id="manage-stock" class="button insight-action">Kelola stok ${icon("chevron", 15)}</button>`
      : `<button id="dashboard-new-order" class="button insight-action">Buat pesanan ${icon("chevron", 15)}</button>`;

  $("#page-content").innerHTML = `
    <div class="grid kpis">
      ${kpi("Pendapatan hari ini", formatIDR(data.metrics.revenue_today), "revenue", "tone-green", trendText(data.metrics.revenue_change), data.metrics.revenue_change)}
      ${kpi("Jumlah transaksi", `${data.metrics.orders_today} pesanan`, "receipt", "tone-amber", trendText(data.metrics.orders_change), data.metrics.orders_change)}
      ${kpi("Rata-rata transaksi", formatIDR(data.metrics.avg_today), "average", "tone-blue", "Nilai per pesanan", 0, false)}
      ${kpi("Pembayaran QRIS", `${data.metrics.qris_share}%`, "qris", "tone-red", "Dari transaksi hari ini", 0, false)}
    </div>
    <div class="grid dashboard-grid">
      <div class="card chart-card">
        <div class="card-header">
          <div><h3>Tren tujuh hari</h3><p>Pantau performa pendapatan dan volume transaksi</p></div>
          <div class="pill-group" role="group" aria-label="Metrik grafik">
            <button type="button" data-chart-metric="revenue" class="${state.chartMetric === "revenue" ? "active" : ""}" aria-pressed="${state.chartMetric === "revenue"}">Pendapatan</button>
            <button type="button" data-chart-metric="orders" class="${state.chartMetric === "orders" ? "active" : ""}" aria-pressed="${state.chartMetric === "orders"}">Transaksi</button>
          </div>
        </div>
        <div id="sales-chart" class="sales-chart"></div>
      </div>
      <div class="card status-card"><div class="card-header"><div><h3>Status pesanan</h3><p>Progres operasional hari ini</p></div></div>${renderStatus(data.status_counts)}</div>
    </div>
    <div class="grid bottom-grid">
      <div class="card table-card"><div class="card-header"><div><h3>Transaksi terbaru</h3><p>Aktivitas paling baru dari kasir</p></div><button class="button ghost compact" type="button" id="see-reports">Lihat laporan ${icon("chevron", 15)}</button></div>${recentTable(data.recent_orders)}</div>
      <div class="card table-card"><div class="card-header"><div><h3>Menu terlaris</h3><p>Akumulasi tujuh hari</p></div></div><div class="top-menu-list">${topMenus}</div></div>
    </div>
    <div class="card insight-card"><div><span class="eyebrow light">Insight operasional</span><h3>${data.low_stock.length ? `${data.low_stock.length} menu perlu perhatian stok` : "Stok menu dalam kondisi aman"}</h3><p>${lowStockText}</p></div>${insightAction}</div>`;

  renderLineChart(data.trend, state.chartMetric);
  $$("[data-chart-metric]").forEach((button) => {
    button.onclick = () => {
      state.chartMetric = button.dataset.chartMetric;
      $$("[data-chart-metric]").forEach((item) => {
        const active = item.dataset.chartMetric === state.chartMetric;
        item.classList.toggle("active", active);
        item.setAttribute("aria-pressed", String(active));
      });
      renderLineChart(data.trend, state.chartMetric);
    };
  });
  $("#see-reports").onclick = () => navigate("reports");
  if ($("#manage-stock")) $("#manage-stock").onclick = () => navigate("menu");
  if ($("#dashboard-new-order"))
    $("#dashboard-new-order").onclick = () => navigate("orders");
}

function kpi(
  label,
  value,
  iconName,
  tone,
  trend,
  trendValue,
  showTrend = true,
) {
  return `<div class="card kpi-card ${tone}"><div class="kpi-head"><span>${label}</span><span class="icon-tile">${icon(iconName, 18)}</span></div><div class="kpi-value">${value}</div>${showTrend ? `<span class="${trendClass(trendValue)}">${trendValue >= 0 ? "&#8593;" : "&#8595;"} ${trend}</span>` : `<span class="trend-tag neutral">${trend}</span>`}</div>`;
}

function renderStatus(counts) {
  const values = {
    new: counts.new || 0,
    preparing: counts.preparing || 0,
    ready: counts.ready || 0,
    completed: counts.completed || 0,
  };
  const realTotal = Object.values(values).reduce(
    (sum, value) => sum + value,
    0,
  );
  const total = realTotal || 1;
  const portions = [
    values.new,
    values.preparing,
    values.ready,
    values.completed,
  ].map((value) => (value / total) * 100);
  const first = portions[0];
  const second = first + portions[1];
  const third = second + portions[2];
  const background = realTotal
    ? `conic-gradient(#5275c9 0 ${first}%,#e7a82d ${first}% ${second}%,#5e9d6a ${second}% ${third}%,#bbc3bb ${third}% 100%)`
    : "#edf0ea";
  return `<div class="status-layout"><div class="donut" style="background:${background}" role="img" aria-label="${realTotal} total pesanan hari ini"><div class="donut-center"><strong>${realTotal}</strong><small>Total pesanan</small></div></div><div class="legend-list">${[
    ["new", "Baru", "#5275c9"],
    ["preparing", "Diproses", "#e7a82d"],
    ["ready", "Siap", "#5e9d6a"],
    ["completed", "Selesai", "#bbc3bb"],
  ]
    .map(
      ([key, label, color]) =>
        `<div class="legend-row"><i class="legend-dot" style="background:${color}"></i><span>${label}</span><b>${values[key]}</b></div>`,
    )
    .join("")}</div></div>`;
}

function recentTable(rows) {
  if (!rows.length)
    return `<div class="empty-state compact-empty">${icon("receipt", 34)}<h3>Belum ada transaksi</h3><p>Transaksi baru akan tampil di sini.</p></div>`;
  return `<div class="table-scroll"><table class="data-table recent-table"><thead><tr><th>ID Pesanan</th><th>Pelanggan</th><th>Waktu</th><th>Status</th><th>Total</th></tr></thead><tbody>${rows
    .map(
      (order) =>
        `<tr><td data-label="Pesanan"><span class="order-id">${escapeHTML(order.order_number)}</span><br><small class="muted">${orderTypeLabel(order.order_type)}${order.table_number ? ` - Meja ${escapeHTML(order.table_number)}` : ""}</small></td><td data-label="Pelanggan">${escapeHTML(order.customer_name)}</td><td data-label="Waktu">${dateTime(order.created_at)}</td><td data-label="Status">${statusBadge(order.status)}</td><td data-label="Total"><b>${formatIDR(order.total)}</b><br><span class="payment-chip">${escapeHTML(order.payment_method.toUpperCase())}</span></td></tr>`,
    )
    .join("")}</tbody></table></div>`;
}

function renderLineChart(data, metric = "revenue") {
  const root = $("#sales-chart");
  if (!root) return;
  const width = 740;
  const height = 245;
  const padding = { left: 34, right: 16, top: 22, bottom: 30 };
  const values = data.map((item) => Number(item[metric]) || 0);
  const baseline = metric === "revenue" ? 100000 : 5;
  const maximum = Math.max(...values, baseline);
  const usableWidth = width - padding.left - padding.right;
  const x = (index) =>
    data.length <= 1
      ? padding.left + usableWidth / 2
      : padding.left + index * (usableWidth / (data.length - 1));
  const y = (value) =>
    padding.top +
    (height - padding.top - padding.bottom) * (1 - value / maximum);
  const points = data
    .map((item, index) => `${x(index)},${y(Number(item[metric]) || 0)}`)
    .join(" ");
  const area = data.length
    ? `M ${x(0)} ${height - padding.bottom} L ${data
        .map((item, index) => `${x(index)} ${y(Number(item[metric]) || 0)}`)
        .join(" L ")} L ${x(data.length - 1)} ${height - padding.bottom} Z`
    : "";
  const title = metric === "revenue" ? "Pendapatan harian" : "Transaksi harian";
  const total = values.reduce((sum, value) => sum + value, 0);
  const totalLabel =
    metric === "revenue" ? formatIDR(total) : `${total} transaksi`;

  root.innerHTML = `<div class="chart-total"><span>${title}</span><strong>${totalLabel}</strong></div><div id="chart-tooltip" class="chart-tooltip" role="status"></div><svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="${title} selama tujuh hari"><defs><linearGradient id="chartGradient" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#73a27e" stop-opacity=".28"/><stop offset="1" stop-color="#73a27e" stop-opacity="0"/></linearGradient></defs>${[
    0, 0.25, 0.5, 0.75, 1,
  ]
    .map(
      (point) =>
        `<line class="chart-grid-line" x1="${padding.left}" x2="${width - padding.right}" y1="${padding.top + (height - padding.top - padding.bottom) * point}" y2="${padding.top + (height - padding.top - padding.bottom) * point}"/>`,
    )
    .join(
      "",
    )}<path class="chart-area" d="${area}"/><polyline class="chart-line" points="${points}"/>${data
    .map(
      (item, index) =>
        `<rect class="chart-hover" data-index="${index}" x="${x(index) - 28}" y="${padding.top}" width="56" height="${height - padding.top - padding.bottom}" tabindex="0" aria-label="${shortDay(item.date)}: ${metric === "revenue" ? formatIDR(item.revenue) : `${item.orders} transaksi`}"/><circle class="chart-dot" cx="${x(index)}" cy="${y(Number(item[metric]) || 0)}" r="4"/><text class="chart-label" x="${x(index)}" y="${height - 8}" text-anchor="middle">${shortDay(item.date)}</text>`,
    )
    .join("")}</svg>`;
  const tooltip = $("#chart-tooltip");
  const showTooltip = (element, event = null) => {
    const item = data[Number(element.dataset.index)];
    const rect = root.getBoundingClientRect();
    const value =
      metric === "revenue"
        ? formatIDR(item.revenue)
        : `${item.orders} transaksi`;
    tooltip.style.left = `${event ? event.clientX - rect.left : rect.width / 2}px`;
    tooltip.style.top = `${event ? event.clientY - rect.top : 80}px`;
    tooltip.style.opacity = 1;
    tooltip.innerHTML = `<b>${value}</b><br>${humanDate(item.date)}`;
  };
  $$(".chart-hover", root).forEach((element) => {
    element.onmousemove = (event) => showTooltip(element, event);
    element.onfocus = () => showTooltip(element);
    element.onmouseleave = () => (tooltip.style.opacity = 0);
    element.onblur = () => (tooltip.style.opacity = 0);
  });
}

async function ensureCatalog() {
  if (!state.categories.length) {
    const [cats, menus] = await Promise.all([
      api("/api/categories"),
      api("/api/menus"),
    ]);
    state.categories = cats.data;
    state.menus = menus.data;
  }
}
async function renderPOS() {
  await ensureCatalog();
  $("#page-content").innerHTML =
    `<div class="pos-layout"><div class="pos-catalog"><div class="toolbar"><div class="search-box">${icon("search")}<input id="menu-search" value="${escapeHTML(state.search)}" placeholder="Cari nama menu atau kategori..." aria-label="Cari menu"></div><button id="clear-cart" type="button" class="button ghost compact">${icon("trash", 15)} Kosongkan</button></div><div id="category-tabs" class="category-tabs" role="tablist" aria-label="Kategori menu"></div><div id="menu-grid" class="menu-grid"></div></div><aside id="cart-panel" class="card cart-panel" aria-label="Keranjang pesanan"></aside></div>`;
  renderCategories();
  renderMenuGrid();
  renderCart();
  $("#menu-search").oninput = (event) => {
    state.search = event.target.value.toLowerCase();
    renderMenuGrid();
  };
  $("#clear-cart").onclick = async () => {
    if (!state.cart.length) {
      toast("Keranjang sudah kosong", "success", "Tidak ada perubahan");
      return;
    }
    const confirmed = await openConfirmModal({
      title: "Kosongkan keranjang?",
      message: "Seluruh item yang sudah dipilih akan dihapus dari pesanan ini.",
      confirmLabel: "Kosongkan",
      danger: true,
    });
    if (!confirmed) return;
    state.cart = [];
    state.orderDraft = { customerName: "", tableNumber: "", notes: "", cashReceived: "", qrisConfirmed: false };
    invalidateOrderRequest();
    renderCart();
    toast("Keranjang berhasil dikosongkan");
  };
}

function renderCategories() {
  const root = $("#category-tabs");
  root.innerHTML = `<button type="button" role="tab" data-id="all" class="${state.category === "all" ? "active" : ""}" aria-selected="${state.category === "all"}">Semua menu</button>${state.categories
    .map(
      (category) =>
        `<button type="button" role="tab" data-id="${category.id}" class="${String(state.category) === String(category.id) ? "active" : ""}" aria-selected="${String(state.category) === String(category.id)}">${escapeHTML(category.name)}</button>`,
    )
    .join("")}`;
  $$("button", root).forEach((button) => {
    button.onclick = () => {
      state.category = button.dataset.id;
      renderCategories();
      renderMenuGrid();
    };
  });
}

function renderMenuGrid() {
  const filtered = state.menus.filter(
    (menu) =>
      (state.category === "all" ||
        String(menu.category_id) === String(state.category)) &&
      (!state.search ||
        `${menu.name} ${menu.category}`.toLowerCase().includes(state.search)),
  );
  $("#menu-grid").innerHTML = filtered.length
    ? filtered
        .map((menu) => {
          const unavailable = !menu.is_available || menu.stock <= 0;
          const stockClass = menu.stock <= 5 ? "low" : "";
          return `<button type="button" class="menu-card ${unavailable ? "sold" : ""}" data-id="${menu.id}" ${unavailable ? "disabled" : ""} aria-label="${escapeHTML(menu.name)}, ${formatIDR(menu.price)}, stok ${menu.stock}"><div class="menu-art art-${safeAccent(menu.accent)}"><span class="food-mark">${escapeHTML(menu.initials)}</span>${unavailable ? '<span class="sold-label">Tidak tersedia</span>' : ""}</div><h4>${escapeHTML(menu.name)}</h4><p>${escapeHTML(menu.description)}</p><div class="menu-meta"><strong>${formatIDR(menu.price)}</strong><span class="stock-chip ${stockClass}">${menu.stock > 0 ? `Stok ${menu.stock}` : "Habis"}</span></div></button>`;
        })
        .join("")
    : `<div class="card empty-state" style="grid-column:1/-1">${icon("search", 42)}<h3>Menu tidak ditemukan</h3><p>Coba kata kunci atau kategori lain.</p><button id="reset-menu-filter" type="button" class="button ghost compact">Reset pencarian</button></div>`;
  $$(".menu-card:not(.sold)").forEach(
    (card) => (card.onclick = () => addCart(Number(card.dataset.id))),
  );
  if ($("#reset-menu-filter")) {
    $("#reset-menu-filter").onclick = () => {
      state.search = "";
      state.category = "all";
      if ($("#menu-search")) $("#menu-search").value = "";
      renderCategories();
      renderMenuGrid();
    };
  }
}

function addCart(id) {
  syncOrderDraft();
  invalidateOrderRequest();
  const menu = state.menus.find((item) => item.id === id);
  if (!menu || !menu.is_available || menu.stock <= 0) {
    toast("Menu ini sedang tidak tersedia", "error");
    return;
  }
  const item = state.cart.find((cartItem) => cartItem.menu_id === id);
  if (item) {
    if (item.qty >= menu.stock) {
      toast("Jumlah melebihi stok tersedia", "error");
      return;
    }
    item.qty += 1;
  } else {
    state.cart.push({
      menu_id: id,
      name: menu.name,
      price: menu.price,
      qty: 1,
      accent: safeAccent(menu.accent),
      initials: menu.initials,
    });
  }
  renderCart();
  toast(`${menu.name} masuk ke keranjang`);
}

function invalidateOrderRequest() {
  if (!state.orderSubmitting) state.orderRequestId = null;
}

function createRequestId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `jati-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function calculateOrderTotal() {
  return state.cart.reduce((sum, item) => sum + Number(item.price || 0) * Number(item.qty || 0), 0);
}

function cartTotal() {
  return calculateOrderTotal();
}

function syncOrderDraft() {
  const customer = $("#customer-name");
  const table = $("#table-number");
  const notes = $("#order-notes");
  const cashReceived = $("#cash-received");
  const qrisConfirmed = $("#qris-confirmed");
  const nextDraft = {
    customerName: customer ? customer.value : state.orderDraft.customerName,
    tableNumber: table ? table.value : state.orderDraft.tableNumber,
    notes: notes ? notes.value : state.orderDraft.notes,
    cashReceived: cashReceived ? cashReceived.value : state.orderDraft.cashReceived,
    qrisConfirmed: qrisConfirmed ? qrisConfirmed.checked : Boolean(state.orderDraft.qrisConfirmed),
  };
  const changed =
    nextDraft.customerName !== state.orderDraft.customerName ||
    nextDraft.tableNumber !== state.orderDraft.tableNumber ||
    nextDraft.notes !== state.orderDraft.notes ||
    nextDraft.cashReceived !== state.orderDraft.cashReceived ||
    nextDraft.qrisConfirmed !== state.orderDraft.qrisConfirmed;
  state.orderDraft = nextDraft;
  if (changed) invalidateOrderRequest();
}

function cashReceivedValue() {
  return Number(String(state.orderDraft.cashReceived || "").replace(/[^0-9]/g, "")) || 0;
}

function calculateCashChange() {
  return Math.max(0, cashReceivedValue() - calculateOrderTotal());
}

function validateOrder() {
  if (!state.token || !state.user) {
    return { valid: false, message: "Sesi kasir telah berakhir. Silakan login kembali." };
  }
  if (!state.cart.length) {
    return { valid: false, message: "Pilih minimal satu produk." };
  }
  if (!["dine_in", "takeaway"].includes(state.orderType)) {
    return { valid: false, message: "Pilih jenis pesanan Dine In atau Takeaway." };
  }
  if (state.orderType === "dine_in" && !state.orderDraft.tableNumber.trim()) {
    return { valid: false, message: "Nomor meja wajib diisi untuk pesanan Dine In.", field: "table-number" };
  }
  if (!["cash", "qris"].includes(state.payment)) {
    return { valid: false, message: "Pilih metode pembayaran terlebih dahulu." };
  }
  if (state.payment === "qris" && !state.orderDraft.qrisConfirmed) {
    return {
      valid: false,
      message: "Konfirmasikan pembayaran QRIS sudah diterima.",
      field: "qris-confirmed",
    };
  }
  if (state.payment === "cash" && cashReceivedValue() < calculateOrderTotal()) {
    const shortage = calculateOrderTotal() - cashReceivedValue();
    return {
      valid: false,
      message: `Uang tunai kurang ${formatIDR(shortage)}.`,
      field: "cash-received",
    };
  }
  for (const item of state.cart) {
    const menu = state.menus.find((entry) => entry.id === item.menu_id);
    if (!menu || !menu.is_available) {
      return { valid: false, message: `${item.name} sudah tidak tersedia.` };
    }
    if (!Number.isInteger(item.qty) || item.qty < 1) {
      return { valid: false, message: `Jumlah ${item.name} minimal satu.` };
    }
    if (item.qty > menu.stock) {
      return { valid: false, message: `Stok ${item.name} hanya tersisa ${menu.stock}.` };
    }
    if (!Number.isFinite(item.price) || item.price < 0 || !item.menu_id) {
      return { valid: false, message: `Data ${item.name} tidak valid. Muat ulang katalog.` };
    }
  }
  if (calculateOrderTotal() <= 0) {
    return { valid: false, message: "Total pembayaran harus lebih dari nol." };
  }
  return { valid: true, message: "Pesanan siap dibuat." };
}

function buildOrderPayload() {
  return {
    customer_name: state.orderDraft.customerName.trim(),
    order_type: state.orderType,
    table_number: state.orderType === "dine_in" ? state.orderDraft.tableNumber.trim() : "",
    notes: state.orderDraft.notes.trim(),
    payment_method: state.payment,
    cash_received: state.payment === "cash" ? cashReceivedValue() : 0,
    payment_confirmed: state.payment === "qris" ? Boolean(state.orderDraft.qrisConfirmed) : true,
    client_request_id: state.orderRequestId,
    items: state.cart.map(({ menu_id, qty, notes }) => ({
      menu_id,
      qty,
      notes: notes || "",
    })),
  };
}

function updateOrderSubmitState() {
  const button = $("#createOrderButton");
  const hint = $("#checkout-requirement");
  if (!button) return;
  const validation = validateOrder();
  button.disabled = state.orderSubmitting || !validation.valid;
  if (!state.orderSubmitting) {
    button.innerHTML = `${icon("receipt", 17)} Buat Pesanan · ${formatIDR(calculateOrderTotal())}`;
  }
  if (hint) {
    hint.textContent = validation.valid ? "Pesanan siap disimpan secara aman." : validation.message;
    hint.classList.toggle("ready", validation.valid);
  }
  const change = $("#cash-change");
  if (change) change.textContent = formatIDR(calculateCashChange());
}

function renderCart() {
  const root = $("#cart-panel");
  if (!root) return;
  const count = state.cart.reduce((sum, item) => sum + item.qty, 0);
  const total = calculateOrderTotal();
  const paymentHint = !state.payment
    ? "Pilih metode pembayaran untuk melanjutkan."
    : state.payment === "qris"
      ? "Konfirmasi pembayaran QRIS sudah diterima sebelum menyimpan transaksi."
      : "Masukkan nominal uang yang diterima untuk menghitung kembalian.";
  const validation = validateOrder();
  const cashPayment = state.payment === "cash"
    ? `<div class="cash-payment-fields"><label><span>Uang diterima</span><input id="cash-received" type="text" inputmode="numeric" autocomplete="off" value="${escapeHTML(state.orderDraft.cashReceived)}" placeholder="Contoh: 50000" aria-describedby="cash-change-hint"></label><div id="cash-change-hint" class="cash-change"><span>Kembalian</span><strong id="cash-change">${formatIDR(calculateCashChange())}</strong></div></div>`
    : "";
  const qrisConfirmation = state.payment === "qris"
    ? `<label class="qris-confirmation"><input id="qris-confirmed" type="checkbox" ${state.orderDraft.qrisConfirmed ? "checked" : ""}><span><b>Pembayaran QRIS sudah diterima</b><small>Centang setelah nominal pada aplikasi pembayaran telah terverifikasi.</small></span></label>`
    : "";

  root.innerHTML = `<form id="order-form" class="order-form" novalidate>
    <header class="order-panel__header">
      <div><span class="eyebrow">Checkout kasir</span><h3>Pesanan baru</h3><p>Periksa data sebelum transaksi disimpan.</p></div>
      <span class="cart-count">${count} item</span>
    </header>
    <div class="order-form__content">
      <section class="order-section order-type-section" aria-labelledby="order-type-heading">
        <div class="order-section__heading"><h4 id="order-type-heading">Jenis pesanan</h4><small>Pilih cara penyajian</small></div>
        <div class="order-mode" role="group" aria-label="Jenis pesanan">
          <button type="button" data-mode="dine_in" class="${state.orderType === "dine_in" ? "active" : ""}" aria-pressed="${state.orderType === "dine_in"}">${icon("table", 16)} Dine In</button>
          <button type="button" data-mode="takeaway" class="${state.orderType === "takeaway" ? "active" : ""}" aria-pressed="${state.orderType === "takeaway"}">${icon("bag", 16)} Takeaway</button>
        </div>
      </section>
      <section class="order-section customer-section" aria-labelledby="customer-heading">
        <div class="order-section__heading"><h4 id="customer-heading">Data pelanggan</h4><small>Nama bersifat opsional</small></div>
        <div class="customer-fields">
          <label class="field-span"><span>Nama pelanggan</span><input id="customer-name" maxlength="60" value="${escapeHTML(state.orderDraft.customerName)}" placeholder="Contoh: Budi" autocomplete="off"></label>
          <label><span>Nomor meja</span><input id="table-number" maxlength="12" value="${escapeHTML(state.orderDraft.tableNumber)}" placeholder="Contoh: 05" ${state.orderType === "takeaway" ? "disabled" : ""}></label>
          <label class="field-span"><span>Catatan umum</span><textarea id="order-notes" maxlength="180" rows="2" placeholder="Tanpa es, pedas, atau catatan lain">${escapeHTML(state.orderDraft.notes)}</textarea></label>
        </div>
      </section>
      <section class="order-section order-items-section" aria-labelledby="items-heading">
        <div class="order-section__heading"><h4 id="items-heading">Item pesanan</h4><small>${count ? `${count} item dipilih` : "Belum ada item"}</small></div>
        <div class="cart-items">${state.cart.length ? state.cart.map((item, index) => `<div class="cart-item">${menuAvatar(item)}<div class="cart-item__copy"><b>${escapeHTML(item.name)}</b><small>${formatIDR(item.price)} per item · ${formatIDR(item.price * item.qty)}</small><div class="qty-control" aria-label="Jumlah ${escapeHTML(item.name)}"><button type="button" data-act="minus" data-index="${index}" aria-label="Kurangi ${escapeHTML(item.name)}">−</button><span>${item.qty}</span><button type="button" data-act="plus" data-index="${index}" aria-label="Tambah ${escapeHTML(item.name)}">+</button></div></div><button type="button" class="cart-remove" data-act="remove" data-index="${index}" aria-label="Hapus ${escapeHTML(item.name)}">${icon("trash", 16)}</button></div>`).join("") : `<div class="empty-cart"><div>${icon("cart", 34)}<b>Keranjang masih kosong</b><small>Pilih menu dari katalog untuk memulai transaksi.</small></div></div>`}</div>
      </section>
      <section class="order-section payment-section" aria-labelledby="payment-heading">
        <div class="order-section__heading"><h4 id="payment-heading">Metode pembayaran</h4><small>Wajib dipilih</small></div>
        <div class="payment-options" role="group" aria-label="Metode pembayaran">
          <button type="button" data-pay="qris" class="${state.payment === "qris" ? "active" : ""}" aria-pressed="${state.payment === "qris"}">${icon("qris", 16)} QRIS</button>
          <button type="button" data-pay="cash" class="${state.payment === "cash" ? "active" : ""}" aria-pressed="${state.payment === "cash"}">${icon("wallet", 16)} Tunai</button>
        </div>
        <p class="payment-hint">${escapeHTML(paymentHint)}</p>
        ${cashPayment}
        ${qrisConfirmation}
      </section>
    </div>
    <footer class="order-actions">
      <div class="order-summary-section" aria-label="Ringkasan pembayaran">
        <div class="summary-line"><span>Subtotal</span><b>${formatIDR(total)}</b></div>
        <div class="summary-line"><span>Biaya layanan</span><b>Rp 0</b></div>
        <div class="summary-line total"><span>Total</span><span>${formatIDR(total)}</span></div>
      </div>
      <p id="checkout-requirement" class="checkout-requirement ${validation.valid ? "ready" : ""}">${escapeHTML(validation.message)}</p>
      <button id="createOrderButton" type="submit" class="button primary wide order-submit" ${validation.valid ? "" : "disabled"}>${icon("receipt", 18)} Buat Pesanan · ${formatIDR(total)}</button>
    </footer>
  </form>`;

  $$(".order-mode button", root).forEach((button) => {
    button.onclick = () => {
      syncOrderDraft();
      state.orderType = button.dataset.mode;
      if (state.orderType === "takeaway") state.orderDraft.tableNumber = "";
      invalidateOrderRequest();
      renderCart();
    };
  });
  $$(".payment-options button", root).forEach((button) => {
    button.onclick = () => {
      syncOrderDraft();
      state.payment = button.dataset.pay;
      if (state.payment !== "cash") state.orderDraft.cashReceived = "";
      if (state.payment !== "qris") state.orderDraft.qrisConfirmed = false;
      invalidateOrderRequest();
      renderCart();
    };
  });
  $$('[data-act]', root).forEach(
    (button) =>
      (button.onclick = () =>
        updateCart(Number(button.dataset.index), button.dataset.act)),
  );
  ["customer-name", "table-number", "order-notes", "cash-received", "qris-confirmed"].forEach((id) => {
    const input = $(`#${id}`, root);
    if (input) {
      input.oninput = () => {
        if (id === "cash-received") input.value = input.value.replace(/[^0-9]/g, "");
        syncOrderDraft();
        updateOrderSubmitState();
      };
    }
  });
  $("#order-form", root).onsubmit = handleCreateOrder;
  if ($("#clear-cart")) $("#clear-cart").disabled = !state.cart.length;
  updateOrderSubmitState();
}

async function handleCreateOrder(event) {
  event?.preventDefault();
  syncOrderDraft();
  if (state.orderSubmitting) return;
  const validation = validateOrder();
  if (!validation.valid) {
    if (validation.field) $(`#${validation.field}`)?.focus();
    toast(validation.message, "warning", "Pesanan belum lengkap");
    updateOrderSubmitState();
    return;
  }

  const button = $("#createOrderButton");
  state.orderSubmitting = true;
  state.orderRequestId ||= createRequestId();
  setLoading(button, true, "Memproses pesanan...");
  try {
    const result = await api("/api/orders", {
      method: "POST",
      body: JSON.stringify(buildOrderPayload()),
    });
    state.cart = [];
    state.orderDraft = { customerName: "", tableNumber: "", notes: "", cashReceived: "", qrisConfirmed: false };
    state.payment = "";
    state.orderType = "dine_in";
    state.orderRequestId = null;
    state.menus = [];
    state.categories = [];
    await ensureCatalog();
    renderMenuGrid();
    renderCart();
    await Promise.all([updateKitchenBadge(), updateNotificationBadge()]);
    toast(
      result.duplicate
        ? `${result.data.order_number} sebelumnya sudah tersimpan.`
        : `${result.data.order_number} telah masuk ke antrean dapur.`,
      result.duplicate ? "info" : "success",
      result.duplicate ? "Duplikasi dicegah" : "Pesanan berhasil dibuat",
    );
    openReceiptModal(result.data, true);
  } catch (error) {
    toast(error.message, "error", "Pesanan gagal dibuat", { duration: 9000 });
  } finally {
    state.orderSubmitting = false;
    if (button?.isConnected) {
      setLoading(button, false);
      updateOrderSubmitState();
    }
  }
}

function updateCart(index, action) {
  syncOrderDraft();
  invalidateOrderRequest();
  const item = state.cart[index];
  if (!item) return;
  const menu = state.menus.find((entry) => entry.id === item.menu_id);
  if (action === "remove") state.cart.splice(index, 1);
  if (action === "minus") {
    item.qty -= 1;
    if (item.qty <= 0) state.cart.splice(index, 1);
  }
  if (action === "plus") {
    if (!menu || item.qty >= menu.stock) {
      toast("Stok menu tidak mencukupi", "error");
      return;
    }
    item.qty += 1;
  }
  renderCart();
}

function openReceiptModal(order, created = false) {
  const root = $("#modal-root");
  const statusText = statusLabel(order.status);
  root.innerHTML = `<div class="modal-backdrop receipt-backdrop" data-modal-backdrop><div class="modal receipt-modal" role="dialog" aria-modal="true" aria-labelledby="receipt-title"><div class="receipt-brand"><div class="brand-mark"><span>5</span></div><div><span class="eyebrow">Warkop Jati Lima Rasuna</span><h2 id="receipt-title">${created ? "Pesanan berhasil dibuat" : "Detail pesanan"}</h2></div></div><button type="button" class="icon-button modal-close" data-close-receipt aria-label="Tutup struk">${icon("close")}</button><div class="receipt-number"><span>Nomor pesanan</span><strong>${escapeHTML(order.order_number)}</strong><small>${dateTime(order.created_at)}</small></div><div class="receipt-status-row"><span>${statusBadge(order.status)}</span><small>${created ? "Sudah masuk ke antrean dapur" : "Status transaksi saat ini"}</small></div><div class="receipt-meta"><span><small>Pelanggan</small><b>${escapeHTML(order.customer_name)}</b></span><span><small>Jenis</small><b>${orderTypeLabel(order.order_type)}${order.table_number ? `, Meja ${escapeHTML(order.table_number)}` : ""}</b></span><span><small>Pembayaran</small><b>${escapeHTML(order.payment_method.toUpperCase())}${order.payment?.method === "cash" ? ` · Kembali ${formatIDR(order.payment.change_amount)}` : " · Terkonfirmasi"}</b></span></div><div class="receipt-items">${order.items.map((item) => `<div><span>${item.qty}x ${escapeHTML(item.menu_name)}</span><b>${formatIDR(item.subtotal)}</b></div>`).join("")}</div><div class="receipt-total"><span>Total</span><strong>${formatIDR(order.total)}</strong></div><p class="receipt-note">${created ? `Transaksi tersimpan dengan status ${escapeHTML(statusText)}. Stok telah diperbarui dan dapur telah menerima notifikasi.` : `Status saat ini: ${escapeHTML(statusText)}.`}</p><div class="modal-footer receipt-actions"><button id="receipt-new-order" type="button" class="button ghost">Buat pesanan baru</button><button id="receipt-reports" type="button" class="button ghost">Lihat detail</button><button id="receipt-kitchen" type="button" class="button ghost">Buka antrean dapur</button><button id="print-receipt" type="button" class="button primary">${icon("printer", 16)} Cetak struk</button></div></div></div>`;
  document.body.classList.add("modal-open");
  $$('[data-close-receipt]', root).forEach(
    (button) => (button.onclick = closeModal),
  );
  $("[data-modal-backdrop]", root).onclick = (event) => {
    if (event.target === event.currentTarget) closeModal();
  };
  $("#receipt-new-order", root).onclick = () => {
    closeModal();
    navigate("orders");
  };
  $("#receipt-reports", root).onclick = async () => {
    closeModal();
    await navigate("reports");
    if (order.id) {
      const result = await api(`/api/orders/${order.id}`);
      openReceiptModal(result.data, false);
    }
  };
  $("#receipt-kitchen", root).onclick = () => {
    closeModal();
    navigate("kitchen");
  };
  $("#print-receipt", root).onclick = () => window.print();
  setTimeout(() => $("#receipt-new-order", root)?.focus(), 0);
}

async function renderKitchen() {
  clearInterval(state.kitchenTimer);
  state.kitchenTimer = null;
  const root = $("#page-content");
  root.innerHTML = `<div class="kitchen-toolbar"><div><div class="auto-refresh"><span class="live-dot"></span> Sinkron otomatis setiap 12 detik</div><small id="kitchen-updated" class="muted">Menyiapkan data...</small></div><button id="refresh-kitchen" type="button" class="button ghost compact">${icon("refresh", 15)} Muat ulang</button></div><div id="kitchen-board" class="kitchen-board"></div>`;
  let loading = false;
  const load = async (showFeedback = false) => {
    if (loading) return;
    loading = true;
    const button = $("#refresh-kitchen");
    if (showFeedback) setLoading(button, true, "Memuat...");
    try {
      const result = await api(
        "/api/kitchen-queue",
      );
      renderKitchenBoard(result.data);
      state.kitchenCount = result.data.length;
      $("#kitchen-updated").textContent =
        `Terakhir diperbarui ${new Intl.DateTimeFormat("id-ID", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        }).format(new Date())}`;
      renderNav();
    } catch (error) {
      $("#kitchen-board").innerHTML =
        `<div class="card empty-state kitchen-error">${icon("alert", 38)}<h3>Antrean gagal dimuat</h3><p>${escapeHTML(error.message)}</p><button id="retry-kitchen" type="button" class="button primary compact">Coba lagi</button></div>`;
      $("#retry-kitchen")?.addEventListener("click", () => load(true));
      if (showFeedback) toast(error.message, "error");
    } finally {
      loading = false;
      if (showFeedback && button?.isConnected) setLoading(button, false);
    }
  };
  await load();
  $("#refresh-kitchen").onclick = () => load(true);
  state.kitchenTimer = setInterval(() => load(false), 12000);
}

function renderKitchenBoard(orders) {
  const groups = { new: [], preparing: [], ready: [] };
  orders.forEach((order) => groups[order.status]?.push(order));
  const configs = [
    ["new", "Pesanan Baru", "#5275c9"],
    ["preparing", "Sedang Dibuat", "#e7a82d"],
    ["ready", "Siap Diambil", "#5e9d6a"],
  ];
  $("#kitchen-board").innerHTML = configs
    .map(
      ([key, label, color]) =>
        `<section class="kanban-column" aria-labelledby="column-${key}"><div class="kanban-head"><h3 id="column-${key}"><i class="legend-dot" style="background:${color}"></i>${label}</h3><span>${groups[key].length}</span></div>${groups[key].length ? groups[key].map((order) => kitchenCard(order)).join("") : `<div class="empty-state kanban-empty">${icon("check", 30)}<p>Tidak ada pesanan</p></div>`}</section>`,
    )
    .join("");
  $$("[data-status-action]").forEach((button) => {
    button.onclick = () =>
      changeOrderStatus(
        Number(button.dataset.id),
        button.dataset.statusAction,
        button,
      );
  });
}

function kitchenCard(order) {
  const createdAt = parseLocalDateTime(order.created_at);
  const minutes = createdAt
    ? Math.max(0, Math.floor((Date.now() - createdAt.getTime()) / 60000))
    : 0;
  const urgent = minutes > 20 && order.status !== "ready";
  const actions = [];
  if (
    order.status === "new" &&
    (state.user.role === "owner" || state.user.role === "kitchen")
  ) {
    actions.push(
      `<button type="button" class="button primary" data-id="${order.id}" data-status-action="preparing">Mulai buat</button>`,
    );
  }
  if (
    order.status === "new" &&
    (state.user.role === "owner" || state.user.role === "cashier")
  ) {
    actions.push(
      `<button type="button" class="button ghost cancel-order" data-id="${order.id}" data-status-action="cancelled">Batalkan</button>`,
    );
  }
  if (
    order.status === "preparing" &&
    (state.user.role === "owner" || state.user.role === "kitchen")
  ) {
    actions.push(
      `<button type="button" class="button primary" data-id="${order.id}" data-status-action="ready">Tandai siap</button>`,
    );
  }
  if (
    order.status === "ready" &&
    (state.user.role === "owner" || state.user.role === "cashier")
  ) {
    actions.push(
      `<button type="button" class="button secondary" data-id="${order.id}" data-status-action="completed">Selesaikan</button>`,
    );
  }
  return `<article class="order-card ${urgent ? "urgent" : ""}"><div class="order-card-head"><div><h4>${escapeHTML(order.order_number)}</h4><span class="order-time">${timeOnly(order.created_at)} · ${minutes} menit</span></div>${urgent ? `<span class="status-badge status-cancelled">Perlu perhatian</span>` : ""}</div><div class="order-location">${icon(order.order_type === "dine_in" ? "table" : "bag", 14)} ${orderTypeLabel(order.order_type)}${order.table_number ? ` · Meja ${escapeHTML(order.table_number)}` : ""} · ${escapeHTML(order.customer_name)}</div><div class="order-items-list">${order.items
    .map(
      (item) =>
        `<div><span><b>${item.qty}x</b> ${escapeHTML(item.menu_name)}</span><span>${item.notes ? escapeHTML(item.notes) : ""}</span></div>`,
    )
    .join(
      "",
    )}</div>${order.notes ? `<div class="order-note"><b>Catatan</b>${escapeHTML(order.notes)}</div>` : ""}<div class="order-card-actions">${actions.join("")}</div></article>`;
}

async function changeOrderStatus(id, status, button) {
  if (status === "cancelled") {
    const confirmed = await openConfirmModal({
      title: "Batalkan pesanan?",
      message:
        "Pesanan akan dikeluarkan dari antrean dan stok item dikembalikan.",
      confirmLabel: "Batalkan pesanan",
      danger: true,
    });
    if (!confirmed) return;
  }
  setLoading(button, true, "Memproses...");
  try {
    await api(`/api/orders/${id}/status`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
    toast(`Pesanan diubah menjadi ${statusLabel(status)}`);
    await renderKitchen();
    updateKitchenBadge();
  } catch (error) {
    toast(error.message, "error");
    if (button?.isConnected) setLoading(button, false);
  }
}

function relativeTime(value) {
  const parsed = parseLocalDateTime(value);
  if (!parsed) return "Waktu tidak tersedia";
  const seconds = Math.max(0, Math.round((Date.now() - parsed.getTime()) / 1000));
  if (seconds < 45) return "Baru saja";
  if (seconds < 3600) return `${Math.floor(seconds / 60)} menit lalu`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} jam lalu`;
  if (seconds < 172800) return "Kemarin";
  return dateTime(value);
}

function notificationGroup(value) {
  const parsed = parseLocalDateTime(value);
  if (!parsed) return "Sebelumnya";
  const today = new Date();
  const dateOnly = new Date(parsed.getFullYear(), parsed.getMonth(), parsed.getDate());
  const todayOnly = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  const diffDays = Math.round((todayOnly - dateOnly) / 86400000);
  if (Date.now() - parsed.getTime() < 60 * 60 * 1000) return "Baru";
  if (diffDays === 0) return "Hari ini";
  if (diffDays === 1) return "Kemarin";
  return "Sebelumnya";
}

function notificationVisual(type = "system_info") {
  const map = {
    order_new: { icon: "receipt", tone: "order", label: "Pesanan" },
    order_created: { icon: "check", tone: "success", label: "Pesanan" },
    order_processing: { icon: "kitchen", tone: "kitchen", label: "Dapur" },
    order_ready: { icon: "kitchen", tone: "success", label: "Dapur" },
    order_completed: { icon: "check", tone: "success", label: "Pesanan" },
    order_cancelled: { icon: "alert", tone: "error", label: "Pesanan" },
    stock_low: { icon: "package", tone: "warning", label: "Stok" },
    transaction_error: { icon: "alert", tone: "error", label: "Transaksi" },
    payment_received: { icon: "wallet", tone: "success", label: "Pembayaran" },
    order_status: { icon: "info", tone: "info", label: "Status" },
    system_info: { icon: "info", tone: "info", label: "Sistem" },
  };
  return map[type] || map.system_info;
}

async function renderNotifications() {
  const root = $("#page-content");
  root.innerHTML = `<section class="notification-center"><div class="notification-center-header"><div><span class="eyebrow">Pusat informasi</span><h2>Notifikasi</h2><p id="notification-summary">Memuat notifikasi...</p></div><div class="notification-header-actions"><button id="mark-all-read" type="button" class="button ghost compact">${icon("check", 15)} Tandai semua dibaca</button></div></div><div class="notification-toolbar"><div class="segmented-control" role="group" aria-label="Filter notifikasi"><button type="button" data-notification-filter="unread" class="${state.notificationFilter === "unread" ? "active" : ""}">Belum dibaca</button><button type="button" data-notification-filter="all" class="${state.notificationFilter === "all" ? "active" : ""}">Lihat semua</button></div></div><div id="notification-list" class="notification-list"><div class="card page-loading"><div class="skeleton"></div></div></div></section>`;

  const load = async () => {
    const unread = state.notificationFilter === "unread" ? "&unread=1" : "";
    const result = await api(`/api/notifications?limit=100${unread}`);
    await updateNotificationBadge();
    renderNotificationList(result.data);
    const summary = $("#notification-summary");
    if (summary) summary.textContent = `${state.notificationCount} belum dibaca`;
    const markAll = $("#mark-all-read");
    if (markAll) markAll.disabled = state.notificationCount === 0;
  };

  $$('[data-notification-filter]').forEach((button) => {
    button.onclick = async () => {
      state.notificationFilter = button.dataset.notificationFilter;
      await renderNotifications();
    };
  });
  $("#mark-all-read").onclick = async () => {
    const button = $("#mark-all-read");
    setLoading(button, true, "Menyimpan...");
    try {
      const result = await api("/api/notifications/read-all", { method: "PUT", body: "{}" });
      state.notificationCount = 0;
      await updateNotificationBadge();
      await load();
      toast(result.message, "success", "Notifikasi diperbarui");
    } catch (error) {
      toast(error.message, "error", "Notifikasi gagal diperbarui");
    } finally {
      if (button?.isConnected) {
        setLoading(button, false);
        button.disabled = state.notificationCount === 0;
      }
    }
  };
  await load();
}

function renderNotificationList(notifications) {
  const root = $("#notification-list");
  if (!notifications.length) {
    root.innerHTML = `<div class="card empty-state notification-empty">${icon("bell", 40)}<h3>Tidak ada notifikasi</h3><p>${state.notificationFilter === "unread" ? "Semua informasi terbaru sudah dibaca." : "Riwayat notifikasi belum tersedia."}</p></div>`;
    return;
  }
  const groups = new Map();
  for (const item of notifications) {
    const group = notificationGroup(item.created_at);
    if (!groups.has(group)) groups.set(group, []);
    groups.get(group).push(item);
  }
  const order = ["Baru", "Hari ini", "Kemarin", "Sebelumnya"];
  root.innerHTML = order
    .filter((group) => groups.has(group))
    .map((group) => `<section class="notification-group"><h3>${group}</h3><div>${groups.get(group).map((item) => {
      const visual = notificationVisual(item.type);
      return `<button type="button" class="notification-item ${item.read_at ? "read" : "unread"}" data-notification-id="${item.id}" data-order-id="${item.order_id || ""}" data-target-page="${escapeHTML(item.target_page)}"><span class="notification-icon tone-${visual.tone}">${icon(visual.icon, 18)}</span><span class="notification-copy"><span><b>${escapeHTML(item.title)}</b>${item.read_at ? "" : '<i aria-label="Belum dibaca"></i>'}</span><small>${escapeHTML(item.message)}</small><em><span>${escapeHTML(visual.label)}</span>${relativeTime(item.created_at)}${item.order_number ? ` · ${escapeHTML(item.order_number)}` : ""}</em></span><span class="notification-action">Buka ${icon("chevron", 15)}</span></button>`;
    }).join("")}</div></section>`)
    .join("");
  $$('[data-notification-id]', root).forEach((button) => {
    button.onclick = () => openNotification(button);
  });
}

async function openNotification(button) {
  if (button.dataset.loading === "1") return;
  button.dataset.loading = "1";
  button.disabled = true;
  const id = Number(button.dataset.notificationId);
  const orderId = Number(button.dataset.orderId || 0);
  const target = button.dataset.targetPage;
  try {
    const wasUnread = button.classList.contains("unread");
    await api(`/api/notifications/${id}/read`, {
      method: "PUT",
      body: "{}",
    });
    if (wasUnread) state.notificationCount = Math.max(0, state.notificationCount - 1);
    await updateNotificationBadge();
    if (target && canAccessPage(target)) {
      await navigate(target);
      if (orderId && target === "reports") {
        const result = await api(`/api/orders/${orderId}`);
        openReceiptModal(result.data, false);
      }
    } else {
      button.classList.remove("unread");
      button.classList.add("read");
      button.disabled = false;
      delete button.dataset.loading;
    }
  } catch (error) {
    button.disabled = false;
    delete button.dataset.loading;
    toast(error.message, "error", "Notifikasi tidak dapat dibuka");
  }
}

async function renderMenuAdmin() {
  state.menus = [];
  state.categories = [];
  await ensureCatalog();
  $("#page-content").innerHTML =
    `<div class="toolbar"><div class="search-box">${icon("search")}<input id="admin-search" placeholder="Cari menu atau kategori..." aria-label="Cari menu yang dikelola"></div><button id="add-menu" type="button" class="button primary compact">${icon("plus", 15)} Tambah menu</button></div><div id="menu-admin-grid" class="menu-admin-grid"></div>`;
  renderAdminCards();
  $("#admin-search").oninput = (event) =>
    renderAdminCards(event.target.value.toLowerCase());
  $("#add-menu").onclick = () => openMenuModal();
}

function renderAdminCards(search = "") {
  const filtered = state.menus.filter(
    (menu) =>
      !search || `${menu.name} ${menu.category}`.toLowerCase().includes(search),
  );
  $("#menu-admin-grid").innerHTML = filtered.length
    ? filtered
        .map(
          (menu) =>
            `<article class="card admin-menu-card"><div class="menu-art art-${safeAccent(menu.accent)}"><span class="food-mark">${escapeHTML(menu.initials)}</span><span class="menu-category-badge">${escapeHTML(menu.category)}</span></div><div class="admin-menu-head"><div><h3>${escapeHTML(menu.name)}</h3><small class="muted">${menu.is_available ? "Tersedia untuk dipesan" : "Sedang dinonaktifkan"}</small></div><i class="availability ${menu.is_available ? "" : "off"}" title="${menu.is_available ? "Tersedia" : "Tidak tersedia"}"></i></div><p>${escapeHTML(menu.description) || "Belum ada deskripsi menu."}</p><div class="admin-menu-stats"><div><small>Harga</small><b>${formatIDR(menu.price)}</b></div><div><small>Stok</small><b class="${menu.stock <= 5 ? "stock-warning" : ""}">${menu.stock} porsi</b></div></div><div class="card-actions"><button type="button" class="button secondary" data-edit="${menu.id}">${icon("edit", 14)} Edit</button><button type="button" class="button danger" data-delete="${menu.id}" aria-label="Hapus ${escapeHTML(menu.name)}">${icon("trash", 14)}</button></div></article>`,
        )
        .join("")
    : `<div class="card empty-state admin-empty">${icon("search", 40)}<h3>Menu tidak ditemukan</h3><p>Gunakan kata kunci lain atau tambahkan menu baru.</p></div>`;
  $$("[data-edit]").forEach((button) => {
    button.onclick = () =>
      openMenuModal(
        state.menus.find((menu) => menu.id === Number(button.dataset.edit)),
      );
  });
  $$("[data-delete]").forEach((button) => {
    button.onclick = () => deleteMenu(Number(button.dataset.delete));
  });
}

function openMenuModal(menu = null) {
  const isEdit = Boolean(menu);
  const root = $("#modal-root");
  const accents = [
    ["amber", "Kuning kopi"],
    ["brown", "Cokelat"],
    ["cream", "Krem"],
    ["green", "Hijau"],
    ["rose", "Rosé"],
    ["lime", "Lime"],
    ["red", "Merah"],
    ["orange", "Oranye"],
    ["navy", "Biru navy"],
    ["yellow", "Kuning cerah"],
    ["gold", "Emas"],
    ["purple", "Ungu"],
  ];
  root.innerHTML = `<div class="modal-backdrop" data-modal-backdrop><form id="menu-form" class="modal menu-modal" role="dialog" aria-modal="true" aria-labelledby="menu-modal-title"><div class="modal-header"><div><span class="eyebrow">Katalog menu</span><h2 id="menu-modal-title">${isEdit ? "Edit menu" : "Tambah menu baru"}</h2><p>Perubahan akan langsung tersimpan ke database SQLite.</p></div><button type="button" class="icon-button" data-close aria-label="Tutup formulir">${icon("close")}</button></div><div class="menu-form-layout"><div class="form-grid"><label class="field full"><span>Nama menu</span><input name="name" maxlength="80" required value="${escapeHTML(menu?.name || "")}" placeholder="Contoh: Kopi Susu Jati"></label><label class="field"><span>Kategori</span><select name="category_id">${state.categories.map((category) => `<option value="${category.id}" ${menu?.category_id === category.id ? "selected" : ""}>${escapeHTML(category.name)}</option>`).join("")}</select></label><label class="field"><span>Inisial visual</span><input name="initials" maxlength="3" value="${escapeHTML(menu?.initials || "JL")}" placeholder="JL"></label><label class="field"><span>Harga</span><input name="price" type="number" min="0" max="10000000" required value="${menu?.price ?? 0}"></label><label class="field"><span>Stok</span><input name="stock" type="number" min="0" max="9999" required value="${menu?.stock ?? 0}"></label><label class="field full"><span>Warna kartu</span><select name="accent">${accents.map(([value, label]) => `<option value="${value}" ${safeAccent(menu?.accent) === value ? "selected" : ""}>${label}</option>`).join("")}</select></label><label class="field full"><span>Deskripsi</span><textarea name="description" maxlength="240" placeholder="Jelaskan komposisi atau karakter menu">${escapeHTML(menu?.description || "")}</textarea></label></div><aside class="menu-preview-wrap"><span class="field-caption">Pratinjau kartu</span><div id="menu-preview" class="menu-preview"></div><div class="switch-row"><button type="button" id="availability-switch" class="switch ${menu?.is_available !== 0 ? "on" : ""}" role="switch" aria-checked="${menu?.is_available !== 0}"></button><span>Menu tersedia untuk dipesan</span></div></aside></div><div class="modal-footer"><button type="button" class="button ghost" data-close>Batal</button><button id="save-menu" class="button primary" type="submit">${isEdit ? "Simpan perubahan" : "Tambah menu"}</button></div></form></div>`;
  document.body.classList.add("modal-open");
  let available = menu?.is_available !== 0;
  const form = $("#menu-form", root);
  const updatePreview = () => {
    const data = new FormData(form);
    const name = String(data.get("name") || "Nama menu");
    const initialsValue = String(
      data.get("initials") || initials(name) || "JL",
    );
    const accent = safeAccent(String(data.get("accent") || "amber"));
    const price = Number(data.get("price") || 0);
    $("#menu-preview", root).innerHTML =
      `<div class="menu-art art-${accent}"><span class="food-mark">${escapeHTML(initialsValue.slice(0, 3).toUpperCase())}</span></div><h4>${escapeHTML(name)}</h4><strong>${formatIDR(price)}</strong>`;
  };
  $("#availability-switch", root).onclick = (event) => {
    available = !available;
    event.currentTarget.classList.toggle("on", available);
    event.currentTarget.setAttribute("aria-checked", String(available));
  };
  $$("[data-close]", root).forEach((button) => (button.onclick = closeModal));
  $("[data-modal-backdrop]", root).onclick = (event) => {
    if (event.target === event.currentTarget) closeModal();
  };
  form.oninput = updatePreview;
  form.onchange = updatePreview;
  updatePreview();
  form.onsubmit = async (event) => {
    event.preventDefault();
    const button = $("#save-menu", root);
    setLoading(button, true, "Menyimpan...");
    const formData = new FormData(event.currentTarget);
    const body = Object.fromEntries(formData.entries());
    body.price = Number(body.price);
    body.stock = Number(body.stock);
    body.category_id = Number(body.category_id);
    body.is_available = available;
    body.initials = String(body.initials || initials(body.name)).toUpperCase();
    try {
      await api(isEdit ? `/api/menus/${menu.id}` : "/api/menus", {
        method: isEdit ? "PUT" : "POST",
        body: JSON.stringify(body),
      });
      closeModal();
      toast(isEdit ? "Menu berhasil diperbarui" : "Menu berhasil ditambahkan");
      await renderMenuAdmin();
    } catch (error) {
      toast(error.message, "error");
      if (button?.isConnected) setLoading(button, false);
    }
  };
  setTimeout(() => form.elements.name.focus(), 0);
}

async function deleteMenu(id) {
  const menu = state.menus.find((item) => item.id === id);
  if (!menu) {
    toast("Menu tidak ditemukan", "error");
    return;
  }
  const confirmed = await openConfirmModal({
    title: `Hapus ${menu.name}?`,
    message:
      "Jika menu sudah pernah dipesan, sistem akan menonaktifkannya agar riwayat transaksi tetap aman.",
    confirmLabel: "Hapus menu",
    danger: true,
  });
  if (!confirmed) return;
  try {
    const result = await api(`/api/menus/${id}`, { method: "DELETE" });
    toast(result.message);
    await renderMenuAdmin();
  } catch (error) {
    toast(error.message, "error");
  }
}

async function renderReports() {
  $("#page-content").innerHTML =
    `<div class="report-toolbar card"><div class="range-presets" role="group" aria-label="Pilihan rentang cepat"><button type="button" data-range="7">7 hari</button><button type="button" data-range="30">30 hari</button><button type="button" data-range="month">Bulan ini</button></div><div class="report-filters"><label><span>Tanggal mulai</span><input id="report-start" type="date" value="${escapeHTML(state.reportStart)}"></label><label><span>Tanggal akhir</span><input id="report-end" type="date" value="${escapeHTML(state.reportEnd)}"></label><button id="apply-report" type="button" class="button primary compact">Terapkan filter</button><button id="export-report" type="button" class="button ghost compact">${icon("download", 15)} Export CSV</button></div></div><div id="report-content"><div class="skeleton" style="height:180px"></div></div>`;

  const load = async (showToast = false) => {
    const startValue = $("#report-start").value;
    const endValue = $("#report-end").value;
    if (!startValue || !endValue) {
      toast("Tanggal mulai dan akhir wajib diisi", "error");
      return;
    }
    if (startValue > endValue) {
      toast("Tanggal mulai tidak boleh melewati tanggal akhir", "error");
      $("#report-start").focus();
      return;
    }
    state.reportStart = startValue;
    state.reportEnd = endValue;
    const button = $("#apply-report");
    setLoading(button, true, "Memuat...");
    try {
      const result = await api(
        `/api/reports?start=${encodeURIComponent(state.reportStart)}&end=${encodeURIComponent(state.reportEnd)}`,
      );
      renderReportData(result);
      if (showToast) toast("Laporan berhasil diperbarui");
    } catch (error) {
      $("#report-content").innerHTML =
        `<div class="card empty-state">${icon("alert", 38)}<h3>Laporan gagal dimuat</h3><p>${escapeHTML(error.message)}</p></div>`;
      toast(error.message, "error");
    } finally {
      if (button?.isConnected) setLoading(button, false);
    }
  };

  $$("[data-range]").forEach((button) => {
    button.onclick = async () => {
      const today = new Date();
      let startDate = new Date(today);
      if (button.dataset.range === "7") startDate.setDate(today.getDate() - 6);
      if (button.dataset.range === "30")
        startDate.setDate(today.getDate() - 29);
      if (button.dataset.range === "month") startDate.setDate(1);
      $("#report-start").value = localDateValue(startDate);
      $("#report-end").value = localDateValue(today);
      $$("[data-range]").forEach((item) =>
        item.classList.toggle("active", item === button),
      );
      state.reportPage = 1;
      await load();
    };
  });
  await load();
  $("#apply-report").onclick = () => {
    state.reportPage = 1;
    load(true);
  };
  $("#export-report").onclick = downloadReportCSV;
}

function renderReportData(result) {
  const summary = result.summary;
  const totalPayment = (summary.qris_count || 0) + (summary.cash_count || 0);
  const qrisShare = totalPayment
    ? Math.round((summary.qris_count / totalPayment) * 100)
    : 0;
  const totalRows = result.data.length;
  const totalPages = Math.max(1, Math.ceil(totalRows / state.reportPageSize));
  state.reportPage = Math.min(Math.max(1, state.reportPage), totalPages);
  const startIndex = (state.reportPage - 1) * state.reportPageSize;
  const pageRows = result.data.slice(
    startIndex,
    startIndex + state.reportPageSize,
  );
  const rows = pageRows.length
    ? pageRows
        .map(
          (order) =>
            `<tr><td data-label="Nomor" class="order-id"><button type="button" class="order-detail-link" data-order-detail="${order.id}">${escapeHTML(order.order_number)}</button></td><td data-label="Pelanggan">${escapeHTML(order.customer_name)}</td><td data-label="Jenis">${orderTypeLabel(order.order_type)}${order.table_number ? ` / Meja ${escapeHTML(order.table_number)}` : ""}</td><td data-label="Status">${statusBadge(order.status)}</td><td data-label="Pembayaran"><span class="payment-chip">${escapeHTML(order.payment_method.toUpperCase())}</span></td><td data-label="Total"><b>${formatIDR(order.total)}</b></td><td data-label="Waktu">${dateTime(order.created_at)}</td></tr>`,
        )
        .join("")
    : `<tr class="empty-data-row"><td colspan="7"><div class="empty-state report-empty">${icon("report", 34)}<h3>Belum ada transaksi</h3><p>Tidak ditemukan transaksi pada rentang tanggal ini.</p></div></td></tr>`;
  const visibleStart = totalRows ? startIndex + 1 : 0;
  const visibleEnd = Math.min(startIndex + pageRows.length, totalRows);
  $("#report-content").innerHTML =
    `<div class="grid report-summary">${reportStat("Total pendapatan", formatIDR(summary.revenue), "revenue", "tone-green")}${reportStat("Total transaksi", String(summary.transactions || 0), "receipt", "tone-amber")}${reportStat("Rata-rata transaksi", formatIDR(Math.round(summary.average || 0)), "average", "tone-blue")}${reportStat("Proporsi QRIS", `${qrisShare}%`, "qris", "tone-red")}</div><div class="card table-card report-table-card"><div class="card-header"><div><span class="eyebrow">Rincian transaksi</span><h3>${humanDate(state.reportStart)} sampai ${humanDate(state.reportEnd)}</h3><p>Transaksi dibatalkan tetap tampil untuk kebutuhan audit, tetapi tidak dihitung sebagai pendapatan.</p></div><span class="result-count">${totalRows} data</span></div><div class="table-scroll"><table class="data-table report-table"><thead><tr><th>Nomor</th><th>Pelanggan</th><th>Jenis</th><th>Status</th><th>Pembayaran</th><th>Total</th><th>Waktu</th></tr></thead><tbody>${rows}</tbody></table></div><div class="pagination-bar"><span>Menampilkan ${visibleStart}-${visibleEnd} dari ${totalRows} transaksi</span><div class="pagination-controls" aria-label="Navigasi halaman laporan"><button id="report-prev" type="button" class="button ghost compact" ${state.reportPage <= 1 ? "disabled" : ""}>Sebelumnya</button><strong>Halaman ${state.reportPage} / ${totalPages}</strong><button id="report-next" type="button" class="button ghost compact" ${state.reportPage >= totalPages ? "disabled" : ""}>Berikutnya</button></div></div></div>`;
  $$('[data-order-detail]').forEach((button) => {
    button.onclick = async () => {
      setLoading(button, true, "Memuat...");
      try {
        const result = await api(`/api/orders/${Number(button.dataset.orderDetail)}`);
        openReceiptModal(result.data, false);
      } catch (error) {
        toast(error.message, "error");
        if (button?.isConnected) setLoading(button, false);
      }
    };
  });
  $("#report-prev").onclick = () => {
    if (state.reportPage <= 1) return;
    state.reportPage -= 1;
    renderReportData(result);
    $(".report-table-card")?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  };
  $("#report-next").onclick = () => {
    if (state.reportPage >= totalPages) return;
    state.reportPage += 1;
    renderReportData(result);
    $(".report-table-card")?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  };
}

function reportStat(label, value, iconName, tone) {
  return `<div class="card small-stat ${tone}"><div><small>${label}</small><strong>${value}</strong></div><span class="icon-tile">${icon(iconName, 18)}</span></div>`;
}

async function downloadReportCSV() {
  const button = $("#export-report");
  if (
    !state.reportStart ||
    !state.reportEnd ||
    state.reportStart > state.reportEnd
  ) {
    toast("Periksa kembali rentang tanggal laporan", "error");
    return;
  }
  setLoading(button, true, "Menyiapkan CSV...");
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), API_TIMEOUT_MS);
    let response;
    try {
      response = await fetch(
        apiUrl(
          `/api/reports.csv?start=${encodeURIComponent(state.reportStart)}&end=${encodeURIComponent(state.reportEnd)}`,
        ),
        {
          signal: controller.signal,
          headers: {
            Accept: "text/csv",
            Authorization: `Bearer ${state.token}`,
          },
        },
      );
    } finally {
      clearTimeout(timeoutId);
    }
    if (response.status === 401) {
      logout(false);
      throw new Error("Sesi berakhir. Silakan login kembali.");
    }
    if (!response.ok) {
      let message = "Gagal membuat CSV";
      try {
        const payload = await response.json();
        message = payload.message || message;
      } catch {}
      throw new Error(message);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `laporan-${state.reportStart}-${state.reportEnd}.csv`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast("File laporan CSV berhasil dibuat");
  } catch (error) {
    toast(error.message, "error");
  } finally {
    if (button?.isConnected) setLoading(button, false);
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  setupLogin();
  updateDatabaseHealth();
  document.addEventListener("click", (event) => {
    if (
      !event.target.closest(".profile-wrap") &&
      !event.target.closest(".mobile-profile-menu") &&
      !event.target.closest("#mobile-profile")
    ) {
      closeFloatingMenus();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if ($("#modal-root")?.children.length) {
      const confirmCancel = $("[data-confirm-cancel]");
      if (confirmCancel) confirmCancel.click();
      else closeModal();
    }
    closeFloatingMenus();
    setSidebar(false);
  });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && state.token) {
      updateKitchenBadge();
      updateNotificationBadge();
    }
  });

  if (state.token && !state.user) {
    state.token = "";
    storageRemove("jati_token");
  }

  if (state.token && state.user) {
    try {
      const result = await api("/api/me");
      state.user = result.user;
      storageSet("jati_user", JSON.stringify(state.user));
      startApp();
    } catch {
      logout(false);
    }
  }
});
